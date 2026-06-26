import os
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

import torch
import soundfile as sf
from transformers import SpeechT5Processor, SpeechT5ForTextToSpeech, SpeechT5HifiGan
from speechbrain.inference.speaker import EncoderClassifier
import sys
import os

# 1. Định nghĩa đường dẫn trỏ thẳng vào thư mục chứa file bigvgan.py
# (Sử dụng os.path giúp code chạy mượt mà trên cả Windows lẫn Linux)
bigvgan_path = os.path.join(r"D:\ModuleAgentic\ModelSTT", "BigVGAN")

# 2. Bơm đường dẫn này vào danh sách tìm kiếm của Python
if bigvgan_path not in sys.path:
    sys.path.append(bigvgan_path)

# 3. Bây giờ đại vương có thể gọi tự do các hàm hoặc class bên trong file bigvgan.py
# from bigvgan import BigVGAN
import bigvgan
device = "cuda:0" if torch.cuda.is_available() else "cpu"

# ── Model ──
processor = SpeechT5Processor.from_pretrained("dolphinnlp/voice_vi")
model = SpeechT5ForTextToSpeech.from_pretrained(r"D:\ModuleAgentic\weights\voice_vi\checkpoint-15000").to(device)
model.eval()

# ── Vocoder ──
# vocoder = SpeechT5HifiGan.from_pretrained("microsoft/speecht5_hifigan").to(device)

vocoder = bigvgan.BigVGAN.from_pretrained(r'D:\ModuleAgentic\ModelSTT\bigvgan_v2_22khz_80band_256x', use_cuda_kernel=False)

# remove weight norm in the model and set to eval mode
vocoder.remove_weight_norm()
vocoder = vocoder.eval().to(device)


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
        # 1. Bắt SpeechT5 sinh ra Log-Mel Spectrogram thô (vocoder=None)
        # Đầu ra có kích thước: [1, Time_steps, 80]
        mel_output = model.generate_speech(
            input_ids,
            speaker_embeddings=speaker_embedding.unsqueeze(0),
            vocoder=None  # <--- Bắt buộc giữ None để lấy Mel thô
        )
        
        mel_output = mel_output.to(device)
        if mel_output.ndim == 2:
            mel_output = mel_output.unsqueeze(0)

        # 2. ĐẢO TRỤC (Transpose): Biến [1, Time_steps, 80] thành [1, 80, Time_steps]
        # Vì bản BigVGAN của đại vương là 80band nên khớp khít khịt luôn, không cần pad!
        mel_output = mel_output.transpose(1, 2)

        # 3. Đưa ma trận đã đảo trục vào BigVGAN để sinh sóng âm Waveform
        waveform = vocoder(mel_output)
        
        # Đưa về mảng 1 chiều cho numpy
        waveform = waveform.squeeze().cpu().numpy()

    # 4. LƯU Ý CHÍ MẠNG: Đổi samplerate về đúng 22050 cho bản BigVGAN 22khz
    sf.write(output_path, waveform, samplerate=22050)
    print(f"Saved to {output_path} thành công với định dạng BigVGAN 22kHz - 80band!")
    return waveform

if __name__ == "__main__":
    import numpy as np

    # Use a random speaker embedding (or provide a reference wav path)
    # Example: use random embedding
    dummy_embedding = torch.randn(512, device=device)
    dummy_embedding = torch.nn.functional.normalize(dummy_embedding, dim=0)

    text = "Xin chào, đây là giọng nói tổng hợp từ mô hình SpeechT5."
    synthesize(text, dummy_embedding)
