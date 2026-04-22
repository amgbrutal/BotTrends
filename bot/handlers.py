import asyncio
import random
from datetime import datetime, timezone, timedelta

import pytz

from aiogram import types
from aiogram.dispatcher import FSMContext
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ParseMode, InputFile
from services.api_binance import *


from keyboards.admin_keyboards import *
from admin.texts import *
from config import dp, bot, CHANNEL_ID
from db.db_utils import *
from keyboards.user_keyboards import *
from bot.states import *
from bot.texts import *


# Обработчик команды /start
@dp.message_handler(commands=['start'])
async def start_survey(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.username or "друг"

    # Проверка, если пользователь администратор
    if user_id == ADMIN_ID:
        await message.reply(admin_main_menu_text, reply_markup=admin_menu, parse_mode="HTML")
        return

    # Здесь больше не проверяем подписку — это делает мидлварь
    survey_completed = await check_survey_completed(user_id)

    if survey_completed:
        greeting = f"👋Приветствую, {username}!\n\n"
        await message.reply(greeting + main_menu_text, reply_markup=main_menu, parse_mode="HTML")
    else:
        await message.reply("Укажите ваш возраст:")
        await Survey.age.set()


# Обработчики для сбора данных анкеты (возраст, пол, страна, вид бизнеса)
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
    await message.reply("Выберите ваш пол:", reply_markup=keyboard)
    await Survey.gender.set()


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


@dp.message_handler(state=Survey.country)
async def process_country(message: types.Message, state: FSMContext):
    if message.text not in ["🇷🇺Россия", "🏳️СНГ", "🇪🇺ЕвроСоюз", "🇺🇸США", "🇨🇳Китай", "🇦🇪ОАЭ"]:
        await message.reply("Выберите вашу страну проживания, используя кнопки")
        return
    await state.update_data(country=message.text)

    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(KeyboardButton("Производство"), KeyboardButton("Оказание услуг"), KeyboardButton("Торговля"))
    keyboard.add(KeyboardButton("В процессе"), KeyboardButton("Фриланс"), KeyboardButton("Работа по найму"))

    await message.reply("Выберите вид вашей деятельности:", reply_markup=keyboard)
    await Survey.business_type.set()


@dp.message_handler(state=Survey.business_type)
async def process_business_type(message: types.Message, state: FSMContext):
    if message.text not in ["Производство", "Торговля", "Оказание услуг", "В процессе", "Фриланс", "Работа по найму"]:
        await message.reply("Выберите вид вашей деятельности, используя кнопки")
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

    # Начисление ELV за заполнение анкеты
    await update_user_rating(message.from_user.id, 3)

    # Сообщение о начислении очков
    await message.reply(complete_survey_text, parse_mode="HTML")

    # Получение текущего времени в московском часовом поясе
    moscow_tz = pytz.timezone('Europe/Moscow')
    current_time = datetime.now(moscow_tz).strftime('%d.%m.%Y %H:%M')

    # Подтверждение завершения анкеты
    await message.reply(
        f"🔢Возраст: {age}\n"
        f"🫂Пол: {gender}\n"
        f"🏙️Страна: {country}\n"
        f"💰Вид бизнеса: {business_type}\n"
        f"📅Анкета создана: {current_time}",
        parse_mode="HTML"
    )

    await state.finish()
    await message.reply(main_menu_text, reply_markup=main_menu)


# Обработчик кнопки "🔃 Проверить"
@dp.callback_query_handler(text='check_subscription')
async def check_subscription(callback_query: types.CallbackQuery):
    user_id = callback_query.from_user.id

    # Проверка подписки
    try:
        member = await bot.get_chat_member(CHANNEL_ID, user_id)

        if member.status in ['member', 'administrator', 'creator']:
            await callback_query.message.answer("✅ Спасибо, что подписались! Теперь вы можете пользоваться ботом.")
        else:
            await callback_query.message.answer(
                "❌ Вы не подписаны на канал. Пожалуйста, подпишитесь, чтобы продолжить.",
                reply_markup=subscribe_keyboard
            )
    except Exception as e:
        print(f"Ошибка проверки подписки: {e}")
        await callback_query.message.answer(
            "❌ Вы не подписаны на канал. Пожалуйста, подпишитесь, чтобы продолжить.",
            reply_markup=subscribe_keyboard
        )


# Обработчик для кнопки "ОКВЭД"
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


# Обработчик выбора бизнеса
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
                    f"👋Приветствую, {user_name}!\n\n"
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


# Обработчик для кнопки "Назад"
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


@dp.callback_query_handler(lambda c: c.data == 'rating')
async def show_rating_menu(callback_query: types.CallbackQuery):
    await bot.answer_callback_query(callback_query.id)

    await bot.edit_message_text(
        "⭐️Рейтинги — следите за своим прогрессом, зарабатывайте очки ELV и достигайте новых высот в своем бизнесе!",
        callback_query.from_user.id,
        callback_query.message.message_id,
        reply_markup=rating_menu
    )


# Клавиатура с одной кнопкой "Назад"
back_to_rating_button = InlineKeyboardMarkup(row_width=1)
back_to_rating_button.add(InlineKeyboardButton("⏮️Назад", callback_data="back_to_rating_menu"))


@dp.callback_query_handler(lambda c: c.data == 'leaderboard')
async def show_leaders_table(callback_query: types.CallbackQuery):
    # Ваш user_id
    admin_user_id = ADMIN_ID  # Замените на ваш реальный ID

    # Получаем список топ-10 пользователей из базы данных
    pool = await create_db_pool()
    async with pool.acquire() as conn:
        leaders = await conn.fetch(
            """
            SELECT user_id, username, rating, title 
            FROM user_ratings 
            ORDER BY rating DESC
            LIMIT 10
            """
        )

    # Формируем сообщение для таблицы лидеров с необходимыми отступами
    leader_text = "🏆<b>Таблица лидеров</b>:\n\n"

    for idx, leader in enumerate(leaders, start=1):
        user_id = leader['user_id']
        username = leader['username'] if leader['username'] else "Без никнейма"
        title = leader['title'] if leader['title'] else "Без звания"
        rating = leader['rating']

        # Проверяем, является ли пользователь администратором
        if user_id == admin_user_id:
            username = "OWNER"

        # Форматируем строку для каждого участника
        leader_text += f"{idx}. {username} — <b>{title}</b> ({rating} ELV)\n\n"

    # Отправляем сообщение с таблицей лидеров и кнопкой "Назад"
    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text=leader_text,
        parse_mode="HTML",
        reply_markup=back_to_rating_button
    )


