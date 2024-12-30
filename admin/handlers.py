from aiogram import types
from aiogram.dispatcher import FSMContext
from aiogram.types import ContentType, ParseMode

from keyboards.admin_keyboards import *
from admin.texts import admin_panel_text, admin_main_menu_text
from bot.states import UserInfoStates, BroadcastState
from config import ADMIN_ID, dp, bot
from db.db_utils import create_db_pool, fetch_user_data, fetch_user_data_by_username
from keyboards.user_keyboards import *


# Обработчик для кнопки "Административная панель"
@dp.callback_query_handler(lambda c: c.data == "admin_panel")
async def admin_panel(callback_query: types.CallbackQuery):
    if callback_query.from_user.id == ADMIN_ID:
        await callback_query.message.edit_text(
            admin_panel_text, reply_markup=admin_panel_menu, parse_mode="HTML"
        )
    else:
        await callback_query.answer("У вас нет доступа к этому разделу", show_alert=True)


# Обработчик для кнопки "Назад" в админ-панель
@dp.callback_query_handler(lambda c: c.data == "back_to_admin_menu")
async def back_to_admin_menu(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text(
        admin_main_menu_text, reply_markup=admin_menu, parse_mode="HTML"
    )


# Обработчик для кнопки "Информация о пользователе"
@dp.callback_query_handler(lambda c: c.data == "user_info")
async def user_info(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text(
        "👤Информация о пользователе: выберите, как искать:",
        reply_markup=user_info_menu,
        parse_mode="HTML"
    )


# Обработчик для кнопки "Найти пользователя"
@dp.callback_query_handler(lambda c: c.data == "find_user")
async def find_user(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text(
        "🔎Введите User ID или Username (без @):",
        parse_mode="HTML"
    )
    await UserInfoStates.waiting_for_user_input.set()


# Обработчик ввода User ID или Username
@dp.message_handler(state=UserInfoStates.waiting_for_user_input)
async def search_user(message: types.Message, state: FSMContext):
    user_input = message.text.strip()

    try:
        if user_input.isdigit():
            user_id = int(user_input)
            result = await fetch_user_data(user_id)
        else:
            if user_input.startswith("@"): user_input = user_input[1:]
            result = await fetch_user_data_by_username(user_input)

        if result:
            pool = await create_db_pool()
            async with pool.acquire() as connection:
                user_rating_data = await connection.fetchrow(
                    "SELECT rating, title FROM user_ratings WHERE user_id = $1",
                    result.get('user_id')
                )

            if user_rating_data:
                rating = user_rating_data.get("rating", 0)
                title = user_rating_data.get("title", "Без звания")
            else:
                rating = 0
                title = "Без звания"

            user_info = (
                f"👤<b>Информация о пользователе</b>\n\n"
                f"• <b>User ID:</b> {result.get('user_id', 'Не указан')}\n"
                f"• <b>Username:</b> {result.get('username', 'Не указан')}\n"
                f"• <b>Возраст:</b> {result.get('age', 'Не указан')}\n"
                f"• <b>Пол:</b> {result.get('gender', 'Не указан')}\n"
                f"• <b>Страна:</b> {result.get('country', 'Не указана')}\n"
                f"• <b>Тип бизнеса:</b> {result.get('business_type', 'Не указан')}\n"
                f"• <b>Звание:</b> {title} ({rating} ELМ)\n"
            )
            await message.reply(user_info, reply_markup=back_button, parse_mode="HTML")
        else:
            await message.reply("❌Пользователь не найден", reply_markup=back_button, parse_mode="HTML")
    except Exception as e:
        await message.reply("❌Произошла ошибка при поиске пользователя", reply_markup=back_button, parse_mode="HTML")
        print(f"Ошибка: {e}")
    finally:
        await state.finish()


# Обработчик кнопки "Назад" в админ-панель
@dp.callback_query_handler(lambda c: c.data == "back_to_admin_panel")
async def back_to_admin_panel(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text(
        admin_panel_text, reply_markup=admin_panel_menu, parse_mode="HTML"
    )


# Обработчик кнопки "Рассылка"
@dp.callback_query_handler(lambda c: c.data == "newsletter")
async def start_broadcast(callback_query: types.CallbackQuery):
    await callback_query.answer()
    await callback_query.message.answer(
        "✉️Пожалуйста, отправьте текст, фото или видео, которое вы хотите разослать.",
        parse_mode="HTML"
    )
    await BroadcastState.waiting_for_post.set()


# Получение сообщения для рассылки
@dp.message_handler(content_types=ContentType.ANY, state=BroadcastState.waiting_for_post)
async def get_broadcast_post(message: types.Message, state: FSMContext):
    await state.update_data(broadcast_message=message)
    markup = InlineKeyboardMarkup(row_width=2).add(
        InlineKeyboardButton("📤Отправить", callback_data="confirm_broadcast"),
        InlineKeyboardButton("❌Отмена", callback_data="cancel_broadcast")
    )
    await message.reply("✅Все верно?", reply_markup=markup, parse_mode="HTML")
    await BroadcastState.confirm_post.set()


# Обработчик отмены
@dp.callback_query_handler(lambda c: c.data == "cancel_broadcast", state=BroadcastState.confirm_post)
async def cancel_broadcast(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer("Рассылка отменена")
    await callback_query.message.edit_text(
        admin_panel_text, reply_markup=admin_panel_menu, parse_mode="HTML"
    )
    await state.finish()


# Подтверждение и рассылка
@dp.callback_query_handler(lambda c: c.data == "confirm_broadcast", state=BroadcastState.confirm_post)
async def confirm_and_send_broadcast(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    data = await state.get_data()
    broadcast_message = data.get("broadcast_message")

    pool = await create_db_pool()
    async with pool.acquire() as connection:
        rows = await connection.fetch("SELECT user_id FROM user_surveys")
    await pool.close()

    user_ids = [row['user_id'] for row in rows]

    success_count = 0
    fail_count = 0

    for user_id in user_ids:
        try:
            if broadcast_message.text:
                await bot.send_message(chat_id=user_id, text=broadcast_message.text, parse_mode="HTML")
            elif broadcast_message.photo:
                await bot.send_photo(chat_id=user_id, photo=broadcast_message.photo[-1].file_id,
                                     caption=broadcast_message.caption, parse_mode="HTML")
            elif broadcast_message.video:
                await bot.send_video(chat_id=user_id, video=broadcast_message.video.file_id,
                                     caption=broadcast_message.caption, parse_mode="HTML")
            success_count += 1
        except Exception as e:
            print(f"Не удалось отправить сообщение пользователю {user_id}: {e}")
            fail_count += 1

    await callback_query.message.answer(
        f"📢Рассылка завершена!\n\n"
        f"✅Успешно отправлено: {success_count}\n"
        f"❌Не удалось отправить: {fail_count}",
        reply_markup=back_button,
        parse_mode="HTML"
    )
    await state.finish()


# Обработчик кнопки "Статистика"
@dp.callback_query_handler(lambda c: c.data == "statistics")
async def show_statistics(callback_query: types.CallbackQuery):
    pool = await create_db_pool()
    async with pool.acquire() as connection:
        try:
            total_users = await connection.fetchval("SELECT COUNT(*) FROM user_surveys")
            users_today = await connection.fetchval(
                "SELECT COUNT(*) FROM user_surveys WHERE created_at >= CURRENT_DATE"
            )
            users_this_week = await connection.fetchval(
                "SELECT COUNT(*) FROM user_surveys WHERE created_at >= NOW() - INTERVAL '7 days'"
            )
            users_this_month = await connection.fetchval(
                "SELECT COUNT(*) FROM user_surveys WHERE created_at >= DATE_TRUNC('month', CURRENT_DATE)"
            )
            users_this_year = await connection.fetchval(
                "SELECT COUNT(*) FROM user_surveys WHERE created_at >= DATE_TRUNC('year', CURRENT_DATE)"
            )

            stats_message = (
                "📊<b>Статистика пользователей</b>\n\n"
                f"• <b>Всего пользователей:</b> {total_users}\n"
                f"• <b>Пользователей за день:</b> +{users_today}\n"
                f"• <b>Пользователей за неделю:</b> +{users_this_week}\n"
                f"• <b>Пользователей за месяц:</b> +{users_this_month}\n"
                f"• <b>Пользователей за год:</b> +{users_this_year}"
            )

            await callback_query.message.edit_text(
                stats_message,
                reply_markup=back_button,
                parse_mode="HTML"
            )
        except Exception as e:
            await callback_query.message.edit_text(
                "❌Произошла ошибка при получении статистики",
                reply_markup=back_button,
                parse_mode="HTML"
            )
            print(f"Ошибка: {e}")



