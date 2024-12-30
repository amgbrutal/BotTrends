from aiogram.utils import executor




if __name__ == "__main__":
    from admin.handlers import *
    from bot.handlers import *
    executor.start_polling(dp, skip_updates=True)
