import os
import tempfile
from pathlib import Path

import torch
import uvicorn
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from transformers import AutoTokenizer, BitsAndBytesConfig
from deepseekocr import DeepseekOCRForCausalLM

os.environ["CUDA_VISIBLE_DEVICES"] = "0"

app = FastAPI(title="DeepSeek OCR API", version="1.0.0")

_model = None
_tokenizer = None


class OCRRequest(BaseModel):
    image_path: str
    prompt: str = "<image>\n<|grounding|>Convert the document to markdown. "
    base_size: int = 1024
    image_size: int = 640
    crop_mode: bool = True
    save_results: bool = False
    output_path: str | None = None


class OCRResponse(BaseModel):
    success: bool
    text: str | None = None
    output_path: str | None = None
    error: str | None = None


def load_model():
    global _model, _tokenizer
    if _model is not None:
        return _model, _tokenizer

    model_name = "deepseek-ai/DeepSeek-OCR"

    _tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)

    quantization_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.bfloat16,
        llm_int8_skip_modules=[
            "sam_model",
            "vision_model",
            "encoder",
            "patch_embedding",
        ],
    )

    _model = DeepseekOCRForCausalLM.from_pretrained(
        model_name,
        _attn_implementation="flash_attention_2",
        use_safetensors=True,
        quantization_config=quantization_config,
        device_map="cuda:0",
    )
    _model = _model.eval()

    return _model, _tokenizer


@app.on_event("startup")
def startup():
    load_model()


@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": _model is not None}


@app.post("/ocr", response_model=OCRResponse)
async def ocr(request: OCRRequest):
    try:
        model, tokenizer = load_model()

        if not os.path.exists(request.image_path):
            raise HTTPException(status_code=400, detail=f"Image not found: {request.image_path}")

        out_path = request.output_path
        if out_path is None:
            out_path = tempfile.mkdtemp(prefix="ocr_output_")

        res = model.infer(
            tokenizer,
            prompt=request.prompt,
            image_file=request.image_path,
            output_path=Path(out_path),
            base_size=request.base_size,
            image_size=request.image_size,
            crop_mode=request.crop_mode,
            save_results=request.save_results,
            test_compress=True,
        )

        return OCRResponse(
            success=True,
            text=str(res) if res else None,
            output_path=str(out_path) if request.save_results else None,
        )

    except HTTPException:
        raise
    except Exception as e:
        return OCRResponse(success=False, error=str(e))


@app.post("/ocr/upload", response_model=OCRResponse)
async def ocr_upload(
    file: UploadFile = File(...),
    prompt: str = "<image>\n<|grounding|>Convert the document to markdown. ",
    base_size: int = 1024,
    image_size: int = 640,
    crop_mode: bool = True,
):
    try:
        model, tokenizer = load_model()

        suffix = Path(file.filename or "image.png").suffix or ".png"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(await file.read())
            tmp_path = tmp.name

        out_path = tempfile.mkdtemp(prefix="ocr_output_")

        res = model.infer(
            tokenizer,
            prompt=prompt,
            image_file=tmp_path,
            output_path=Path(out_path),
            base_size=base_size,
            image_size=image_size,
            crop_mode=crop_mode,
            save_results=True,
            test_compress=True,
        )

        os.unlink(tmp_path)

        return OCRResponse(
            success=True,
            text=str(res) if res else None,
            output_path=out_path,
        )

    except Exception as e:
        return OCRResponse(success=False, error=str(e))


if __name__ == "__main__":
    uvicorn.run("api:app", host="0.0.0.0", port=8010, reload=False)
