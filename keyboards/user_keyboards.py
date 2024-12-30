from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

# Главное меню
main_menu = InlineKeyboardMarkup(row_width=2, resize_keyboard=True)
main_menu.add(
    InlineKeyboardButton("📈Развитие", callback_data="growth"),
    InlineKeyboardButton("📖Мотивационные фразы", callback_data="motivational_phrases"),
    InlineKeyboardButton("🧮Калькуляторы", callback_data="calculators"),
    InlineKeyboardButton("🤩Тренды", callback_data="trends"),
    InlineKeyboardButton("☎️Персональная помощь", callback_data="personal_help"),
    InlineKeyboardButton("📄Коды ОКВЭД", callback_data="okved"),
    InlineKeyboardButton("🔔Напоминания", callback_data="reminders"),
    InlineKeyboardButton("📋Справка", callback_data="help"),
    InlineKeyboardButton("🫂Личный кабинет", callback_data="personal_account"),
    InlineKeyboardButton("💹Курс криптовалюты", callback_data="crypto_rates"),
    InlineKeyboardButton("🏆Рейтинг", callback_data="rating"),
    InlineKeyboardButton("📝SWOT-анализ", callback_data="swot_analysis")  # Добавленная кнопка
)

rating_menu = InlineKeyboardMarkup(row_width=2, resize_keyboard=True)
rating_menu.add(
    InlineKeyboardButton("🏅Таблица лидеров", callback_data="leaderboard"),
    InlineKeyboardButton("🎁Получить бонус", callback_data="daily_bonus"),
    InlineKeyboardButton("🏆Звания", callback_data="titles"),
    InlineKeyboardButton("📊Мой рейтинг", callback_data="my_rating"),
    InlineKeyboardButton("📜Правила получения ELV", callback_data="elv_rules"),
    InlineKeyboardButton("⏮️Назад", callback_data="back_to_main_menu")
)

# Клавиатура для раздела "Мой рейтинг"
my_rating_menu = InlineKeyboardMarkup()
my_rating_menu.add(
    InlineKeyboardButton("🔄Обновить звание", callback_data="update_title"),
    InlineKeyboardButton("⏮️Назад", callback_data="back_to_rating_menu")
)

# Кнопки для подписки
subscribe_keyboard = InlineKeyboardMarkup()
subscribe_keyboard.add(InlineKeyboardButton("✅Подписаться", url="https://t.me/offgrowpath"))
subscribe_keyboard.add(InlineKeyboardButton("🔃Проверить", callback_data="check_subscription"))

# Кнопки для получения фраз
motivation_menu = InlineKeyboardMarkup(row_width=1)
motivation_menu.add(
    InlineKeyboardButton("Получить фразу", callback_data="get_phrase"),
    InlineKeyboardButton("⏮️Назад", callback_data="back_to_main_menu"))

# Кнопки для личного кабинета
personal_menu = InlineKeyboardMarkup(row_width=2)
personal_menu.add(
    InlineKeyboardButton("👤Моя анкета", callback_data="my_survey"),
    InlineKeyboardButton("📜Пользовательское соглашение", callback_data="user_agreement"),
    InlineKeyboardButton("⏮️Назад", callback_data="back_to_main_menu")
)

# Кнопки для Развития
growth_menu = InlineKeyboardMarkup(row_width=1)
growth_menu.add(
    InlineKeyboardButton("📕Полезные Книги", callback_data="useful_books"),
    InlineKeyboardButton("📀Полезные Видео", callback_data="useful_videos"),
    InlineKeyboardButton("🔗Полезные Ссылки", callback_data="useful_links"),
    InlineKeyboardButton("⏮️Назад", callback_data="back_to_main_menu")
)

#Кнопки для получения книги
books_menu = InlineKeyboardMarkup(row_width=1)
books_menu.add(
    InlineKeyboardButton("Получить книгу", callback_data="get_book"),
    InlineKeyboardButton("⏮️Назад", callback_data="back_to_growth_menu")
)

#Кнопки для получения видео
videos_menu = InlineKeyboardMarkup(row_width=1)
videos_menu.add(
    InlineKeyboardButton("Получить видео", callback_data="get_next_video"),
    InlineKeyboardButton("⏮️Назад", callback_data="back_to_growth_menu"))

#Кнопки для раздела Справка
info_menu = InlineKeyboardMarkup(row_width=2)
info_menu.add(
    InlineKeyboardButton("📜О боте", callback_data="bot_info"),
    InlineKeyboardButton("❓F.A.Q", callback_data="faq"),
    InlineKeyboardButton("👑Канал", url="https://t.me/offgrowpath"),
    InlineKeyboardButton("👨‍💻Техническая поддержка", url="https://t.me/growpsupport"),
    InlineKeyboardButton("⏮️Назад", callback_data="back_to_main_menu")
)

#Кнопки для раздела Тренды
trends_menu = InlineKeyboardMarkup(row_width=1)
trends_menu.add(
    InlineKeyboardButton("📈Получить тренды", callback_data="get_trends"),
    InlineKeyboardButton("⏮️Назад", callback_data="back_to_main_menu")
)

back_menu = InlineKeyboardMarkup(row_width=1)
back_menu.add(
    InlineKeyboardButton("⏮️Назад", callback_data="back_to_main_menu")
)

# Клавиатура для FV калькулятора
fv_keyboard = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("📅FV Год", callback_data="fv_year"),
    InlineKeyboardButton("📅FV Квартал", callback_data="fv_quarter"),
    InlineKeyboardButton("📅FV Месяц", callback_data="fv_month"),
    InlineKeyboardButton("📅FV День", callback_data="fv_day"),
    InlineKeyboardButton("⏮️Назад", callback_data="calculators")
)

# Клавиатура для ROE калькулятора
roe_calculator_keyboard = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("📊Начать расчет", callback_data="start_roe_calculation"),
    InlineKeyboardButton("⏮️Назад", callback_data="calculators")
)

# Клавиатура для меню калькуляторов
calculators_keyboard = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("📊Калькулятор ROE", callback_data="roe_calculator"),
    InlineKeyboardButton("📈Калькулятор FV", callback_data="fv_calculator"),
    InlineKeyboardButton("📉Калькулятор точки безубыточности", callback_data="breakeven_calculator"),
    InlineKeyboardButton("⏮️Назад", callback_data="back_to_main_menu")
)

# Клавиатура для меню "Полезные ссылки"
useful_links_keyboard = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("🔗Получить ссылку", callback_data="get_next_link"),
    InlineKeyboardButton("⏮️Назад", callback_data="back_to_growth_menu")
)

# Клавиатура для дальнейших действий после получения ссылки
next_action_keyboard = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("🔗Получить ещё одну ссылку", callback_data="get_next_link"),
    InlineKeyboardButton("⏮️Назад", callback_data="back_to_growth_menu")
)
