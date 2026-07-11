
import os
import torch
from transformers import AutoTokenizer, BitsAndBytesConfig
from deepseekocr import DeepseekOCRForCausalLM

os.environ["CUDA_VISIBLE_DEVICES"] = '0'
model_name = 'deepseek-ai/DeepSeek-OCR'

tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)

quantization_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_use_double_quant=True,
    bnb_4bit_compute_dtype=torch.bfloat16,
    llm_int8_skip_modules=["sam_model", "vision_model", "encoder", "patch_embedding"]
)

model = DeepseekOCRForCausalLM.from_pretrained(
    model_name,
    _attn_implementation="flash_attention_2",
    use_safetensors=True,
    quantization_config=quantization_config,
    device_map="cuda:0",
)

model = model.eval()

# --- Phần xử lý dữ liệu của đại vương ---
prompt = "<image>\n<|grounding|>Convert the document to markdown. "
image_file = r"C:\Users\ADMIN\Pictures\Screenshots\Screenshot 2025-03-13 084642.png"
output_path = r'D:\ModuleAgentic\ModelOCR\output'
import time
start_time = time.time()
res = model.infer(
    tokenizer, 
    prompt=prompt, 
    image_file=image_file, 
    output_path=output_path, 
    base_size=1024, 
    image_size=640, 
    crop_mode=True, 
    save_results=True, 
    test_compress=True,
    eval_mode=True
)
print("Thời gian thực hiện:", time.time() - start_time, "giây")