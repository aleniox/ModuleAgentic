from transformers import SpeechT5Processor, SpeechT5ForTextToSpeech, UniSpeechSatForXVector, Wav2Vec2FeatureExtractor
from transformers import SpeechT5HifiGan
from transformers import Seq2SeqTrainingArguments
from dataclasses import dataclass
from typing import Any, Dict, List, Union
import torch


device = "cuda:0" if torch.cuda.is_available() else "cpu"
def get_vn_tokens():
    tokens = [char for char in "áàạảãâẩấầậẫăẫắằặẳéèẻẽẹóòỏõọốồỗổộôớờởỡợơíìịĩỉýỳỷỹỵếềểễệêứừửữựưúùủũụđ1234567890 "]
    return tokens
processor = SpeechT5Processor.from_pretrained("dolphinnlp/voice_vi")
processor.tokenizer.add_tokens(get_vn_tokens())


# feature_extractor = Wav2Vec2FeatureExtractor.from_pretrained('microsoft/unispeech-sat-base-plus-sv')
speaker_model = UniSpeechSatForXVector.from_pretrained('microsoft/unispeech-sat-base-plus-sv')
spk_feature_extractor = Wav2Vec2FeatureExtractor.from_pretrained('microsoft/unispeech-sat-base-plus-sv')
speaker_model.to(device)
speaker_model.eval()
# def create_speaker_embedding(waveform):
#     global speaker_model
#     with torch.no_grad():
#         speaker_embeddings = speaker_model.encode_batch(torch.tensor(waveform))
#         speaker_embeddings = torch.nn.functional.normalize(speaker_embeddings, dim=2)
#         speaker_embeddings = speaker_embeddings.squeeze().cpu().numpy()
#     return speaker_embeddings
def create_speaker_embedding(waveform):
    global speaker_model, spk_feature_extractor
    
    with torch.no_grad():
        # Chuẩn hóa waveform đầu vào thành định dạng chuẩn tensor của transformers
        inputs = spk_feature_extractor(waveform, sampling_rate=16000, return_tensors="pt").to(device)
        
        # Chạy qua mô hình UniSpeechSat
        outputs = speaker_model(**inputs)
        
        # Mô hình này trả về một object, đặc trưng embedding nằm ngay ở thuộc tính .embeddings
        speaker_embeddings = outputs.embeddings # Kích thước tensor: [1, 512]
        
        # Thực hiện normalize y hệt logic cũ của đại vương
        speaker_embeddings = torch.nn.functional.normalize(speaker_embeddings, dim=1)
        
        # Squeeze để đưa về vector 1 chiều 512 phần tử và chuyển sang numpy
        speaker_embeddings = speaker_embeddings.squeeze().cpu().numpy()
        
    return speaker_embeddings


def prepare_dataset(example):
    global processor
    # load the audio data; if necessary, this resamples the audio to 16kHz
    audio = example['audio']
    # print(audio)
    # feature extraction and tokenization
    example = processor(
        text=example["text"].lower(),
        audio_target=audio["array"],
        sampling_rate=16000,
        return_attention_mask=False,
    )

    # strip off the batch dimension
    example["labels"] = example["labels"][0]

    # use SpeechBrain to obtain x-vector
    example["speaker_embeddings"] = create_speaker_embedding(audio["array"])

    return example


vocoder = SpeechT5HifiGan.from_pretrained("microsoft/speecht5_hifigan")


def is_not_too_long(input_ids):
    input_length = len(input_ids)
    return input_length < 400




@dataclass
class TTSDataCollatorWithPadding:
    processor: Any

    def __call__(self, features: List[Dict[str, Union[List[int], torch.Tensor]]]) -> Dict[str, torch.Tensor]:

        input_ids = [{"input_ids": feature["input_ids"]} for feature in features]
        label_features = [{"input_values": feature["labels"]} for feature in features]
        speaker_features = [feature["speaker_embeddings"] for feature in features]

        # collate the inputs and targets into a batch
        batch = processor.pad(
            input_ids=input_ids,
            labels=label_features,
            return_tensors="pt",
        )

        # replace padding with -100 to ignore loss correctly
        batch["labels"] = batch["labels"].masked_fill(
            batch.decoder_attention_mask.unsqueeze(-1).ne(1), -100
        )

        # not used during fine-tuning
        del batch["decoder_attention_mask"]

        # round down target lengths to multiple of reduction factor
        if model.config.reduction_factor > 1:
            target_lengths = torch.tensor([
                len(feature["input_values"]) for feature in label_features
            ])
            target_lengths = target_lengths.new([
                length - length % model.config.reduction_factor for length in target_lengths
            ])
            max_length = max(target_lengths)
            batch["labels"] = batch["labels"][:, :max_length]

        # also add in the speaker embeddings
        batch["speaker_embeddings"] = torch.tensor(speaker_features)

        return batch
    


if __name__ == "__main__":
    # tokenizer = SpeechT5Tokenizer.from_pretrained("microsoft/speecht5_tts")#"linl03/speecht5_tts_kcn"
    model = SpeechT5ForTextToSpeech.from_pretrained("dolphinnlp/voice_vi")
    
    from datasets import load_dataset, load_from_disk
    dataset = load_dataset("leduckhai/VietMed", split="train")
    dataset = dataset.map(
    prepare_dataset, remove_columns=dataset.column_names, load_from_cache_file=True, num_proc=1
)
    dataset = dataset.filter(is_not_too_long, input_columns=["input_ids"])


    dataset = dataset.train_test_split(test_size=0.1)
    
    data_collator = TTSDataCollatorWithPadding(processor=processor)


    model.resize_token_embeddings(len(processor.tokenizer))

    model.config.use_cache = False



    training_args = Seq2SeqTrainingArguments(
        output_dir="weights/voice_vi",  # change to a repo name of your choice
        per_device_train_batch_size=8,
        gradient_accumulation_steps=2,
        learning_rate=1e-5,
        warmup_steps=500,
        max_steps=15000,
        gradient_checkpointing=False,
        # fp16=True,
        bf16=True,
        # evaluation_strategy="steps",
        per_device_eval_batch_size=8,
        save_steps=2000,
        eval_steps=1000,
        logging_steps=25,
        report_to=["wandb"],
        eval_strategy="steps",
        save_strategy="steps",
        load_best_model_at_end=True,
        greater_is_better=False,
        label_names=["labels"],
        save_total_limit=3
    )

    from transformers import Seq2SeqTrainer

    trainer = Seq2SeqTrainer(
        args=training_args,
        model=model,
        train_dataset=dataset["train"],
        eval_dataset=dataset["test"],
        data_collator=data_collator,
        processing_class=processor.tokenizer,
    )

    trainer.train(
        # resume_from_checkpoint=True
        )