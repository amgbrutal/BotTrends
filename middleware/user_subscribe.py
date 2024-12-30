from aiogram import types
from keyboards.user_keyboards import subscribe_keyboard
from aiogram.dispatcher.middlewares import BaseMiddleware
from aiogram.dispatcher.handler import CancelHandler


class SubscriptionMiddleware(BaseMiddleware):
    def __init__(self, channel_id):
        super().__init__()
        self.channel_id = channel_id

    async def check_subscription(self, user_id, bot):
        try:
            member = await bot.get_chat_member(self.channel_id, user_id)
            return member.status in ['member', 'administrator', 'creator']
        except Exception as e:
            print(f"Ошибка проверки подписки: {e}")
            return False

    async def on_pre_process_update(self, update: types.Update, data: dict):
        from config import ADMIN_ID, bot

        # Пропускаем администратора
        if update.message and update.message.from_user.id == ADMIN_ID:
            return
        if update.callback_query and update.callback_query.from_user.id == ADMIN_ID:
            return

        # Определяем ID пользователя
        if update.message:
            user_id = update.message.from_user.id
        elif update.callback_query:
            user_id = update.callback_query.from_user.id
        else:
            return  # Если это не сообщение или callback, пропускаем

        # Проверяем подписку
        is_subscribed = await self.check_subscription(user_id, bot)
        if not is_subscribed:
            # Если пользователь не подписан
            if update.message:
                await update.message.answer(
                    "❌ Чтобы продолжить пользоваться ботом, подпишитесь на канал Growth Path и нажмите '🔃 Проверить'.",
                    reply_markup=subscribe_keyboard
                )
                raise CancelHandler()

            if update.callback_query:
                await update.callback_query.message.answer(
                    "❌ Чтобы продолжить пользоваться ботом, подпишитесь на канал Growth Path и нажмите '🔃 Проверить'.",
                    reply_markup=subscribe_keyboard
                )
                raise CancelHandler()