# from transformers import AutoModel, AutoTokenizer
# import torch
# import os
# os.environ["CUDA_VISIBLE_DEVICES"] = '0'
model_name = 'deepseek-ai/DeepSeek-OCR'

# tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
# model = AutoModel.from_pretrained(model_name, 
#                                 #   _attn_implementation='flash_attention_2', 
#                                   _attn_implementation="eager",
#                                   trust_remote_code=True, 
#                                   use_safetensors=True)
# model = model.eval().cuda().to(torch.bfloat16)

# # prompt = "<image>\nFree OCR. "
# prompt = "<image>\n<|grounding|>Convert the document to markdown. "
# image_file = r'D:\ModuleAgentic\ModelOCR\Screenshot 2026-04-13 161943.png'
# output_path = r'D:\ModuleAgentic\ModelOCR\output'

# # infer(self, tokenizer, prompt='', image_file='', output_path = ' ', base_size = 1024, image_size = 640, crop_mode = True, test_compress = False, save_results = False):

# # Tiny: base_size = 512, image_size = 512, crop_mode = False
# # Small: base_size = 640, image_size = 640, crop_mode = False
# # Base: base_size = 1024, image_size = 1024, crop_mode = False
# # Large: base_size = 1280, image_size = 1280, crop_mode = False

# # Gundam: base_size = 1024, image_size = 640, crop_mode = True

# res = model.infer(tokenizer, prompt=prompt, image_file=image_file, output_path = output_path, base_size = 1024, image_size = 640, crop_mode=True, save_results = True, test_compress = True)



# import os
# import torch
# from transformers import AutoModel, AutoTokenizer, BitsAndBytesConfig

# os.environ["CUDA_VISIBLE_DEVICES"] = '0'
# model_name = 'deepseek-ai/DeepSeek-OCR'

# tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)

# # --- CẤU HÌNH LƯỢNG TỬ HÓA 8-BIT ---
# quantization_config = BitsAndBytesConfig(
#     load_in_8bit=True,  # Kích hoạt chế độ 8-bit
#     llm_int8_skip_modules=["sam_model", "vision_model", "encoder", "patch_embedding"]
# )

# model = AutoModel.from_pretrained(
#     model_name, 
#     _attn_implementation="eager", # Giữ nguyên cấu hình attention của ngài
#     trust_remote_code=True, 
#     use_safetensors=True,
#     quantization_config=quantization_config,
#     device_map="cuda:0"            # Ép model load thẳng vào GPU 0
# )

# # THÔNG BÁO QUAN TRỌNG: 
# # Khi dùng bitsandbytes 8-bit, KHÔNG ĐƯỢC DÙNG `.cuda()` hay `.to(torch.bfloat16)`
# # Thư viện sẽ tự động quản lý việc này. Ngài chỉ cần chuyển sang chế độ eval:
# model = model.eval()

# # --- Phần xử lý dữ liệu của đại vương ---
# prompt = "<image>\n<|grounding|>Convert the document to markdown. "
# image_file = r'D:\ModuleAgentic\ModelOCR\Screenshot 2026-04-13 161943.png'
# output_path = r'D:\ModuleAgentic\ModelOCR\output'

# res = model.infer(
#     tokenizer, 
#     prompt=prompt, 
#     image_file=image_file, 
#     output_path=output_path, 
#     base_size=1024, 
#     image_size=640, 
#     crop_mode=True, 
#     save_results=True, 
#     test_compress=True
# )


import os
import torch
from transformers import AutoModel, AutoTokenizer, BitsAndBytesConfig

os.environ["CUDA_VISIBLE_DEVICES"] = '0'
# model_name = 'deepseek-ai/DeepSeek-OCR-2'

tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)

# --- CẤU HÌNH LƯỢNG TỬ HÓA 4-BIT (NF4) ---
quantization_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",            # Sử dụng kiểu dữ liệu NF4 tối ưu cho LLM
    bnb_4bit_use_double_quant=True,       # Lượng tử hóa 2 lần để tiết kiệm thêm VRAM
    bnb_4bit_compute_dtype=torch.float16,  # Ép kiểu tính toán về Float16 (Half) để khớp với file ngài vừa sửa
    llm_int8_skip_modules=["sam_model", "vision_model", "encoder", "patch_embedding"] # Né các module ảnh 4 chiều để tránh lỗi ma trận
)

model = AutoModel.from_pretrained(
    model_name, 
    _attn_implementation="flash_attention_2",
    trust_remote_code=True, 
    use_safetensors=True,
    quantization_config=quantization_config,
    device_map="cuda:0"                   # Load thẳng vào GPU 0
)

# Chuyển sang chế độ eval và tuyệt đối không dùng .cuda() hay .to() thủ công nữa
model = model.eval()

# --- Phần xử lý dữ liệu của đại vương ---
prompt = "<image>\n<|grounding|>Convert the document to markdown. "
image_file = r'D:\ModuleAgentic\ModelOCR\Screenshot 2026-06-22 084909.png'
output_path = r'D:\ModuleAgentic\ModelOCR\output'

res = model.infer(
    tokenizer, 
    prompt=prompt, 
    image_file=image_file, 
    output_path=output_path, 
    base_size=1024, 
    image_size=640, 
    crop_mode=True, 
    save_results=True, 
    test_compress=True
)