from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
import config

bot = None
dp = Dispatcher()
approval_pending = {}

if config.TELEGRAM_BOT_TOKEN:
    try:
        bot = Bot(
            token=config.TELEGRAM_BOT_TOKEN,
            default=DefaultBotProperties(parse_mode=None),
        )
    except Exception:
        bot = None
