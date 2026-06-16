from tools.registry import registry, Tool

_bot_instance = None


def set_bot(bot):
    global _bot_instance
    _bot_instance = bot


async def send_telegram(text: str, chat_id: str = None):
    if _bot_instance is None:
        return "Loi: Bot chua duoc khoi tao"
    try:
        target = int(chat_id) if chat_id else None
        if target:
            await _bot_instance.send_message(target, text)
        # Without chat_id, we can't send - the handler will provide it
        return f"Da gui tin nhan: {text[:100]}..."
    except Exception as e:
        return f"Loi gui tin nhan: {e}"


async def send_telegram_reply(text: str, chat_id: int):
    if _bot_instance is None:
        return "Loi: Bot chua duoc khoi tao"
    try:
        await _bot_instance.send_message(chat_id, text)
        return f"Da gui tin nhan: {text[:100]}..."
    except Exception as e:
        return f"Loi gui tin nhan: {e}"


registry.register(Tool(
    name="send_telegram",
    description="Gui tin nhan Telegram",
    parameters={"text": "Noi dung tin nhan"},
    fn=send_telegram,
))
