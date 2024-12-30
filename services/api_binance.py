import requests
from bot.texts import crypto_symbols


# Обработчик кнопки "Курс криптовалюты"
def get_filtered_crypto_rates():

    url = "https://api.binance.com/api/v3/ticker/24hr"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()  # Проверка статуса ответа
        data = response.json()

        result = []
        for item in data:
            if item['symbol'] in crypto_symbols:
                symbol_name = crypto_symbols[item['symbol']]
                price = float(item['lastPrice'])
                change_1h = float(item['priceChangePercent'])
                change_24h = float(item['priceChangePercent'])

                result.append(
                    f"<b>{symbol_name}</b>\n"
                    f"Цена: {price:.2f} USD\n"
                    f"Изменение за 1ч: {change_1h:+.2f}%\n"
                    f"Изменение за 24ч: {change_24h:+.2f}%\n"
                )
        return "\n".join(result)

    except requests.RequestException as e:
        return f"Ошибка получения данных: {str(e)}"
