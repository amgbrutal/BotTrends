import logging
import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ParseMode, InputFile, InlineKeyboardMarkup, \
    InlineKeyboardButton
from aiogram.utils import executor
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from aiogram.contrib.fsm_storage.memory import MemoryStorage
import asyncpg
import random
from config import BOT_TOKEN, DB_USER, DB_PASSWORD, DB_NAME, DB_HOST, DB_PORT, CHANNEL_ID
from buisnes_text import business_texts
from text import main_menu_text, bot_about_text, bot_faq_text, trends_texts
from keyboards import main_menu, subscribe_keyboard, motivation_menu, personal_menu, growth_menu, books_menu, \
    videos_menu, info_menu, trends_menu
from datetime import datetime
import pytz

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


# Состояния для анкеты
class Survey(StatesGroup):
    age = State()
    gender = State()
    country = State()
    business_type = State()


# Функция для получения анкеты пользователя из базы данных
async def get_user_survey(user_id):
    pool = await create_db_pool()
    async with pool.acquire() as connection:
        row = await connection.fetchrow(
            "SELECT age, gender, country, business_type FROM user_surveys WHERE user_id = $1", user_id)
    await pool.close()
    return row


# Функция для получения видео по индексу
async def get_video_by_index(index):
    pool = await create_db_pool()
    async with pool.acquire() as connection:
        row = await connection.fetchrow(
            "SELECT title, description, image_path, video_link FROM videos OFFSET $1 LIMIT 1",
            index
        )
    await pool.close()
    return row


# Словарь для хранения текущего индекса книг и видео для каждого пользователя
user_book_index = {}
user_video_index = {}


# Функция для получения книги по индексу
async def get_book_by_index(index):
    pool = await create_db_pool()
    try:
        async with pool.acquire() as connection:
            query = "SELECT title, description, image_path, b_link, d_link FROM books OFFSET $1 LIMIT 1"
            row = await connection.fetchrow(query, index)
            return row
    finally:
        await pool.close()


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
        print(f"❌Ошибка проверки подписки: {e}")
        return False


@dp.message_handler(commands=['start'])
async def start_survey(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.username or "друг"  # Если username отсутствует
    user_subscribed = await is_user_subscribed(user_id)

    if not user_subscribed:
        await message.reply(
            "Чтобы продолжить, подпишитесь на новостной канал Growth Path и нажмите '🔃Проверить'.",
            reply_markup=subscribe_keyboard
        )
    else:
        survey_completed = await check_survey_completed(user_id)
        if survey_completed:
            # Приветствие пользователя
            greeting = f"👋 Привет, {username}!\n\n"
            # Отправляем главное меню с приветствием и текстом
            await message.reply(greeting + main_menu_text, reply_markup=main_menu, parse_mode="HTML")
        else:
            # Начинаем анкету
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

    await message.reply("Выберите вид вашего бизнеса", reply_markup=keyboard)
    await Survey.business_type.set()


@dp.message_handler(state=Survey.business_type)
async def process_business_type(message: types.Message, state: FSMContext):
    if message.text not in ["Производство", "Торговля", "Оказание услуг", "В процессе", "Фриланс", "Работа по найму"]:
        await message.reply("Выберите вид бизнеса, используя кнопки")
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


@dp.callback_query_handler(lambda c: c.data == "okved")
async def okved_menu(callback_query: types.CallbackQuery):
    await bot.answer_callback_query(callback_query.id)

    okved_menu = InlineKeyboardMarkup(row_width=2)  # Устанавливаем два столбца

    # Добавляем кнопки для бизнесов из business_texts по парам
    buttons = [InlineKeyboardButton(business, callback_data=f"business_{business}") for business in business_texts.keys()]
    okved_menu.add(*buttons)

    # Кнопка "Назад"
    okved_menu.add(InlineKeyboardButton("⏮️Назад", callback_data="back_to_main_menu"))

    # Редактируем сообщение
    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text="📄Коды ОКВЭД — подборка актуальных кодов ОКВЭД для вашего бизнеса, упрощающая процесс выбора и регистрации.",
        reply_markup=okved_menu,
        parse_mode="HTML"
    )


@dp.callback_query_handler(lambda c: c.data.startswith("business_") or c.data == "back_to_main_menu")
async def process_callback_button(callback_query: types.CallbackQuery):
    await bot.answer_callback_query(callback_query.id)

    if callback_query.data == "back_to_main_menu":
        user_name = callback_query.from_user.username or "Пользователь"  # Получаем имя пользователя
        main_menu_with_greeting = (
            f"👋 Привет, {user_name}!\n\n"
            f"{main_menu_text}"  # Добавляем текст главного меню
        )

        # Изменяем текст сообщения на текст главного меню с приветствием
        await bot.edit_message_text(
            chat_id=callback_query.from_user.id,
            message_id=callback_query.message.message_id,
            text=main_menu_with_greeting,
            reply_markup=main_menu,
            parse_mode="HTML"
        )
    else:
        business_key = callback_query.data.split("business_")[1]

        # Редактируем текст сообщения, показывая индикатор загрузки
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

        # Обновляем текст сообщения с информацией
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
    okved_menu = InlineKeyboardMarkup(row_width=3)
    for business in business_texts.keys():
        okved_menu.add(InlineKeyboardButton(business, callback_data=f"business_{business}"))

    okved_menu.add(InlineKeyboardButton("⏮️Назад", callback_data="back_to_main_menu"))

    # Редактируем текст сообщения, вместо удаления
    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text="📄Коды ОКВЭД — подборка актуальных кодов ОКВЭД для вашего бизнеса, упрощающая процесс выбора и регистрации.",
        reply_markup=okved_menu
    )


