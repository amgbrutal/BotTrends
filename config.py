from aiogram import Bot, Dispatcher
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from middleware.anti_spam import AntiSpamMiddleware
from middleware.user_subscribe import SubscriptionMiddleware
from middleware.logging import AdvancedLoggingMiddleware
import os


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if value is None or not value.strip():
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value

BOT_TOKEN = _require_env("BOT_TOKEN")
CHANNEL_ID = os.getenv("CHANNEL_ID", "").strip() or "@offgrowpath"
ADMIN_ID = int(_require_env("ADMIN_ID"))

DB_USER = _require_env("DB_USER")
DB_PASSWORD = _require_env("DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME", "").strip() or "gpdb"
DB_HOST = _require_env("DB_HOST")
DB_PORT = os.getenv("DB_PORT", "").strip() or "5432"

#Запуск бота и диспатчера
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(bot, storage=storage)
dp.middleware.setup(AntiSpamMiddleware(rate_limit=5, max_start_requests=3, block_duration=5))
dp.middleware.setup(SubscriptionMiddleware(CHANNEL_ID))
dp.middleware.setup(AdvancedLoggingMiddleware(bot))
