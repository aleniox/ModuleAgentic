# from transformers import AutoProcessor, AutoModelForImageTextToText
# import torch

# MODEL_PATH = "zai-org/GLM-OCR"
# messages = [
#     {
#         "role": "user",
#         "content": [
#             {
#                 "type": "image",
#                 "url": r"D:\ModuleAgentic\ModelOCR\Screenshot 2026-04-13 161943.png"
#             },
#             {
#                 "type": "text",
#                 "text": "Text Recognition:"
#             }
#         ],
#     }
# ]
# processor = AutoProcessor.from_pretrained(MODEL_PATH, trust_remote_code=True)
# model = AutoModelForImageTextToText.from_pretrained(
#     pretrained_model_name_or_path=MODEL_PATH,
#     torch_dtype="auto",
#     device_map="auto",
#     trust_remote_code=True,
# )
# inputs = processor.apply_chat_template(
#     messages,
#     tokenize=True,
#     add_generation_prompt=True,
#     return_dict=True,
#     return_tensors="pt"
# ).to(model.device)
# inputs.pop("token_type_ids", None)
# import time
# start = time.time()
# generated_ids = model.generate(**inputs, max_new_tokens=8192)
# output_text = processor.decode(generated_ids[0][inputs["input_ids"].shape[1]:], skip_special_tokens=False)
# print(output_text)
# print("Thời gian thực hiện:", time.time() - start, "giây")