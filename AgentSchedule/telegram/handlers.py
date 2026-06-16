import asyncio
import json
import config
from aiogram import types
from aiogram.filters import Command

from agent.llm import LLMClient
from agent.core import Agent
from tools.telegram_tool import set_bot
from tools.schedule_tool import set_current_user_id
from user_store import save_user
from telegram.bot import dp, bot, approval_pending
from scheduler.engine import ScheduleEngine
from logger import info, step, approval as approval_log, error as error_log

llm = LLMClient()


def setup(schedule_engine: ScheduleEngine):
    set_bot(bot)

    @dp.message(Command("start"))
    async def cmd_start(message: types.Message):
        await message.answer(
            "AI Agent san sang!\n\n"
            "Gui yeu cau cua ban, toi se phan tich va thuc hien.\n\n"
            "Lenh:\n"
            "/list - Xem lich trinh\n"
            "/reload - Tai lai lich tu Excel\n"
            "/help - Huong dan"
        )

    @dp.message(Command("help"))
    async def cmd_help(message: types.Message):
        await message.answer(
            "Cach su dung:\n"
            "Gui bat ky yeu cau gi, toi se xu ly.\n\n"
            "Vi du:\n"
            "- Tim kiem thong tin ve Python\n"
            "- Doc file config.txt\n"
            "- Liet ke file trong thu muc data\n"
            "- Them lich nhao toi uong nuoc moi 2 tieng\n"
            "- Xem lich trinh hien tai\n\n"
            "Lenh dac biet:\n"
            "/list - Xem lich trinh\n"
            "/reload - Tai lai lich tu Excel\n"
            "/status - Kiem tra trang thai"
        )

    @dp.message(Command("list"))
    async def cmd_list(message: types.Message):
        from tools.schedule_tool import read_schedule_tool
        result = await read_schedule_tool()
        info("CMD", f"/list from {message.from_user.id}")
        await message.answer(result)

    @dp.message(Command("reload"))
    async def cmd_reload(message: types.Message):
        try:
            info("CMD", f"/reload from {message.from_user.id}")
            await schedule_engine.reload()
            await message.answer("Da tai lai lich trinh tu Excel.")
        except Exception as e:
            await message.answer(f"Loi: {e}")

    @dp.message(Command("status"))
    async def cmd_status(message: types.Message):
        connected = await llm.check_connection()
        status = (
            f"Trang thai:\n"
            f"LLM: {'OK' if connected else 'KHONG KET NOI'}\n"
            f"Lich: {len(schedule_engine.jobs)} lich\n"
            f"Model: {config.LLM_MODEL}"
        )
        await message.answer(status)

    @dp.message()
    async def handle_message(message: types.Message):
        user_id = message.from_user.id
        text = message.text.strip()

        if not text:
            return

        if text.lower() in ["/start", "/help", "/list", "/reload", "/status"]:
            return

        if user_id in approval_pending:
            data = approval_pending[user_id]
            is_yes = text.lower() in [
                "yes", "y", "ok", "oke", "okie", "yeah", "yh", "go",
                "do it", "lam di", "duoc", "co", "dong y", "do", "lam di",
            ]
            data["approved"] = is_yes
            data["event"].set()
            if is_yes:
                approval_log(user_id, "DA XAC NHAN")
                await message.reply("Da xac nhan, dang thuc hien...")
            else:
                approval_log(user_id, "BI TU CHOI")
                await message.reply("Da huy.")
            return

        step(user_id, f"New message: {text[:60]}")
        save_user(user_id, user_id, username=message.from_user.username)
        set_current_user_id(user_id)

        await message.bot.send_chat_action(
            chat_id=message.chat.id, action="typing"
        )

        async def ask_approval(uid, msg):
            sent = await bot.send_message(uid, msg)
            event = asyncio.Event()
            approval_pending[uid] = {"event": event, "approved": False}
            approval_log(uid, "Gui yeu cau xac nhan")
            return event

        agent = Agent(llm_client=llm, user_id=user_id, on_ask_approval=ask_approval)

        try:
            context = {
                "chat_id": user_id,
                "bot": bot,
                "approval_pending_ref": approval_pending,
            }
            info("AGENT", f"Start agent.run() for user {user_id}")
            final_response = await agent.run(user_input=text, context=context)
            if final_response:
                step(user_id, f"Send response ({len(final_response)} chars)")
                await message.reply(final_response, parse_mode=None)
        except Exception as e:
            error_log("HANDLER", f"{user_id}: {e}")
            await message.reply(f"Co loi xay ra: {e}")
            approval_pending.pop(user_id, None)
