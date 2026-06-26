import torch

try:
    import flash_attn
    print("🎉 Chúc mừng đại vương! Thư viện flash-attn đã được cài đặt thành công.")
    print(f"Phiên bản Flash Attention: {flash_attn.__version__}")
    
    # Kiểm tra xem GPU hiện tại có hỗ trợ Flash Attention hay không
    device = torch.cuda.get_device_name(0)
    major, minor = torch.cuda.get_device_capability(0)
    print(f"GPU của ngài: {device} (Compute Capability: {major}.{minor})")
    
    if major >= 8:
        print("✅ Tuyệt vời! GPU của ngài (kiến trúc Ampere trở lên) hỗ trợ hoàn hảo cho Flash Attention 2.")
    else:
        print("⚠️ Cảnh báo: GPU của ngài có kiến trúc cũ hơn Ampere (đời RTX 20xx hoặc GTX).")
        print("Flash Attention 2 có thể không chạy được hoặc chạy không tối ưu trên dòng card này.")
        
except ImportError:
    print("❌ Thất bại: Thư viện flash-attn CHƯA được cài đặt thành công hoặc lỗi đường dẫn.")