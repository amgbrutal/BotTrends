import asyncio
import random
from datetime import datetime, timezone

import asyncpg
import pytz
from aiogram import Bot, Dispatcher, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ParseMode, InputFile, InlineKeyboardMarkup, \
    InlineKeyboardButton
from aiogram.utils import executor
from buisnes_text import business_texts
from config import BOT_TOKEN, DB_USER, DB_PASSWORD, DB_NAME, DB_HOST, DB_PORT, CHANNEL_ID, ADMIN_ID
from keyboards import main_menu, subscribe_keyboard, motivation_menu, personal_menu, growth_menu, books_menu, \
    videos_menu, info_menu, trends_menu, admin_menu, admin_panel_menu, user_info_menu
from states import Survey, UserInfoStates, BroadcastState
from text import main_menu_text, bot_about_text, bot_faq_text, trends_texts, admin_main_menu_text, admin_panel_text, \
    agreement_text

# Инициализация бота и диспетчера
bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
storage = MemoryStorage()
dp = Dispatcher(bot, storage=storage)


# Функция подключения к базе данных
async def create_db_pool():
    return await asyncpg.create_pool(
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        host=DB_HOST,
        port=DB_PORT
    )


# Функция для получения анкеты пользователя из БД
async def get_user_survey(user_id):
    pool = await create_db_pool()
    async with pool.acquire() as connection:
        row = await connection.fetchrow(
            "SELECT age, gender, country, business_type, created_at FROM user_surveys WHERE user_id = $1", user_id)
    await pool.close()
    return row


# Функция для сохранения данных анкеты в БД
async def save_survey_data(user_id, username, age, gender, country, business_type):
    pool = await create_db_pool()
    async with pool.acquire() as connection:
        await connection.execute(
            """
            INSERT INTO user_surveys (user_id, username, age, gender, country, business_type, created_at) 
            VALUES ($1, $2, $3, $4, $5, $6, CURRENT_TIMESTAMP)
            """,
            user_id, username, age, gender, country, business_type
        )
    await pool.close()


#Функция для поиска по UserID
async def fetch_user_data(user_id):
    pool = await create_db_pool()
    async with pool.acquire() as connection:
        result = await connection.fetchrow(
            """
            SELECT username, age, gender, country, business_type
            FROM user_surveys
            WHERE user_id = $1
            """,
            user_id
        )
    await pool.close()
    return result


#Функция для поиска по Username
async def fetch_user_data_by_username(username):
    pool = await create_db_pool()
    async with pool.acquire() as connection:
        result = await connection.fetchrow(
            """
            SELECT user_id, username, age, gender, country, business_type
            FROM user_surveys
            WHERE username = $1
            """,
            username
        )
    await pool.close()
    return result


# Проверка, заполнена ли анкета
async def check_survey_completed(user_id):
    pool = await create_db_pool()
    async with pool.acquire() as connection:
        result = await connection.fetchrow(
            "SELECT age, gender, country, business_type FROM user_surveys WHERE user_id = $1",
            user_id
        )
    await pool.close()
    return result is not None


# Проверка подписки на канал
async def is_user_subscribed(user_id):
    try:
        member = await bot.get_chat_member(CHANNEL_ID, user_id)
        return member.status in ['member', 'administrator', 'creator']
    except Exception as e:
        print(f"❌Ошибка проверки подписки на канал: {e}")
        return False


