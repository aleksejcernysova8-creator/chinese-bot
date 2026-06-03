# config.example.py
# Пример файла конфигурации
# Скопируй этот файл как config.py и вставь свой токен

import os

BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_TELEGRAM_BOT_TOKEN_HERE")

HSK_LEVELS = {
    1: "HSK 1 - Начальный",
    2: "HSK 2 - Элементарный",
    3: "HSK 3 - Средний",
    4: "HSK 4 - Продвинутый средний",
    5: "HSK 5 - Продвинутый",
    6: "HSK 6 - Свободный",
}

FLASHCARD_SESSION_SIZE = 10
QUIZ_SIZE = 10
DEFAULT_REMINDER_TIME = (9, 0)