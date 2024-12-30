from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

# Меню для администратора
admin_menu = InlineKeyboardMarkup(row_width=2, resize_keyboard=True)
admin_menu.add(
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
    InlineKeyboardButton("📝SWOT-анализ", callback_data="swot_analysis"),  # Добавленная кнопка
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
    InlineKeyboardButton("🔍Найти пользователя", callback_data="find_user"),
    InlineKeyboardButton("Назад", callback_data="back_to_admin_panel")
)

# Кнопка "Назад" для возвращения в меню администрирования
back_button = InlineKeyboardMarkup().add(
    InlineKeyboardButton("Назад", callback_data="back_to_admin_panel")
)