@dp.callback_query_handler(lambda c: c.data == "back_to_rating_menu")
async def back_to_rating_menu(callback_query: types.CallbackQuery):
    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text="⭐️Рейтинги — следите за своим прогрессом, зарабатывайте очки ELV и достигайте новых высот в своем бизнесе!",
        reply_markup=rating_menu
    )


@dp.callback_query_handler(lambda c: c.data == 'titles')
async def show_titles(callback_query: types.CallbackQuery):
    titles = [
        ("Wood I", 1), ("Wood II", 21), ("Wood III", 41),
        ("Leather I", 61), ("Leather II", 81), ("Leather III", 101),
        ("Bronze I", 121), ("Bronze II", 141), ("Bronze III", 161),
        ("Silver I", 181), ("Silver II", 201), ("Silver III", 221),
        ("Gold I", 241), ("Gold II", 261), ("Gold III", 281),
        ("Platinum I", 301), ("Platinum II", 321), ("Platinum III", 341),
        ("Diamond I", 361), ("Diamond II", 381), ("Diamond III", 401),
        ("Sapphire I", 421), ("Sapphire II", 441), ("Sapphire III", 461),
        ("Titan I", 481), ("Titan II", 501), ("Titan III", 521),
        ("Grandmaster I", 541), ("Grandmaster II", 561), ("Grandmaster III", 581),
        ("Legend I", 601), ("Legend II", 621), ("Legend III", 641),
        ("Eternal I", 661), ("Eternal II", 681), ("Eternal III", 701),
        ("Oblivion", 721)
    ]

    # Формируем текст для всех званий
    titles_text = "🏅<b>Список званий</b>:\n\n"

    for idx, (title, elv) in enumerate(titles, start=1):
        titles_text += f"{idx}. {title} – {elv} ELV\n"

    # Отправляем сообщение со званиями и кнопкой "Назад"
    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text=titles_text,
        parse_mode="HTML",
        reply_markup=back_to_rating_button
    )


