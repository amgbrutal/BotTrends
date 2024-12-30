from aiogram.dispatcher.filters.state import State, StatesGroup


# Состояния для анкеты
class Survey(StatesGroup):
    age = State()
    gender = State()
    country = State()
    business_type = State()


# Класс состояний для управления диалогом
class UserInfoStates(StatesGroup):
    waiting_for_user_input = State()


# Состояние для рассылки
class BroadcastState(StatesGroup):
    waiting_for_post = State()
    confirm_post = State()


# Состояние для калькулятора РОЕ
class ROECalculator(StatesGroup):
    assets = State()
    equity = State()
    revenue = State()
    net_income = State()


# Состояния для калькулятора FV
class FutureValueCalculator(StatesGroup):
    principal_year = State()
    periods_year = State()
    annual_rate_year = State()

    principal_quarter = State()
    periods_quarter = State()
    annual_rate_quarter = State()

    principal_month = State()
    periods_month = State()
    annual_rate_month = State()

    principal_day = State()
    periods_day = State()
    annual_rate_day = State()


class SWOTAnalysis(StatesGroup):
    Strengths = State()
    Weaknesses = State()
    Opportunities = State()
    Threats = State()
    Summary = State()


# Стейт для калькулятора точки безубыточности
class BreakevenState(StatesGroup):
    ConstantCosts = State()
    VariableCosts = State()
    PricePerUnit = State()
