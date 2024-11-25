from aiogram.dispatcher.filters.state import State, StatesGroup


# Состояния для анкеты
class Survey(StatesGroup):
    age = State()
    gender = State()
    country = State()
    business_type = State()


# Состояния для поиска пользователей
class UserInfoStates(StatesGroup):
    waiting_for_user_id = State()
    waiting_for_username = State()


# Состояние для рассылки
class BroadcastState(StatesGroup):
    waiting_for_post = State()
    confirm_post = State()