@dp.callback_query_handler(lambda c: c.data == 'daily_bonus')
async def handle_daily_bonus(callback_query: types.CallbackQuery):
    user_id = callback_query.from_user.id
    pool = await create_db_pool()

    async with pool.acquire() as conn:
        result = await conn.fetchrow(
            "SELECT rating, last_bonus FROM user_ratings WHERE user_id = $1", user_id
        )

        current_time = datetime.now()
        cooldown = timedelta(seconds=1)

        if result is None:
            # Пользователь впервые получает бонус
            bonus = random.randint(1, 5)
            await conn.execute(
                """
                INSERT INTO user_ratings (user_id, rating, last_bonus) 
                VALUES ($1, $2, $3)
                """,
                user_id, bonus, current_time
            )
            await bot.answer_callback_query(
                callback_query.id,
                text=f"✅Вы получили бонус! Вам начислено {bonus} ELV.",
                show_alert=True
            )
        else:
            last_bonus = result["last_bonus"]

            if last_bonus is None or (current_time - last_bonus) >= cooldown:
                # Если прошло 4 часа, начисляем новый бонус
                bonus = random.randint(1, 5)
                new_rating = result["rating"] + bonus
                await conn.execute(
                    """
                    UPDATE user_ratings 
                    SET rating = $1, last_bonus = $2 
                    WHERE user_id = $3
                    """,
                    new_rating, current_time, user_id
                )
                await bot.answer_callback_query(
                    callback_query.id,
                    text=f"✅Вы получили бонус! Вам начислено {bonus} ELV.",
                    show_alert=True
                )
            else:
                # Если 4 часа не прошли, уведомляем пользователя
                remaining_time = cooldown - (current_time - last_bonus)
                hours, remainder = divmod(remaining_time.total_seconds(), 3600)
                minutes = remainder // 60

                await bot.answer_callback_query(
                    callback_query.id,
                    text=(
                        f"❌Вы уже получили бонус\n"
                        f"До следующего сброса осталось:\n"
                        f"{int(hours)} ч. {int(minutes)} мин."
                    ),
                    show_alert=True
                )


@dp.callback_query_handler(lambda c: c.data == "elv_rules")
async def show_elv_rules(callback_query: types.CallbackQuery):
    back_keyboard = InlineKeyboardMarkup().add(
        InlineKeyboardButton("⏮️Назад", callback_data="back_to_rating_menu")
    )

    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text=elv_rules_text,
        parse_mode="HTML",
        reply_markup=back_keyboard
    )


@dp.callback_query_handler(lambda c: c.data == "my_rating")
async def show_user_rating(callback_query: types.CallbackQuery):
    user_id = callback_query.from_user.id
    pool = await create_db_pool()

    async with pool.acquire() as conn:
        user_data = await conn.fetchrow(
            "SELECT rating, title FROM user_ratings WHERE user_id = $1",
            user_id
        )

    # Если пользователь отсутствует в таблице рейтинга
    if not user_data:
        await bot.answer_callback_query(callback_query.id, "Рейтинг не найден")
        return

    user_rating = user_data["rating"]
    current_title = user_data["title"]

    # Определяем следующее звание и ELV до него
    next_title = "Без звания"
    elv_to_next = 0

    for elv, title in sorted(TITLES.items()):
        if user_rating < elv:
            next_title = title
            elv_to_next = elv - user_rating
            break

    # Формируем текст для сообщения
    rating_text = (
        f"<b>Ваш рейтинг:</b>\n"
        f"{current_title} — {user_rating} ELV\n\n"
        f"<b>До следующего звания:</b>\n"
        f"{next_title} — осталось {elv_to_next} ELV\n\n"
        f"<i>⚠️ Рекомендую обновлять звание каждый раз, когда вы получаете достаточное количество ELV для повышения рейтинга</i>"
    )

    # Отправляем сообщение с кнопками "Обновить звание" и "Назад"
    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text=rating_text,
        parse_mode="HTML",
        reply_markup=my_rating_menu
    )


@dp.callback_query_handler(lambda c: c.data == "update_title")
async def update_user_title(callback_query: types.CallbackQuery):
    user_id = callback_query.from_user.id
    pool = await create_db_pool()

    async with pool.acquire() as conn:
        user_data = await conn.fetchrow(
            "SELECT rating, title FROM user_ratings WHERE user_id = $1",
            user_id
        )

        if not user_data:
            await callback_query.answer("Рейтинг не найден. Начните зарабатывать очки!", show_alert=True)
            return

        user_rating = user_data["rating"]
        current_title = user_data["title"]

        # Определяем звание на основе рейтинга
        new_title = "Без звания"
        for elv, title in sorted(TITLES.items(), reverse=True):
            if user_rating >= elv:
                new_title = title
                break

        # Обновляем звание в базе данных, если оно изменилось
        if current_title != new_title:
            await conn.execute(
                "UPDATE user_ratings SET title = $1 WHERE user_id = $2",
                new_title, user_id
            )
            await callback_query.answer("Ваше звание обновлено!", show_alert=True)
        else:
            await callback_query.answer("Ваше звание уже актуально.", show_alert=True)

    # Отправляем сообщение с обновленным рейтингом
    await show_user_rating(callback_query)