# Обработка команды /start
@dp.message_handler(commands=['start'])
async def start_survey(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.username or "друг"
    user_subscribed = await is_user_subscribed(user_id)

    # Проверка, если пользователь администратор
    if user_id == ADMIN_ID:
        await message.reply(admin_main_menu_text, reply_markup=admin_menu)
        return

    if not user_subscribed:
        await message.reply(
            "Чтобы продолжить, подпишитесь на новостной канал Growth Path и нажмите '🔃Проверить'.",
            reply_markup=subscribe_keyboard
        )
    else:
        survey_completed = await check_survey_completed(user_id)
        if survey_completed:
            greeting = f"👋 Приветствую, {username}!\n\n"

            await message.reply(greeting + main_menu_text, reply_markup=main_menu, parse_mode="HTML")
        else:
            await message.reply("Укажите ваш возраст:")
            await Survey.age.set()


# Обработка возраста
@dp.message_handler(state=Survey.age)
async def process_age(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.reply("Введите возраст цифрами. Попробуйте еще раз")
        return
    age = int(message.text)
    if age < 18 or age > 80:
        await message.reply("Возраст должен быть в диапазоне от 18 до 80 лет. Попробуйте еще раз")
        return
    await state.update_data(age=age)
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(KeyboardButton("🧔‍Мужской"), KeyboardButton("👩Женский"))
    await message.reply("Укажите ваш пол:", reply_markup=keyboard)
    await Survey.gender.set()


# Обработка выбора пола
@dp.message_handler(state=Survey.gender)
async def process_gender(message: types.Message, state: FSMContext):
    if message.text not in ["🧔‍Мужской", "👩Женский"]:
        await message.reply("Выберите пол, используя кнопки")
        return
    await state.update_data(gender=message.text)
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(KeyboardButton("🇷🇺Россия"), KeyboardButton("🏳️СНГ"), KeyboardButton("🇪🇺ЕвроСоюз"))
    keyboard.add(KeyboardButton("🇺🇸США"), KeyboardButton("🇨🇳Китай"), KeyboardButton("🇦🇪ОАЭ"))
    await message.reply("Выберите вашу страну проживания:", reply_markup=keyboard)
    await Survey.country.set()


# Обработка выбора страны
@dp.message_handler(state=Survey.country)
async def process_country(message: types.Message, state: FSMContext):
    if message.text not in ["🇷🇺Россия", "🏳️СНГ", "🇪🇺ЕвроСоюз", "🇺🇸США", "🇨🇳Китай", "🇦🇪ОАЭ"]:
        await message.reply("Выберите страну проживания, используя кнопки")
        return
    await state.update_data(country=message.text)

    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(KeyboardButton("Производство"), KeyboardButton("Оказание услуг"), KeyboardButton("Торговля"))
    keyboard.add(KeyboardButton("В процессе"), KeyboardButton("Фриланс"), KeyboardButton("Работа по найму"))

    await message.reply("Выберите вид вашей деятельности", reply_markup=keyboard)
    await Survey.business_type.set()


@dp.message_handler(state=Survey.business_type)
async def process_business_type(message: types.Message, state: FSMContext):
    if message.text not in ["Производство", "Торговля", "Оказание услуг", "В процессе", "Фриланс", "Работа по найму"]:
        await message.reply("Выберите род деятельности, используя кнопки")
        return

    await state.update_data(business_type=message.text)

    # Получение данных анкеты
    user_data = await state.get_data()
    age = user_data['age']
    gender = user_data['gender']
    country = user_data['country']
    business_type = user_data['business_type']
    username = message.from_user.username

    # Сохранение данных в базу данных
    await save_survey_data(message.from_user.id, username, age, gender, country, business_type)

    # Получение текущего времени в московском часовом поясе
    moscow_tz = pytz.timezone('Europe/Moscow')
    current_time = datetime.now(moscow_tz).strftime('%d.%m.%Y %H:%M')

    await message.reply(
        f"Спасибо за заполнение анкеты!\n\n"
        f"🔢Возраст: {age}\n"
        f"🫂Пол: {gender}\n"
        f"🏙️Страна: {country}\n"
        f"💰Вид бизнеса: {business_type}\n"
        f"📅Анкета создана: {current_time}"
    )

    await state.finish()
    await message.reply(main_menu_text, reply_markup=main_menu)


@dp.callback_query_handler(lambda c: c.data == "admin_panel")
async def admin_panel(callback_query: types.CallbackQuery):
    if callback_query.from_user.id == ADMIN_ID:
        await callback_query.message.edit_text(
            admin_panel_text, reply_markup=admin_panel_menu
        )
    else:
        await callback_query.answer("У вас нет доступа к этому разделу.", show_alert=True)


@dp.callback_query_handler(lambda c: c.data == "back_to_admin_menu")
async def back_to_admin_menu(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text(admin_main_menu_text, reply_markup=admin_menu)


@dp.callback_query_handler(lambda c: c.data == "user_info")
async def user_info(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text(
        "👤 Информация о пользователе: выберите, как искать:",
        reply_markup=user_info_menu
    )


# Кнопка "Назад" для возврата в админ-панель
back_button = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("🔙 Назад", callback_data="back_to_admin_panel")
)


# Обработчик для кнопки "Найти по User ID"
@dp.callback_query_handler(lambda c: c.data == "find_by_user_id")
async def find_by_user_id(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text("🔎 Введите User ID:")
    await UserInfoStates.waiting_for_user_id.set()


# Обработчик кнопки "Найти по User ID"
@dp.message_handler(state=UserInfoStates.waiting_for_user_id)
async def search_user_by_id(message: types.Message, state: FSMContext):
    user_id = message.text

    # Проверяем, что введено число
    if not user_id.isdigit():
        await message.reply("❌ Пожалуйста, введите корректный User ID (только цифры).")
        return

    user_id = int(user_id)

    # Поиск данных в БД
    try:
        result = await fetch_user_data(user_id)

        if result:

            user_info = (
                f"👤 Информация о пользователе:\n\n"
                f"• <b>Username:</b> {result['username'] or 'Не указан'}\n"
                f"• <b>Возраст:</b> {result['age'] or 'Не указан'}\n"
                f"• <b>Пол:</b> {result['gender'] or 'Не указан'}\n"
                f"• <b>Страна:</b> {result['country'] or 'Не указана'}\n"
                f"• <b>Тип бизнеса:</b> {result['business_type'] or 'Не указан'}\n"

            )
            await message.reply(user_info, reply_markup=back_button, parse_mode="HTML")
        else:
            await message.reply("❌ Пользователь с таким User ID не найден.", reply_markup=back_button)
    except Exception as e:
        await message.reply("❌ Произошла ошибка при подключении к базе данных.", reply_markup=back_button)
        print(f"Ошибка: {e}")
    finally:
        await state.finish()


# Обработчик для кнопки "Назад"
@dp.callback_query_handler(lambda c: c.data == "back_to_admin_panel")
async def back_to_admin_panel(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text(
        admin_panel_text, reply_markup=admin_panel_menu)


# Обработчик для кнопки "Найти по Username"
@dp.callback_query_handler(lambda c: c.data == "find_by_username")
async def find_by_username(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text("🔎 Введите Username (без @):", reply_markup=back_button)
    await UserInfoStates.waiting_for_username.set()


# Обработчик кнопки "Найти по Username"
@dp.message_handler(state=UserInfoStates.waiting_for_username)
async def search_user_by_username(message: types.Message, state: FSMContext):
    username = message.text.strip()

    if username.startswith("@"):
        username = username[1:]

    if not username:
        await message.reply("❌ Пожалуйста, введите корректный Username (без пробелов).")
        return

    try:
        result = await fetch_user_data_by_username(username)

        if result:

            user_info = (
                f"👤 Информация о пользователе:\n\n"
                f"• <b>User ID:</b> {result['user_id'] or 'Не указан'}\n"
                f"• <b>Возраст:</b> {result['age'] or 'Не указан'}\n"
                f"• <b>Пол:</b> {result['gender'] or 'Не указан'}\n"
                f"• <b>Страна:</b> {result['country'] or 'Не указана'}\n"
                f"• <b>Тип бизнеса:</b> {result['business_type'] or 'Не указан'}\n"

            )
            await message.reply(user_info, reply_markup=back_button, parse_mode="HTML")
        else:
            await message.reply("❌ Пользователь с таким Username не найден.", reply_markup=back_button)
    except Exception as e:
        await message.reply("❌ Произошла ошибка при подключении к базе данных.", reply_markup=back_button)
        print(f"Ошибка: {e}")
    finally:
        await state.finish()


@dp.callback_query_handler(lambda c: c.data == "back_to_admin_panel")
async def back_to_admin_panel(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text(
        admin_panel_text, reply_markup=admin_panel_menu)


# Получение сообщения для рассылки
@dp.message_handler(content_types=types.ContentType.ANY, state=BroadcastState.waiting_for_post)
async def get_broadcast_post(message: types.Message, state: FSMContext):
    await state.update_data(broadcast_message=message)
    markup = InlineKeyboardMarkup(row_width=2).add(
        InlineKeyboardButton("📤 Отправить", callback_data="confirm_broadcast"),
        InlineKeyboardButton("❌ Отмена", callback_data="cancel_broadcast")
    )
    await message.reply("✅ Все верно?", reply_markup=markup)
    await BroadcastState.confirm_post.set()


# Обработчик отмены
@dp.callback_query_handler(lambda c: c.data == "cancel_broadcast", state=BroadcastState.confirm_post)
async def cancel_broadcast(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer("Рассылка отменена.")
    await callback_query.message.edit_text(
        admin_panel_text, reply_markup=admin_panel_menu
    )
    await state.finish()


# Подтверждение и рассылка
@dp.callback_query_handler(lambda c: c.data == "confirm_broadcast", state=BroadcastState.confirm_post)
async def confirm_and_send_broadcast(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    data = await state.get_data()
    broadcast_message = data.get("broadcast_message")

    # Получение всех user_id из базы данных
    pool = await create_db_pool()
    async with pool.acquire() as connection:
        rows = await connection.fetch("SELECT user_id FROM user_surveys")
    await pool.close()

    user_ids = [row['user_id'] for row in rows]

    # Отправка сообщения всем пользователям
    success_count = 0
    fail_count = 0

    for user_id in user_ids:
        try:
            if broadcast_message.text:
                await bot.send_message(chat_id=user_id, text=broadcast_message.text)
            elif broadcast_message.photo:
                await bot.send_photo(chat_id=user_id, photo=broadcast_message.photo[-1].file_id,
                                     caption=broadcast_message.caption)
            elif broadcast_message.video:
                await bot.send_video(chat_id=user_id, video=broadcast_message.video.file_id,
                                     caption=broadcast_message.caption)
            success_count += 1
        except Exception as e:
            print(f"Не удалось отправить сообщение пользователю {user_id}: {e}")
            fail_count += 1

    # Кнопка "Назад" для возвращения в меню администрирования
    back_button = InlineKeyboardMarkup().add(
        InlineKeyboardButton("🔙 Назад", callback_data="back_to_admin_panel")
    )

    # Сообщение о результате рассылки
    await callback_query.message.answer(
        f"📢 Рассылка завершена:\n\n"
        f"✅ Успешно отправлено: {success_count}\n"
        f"❌ Не удалось отправить: {fail_count}",
        reply_markup=back_button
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
                "📊 <b>Статистика пользователей:</b>\n\n"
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
                "❌ Произошла ошибка при получении статистики.",
                reply_markup=back_button
            )
            print(f"Ошибка: {e}")


# Проверка на администратора
async def is_admin(user_id: int) -> bool:
    admin_ids = [ADMIN_ID]
    return user_id in admin_ids


@dp.callback_query_handler(lambda c: c.data == "okved")
async def okved_menu(callback_query: types.CallbackQuery):
    await bot.answer_callback_query(callback_query.id)

    okved_menu = InlineKeyboardMarkup(row_width=2)
    buttons = [
        InlineKeyboardButton(business, callback_data=f"business_{business}")
        for business in business_texts.keys()
    ]
    okved_menu.add(*buttons)
    okved_menu.add(InlineKeyboardButton("⏮️Назад", callback_data="back_to_main_menu"))

    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text=(
            "📄Коды ОКВЭД — подборка актуальных кодов ОКВЭД для вашего бизнеса, "
            "упрощающая процесс выбора и регистрации."
        ),
        reply_markup=okved_menu,
        parse_mode="HTML"
    )


@dp.callback_query_handler(lambda c: c.data.startswith("business_") or c.data == "back_to_main_menu")
async def process_callback_button(callback_query: types.CallbackQuery):
    await bot.answer_callback_query(callback_query.id)

    if callback_query.data == "back_to_main_menu":
        if await is_admin(callback_query.from_user.id):
            await bot.edit_message_text(
                chat_id=callback_query.from_user.id,
                message_id=callback_query.message.message_id,
                text=admin_main_menu_text,
                reply_markup=admin_menu,
                parse_mode="HTML"
            )
        else:
            user_name = callback_query.from_user.username or "Пользователь"
            await bot.edit_message_text(
                chat_id=callback_query.from_user.id,
                message_id=callback_query.message.message_id,
                text=(
                    f"👋 Приветствую, {user_name}!\n\n"
                    f"{main_menu_text}"
                ),
                reply_markup=main_menu,
                parse_mode="HTML"
            )
    else:
        business_key = callback_query.data.split("business_")[1]

        await bot.edit_message_text(
            chat_id=callback_query.from_user.id,
            message_id=callback_query.message.message_id,
            text="⌛️Подождите, пожалуйста, собираю информацию..."
        )

        # Задержка в 7 секунд
        await asyncio.sleep(7)

        # Получаем информацию для выбранного бизнеса
        info_text = business_texts.get(business_key, "Информация не найдена")
        back_button = InlineKeyboardMarkup().add(InlineKeyboardButton("⏮️Назад", callback_data="back_to_business_list"))

        await bot.edit_message_text(
            chat_id=callback_query.from_user.id,
            message_id=callback_query.message.message_id,
            text=info_text,
            reply_markup=back_button
        )


@dp.callback_query_handler(lambda c: c.data == "back_to_business_list")
async def process_back_to_business_list(callback_query: types.CallbackQuery):
    await bot.answer_callback_query(callback_query.id)

    # Создаем меню ОКВЭД
    okved_menu = InlineKeyboardMarkup(row_width=2)
    buttons = [
        InlineKeyboardButton(business, callback_data=f"business_{business}")
        for business in business_texts.keys()
    ]
    okved_menu.add(*buttons)
    okved_menu.add(InlineKeyboardButton("⏮️Назад", callback_data="back_to_main_menu"))

    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text=(
            "📄Коды ОКВЭД — подборка актуальных кодов ОКВЭД для вашего бизнеса, "
            "упрощающая процесс выбора и регистрации."
        ),
        reply_markup=okved_menu
    )


@dp.callback_query_handler(lambda c: c.data == "help")
async def show_info_menu(callback_query: types.CallbackQuery):
    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text="📋 Справка — ответы на часто задаваемые вопросы и полезная информация по использованию бота.",
        reply_markup=info_menu,
        parse_mode="HTML"
    )


@dp.callback_query_handler(lambda c: c.data == "faq")
async def faq_handler(callback_query: types.CallbackQuery):
    faq_text = bot_faq_text
    inline_kb = InlineKeyboardMarkup().add(
        InlineKeyboardButton("⏮️Назад", callback_data="back_to_info_menu")
    )
    await bot.edit_message_text(chat_id=callback_query.from_user.id,
                                message_id=callback_query.message.message_id,
                                text=faq_text,
                                parse_mode="HTML",
                                reply_markup=inline_kb)


@dp.callback_query_handler(lambda c: c.data == "bot_info")
async def bot_info_menu(callback_query: types.CallbackQuery):
    bot_info_text = bot_about_text
    inline_kb = InlineKeyboardMarkup().add(
        InlineKeyboardButton("⏮️Назад", callback_data="back_to_info_menu")
    )
    await bot.edit_message_text(chat_id=callback_query.from_user.id,
                                message_id=callback_query.message.message_id,
                                text=bot_info_text,
                                parse_mode="HTML",
                                reply_markup=inline_kb)


@dp.callback_query_handler(lambda c: c.data == "back_to_info_menu")
async def back_to_info_menu(callback_query: types.CallbackQuery):
    await bot.edit_message_text(chat_id=callback_query.from_user.id,
                                message_id=callback_query.message.message_id,
                                text="📋Справка — ответы на часто задаваемые вопросы и полезная информация по использованию бота",
                                reply_markup=info_menu)


@dp.callback_query_handler(lambda c: c.data == "back_to_main_menu")
async def back_to_main_menu_handler(callback_query: types.CallbackQuery):
    await bot.delete_message(chat_id=callback_query.from_user.id, message_id=callback_query.message.message_id)
    await send_main_menu(callback_query.message)


# Обработчик кнопки Развитие
@dp.callback_query_handler(lambda c: c.data == "growth")
async def development_menu(callback_query: types.CallbackQuery):
    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text="📈Развитие — здесь вы найдете полезные материалы, которые помогут вам развиваться и совершенствоваться в бизнесе и личностном росте.",
        reply_markup=growth_menu
    )


@dp.callback_query_handler(lambda c: c.data == "useful_videos")
async def useful_videos_menu(callback_query: types.CallbackQuery):
    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text="Здесь вы получите самые качественные видеоролики, которые необходимы для развития вашего бизнеса и личностного роста",
        reply_markup=videos_menu
    )


# Обработка нажатия кнопки "Получить видео"
@dp.callback_query_handler(lambda c: c.data == "get_next_video")
async def get_random_video(callback_query: types.CallbackQuery):
    pool = await create_db_pool()
    async with pool.acquire() as connection:
        row = await connection.fetchrow(
            "SELECT title, description, image_path, video_link FROM videos ORDER BY RANDOM() LIMIT 1"
        )

    if row:
        title = row['title']
        description = row['description']
        image_path = row['image_path']
        video_link = row['video_link']

        caption = (
            f"<b>📹Название:</b> {title}\n\n"
            f"<b>💬Описание:</b> {description}\n\n"
            f"Ссылка: <a href='{video_link}'>Смотреть видео</a>"
        )

        await bot.send_photo(
            chat_id=callback_query.from_user.id,
            photo=InputFile(image_path),
            caption=caption,
            parse_mode=ParseMode.HTML
        )

    await callback_query.message.answer(
        "Выберите следующее действие:",
        reply_markup=videos_menu
    )


@dp.callback_query_handler(lambda c: c.data == "back_to_growth_menu")
async def back_to_development_menu(callback_query: types.CallbackQuery):
    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text="📈Развитие — здесь вы найдете полезные материалы, которые помогут вам развиваться и совершенствоваться в бизнесе и личностном росте.",
        reply_markup=growth_menu
    )


# Обработчик кнопки "Полезные ссылки"
@dp.callback_query_handler(lambda c: c.data == "useful_links")
async def useful_links_menu(callback_query: types.CallbackQuery):
    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text="Здесь вы найдете полезные ссылки, которые помогут вам в развитии вашего бизнеса и саморазвитии.",
        reply_markup=InlineKeyboardMarkup(row_width=1).add(
            InlineKeyboardButton("🔗Получить ссылку", callback_data="get_next_link"),
            InlineKeyboardButton("⏮️Назад", callback_data="back_to_growth_menu")
        )
    )


# Обработка нажатия кнопки "Получить ссылку"
@dp.callback_query_handler(lambda c: c.data == "get_next_link")
async def get_random_link(callback_query: types.CallbackQuery):
    pool = await create_db_pool()
    async with pool.acquire() as connection:
        row = await connection.fetchrow(
            "SELECT link, description FROM sites ORDER BY RANDOM() LIMIT 1"
        )

    if row:
        link = row['link']
        description = row['description']

        message = (
            f"<b>🔗Ссылка:</b> <a href='{link}'>{link}</a>\n\n"
            f"<b>💬Описание:</b> {description}"
        )

        await bot.send_message(
            chat_id=callback_query.from_user.id,
            text=message,
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True  # Отключение предпросмотра ссылки
        )

    # Кнопки для дальнейших действий
    await bot.send_message(
        chat_id=callback_query.from_user.id,
        text="Выберите следующее действие:",
        reply_markup=InlineKeyboardMarkup(row_width=1).add(
            InlineKeyboardButton("🔗Получить ещё одну ссылку", callback_data="get_next_link"),
            InlineKeyboardButton("⏮️Назад", callback_data="back_to_growth_menu")
        ),
        disable_web_page_preview=True  # Отключение предпросмотра ссылки для этого сообщения
    )


@dp.callback_query_handler(lambda c: c.data == "back_to_main_menu")
async def back_to_main_menu_handler(callback_query: types.CallbackQuery):
    await bot.delete_message(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id
    )
    await send_main_menu(callback_query.message)


# Обработчик для инлайн-кнопки "☎️Персональная помощь"
@dp.callback_query_handler(lambda c: c.data == "personal_help")
async def personal_help_menu(callback_query: types.CallbackQuery):
    personal_help_menu = InlineKeyboardMarkup(row_width=1)
    personal_help_menu.add(
        InlineKeyboardButton("⏮️Назад", callback_data="back_to_main_menu")
    )
    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text="Раздел в разработке...",
        reply_markup=personal_help_menu
    )


# Обработчик для инлайн-кнопки "🔔Напоминание"
@dp.callback_query_handler(lambda c: c.data == "reminders")
async def reminders_menu(callback_query: types.CallbackQuery):
    reminders_menu = InlineKeyboardMarkup(row_width=1)
    reminders_menu.add(
        InlineKeyboardButton("⏮️Назад", callback_data="back_to_main_menu")
    )
    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text="Раздел в разработке...",
        reply_markup=reminders_menu
    )


