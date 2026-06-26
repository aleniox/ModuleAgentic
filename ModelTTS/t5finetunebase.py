from transformers import SpeechT5Processor, SpeechT5ForTextToSpeech, UniSpeechSatForXVector, Wav2Vec2FeatureExtractor
from transformers import Seq2SeqTrainingArguments
from dataclasses import dataclass
from typing import Any, Dict, List
import torch
import gc
import math
from transformers import Seq2SeqTrainer, TrainerCallback


device = "cuda:0" if torch.cuda.is_available() else "cpu"


def get_vn_tokens():
    tokens = [char for char in "áàạảãâẩấầậẫăẫắằặẳéèẻẽẹóòỏõọốồỗổộôớờởỡợơíìịĩỉýỳỷỹỵếềểễệêứừửữựưúùủũụđ1234567890 "]
    return tokens


processor = SpeechT5Processor.from_pretrained("dolphinnlp/voice_vi")
processor.tokenizer.add_tokens(get_vn_tokens())

speaker_model = UniSpeechSatForXVector.from_pretrained('microsoft/unispeech-sat-base-plus-sv')
spk_feature_extractor = Wav2Vec2FeatureExtractor.from_pretrained('microsoft/unispeech-sat-base-plus-sv')
speaker_model.to(device)
speaker_model.eval()


@dataclass
class TTSStreamingCollator:
    processor: Any
    speaker_model: Any
    spk_feature_extractor: Any
    device: str
    reduction_factor: int = 2
    max_input_length: int = 400
    max_speech_positions: int = 1876

    def __call__(self, features: List[Dict]) -> Dict[str, torch.Tensor]:
        batch_input_ids = []
        batch_labels = []
        audio_arrays = []

        for f in features:
            text = f.get("text", f.get("transcription", "")).lower()
            audio = f["audio"]
            audio_arrays.append(audio["array"])

            processed = self.processor(
                text=text,
                audio_target=audio["array"],
                sampling_rate=16000,
                return_attention_mask=False,
            )

            input_ids = processed["input_ids"][:self.max_input_length]
            labels = processed["labels"][0]

            batch_input_ids.append({"input_ids": input_ids})
            batch_labels.append({"input_values": labels})

        batch = self.processor.pad(
            input_ids=batch_input_ids,
            labels=batch_labels,
            return_tensors="pt",
        )

        batch["labels"] = batch["labels"].masked_fill(
            batch.decoder_attention_mask.unsqueeze(-1).ne(1), -100
        )
        del batch["decoder_attention_mask"]

        L = batch["labels"].shape[1]
        L = min(L, self.max_speech_positions)
        if self.reduction_factor > 1:
            L = L - (L % self.reduction_factor)
        batch["labels"] = batch["labels"][:, :L]

        with torch.no_grad():
            is_cuda = "cuda" in self.device
            with torch.amp.autocast(device_type="cuda" if is_cuda else "cpu", enabled=is_cuda, dtype=torch.float16):
                inputs = self.spk_feature_extractor(
                    audio_arrays, sampling_rate=16000, return_tensors="pt", padding=True
                ).to(self.device)
                outputs = self.speaker_model(**inputs)
                embeddings = torch.nn.functional.normalize(outputs.embeddings, dim=1)

        batch["speaker_embeddings"] = embeddings.cpu()

        return batch


class ClearMemoryCallback(TrainerCallback):
    def __init__(self, clean_every_steps=100):
        self.clean_every_steps = clean_every_steps

    def on_step_end(self, args, state, control, **kwargs):
        if state.global_step > 0 and state.global_step % self.clean_every_steps == 0:
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()


if __name__ == "__main__":
    model = SpeechT5ForTextToSpeech.from_pretrained("dolphinnlp/voice_vi")

    # Increase max_speech_positions to 4000 and calculate positional encoding table
    model.config.max_speech_positions = 4000
    pe = torch.zeros(4000, model.config.hidden_size)
    position = torch.arange(0, 4000).unsqueeze(1)
    div_term = torch.exp(torch.arange(0, model.config.hidden_size, 2).float() * -(math.log(10000.0) / model.config.hidden_size))
    pe[:, 0::2] = torch.sin(position.float() * div_term)
    pe[:, 1::2] = torch.cos(position.float() * div_term)
    pe = pe.unsqueeze(0)
    model.speecht5.decoder.prenet.encode_positions.pe = pe

    from datasets import load_dataset, interleave_datasets

    dict_hf = {
        "leduckhai/VietMed": "text",
        "doof-ferb/vlsp2020_vinai_100h": "transcription"
    }
    NUM_EVAL_SAMPLES = 500

    raw_datasets = []
    for hf_source, text_column in dict_hf.items():
        try:
            ds = load_dataset(hf_source, split="train", streaming=True)
            if text_column != "text":
                ds = ds.rename_column(text_column, "text")
            ds = ds.select_columns(["audio", "text"])
            raw_datasets.append(ds)
            print(f"Loaded {hf_source} (streaming)")
        except Exception as e:
            print(f"Failed to load {hf_source}: {e}")
            raise

    if not raw_datasets:
        raise ValueError("No datasets loaded!")

    all_data = interleave_datasets(raw_datasets, seed=42, stopping_strategy="all_exhausted")
    all_data = all_data.shuffle(buffer_size=10000, seed=42)

    eval_dataset = all_data.take(NUM_EVAL_SAMPLES)
    train_dataset = all_data.skip(NUM_EVAL_SAMPLES)

    data_collator = TTSStreamingCollator(
        processor=processor,
        speaker_model=speaker_model,
        spk_feature_extractor=spk_feature_extractor,
        device=device,
        reduction_factor=model.config.reduction_factor,
        max_speech_positions=model.config.max_speech_positions,
    )

    model.resize_token_embeddings(len(processor.tokenizer))
    model.config.use_cache = False

    training_args = Seq2SeqTrainingArguments(
        output_dir="weights/voice_vi",
        per_device_train_batch_size=8,
        gradient_accumulation_steps=2,
        max_steps=10000,
        learning_rate=1e-5,
        warmup_steps=500,
        gradient_checkpointing=False,
        bf16=True,
        per_device_eval_batch_size=2,
        save_steps=1000,
        eval_steps=1000,
        logging_steps=25,
        report_to=["wandb"],
        eval_strategy="steps",
        save_strategy="steps",
        load_best_model_at_end=True,
        greater_is_better=False,
        label_names=["labels"],
        remove_unused_columns=False,
        save_total_limit=3,
        dataloader_num_workers=0,
    )

    trainer = Seq2SeqTrainer(
        args=training_args,
        model=model,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        data_collator=data_collator,
        processing_class=processor.tokenizer,
        callbacks=[ClearMemoryCallback(clean_every_steps=100)]
    )

    trainer.train(
        # resume_from_checkpoint=True
        )
