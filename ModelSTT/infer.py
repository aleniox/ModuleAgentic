import os
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

import torch
import soundfile as sf
from transformers import SpeechT5Processor, SpeechT5ForTextToSpeech, SpeechT5HifiGan
from speechbrain.inference.speaker import EncoderClassifier

device = "cuda" if torch.cuda.is_available() else "cpu"

# ── Model ──
processor = SpeechT5Processor.from_pretrained("dolphinnlp/voice_vi")
model = SpeechT5ForTextToSpeech.from_pretrained(r"D:\ModuleAgentic\weights\voice_vi\checkpoint-10476").to(device)
model.eval()

# ── Vocoder ──
vocoder = SpeechT5HifiGan.from_pretrained("microsoft/speecht5_hifigan").to(device)

# ── Speaker embedding ──
speaker_model = EncoderClassifier.from_hparams(
    source="speechbrain/spkrec-ecapa-voxceleb",
    run_opts={"device": device},
)
speaker_model.eval()
# vn_tokens = [char for char in "áàạảãâẩấầậẫăẫắằặẳéèẻẽẹóòỏõọốồỗổộôớờởỡợơíìịĩỉýỳỷỹỵếềểễệêứừửữựưúùủũụđ1234567890 "]
# processor.tokenizer.add_tokens(vn_tokens)
# ── Speaker embedding from a reference audio ──
def get_speaker_embedding(waveform, sr=16000):
    with torch.no_grad():
        wav = torch.tensor(waveform, dtype=torch.float32).unsqueeze(0).to(device)
        emb = speaker_model.encode_batch(wav)
        emb = emb.squeeze(1)
        emb = torch.nn.functional.normalize(emb, dim=1)
    return emb.squeeze(0)

def synthesize(text, speaker_embedding, output_path="output.wav"):
    inputs = processor(text=text, return_tensors="pt")
    input_ids = inputs["input_ids"].to(device)

    with torch.no_grad():
        waveform = model.generate_speech(
            input_ids,
            speaker_embeddings=speaker_embedding.unsqueeze(0),
            vocoder=vocoder,
        )

    waveform = waveform.cpu().numpy()
    sf.write(output_path, waveform, samplerate=16000)
    print(f"Saved to {output_path}")
    return waveform

if __name__ == "__main__":
    import numpy as np

    # Use a random speaker embedding (or provide a reference wav path)
    # Example: use random embedding
    dummy_embedding = torch.randn(512, device=device)
    dummy_embedding = torch.nn.functional.normalize(dummy_embedding, dim=0)

    text = "Xin chào, đây là giọng nói tổng hợp từ mô hình SpeechT5."
    synthesize(text, dummy_embedding)
