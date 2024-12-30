from aiogram.utils import executor
from config import BOT_TOKEN, bot, dp
from bot.handlers import *
from admin.handlers import *

if __name__ == "__main__":
    executor.start_polling(dp, skip_updates=True)
