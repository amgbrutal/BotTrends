# db/db_utils.py

import asyncpg
from config import DB_USER, DB_PASSWORD, DB_NAME, DB_HOST, DB_PORT, ADMIN_ID


# Функция подключения к базе данных
async def create_db_pool():
    return await asyncpg.create_pool(
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        host=DB_HOST,
        port=DB_PORT
    )


# Функция для получения звания по рейтингу
def get_title_by_rating(rating):
    if 1 <= rating < 21:
        return "Wood I"
    elif 21 <= rating < 41:
        return "Wood II"
    elif 41 <= rating < 61:
        return "Wood III"
    elif 61 <= rating < 81:
        return "Leather I"
    elif 81 <= rating < 101:
        return "Leather II"
    elif 101 <= rating < 121:
        return "Leather III"
    elif 121 <= rating < 141:
        return "Bronze I"
    elif 141 <= rating < 161:
        return "Bronze II"
    elif 161 <= rating < 181:
        return "Bronze III"
    elif 181 <= rating < 201:
        return "Silver I"
    elif 201 <= rating < 221:
        return "Silver II"
    elif 221 <= rating < 241:
        return "Silver III"
    elif 241 <= rating < 261:
        return "Gold I"
    elif 261 <= rating < 281:
        return "Gold II"
    elif 281 <= rating < 301:
        return "Gold III"
    elif 301 <= rating < 321:
        return "Platinum I"
    elif 321 <= rating < 341:
        return "Platinum II"
    elif 341 <= rating < 361:
        return "Platinum III"
    elif 361 <= rating < 381:
        return "Diamond I"
    elif 381 <= rating < 401:
        return "Diamond II"
    elif 401 <= rating < 421:
        return "Diamond III"
    elif 421 <= rating < 441:
        return "Sapphire I"
    elif 441 <= rating < 461:
        return "Sapphire II"
    elif 461 <= rating < 481:
        return "Sapphire III"
    elif 481 <= rating < 501:
        return "Titan I"
    elif 501 <= rating < 521:
        return "Titan II"
    elif 521 <= rating < 541:
        return "Titan III"
    elif 541 <= rating < 561:
        return "Grandmaster I"
    elif 561 <= rating < 581:
        return "Grandmaster II"
    elif 581 <= rating < 601:
        return "Grandmaster III"
    elif 601 <= rating < 621:
        return "Legend I"
    elif 621 <= rating < 641:
        return "Legend II"
    elif 641 <= rating < 661:
        return "Legend III"
    elif 661 <= rating < 681:
        return "Eternal I"
    elif 681 <= rating < 701:
        return "Eternal II"
    elif 701 <= rating < 721:
        return "Eternal III"
    else:
        return "Oblivion"


# Обновление рейтинга и звания
async def update_user_rating(user_id, points):
    pool = await create_db_pool()
    async with pool.acquire() as conn:
        # Обновляем или добавляем рейтинг пользователя
        await conn.execute(
            """
            INSERT INTO user_ratings (user_id, rating, title)
            VALUES ($1, $2, $3)
            ON CONFLICT (user_id)
            DO UPDATE SET rating = user_ratings.rating + $2
            """,
            user_id, points, None
        )

        # Получаем обновленный рейтинг
        new_rating = await conn.fetchval(
            "SELECT rating FROM user_ratings WHERE user_id = $1",
            user_id
        )

        # Определяем новое звание
        new_title = get_title_by_rating(new_rating)

        # Обновляем звание в базе данных
        await conn.execute(
            """
            UPDATE user_ratings
            SET title = $1
            WHERE user_id = $2 AND title != $1
            """,
            new_title, user_id
        )


# Функция для получения анкеты пользователя
async def get_user_survey(user_id):
    pool = await create_db_pool()
    async with pool.acquire() as connection:
        row = await connection.fetchrow(
            "SELECT age, gender, country, business_type, created_at FROM user_surveys WHERE user_id = $1", user_id)
    await pool.close()
    return row


# Функция для сохранения данных анкеты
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


# Функция для поиска данных пользователя по UserID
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


# Функция для поиска данных пользователя по Username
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


# Функция для проверки, заполнена ли анкета
async def check_survey_completed(user_id):
    pool = await create_db_pool()
    async with pool.acquire() as connection:
        result = await connection.fetchrow(
            "SELECT age, gender, country, business_type FROM user_surveys WHERE user_id = $1",
            user_id
        )
    await pool.close()
    return result is not None


# Проверка на администратора
async def is_admin(user_id: int) -> bool:
    admin_ids = [ADMIN_ID]
    return user_id in admin_ids
