from loguru import logger
import sys
import os
from datetime import datetime

# Tạo thư mục logs nếu chưa có
os.makedirs("logs", exist_ok=True)

# Xóa handler mặc định
logger.remove()

# Thêm handler cho console với màu sắc
logger.add(
    sys.stdout,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <7}</level> | <cyan>{message}</cyan>",
    colorize=True
)

# Thêm handler cho file log theo ngày
logger.add(
    "logs/training_{time:YYYY-MM-DD}.log",  # Tên file tự động thêm ngày ⭐
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <7} | {message}",
    rotation="00:00",           # Tạo file mới vào lúc 00:00 mỗi ngày
    retention="10 days",        # Giữ log 10 ngày
    compression="zip",          # Nén file cũ
    level="INFO"
)

# Test
logger.info("🚀 Bắt đầu chương trình")
logger.success("✅ Log sẽ được ghi theo từng ngày")
logger.warning("⚠️ Mỗi ngày sẽ có 1 file log riêng")
logger.error("lỗi")
logger.info(f"📁 Log file: logs/training_{datetime.now().strftime('%Y-%m-%d')}.log")

# Log nhiều dòng
for i in range(5):
    logger.info(f"Test log {i+1}")
    
logger.info("✅ Hoàn thành!")