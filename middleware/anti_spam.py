import time
from collections import defaultdict
import re
from aiogram import types
from aiogram.dispatcher.middlewares import BaseMiddleware


class AntiSpamMiddleware(BaseMiddleware):
    def __init__(self, rate_limit=5, max_start_requests=3, block_duration=60):
        super().__init__()
        self.rate_limit = rate_limit
        self.max_start_requests = max_start_requests
        self.block_duration = block_duration
        self.last_message_time = defaultdict(float)
        self.user_start_requests = defaultdict(int)
        self.blocked_users = defaultdict(float)

    async def on_pre_process_message(self, message: types.Message, data: dict):
        from config import ADMIN_ID

        user_id = message.from_user.id
        current_time = time.time()

        # Исключение для администратора
        if user_id == ADMIN_ID:
            return  # Пропускаем проверки для администратора

        # Проверка на блокировку
        if user_id in self.blocked_users:
            if current_time < self.blocked_users[user_id]:
                remaining_time = round(self.blocked_users[user_id] - current_time)
                await message.answer(
                    f"❌ Вы заблокированы на {remaining_time} секунд за нарушение правил. Пожалуйста, подождите.")
                await message.delete()  # Удаляем сообщение
                raise RuntimeError("Пользователь заблокирован.")
            else:
                del self.blocked_users[user_id]

        # Проверка на частоту сообщений
        if current_time - self.last_message_time[user_id] < self.rate_limit:
            await message.answer("⚠️ Пожалуйста, не спамьте! Подождите немного перед отправкой следующего сообщения.")
            self.blocked_users[user_id] = current_time + self.block_duration
            await message.delete()  # Удаляем сообщение
            raise RuntimeError("Частое сообщение от пользователя.")

        # Обновить время последнего сообщения
        self.last_message_time[user_id] = current_time

        # Проверка на эмодзи
        if message.text and re.search(r'[\U00010000-\U0010ffff]', message.text):
            await message.answer("⚠️ Пожалуйста, не отправляйте смайлики.")
            await message.delete()  # Удаляем сообщение
            raise RuntimeError("Пользователь отправил сообщение со смайликами.")

        # Проверка на гифки
        if message.content_type == 'animation':
            await message.answer("⚠️ Гифки не поддерживаются.")
            await message.delete()  # Удаляем сообщение
            raise RuntimeError("Пользователь отправил гифку.")

        # Проверка на стикеры
        if message.content_type == 'sticker':
            await message.answer("⚠️ Стикеры не поддерживаются.")
            await message.delete()  # Удаляем сообщение
            raise RuntimeError("Пользователь отправил стикер.")

        # Проверка на фото
        if message.content_type == 'photo':
            await message.answer("⚠️ Фото не поддерживаются.")
            await message.delete()  # Удаляем сообщение
            raise RuntimeError("Пользователь отправил фото.")

        # Проверка на видео
        if message.content_type == 'video':
            await message.answer("⚠️ Видео не поддерживаются.")
            await message.delete()  # Удаляем сообщение
            raise RuntimeError("Пользователь отправил видео.")

        # Проверка на файлы (PDF, EXE, ZIP и другие)
        if message.content_type == 'document':
            file_name = message.document.file_name.lower()
            forbidden_extensions = [
                '.pdf', '.exe', '.zip', '.rar', '.apk', '.bat', '.cmd', '.sh',
                '.dll', '.py', '.js', '.html', '.php', '.sql', '.java',
                '.c', '.cpp', '.rb', '.txt', '.log', '.cfg', '.ini'
            ]
            if any(file_name.endswith(ext) for ext in forbidden_extensions):
                await message.answer(f"⚠️ Файлы форматов {', '.join(forbidden_extensions)} не поддерживаются.")
                await message.delete()  # Удаляем сообщение
                raise RuntimeError("Пользователь отправил запрещённый файл.")

        # Проверка на ссылки
        if message.text and re.search(r'http[s]?://', message.text):
            await message.answer("⚠️ Отправка ссылок запрещена.")
            await message.delete()  # Удаляем сообщение
            raise RuntimeError("Пользователь отправил ссылку.")

        # Защита от частой отправки команды /start
        if message.text and message.text.lower() == "/start":
            self.user_start_requests[user_id] += 1
            if self.user_start_requests[user_id] > self.max_start_requests:
                await message.answer("⚠️ Вы слишком часто нажимаете на команду /start. Пожалуйста, подождите немного.")
                self.blocked_users[user_id] = current_time + self.block_duration
                await message.delete()  # Удаляем сообщение
                raise RuntimeError("Пользователь слишком часто отправляет команду /start.")