@dp.callback_query_handler(lambda c: c.data == "help")
async def show_info_menu(callback_query: types.CallbackQuery):
    # Редактируем сообщение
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


# Обработка нажатия на кнопку "Получить видео"
@dp.callback_query_handler(lambda c: c.data == "get_next_video")
async def send_next_video(callback_query: types.CallbackQuery):
    user_id = callback_query.from_user.id

    # Получаем текущий индекс видео для пользователя, если его нет, устанавливаем 0
    current_index = user_video_index.get(user_id, 0)

    # Получаем видео по текущему индексу
    video = await get_video_by_index(current_index)

    if video:
        title = video['title']
        description = video['description']
        image_path = video['image_path']
        video_link = video['video_link']

        caption = (
            f"<b>📹Название:</b> {title}\n\n"
            f"<b>💬Описание:</b> {description}\n\n"
            f"Ссылка: <a href='{video_link}'>Смотреть видео</a>"
        )

        # Отправка изображения с описанием и ссылкой на видео
        await bot.send_photo(
            chat_id=callback_query.from_user.id,
            photo=InputFile(image_path),
            caption=caption,
            parse_mode=ParseMode.HTML
        )

        # Обновляем индекс видео для пользователя
        user_video_index[user_id] = current_index + 1

        # Проверяем, есть ли следующее видео
        next_video = await get_video_by_index(user_video_index[user_id])
        if not next_video:
            user_video_index[user_id] = 0  # Сброс индекса, если видео закончились
    else:
        await bot.send_message(
            chat_id=callback_query.from_user.id,
            text="Видео закончились!"
        )

    await bot.send_message(
        chat_id=callback_query.from_user.id,
        text="Выберите следующее действие:",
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


# Обработчик для инлайн-кнопки "Напоминание"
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
async def send_next_book(callback_query: types.CallbackQuery):
    user_id = callback_query.from_user.id

    # Получаем текущий индекс для пользователя, если его нет - устанавливаем 0
    current_index = user_book_index.get(user_id, 0)

    # Получаем книгу по текущему индексу
    book = await get_book_by_index(current_index)

    if book:
        title = book['title']
        description = book['description']
        image_path = book['image_path']
        b_link = book['b_link']
        d_link = book['d_link']

        caption = (
            f"<b>📗Название:</b> {title}\n\n"
            f"<b>💬Описание:</b> {description}\n\n"
            f"<b>Ссылки:</b>\n"
            f"• <a href='{b_link}'>Купить книгу</a>\n"
            f"• <a href='{d_link}'>Скачать книгу</a>"
        )

        # Отправка изображения с описанием и ссылками
        await bot.send_photo(
            chat_id=callback_query.from_user.id,
            photo=InputFile(image_path),
            caption=caption,
            parse_mode=ParseMode.HTML
        )

        # Обновляем индекс книги для пользователя
        user_book_index[user_id] = current_index + 1

        # Проверяем, есть ли следующая книга
        next_book = await get_book_by_index(user_book_index[user_id])
        if not next_book:
            user_book_index[user_id] = 0

    else:
        await bot.send_message(
            chat_id=callback_query.from_user.id,
            text="Книги закончились!"
        )

    await bot.send_message(
        chat_id=callback_query.from_user.id,
        text="Выберите следующее действие:",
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
        age, gender, country, business_type = (
            user_survey['age'],
            user_survey['gender'],
            user_survey['country'],
            user_survey['business_type']
        )
        survey_text = (
            f"🔑 Ваш ID: {user_id}\n"
            f"👤 Никнейм: @{username}\n\n"
            f"🔢 Возраст: {age}\n"
            f"🫂 Пол: {gender}\n"
            f"🏙️ Страна: {country}\n"
            f"💰 Вид бизнеса: {business_type}"
        )

        # Создание кнопки "Назад"
        back_button = InlineKeyboardButton("⏮️Назад", callback_data='personal_account')
        keyboard = InlineKeyboardMarkup().add(back_button)

        await callback_query.message.edit_text(survey_text, reply_markup=keyboard)
    else:
        await callback_query.message.edit_text("Анкета не найдена. Пожалуйста, заполните анкету через команду /start.")


# Обработка нажатия кнопки "Назад" в личном кабинете
@dp.callback_query_handler(lambda c: c.data == "back_to_main_menu")
async def back_to_main_menu(callback_query: types.CallbackQuery):
    await message.reply(main_menu_text, reply_markup=main_menu)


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
        await callback_query.message.edit_text(f"\"{phrase}\" — {author}")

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
