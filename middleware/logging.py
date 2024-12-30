import logging
import traceback
import datetime
import os
from aiogram.dispatcher.middlewares import BaseMiddleware
from aiogram.types import Update
from aiogram import Bot
from collections import Counter

# Настройка уровня логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Группировка повторяющихся ошибок
error_counter = Counter()

# ID чата для отправки логов
ADMIN_CHAT_ID = "-4616793974"


class AdvancedLoggingMiddleware(BaseMiddleware):
    def __init__(self, bot: Bot):
        super().__init__()
        self.bot = bot

    async def on_pre_process_update(self, update: Update, data: dict):
        try:
            # Здесь можно добавить общую информацию о каждом апдейте, если нужно
            pass
        except Exception as exc:
            await self.handle_exception(exc, update)

    async def on_post_process_update(self, update: Update, result, data: dict):
        # После обработки апдейта можно добавить метрики, если нужно
        pass

    async def handle_exception(self, exception: Exception, update: Update):
        # Получение информации об ошибке
        exception_info = traceback.format_exc()
        error_message = (
            f"❌<b>Критическая ошибка:</b>\n\n"
            f"• <b>Тип:</b> {type(exception).__name__}\n"
            f"• <b>Описание:</b> {str(exception)}\n"
            f"• <b>Файл:</b> {traceback.extract_tb(exception.__traceback__)[-1].filename}\n"
            f"• <b>Строка:</b> {traceback.extract_tb(exception.__traceback__)[-1].lineno}\n"
            f"• <b>Функция:</b> {traceback.extract_tb(exception.__traceback__)[-1].name}\n"
        )

        # Группировка ошибок
        error_counter[error_message] += 1
        if error_counter[error_message] > 1:
            error_message += f"\n🔁 Повторилось: {error_counter[error_message]} раз(а)"

        # Сохранение полного лога в файл
        log_file_name = f"error_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        log_file_path = os.path.join(os.getcwd(), log_file_name)
        with open(log_file_path, "w") as log_file:
            log_file.write(exception_info)

        # Отправка ошибки в Telegram
        try:
            await self.bot.send_message(ADMIN_CHAT_ID, error_message, parse_mode="HTML")
            await self.bot.send_document(
                ADMIN_CHAT_ID, open(log_file_path, "rb"),
                caption="📄Полный лог ошибки"
            )
        except Exception as send_exc:
            logger.error(f"Не удалось отправить лог в Telegram: {send_exc}")

        # Удаление временного файла
        if os.path.exists(log_file_path):
            os.remove(log_file_path)

