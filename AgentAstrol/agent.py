"""Agent Tử Vi - Entry Point

Chế độ: 
  1. Luận giải nhanh (LLM Agent) - mặc định
  2. Xem lá số gốc (không luận giải)
  3. Tương tác (hỏi đáp về lá số)
"""
import sys
import os
import io

# Fix encoding for Windows console
try:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

from agent_astrology import TuViAgent, cli as interactive_cli


def quick_chart():
    """Chế độ xem lá số gốc (không luận giải)."""
    from engine.astrology_engine import AstrologyEngine

    engine = AstrologyEngine()
    print("=== LÁ SỐ TỬ VI (KHÔNG LUẬN GIẢI) ===")
    print("Nhập thông tin sinh (Dương lịch):")
    name = input("Họ tên: ").strip()
    day = int(input("Ngày: ").strip())
    month = int(input("Tháng: ").strip())
    year = int(input("Năm: ").strip())
    hour = int(input("Giờ (0-23): ").strip())
    gender = input("Giới tính (nam/nữ): ").strip().lower()

    cid = engine.create_chart(day=day, month=month, year=year,
                              hour=hour, gender=gender, name=name)
    print("\n" + engine.get_full_chart_text(cid))


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""

    if mode == "--quick" or mode == "-q":
        quick_chart()
    elif mode == "--interactive" or mode == "-i":
        interactive_cli()
    else:
        # Mặc định: LLM Agent luận giải
        interactive_cli()


if __name__ == "__main__":
    main()