# Обработчик кнопки "Помощь"
@dp.callback_query_handler(lambda c: c.data == "help")
async def show_info_menu(callback_query: types.CallbackQuery):
    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text="📋Справка — ответы на часто задаваемые вопросы и полезная информация по использованию бота.",
        reply_markup=info_menu,
        parse_mode="HTML"
    )


# Обработчик кнопки "F.A.Q"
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


# Обработчик кнопки "О боте"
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


# Обработчик кнопки "Развитие"
@dp.callback_query_handler(lambda c: c.data == "growth")
async def development_menu(callback_query: types.CallbackQuery):
    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text="📈Развитие — здесь вы найдете полезные материалы, которые помогут вам развиваться и совершенствоваться в бизнесе и личностном росте.",
        reply_markup=growth_menu
    )


# Обработчик кнопки "Полезные видео"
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
        reply_markup=useful_links_keyboard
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
        reply_markup=next_action_keyboard,
        disable_web_page_preview=True  # Отключение предпросмотра ссылки для этого сообщения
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
        text="📈Развитие — здесь вы найдете полезные материалы, которые помогут вам развиваться и совершенствоваться в бизнесе и личностном росте",
        reply_markup=growth_menu
    )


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


@dp.callback_query_handler(lambda c: c.data == "calculators")
async def calculators_menu(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text(
        "🧮Калькуляторы — инструменты для расчета прибыли, налогов и других финансовых показателей, помогающие эффективно управлять финансами.",
        reply_markup=calculators_keyboard
    )


@dp.callback_query_handler(lambda c: c.data == "roe_calculator")
async def roe_calculator_menu(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text(
        "Калькулятор ROE (Модель Дюпона) — это инструмент для расчета рентабельности собственного капитала.\n",
        reply_markup=roe_calculator_keyboard
    )


@dp.callback_query_handler(lambda c: c.data == "start_roe_calculation")
async def start_roe_calculator(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text(
        "Начнем расчет ROE. Сначала введите общую сумму активов (например, 1000000):"
    )
    await ROECalculator.assets.set()


@dp.message_handler(state=ROECalculator.assets)
async def get_assets(message: types.Message, state: FSMContext):
    try:
        assets = float(message.text.replace(',', '').strip())
        if assets <= 0:
            raise ValueError
        await state.update_data(assets=assets)
        await message.reply("Теперь введите сумму собственного капитала (например, 600000):")
        await ROECalculator.equity.set()
    except ValueError:
        await message.reply("Введите корректное число для активов")


@dp.message_handler(state=ROECalculator.equity)
async def get_equity(message: types.Message, state: FSMContext):
    try:
        equity = float(message.text.replace(',', '').strip())
        if equity <= 0:
            raise ValueError
        await state.update_data(equity=equity)
        await message.reply("Введите выручку (например, 2800000):")
        await ROECalculator.revenue.set()
    except ValueError:
        await message.reply("Введите корректное число для собственного капитала")


@dp.message_handler(state=ROECalculator.revenue)
async def get_revenue(message: types.Message, state: FSMContext):
    try:
        revenue = float(message.text.replace(',', '').strip())
        if revenue <= 0:
            raise ValueError
        await state.update_data(revenue=revenue)
        await message.reply("Введите чистую прибыль (например, 900000):")
        await ROECalculator.net_income.set()
    except ValueError:
        await message.reply("Введите корректное число для выручки")


@dp.message_handler(state=ROECalculator.net_income)
async def calculate_roe(message: types.Message, state: FSMContext):
    try:
        net_income = float(message.text.replace(',', '').strip())
        if net_income <= 0:
            raise ValueError
        data = await state.get_data()
        assets = data['assets']
        equity = data['equity']
        revenue = data['revenue']

        # Расчет ROE через формулу Дюпона
        profitability = (net_income / revenue) * 100  # Рентабельность продаж (%)
        asset_turnover = revenue / assets  # Коэффициент оборачиваемости активов
        financial_leverage = assets / equity  # Финансовый рычаг
        roe = profitability * asset_turnover * financial_leverage

        result_text = (
            f"📊Расчет ROE завершен:\n\n"
            f"🔹Рентабельность продаж: {profitability:.2f}%\n"
            f"🔹Оборачиваемость активов: {asset_turnover:.2f}\n"
            f"🔹Финансовый рычаг: {financial_leverage:.2f}\n\n"
            f"💡<b>Рентабельность собственного капитала (ROE): {roe:.2f}%</b>"
        )

        await message.reply(result_text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup().add(
            InlineKeyboardButton("⏮️Назад", callback_data="calculators")
        ))
        await state.finish()
    except ValueError:
        await message.reply("Введите корректное число для чистой прибыли")


# Обработчик для FV калькулятора
@dp.callback_query_handler(lambda c: c.data == "fv_calculator")
async def fv_menu(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text(
        "Калькулятор будущей стоимости инвестиций (FV):\n"
        "Выберите периодичность расчета",
        reply_markup=fv_keyboard
    )


@dp.callback_query_handler(lambda c: c.data == "fv_year")
async def start_fv_year_calculation(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text(
        "Введите сумму инвестиций (PV), например, 100.00:"
    )
    await FutureValueCalculator.principal_year.set()


@dp.message_handler(state=FutureValueCalculator.principal_year)
async def get_principal_year(message: types.Message, state: FSMContext):
    try:
        principal = float(message.text.replace(',', '').strip())
        if principal <= 0:
            raise ValueError
        await state.update_data(principal=principal)
        await message.reply("Введите количество лет (n), например, 1:")
        await FutureValueCalculator.periods_year.set()
    except ValueError:
        await message.reply("Введите корректную сумму для инвестиций")


@dp.message_handler(state=FutureValueCalculator.periods_year)
async def get_years(message: types.Message, state: FSMContext):
    try:
        years = int(message.text.strip())
        if years <= 0:
            raise ValueError
        await state.update_data(years=years)
        await message.reply("Введите годовую процентную ставку (i), например, 12.00 (без знака %):")
        await FutureValueCalculator.annual_rate_year.set()
    except ValueError:
        await message.reply("Введите корректное количество лет")


@dp.message_handler(state=FutureValueCalculator.annual_rate_year)
async def calculate_fv_year(message: types.Message, state: FSMContext):
    try:
        annual_rate = float(message.text.replace(',', '').strip())
        if annual_rate <= 0:
            raise ValueError
        data = await state.get_data()
        principal = data['principal']
        years = data['years']
        rate_decimal = annual_rate / 100

        # Формула FV: FV = PV * (1 + i)^n
        fv = principal * ((1 + rate_decimal) ** years)

        result_text = (
            f"📊Расчет будущей стоимости (FV) за {years} год(а/лет):\n\n"
            f"🔹Инвестированная сумма (PV): {principal:.2f}\n"
            f"🔹Процентная ставка: {annual_rate:.2f}%\n"
            f"🔹Будущая стоимость (FV): {fv:.2f}"
        )

        await message.reply(result_text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup().add(
            InlineKeyboardButton("⏮️Назад", callback_data="fv_calculator")
        ))
        await state.finish()
    except ValueError:
        await message.reply("Введите корректное значение для процентной ставки")


@dp.callback_query_handler(lambda c: c.data == "fv_quarter")
async def start_fv_quarter_calculation(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text(
        "Введите сумму инвестиций (PV), например, 100.00:"
    )
    await FutureValueCalculator.principal_quarter.set()


@dp.message_handler(state=FutureValueCalculator.principal_quarter)
async def get_quarter_principal(message: types.Message, state: FSMContext):
    try:
        principal = float(message.text.replace(',', '').strip())
        if principal <= 0:
            raise ValueError
        await state.update_data(principal=principal)
        await message.reply("Введите количество кварталов (n), например, 4:")
        await FutureValueCalculator.periods_quarter.set()
    except ValueError:
        await message.reply("Введите корректную сумму для инвестиций")


@dp.message_handler(state=FutureValueCalculator.periods_quarter)
async def get_quarter_periods(message: types.Message, state: FSMContext):
    try:
        periods = int(message.text.strip())
        if periods <= 0:
            raise ValueError
        await state.update_data(periods=periods)
        await message.reply("Введите годовую процентную ставку (i), например, 12.00 (без знака %):")
        await FutureValueCalculator.annual_rate_quarter.set()
    except ValueError:
        await message.reply("Введите корректное количество кварталов")


@dp.message_handler(state=FutureValueCalculator.annual_rate_quarter)
async def calculate_fv_quarter(message: types.Message, state: FSMContext):
    try:
        annual_rate = float(message.text.replace(',', '').strip())
        if annual_rate <= 0:
            raise ValueError
        data = await state.get_data()
        principal = data['principal']
        periods = data['periods']
        quarterly_rate = (annual_rate / 4) / 100

        # Формула FV: FV = PV * (1 + i)^n
        fv = principal * ((1 + quarterly_rate) ** periods)

        result_text = (
            f"📊Расчет будущей стоимости (FV) за {periods} квартал(а/ов):\n\n"
            f"🔹Инвестированная сумма (PV): {principal:.2f}\n"
            f"🔹Процентная ставка за квартал: {quarterly_rate * 100:.2f}%\n"
            f"🔹Будущая стоимость (FV): {fv:.2f}"
        )

        await message.reply(result_text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup().add(
            InlineKeyboardButton("⏮️Назад", callback_data="fv_calculator")
        ))
        await state.finish()
    except ValueError:
        await message.reply("Введите корректное значение для процентной ставки")


@dp.callback_query_handler(lambda c: c.data == "fv_month")
async def start_fv_month_calculation(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text(
        "Введите сумму инвестиций (PV), например, 100.00:"
    )
    await FutureValueCalculator.principal_month.set()


@dp.message_handler(state=FutureValueCalculator.principal_month)
async def get_month_principal(message: types.Message, state: FSMContext):
    try:
        principal = float(message.text.replace(',', '').strip())
        if principal <= 0:
            raise ValueError
        await state.update_data(principal=principal)
        await message.reply("Введите количество месяцев (n), например, 12:")
        await FutureValueCalculator.periods_month.set()
    except ValueError:
        await message.reply("Введите корректную сумму для инвестиций")


@dp.message_handler(state=FutureValueCalculator.periods_month)
async def get_month_periods(message: types.Message, state: FSMContext):
    try:
        periods = int(message.text.strip())
        if periods <= 0:
            raise ValueError
        await state.update_data(periods=periods)
        await message.reply("Введите годовую процентную ставку (i), например, 12.00 (без знака %):")
        await FutureValueCalculator.annual_rate_month.set()
    except ValueError:
        await message.reply("Введите корректное количество месяцев")


@dp.message_handler(state=FutureValueCalculator.annual_rate_month)
async def calculate_fv_month(message: types.Message, state: FSMContext):
    try:
        annual_rate = float(message.text.replace(',', '').strip())
        if annual_rate <= 0:
            raise ValueError
        data = await state.get_data()
        principal = data['principal']
        periods = data['periods']
        monthly_rate = (annual_rate / 12) / 100

        # Формула FV: FV = PV * (1 + i)^n
        fv = principal * ((1 + monthly_rate) ** periods)

        result_text = (
            f"📊Расчет будущей стоимости (FV) за {periods} месяц(а/ев):\n\n"
            f"🔹Инвестированная сумма (PV): {principal:.2f}\n"
            f"🔹Процентная ставка за месяц: {monthly_rate * 100:.2f}%\n"
            f"🔹Будущая стоимость (FV): {fv:.2f}"
        )

        await message.reply(result_text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup().add(
            InlineKeyboardButton("⏮️ Назад", callback_data="fv_calculator")
        ))
        await state.finish()
    except ValueError:
        await message.reply("Введите корректное значение для процентной ставки")


@dp.callback_query_handler(lambda c: c.data == "fv_day")
async def start_fv_day_calculation(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text(
        "Введите сумму инвестиций (PV), например, 100.00:"
    )
    await FutureValueCalculator.principal_day.set()


@dp.message_handler(state=FutureValueCalculator.principal_day)
async def get_day_principal(message: types.Message, state: FSMContext):
    try:
        principal = float(message.text.replace(',', '').strip())
        if principal <= 0:
            raise ValueError
        await state.update_data(principal=principal)
        await message.reply("Введите количество дней (n), например, 360:")
        await FutureValueCalculator.periods_day.set()
    except ValueError:
        await message.reply("Введите корректную сумму для инвестиций")


@dp.message_handler(state=FutureValueCalculator.periods_day)
async def get_day_periods(message: types.Message, state: FSMContext):
    try:
        periods = int(message.text.strip())
        if periods <= 0:
            raise ValueError
        await state.update_data(periods=periods)
        await message.reply("Введите годовую процентную ставку (i), например, 12.00 (без знака %):")
        await FutureValueCalculator.annual_rate_day.set()
    except ValueError:
        await message.reply("Введите корректное количество дней")


@dp.message_handler(state=FutureValueCalculator.annual_rate_day)
async def calculate_fv_day(message: types.Message, state: FSMContext):
    try:
        annual_rate = float(message.text.replace(',', '').strip())
        if annual_rate <= 0:
            raise ValueError
        data = await state.get_data()
        principal = data['principal']
        periods = data['periods']
        daily_rate = (annual_rate / 365) / 100

        # Формула FV: FV = PV * (1 + i)^n
        fv = principal * ((1 + daily_rate) ** periods)

        result_text = (
            f"📊Расчет будущей стоимости (FV) за {periods} день(ей):\n\n"
            f"🔹Инвестированная сумма (PV): {principal:.2f}\n"
            f"🔹Процентная ставка за день: {daily_rate * 100:.2f}%\n"
            f"🔹Будущая стоимость (FV): {fv:.2f}"
        )

        await message.reply(result_text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup().add(
            InlineKeyboardButton("⏮️Назад", callback_data="fv_calculator")
        ))
        await state.finish()
    except ValueError:
        await message.reply("Введите корректное значение для процентной ставки")


# Обработчик кнопки для калькулятора точки безубыточности
@dp.callback_query_handler(lambda c: c.data == "breakeven_calculator")
async def breakeven_calculator(callback_query: types.CallbackQuery):
    await callback_query.message.answer(
        "Введите ваши постоянные затраты (например, 50000):",
    )
    await BreakevenState.ConstantCosts.set()


# Сбор постоянных затрат
@dp.message_handler(state=BreakevenState.ConstantCosts)
async def get_constant_costs(message: types.Message, state: FSMContext):
    try:
        constant_costs = float(message.text)
        await state.update_data(constant_costs=constant_costs)
        await message.answer(
            "Введите переменные затраты на единицу товара (например, 500):"
        )
        await BreakevenState.VariableCosts.set()
    except ValueError:
        await message.answer("Пожалуйста, введите корректное число для постоянных затрат")


# Сбор переменных затрат
@dp.message_handler(state=BreakevenState.VariableCosts)
async def get_variable_costs(message: types.Message, state: FSMContext):
    try:
        variable_costs = float(message.text)
        await state.update_data(variable_costs=variable_costs)
        await message.answer(
            "Введите цену продажи за единицу товара (например, 1000):"
        )
        await BreakevenState.PricePerUnit.set()
    except ValueError:
        await message.answer("Пожалуйста, введите корректное число для переменных затрат")


# Сбор цены продажи и расчет
@dp.message_handler(state=BreakevenState.PricePerUnit)
async def get_price_per_unit(message: types.Message, state: FSMContext):
    try:
        price_per_unit = float(message.text)
        await state.update_data(price_per_unit=price_per_unit)

        # Получаем все данные
        data = await state.get_data()
        constant_costs = data.get("constant_costs")
        variable_costs = data.get("variable_costs")
        price_per_unit = data.get("price_per_unit")

        # Расчет точки безубыточности
        if price_per_unit > variable_costs:
            breakeven_point = constant_costs / (price_per_unit - variable_costs)
            await message.answer(
                f"<b>🎯Ваша точка безубыточности:</b> {breakeven_point:.2f} единиц товара.\n\n"
                "💡Чтобы выйти в плюс, продайте больше единиц\n"
                "💡Снижение постоянных затрат ускорит достижение прибыли!",
                parse_mode="HTML",
                reply_markup=InlineKeyboardMarkup().add(
                    InlineKeyboardButton("⏮️Назад", callback_data="calculators")
                )
            )
        else:
            await message.answer(
                "Цена за единицу не может быть меньше или равна переменным затратам")

        await state.finish()
    except ValueError:
        await message.answer("Пожалуйста, введите корректное число для цены за единицу")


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

    await bot.edit_message_text(
        chat_id=callback_query.from_user.id,
        message_id=callback_query.message.message_id,
        text=trends_list,
        parse_mode="HTML",
        reply_markup=back_menu
    )


# Обработка кнопки Мой профиль
@dp.callback_query_handler(lambda c: c.data == "personal_account")
async def personal_cabinet_menu(callback_query: types.CallbackQuery):
    user_id = callback_query.from_user.id
    username = callback_query.from_user.username or "Не указан"

    personal_text = (
        f"👤<b>Имя пользователя:</b> @{username}\n"
        f"🔑<b>ID:</b> <code>{user_id}</code>\n\n"
        "🫂Личный кабинет — доступ к информации о вашей анкете и связь с поддержкой."
    )

    # Отправляем сообщение с использованием HTML
    await callback_query.message.edit_text(
        personal_text,
        parse_mode="HTML"
    )

    await callback_query.message.edit_text(
        personal_text,
        reply_markup=personal_menu,
        parse_mode="HTML"
    )


# Обработка нажатия кнопки "Моя анкета"
@dp.callback_query_handler(lambda c: c.data == "my_survey")
async def show_user_survey(callback_query: types.CallbackQuery):
    user_survey = await get_user_survey(callback_query.from_user.id)

    if user_survey:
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

        # Текст анкеты
        survey_text = (
            f"📅<b>Дата регистрации:</b> {registration_date} ({days_since_registration} дней)\n\n"
            f"🔢<b>Возраст:</b> {age}\n"
            f"🫂<b>Пол:</b> {gender}\n"
            f"🏙️<b>Страна:</b> {country}\n"
            f"💰<b>Вид бизнеса:</b> {business_type}"
        )

        # Кнопка "Назад"
        buttons = InlineKeyboardMarkup().add(
            InlineKeyboardButton("⏮️Назад", callback_data='personal_account')
        )

        await callback_query.message.edit_text(survey_text, reply_markup=buttons, parse_mode="HTML")
    else:
        await callback_query.message.edit_text(
            "Анкета не найдена. Пожалуйста, заполните анкету через команду /start"
        )


# Обработка нажатия кнопки "Пользовательское соглашение"
@dp.callback_query_handler(lambda c: c.data == "user_agreement")
async def show_user_agreement(callback_query: types.CallbackQuery):
    buttons = InlineKeyboardMarkup().add(
        InlineKeyboardButton("⏮️Назад", callback_data='personal_account')
    )

    await callback_query.message.edit_text(
        agreement_text,
        reply_markup=buttons,
        parse_mode="HTML"
    )


@dp.callback_query_handler(lambda c: c.data == "swot_analysis")
async def start_swot_analysis(callback_query: types.CallbackQuery):
    await callback_query.message.edit_text(
        "Давайте проведем SWOT-анализ вашего проекта.\n\n"
        "<b>Шаг 1:</b> Опишите свои сильные стороны (Strengths).\n"
        "Например: Уникальный продукт, хорошая репутация, доступ к ресурсам.",
        parse_mode="HTML"
    )
    await SWOTAnalysis.Strengths.set()


@dp.message_handler(state=SWOTAnalysis.Strengths)
async def get_strengths(message: types.Message, state: FSMContext):
    await state.update_data(strengths=message.text)
    await message.answer(
        "<b>Шаг 2:</b> Опишите слабости (Weaknesses).\n"
        "Например: Недостаток финансирования, слабая команда, низкая узнаваемость бренда.",
        parse_mode="HTML"
    )
    await SWOTAnalysis.Weaknesses.set()


@dp.message_handler(state=SWOTAnalysis.Weaknesses)
async def get_weaknesses(message: types.Message, state: FSMContext):
    await state.update_data(weaknesses=message.text)
    await message.answer(
        "<b>Шаг 3:</b> Опишите возможности (Opportunities).\n"
        "Например: Растущий рынок, технологические инновации, изменения в законодательстве.",
        parse_mode="HTML"
    )
    await SWOTAnalysis.Opportunities.set()


@dp.message_handler(state=SWOTAnalysis.Opportunities)
async def get_opportunities(message: types.Message, state: FSMContext):
    await state.update_data(opportunities=message.text)
    await message.answer(
        "<b>Шаг 4:</b> Опишите угрозы (Threats).\n"
        "Например: Высокая конкуренция, экономический спад, регуляторные ограничения.",
        parse_mode="HTML"
    )
    await SWOTAnalysis.Threats.set()


@dp.message_handler(state=SWOTAnalysis.Threats)
async def get_threats(message: types.Message, state: FSMContext):
    await state.update_data(threats=message.text)

    data = await state.get_data()
    strengths = data.get("strengths")
    weaknesses = data.get("weaknesses")
    opportunities = data.get("opportunities")
    threats = data.get("threats")

    summary_text = (
        "<b>Ваш SWOT-анализ:</b>\n\n"
        f"<b>Сильные стороны (Strengths):</b>\n{strengths}\n\n"
        f"<b>Слабости (Weaknesses):</b>\n{weaknesses}\n\n"
        f"<b>Возможности (Opportunities):</b>\n{opportunities}\n\n"
        f"<b>Угрозы (Threats):</b>\n{threats}\n\n\n"
        "<i>Для сохранения анализа перешлите это сообщение себе в Избранное.</i>\n"
    )

    await message.answer(
        summary_text,
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup().add(
            InlineKeyboardButton("🔄Начать заново", callback_data="swot_analysis"),
            InlineKeyboardButton("⏮️Назад", callback_data="back_to_main_menu")
        )
    )
    await state.finish()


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


@dp.callback_query_handler(lambda c: c.data == "crypto_rates")
async def crypto_rates_menu(callback_query: types.CallbackQuery):
    crypto_rates = get_filtered_crypto_rates()
    back_button = InlineKeyboardMarkup(row_width=1).add(
        InlineKeyboardButton("⏮️Назад", callback_data="back_to_main_menu")
    )
    await callback_query.message.edit_text(
        f"<b>Текущие курсы криптовалют:</b>\n\n{crypto_rates}",
        parse_mode="HTML",
        reply_markup=back_button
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
