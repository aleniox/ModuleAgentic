import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

import config
import tools
from agent.llm import LLMClient
from telegram.bot import dp, bot
from telegram.handlers import setup
from scheduler.engine import ScheduleEngine
from logger import info, error as error_log


async def main():
    info("MAIN", "Khoi dong AI Agent + Scheduler...")

    if not config.TELEGRAM_BOT_TOKEN:
        error_log("MAIN", "TELEGRAM_BOT_TOKEN chua duoc cau hinh trong .env")
        print("  Tao bot tai @BotFather va them token vao file .env")
        return

    if bot is None:
        error_log("MAIN", "Telegram bot khoi dong that bai. Kiem tra token.")
        return

    llm = LLMClient()
    connected = await llm.check_connection()
    if not connected:
        error_log("MAIN", f"Khong the ket noi toi LLM server tai {config.LLM_API_URL}")
        print("  Dam bao llama-server dang chay")
        return

    info("MAIN", f"LLM ({config.LLM_MODEL}) san sang")
    info("MAIN", "Telegram bot OK")

    schedule_engine = ScheduleEngine(bot=bot)

    setup(schedule_engine)

    await schedule_engine.start()
    info("MAIN", f"Schedule engine: {len(schedule_engine.jobs)} lich")

    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await asyncio.sleep(0.5)

        info("MAIN", "Dang chay! Gui tin nhan tren Telegram")
        print("=" * 50)
        print("  AI Agent dang chay! Gui tin nhan tren Telegram")
        print("=" * 50)

        await dp.start_polling(
            bot,
            allowed_updates=["message"],
        )
    except Exception as e:
        if "Conflict" in str(e):
            error_log("MAIN", "Conflict - instance khac dang chay!")
            print("  Giai phap:")
            print("  1. Tat cac terminal/CMD dang chay bot")
            print("  2. Task Manager > ket thuc Python process")
            print("  3. Chay lai")
        else:
            error_log("MAIN", str(e))
    finally:
        await schedule_engine.stop()
        try:
            await bot.session.close()
        except Exception:
            pass


if __name__ == "__main__":
    asyncio.run(main())
