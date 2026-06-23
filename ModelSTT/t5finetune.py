import os
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True,max_split_size_mb:128"

import numpy as np
import torch
from datasets import load_dataset
from transformers import (
    SpeechT5Processor,
    SpeechT5ForTextToSpeech,
    WhisperFeatureExtractor,
    WhisperModel,
    Seq2SeqTrainingArguments,
    Seq2SeqTrainer,
)
from dataclasses import dataclass
from typing import Any, List

# ── Model & Processor ──
processor = SpeechT5Processor.from_pretrained("dolphinnlp/voice_vi")
model = SpeechT5ForTextToSpeech.from_pretrained("dolphinnlp/voice_vi")
model.config.max_speech_positions = 4000
# Recreate positional encoding table for new max_speech_positions
import math
pe = torch.zeros(4000, model.config.hidden_size)
position = torch.arange(0, 4000).unsqueeze(1)
div_term = torch.exp(torch.arange(0, model.config.hidden_size, 2).float() * -(math.log(10000.0) / model.config.hidden_size))
pe[:, 0::2] = torch.sin(position.float() * div_term)
pe[:, 1::2] = torch.cos(position.float() * div_term)
pe = pe.unsqueeze(0)
model.speecht5.decoder.prenet.encode_positions.pe = pe
vn_tokens = [char for char in "áàạảãâẩấầậẫăẫắằặẳéèẻẽẹóòỏõọốồỗổộôớờởỡợơíìịĩỉýỳỷỹỵếềểễệêứừửữựưúùủũụđ1234567890 "]
processor.tokenizer.add_tokens(vn_tokens)

# ── Speaker Embedding Model (Whisper) — kept on CPU, only output moved to GPU ──
feature_extractor = WhisperFeatureExtractor.from_pretrained("openai/whisper-base")
speaker_model = WhisperModel.from_pretrained("openai/whisper-base").to("cuda")

def get_vietnamese_embedding_batch(waveforms):
    inputs = feature_extractor(
        waveforms, 
        sampling_rate=16000, 
        return_tensors="pt",
        chunk_length=30
    )
    
    # Đẩy input features lên GPU đồng bộ với mô hình
    input_features = inputs.input_features.to("cuda")
    
    with torch.no_grad():
        encoder_outputs = speaker_model.encoder(input_features)
        embeddings = encoder_outputs.last_hidden_state.mean(dim=1)
        embeddings = torch.nn.functional.normalize(embeddings, dim=1)
        
    # Trả về tensor dạng bfloat16 ngay trên GPU, dùng .detach() để tránh leak VRAM
    return embeddings.detach().to(torch.bfloat16)

# ── Raw Dataset (no map, no filter) ──
dataset = load_dataset("doof-ferb/vlsp2020_vinai_100h", split="train")
dataset = dataset.train_test_split(test_size=0.01)

# ── Data Collator (filter + process on-the-fly) ──

MAX_INPUT_LENGTH = 400

@dataclass
class TTSDataCollatorWithPadding:
    processor: Any
    reduction_factor: int = 1
    max_speech_positions: int = 1876

    def __call__(self, features: List[dict]) -> dict[str, torch.Tensor]:
        input_ids_list = []
        label_list = []
        waveforms = []

        for f in features:
            text_input = f["transcription"].lower()
            example = self.processor(
                text=text_input,
                audio_target=f["audio"]["array"],
                sampling_rate=16000,
                return_attention_mask=False,
            )
            input_ids = example["input_ids"][:MAX_INPUT_LENGTH]
            labels = example["labels"][0]

            input_ids_list.append({"input_ids": input_ids})
            label_list.append({"input_values": labels})
            waveforms.append(f["audio"]["array"])

        batch = self.processor.pad(
            input_ids=input_ids_list,
            labels=label_list,
            return_tensors="pt",
        )

        # Mask padding in labels
        batch["labels"] = batch["labels"].masked_fill(
            batch.decoder_attention_mask.unsqueeze(-1).ne(1), -100
        )
        del batch["decoder_attention_mask"]

        # Truncate to max_speech_positions and align to reduction_factor
        L = batch["labels"].shape[1]
        L = min(L, self.max_speech_positions)
        if self.reduction_factor > 1:
            L = L - (L % self.reduction_factor)
        batch["labels"] = batch["labels"][:, :L]

        # Batch Whisper speaker embedding — single GPU call
        batch["speaker_embeddings"] = get_vietnamese_embedding_batch(waveforms)
        del waveforms
        # import gc; gc.collect(); torch.cuda.empty_cache()
        return batch

data_collator = TTSDataCollatorWithPadding(
    processor=processor,
    reduction_factor=model.config.reduction_factor,
    max_speech_positions=model.config.max_speech_positions,
)

model.resize_token_embeddings(len(processor.tokenizer))
model.config.use_cache = False

# ── Training Arguments ──
training_args = Seq2SeqTrainingArguments(
    output_dir="weights/voice_vi",
    per_device_train_batch_size=4,
    gradient_accumulation_steps=4,
    learning_rate=1e-5,
    warmup_steps=500,
    gradient_checkpointing=True,
    bf16=True,
    eval_strategy="steps",
    per_device_eval_batch_size=8,
    save_steps=200,
    eval_steps=200,
    logging_steps=25,
    report_to=["wandb"],
    load_best_model_at_end=True,
    greater_is_better=False,
    label_names=["labels"],
    remove_unused_columns=False,
    # remove_unused_columns=True,
    dataloader_pin_memory=False,
    save_total_limit=3,
    push_to_hub=False,
)

# ── Trainer ──
trainer = Seq2SeqTrainer(
    args=training_args,
    model=model,
    train_dataset=dataset["train"],
    eval_dataset=dataset["test"],
    data_collator=data_collator,
    processing_class=processor.tokenizer,
)

if __name__ == "__main__":
    trainer.train(
        # resume_from_checkpoint=True
        )