# Обработчик для инлайн-кнопки "🤩Тренды"
@dp.callback_query_handler(lambda c: c.data == "trends")
async def show_trends_menu(callback_query: types.CallbackQuery):
    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text="🤩Тренды — актуальная информация о трендах в мире бизнеса, чтобы вы всегда были в курсе последних изменений и нововведений.",
        parse_mode="HTML",
        reply_markup=trends_menu
    )


# Обработчик для кнопки "📈Получить тренды"
@dp.callback_query_handler(lambda c: c.data == "get_trends")
async def get_trends(callback_query: types.CallbackQuery):
    trends_list = trends_texts
    back_menu = InlineKeyboardMarkup(row_width=1)
    back_menu.add(
        InlineKeyboardButton("⏮️Назад", callback_data="back_to_main_menu")
    )
    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text=trends_list,
        parse_mode="HTML",
        reply_markup=back_menu
    )


# Обработчик для инлайн-кнопки "📕Полезные Книги"
@dp.callback_query_handler(lambda c: c.data == "useful_books")
async def useful_books_menu(callback_query: types.CallbackQuery):
    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text="Здесь вы получите самые качественные и мощные книги, которые необходимы для развития вашего бизнеса и личностного роста",
        reply_markup=books_menu
    )


# Обработка нажатия на инлайн-кнопку "Получить книгу"
@dp.callback_query_handler(lambda c: c.data == "get_book")
async def get_random_book(callback_query: types.CallbackQuery):
    pool = await create_db_pool()
    async with pool.acquire() as connection:
        row = await connection.fetchrow(
            "SELECT title, description, image_path, b_link, d_link FROM books ORDER BY RANDOM() LIMIT 1"
        )

    if row:
        title = row['title']
        description = row['description']
        image_path = row['image_path']
        b_link = row['b_link']
        d_link = row['d_link']

        caption = (
            f"<b>📗Название:</b> {title}\n\n"
            f"<b>💬Описание:</b> {description}\n\n"
            f"<b>Ссылки:</b>\n"
            f"• <a href='{b_link}'>Купить книгу</a>\n"
            f"• <a href='{d_link}'>Скачать книгу</a>"
        )

        await bot.send_photo(
            chat_id=callback_query.from_user.id,
            photo=InputFile(image_path),
            caption=caption,
            parse_mode=ParseMode.HTML
        )

    await callback_query.message.answer(
        "Выберите следующее действие:",
        reply_markup=books_menu
    )


