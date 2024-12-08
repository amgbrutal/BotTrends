from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

# Главное меню
main_menu = InlineKeyboardMarkup(row_width=2, resize_keyboard=True)
main_menu.add(
    InlineKeyboardButton("📈Развитие", callback_data="growth"),
    InlineKeyboardButton("📖Мотивационные фразы", callback_data="motivational_phrases"),
    InlineKeyboardButton("🤩Тренды", callback_data="trends"),
    InlineKeyboardButton("☎️Персональная помощь", callback_data="personal_help"),
    InlineKeyboardButton("📄Коды ОКВЭД", callback_data="okved"),
    InlineKeyboardButton("🔔Напоминания", callback_data="reminders"),
    InlineKeyboardButton("📋Справка", callback_data="help"),
    InlineKeyboardButton("🫂Личный кабинет", callback_data="personal_account")
)

# Меню для администратора
admin_menu = InlineKeyboardMarkup(row_width=2, resize_keyboard=True)
admin_menu.add(
    InlineKeyboardButton("📈Развитие", callback_data="growth"),
    InlineKeyboardButton("📖Мотивационные фразы", callback_data="motivational_phrases"),
    InlineKeyboardButton("🤩Тренды", callback_data="trends"),
    InlineKeyboardButton("☎️Персональная помощь", callback_data="personal_help"),
    InlineKeyboardButton("📄Коды ОКВЭД", callback_data="okved"),
    InlineKeyboardButton("🔔Напоминания", callback_data="reminders"),
    InlineKeyboardButton("📋Справка", callback_data="help"),
    InlineKeyboardButton("🫂Личный кабинет", callback_data="personal_account"),
    InlineKeyboardButton("⚙️Администрирование", callback_data="admin_panel")
)

# Меню для администрирования
admin_panel_menu = InlineKeyboardMarkup(row_width=1, resize_keyboard=True)
admin_panel_menu.add(
    InlineKeyboardButton("📢Рассылка", callback_data="newsletter"),
    InlineKeyboardButton("👤Информация о пользователе", callback_data="user_info"),
    InlineKeyboardButton("📊Статистика", callback_data="statistics"),
    InlineKeyboardButton("Назад", callback_data="back_to_admin_menu")
)

# Меню для информации о пользователе
user_info_menu = InlineKeyboardMarkup(row_width=1, resize_keyboard=True)
user_info_menu.add(
    InlineKeyboardButton("🔍Найти по UserID", callback_data="find_by_user_id"),
    InlineKeyboardButton("🔍Найти по Username", callback_data="find_by_username"),
    InlineKeyboardButton("Назад", callback_data="back_to_admin_panel")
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
