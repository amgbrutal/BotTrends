from aiogram import Bot, Dispatcher
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from middleware.anti_spam import AntiSpamMiddleware
from middleware.user_subscribe import SubscriptionMiddleware
from middleware.logging import AdvancedLoggingMiddleware

BOT_TOKEN = "REDACTED_TELEGRAM_BOT_TOKEN"
CHANNEL_ID = "@offgrowpath"
ADMIN_ID = 718032926

DB_USER = 'brikz'
DB_PASSWORD = 'REDACTED_DB_PASSWORD'
DB_NAME = 'gpdb'
DB_HOST = 'REDACTED_DB_HOST'
DB_PORT = '5432'

#Запуск бота и диспатчера
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(bot, storage=storage)
dp.middleware.setup(AntiSpamMiddleware(rate_limit=5, max_start_requests=3, block_duration=5))
dp.middleware.setup(SubscriptionMiddleware(CHANNEL_ID))
dp.middleware.setup(AdvancedLoggingMiddleware(bot))