# Обработка нажатия кнопки "Назад" из раздела "Полезные книги" в меню "Развитие"
@dp.callback_query_handler(lambda c: c.data == "back_to_growth_menu")
async def back_to_growth_menu(callback_query: types.CallbackQuery):
    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text="Здесь вы можете найти полезные книги и видео для развития вашего бизнеса и личностного роста",
        reply_markup=growth_menu
    )


# Обработка нажатия кнопки "🫂Личный кабинет"
@dp.callback_query_handler(lambda c: c.data == "personal_account")
async def personal_cabinet_menu(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text(
        "🫂Личный кабинет — доступ к информации о вашей анкете и свзяь с поддержкой.",
        reply_markup=personal_menu
    )


# Обработка нажатия кнопки "Моя анкета"
@dp.callback_query_handler(lambda c: c.data == "my_survey")
async def show_user_survey(callback_query: types.CallbackQuery):
    user_survey = await get_user_survey(callback_query.from_user.id)

    if user_survey:
        user_id = callback_query.from_user.id
        username = callback_query.from_user.username or "Не указан"
        created_at = user_survey['created_at']

        # Форматирование даты и расчёт количества дней
        days_since_registration = (datetime.now(timezone.utc) - created_at).days
        registration_date = created_at.strftime("%d.%m.%Y")

        age, gender, country, business_type = (
            user_survey['age'],
            user_survey['gender'],
            user_survey['country'],
            user_survey['business_type']
        )
        survey_text = (
            f"🔑 Ваш ID: {user_id}\n"
            f"👤 Никнейм: @{username}\n"
            f"📅 Дата регистрации: {registration_date} ({days_since_registration} дней)\n\n"
            f"🔢 Возраст: {age}\n"
            f"🫂 Пол: {gender}\n"
            f"🏙️ Страна: {country}\n"
            f"💰 Вид бизнеса: {business_type}"
        )

        # Кнопки "Назад" и "Изменить данные"
        buttons = InlineKeyboardMarkup()
        buttons.add(InlineKeyboardButton("⏮️Назад", callback_data='personal_account'))

        await callback_query.message.edit_text(survey_text, reply_markup=buttons)
    else:
        await callback_query.message.edit_text("Анкета не найдена. Пожалуйста, заполните анкету через команду /start.")


@dp.callback_query_handler(lambda c: c.data == "user_agreement")
async def license_agreement(callback_query: types.CallbackQuery):
    license_text = agreement_text

    # Кнопка "Назад"
    back_button = InlineKeyboardButton("⏮️Назад", callback_data="personal_account")
    keyboard = InlineKeyboardMarkup().add(back_button)

    await callback_query.message.edit_text(license_text, reply_markup=keyboard, parse_mode="HTML")


# Обработка нажатия кнопки "📖Мотивационные фразы"
@dp.callback_query_handler(lambda c: c.data == "motivational_phrases")
async def show_motivation_menu(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text(
        "📖Мотивационные фразы — вдохновляющие цитаты и высказывания для поддержания мотивации и заряда на успех.",
        reply_markup=motivation_menu
    )


# Обработка нажатия кнопки "Получить фразу"
@dp.callback_query_handler(lambda c: c.data == "get_phrase")
async def get_phrase(callback_query: types.CallbackQuery):
    pool = await create_db_pool()
    async with pool.acquire() as connection:
        row = await connection.fetchrow("SELECT phrases, author FROM motivational_phrases ORDER BY RANDOM() LIMIT 1")

    if row:
        phrase = row['phrases']
        author = row['author']
        await callback_query.message.edit_text(
            f"<i>«{phrase}»</i>\n\n<b>— {author}</b>",
            parse_mode=ParseMode.HTML
        )

    await callback_query.message.answer(
        "Выберите следующее действие:",
        reply_markup=motivation_menu
    )


# Обработка нажатия кнопки "Назад" в личном кабинете
@dp.callback_query_handler(lambda c: c.data == "back_to_main_menu")
async def back_to_main_menu(callback_query: types.CallbackQuery):
    await callback_query.message.delete()

    await bot.edit_message(
        chat_id=callback_query.from_user.id,
        text=main_menu_text,
        reply_markup=main_menu
    )


if __name__ == '__main__':
    executor.start_polling(dp, skip_updates=True)
