# utils/keyboards.py
from telegram import (
    InlineKeyboardButton, InlineKeyboardMarkup,
    ReplyKeyboardMarkup, KeyboardButton
)


def main_menu_keyboard():
    keyboard = [
        [KeyboardButton("📚 Слово дня"), KeyboardButton("🃏 Карточки")],
        [KeyboardButton("📝 Квиз"), KeyboardButton("📊 Статистика")],
        [KeyboardButton("⚙️ Настройки"), KeyboardButton("⏰ Напоминания")],
        [KeyboardButton("📖 Мои слова"), KeyboardButton("ℹ️ Помощь")],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def hsk_level_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("HSK 1 🌱", callback_data="level_1"),
            InlineKeyboardButton("HSK 2 🌿", callback_data="level_2"),
        ],
        [
            InlineKeyboardButton("HSK 3 🌳", callback_data="level_3"),
            InlineKeyboardButton("HSK 4 🎋", callback_data="level_4"),
        ],
        [
            InlineKeyboardButton("HSK 5 🎍", callback_data="level_5"),
            InlineKeyboardButton("HSK 6 🏯", callback_data="level_6"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


def flashcard_keyboard(word: str):
    keyboard = [
        [InlineKeyboardButton("🔄 Показать ответ", callback_data=f"flip_{word}")],
        [
            InlineKeyboardButton("✅ Знаю", callback_data=f"know_{word}"),
            InlineKeyboardButton("❌ Не знаю", callback_data=f"dontknow_{word}"),
        ],
        [InlineKeyboardButton("⏭ Следующая", callback_data="next_card")],
        [InlineKeyboardButton("🏠 В меню", callback_data="back_menu")],
    ]
    return InlineKeyboardMarkup(keyboard)


def flashcard_answer_keyboard(word: str):
    keyboard = [
        [
            InlineKeyboardButton("✅ Знал(а)", callback_data=f"know_{word}"),
            InlineKeyboardButton("❌ Не знал(а)", callback_data=f"dontknow_{word}"),
        ],
        [InlineKeyboardButton("⏭ Следующая", callback_data="next_card")],
        [InlineKeyboardButton("🔊 Произношение", callback_data=f"audio_{word}")],
        [InlineKeyboardButton("🏠 В меню", callback_data="back_menu")],
    ]
    return InlineKeyboardMarkup(keyboard)


def quiz_keyboard(options: list, correct_idx: int, question_num: int):
    keyboard = []
    for i, option in enumerate(options):
        callback = f"quiz_{question_num}_{i}_{correct_idx}"
        keyboard.append([InlineKeyboardButton(
            f"{chr(65 + i)}. {option}",
            callback_data=callback
        )])
    keyboard.append([InlineKeyboardButton("⏩ Пропустить",
                                          callback_data=f"quiz_skip_{question_num}")])
    return InlineKeyboardMarkup(keyboard)


def quiz_type_keyboard():
    keyboard = [
        [InlineKeyboardButton("🇨🇳→🇷🇺 Иероглиф → Перевод",
                              callback_data="quiztype_cn_ru")],
        [InlineKeyboardButton("🇷🇺→🇨🇳 Перевод → Иероглиф",
                              callback_data="quiztype_ru_cn")],
        [InlineKeyboardButton("📝 Пиньинь → Иероглиф",
                              callback_data="quiztype_pinyin_cn")],
        [InlineKeyboardButton("🔀 Смешанный",
                              callback_data="quiztype_mixed")],
    ]
    return InlineKeyboardMarkup(keyboard)


def daily_word_keyboard(word: str):
    keyboard = [
        [
            InlineKeyboardButton("🔊 Произношение", callback_data=f"audio_{word}"),
            InlineKeyboardButton("📝 Добавить в изученные",
                                 callback_data=f"learn_{word}"),
        ],
        [InlineKeyboardButton("➡️ Ещё слово", callback_data="more_daily")],
        [InlineKeyboardButton("🏠 В меню", callback_data="back_menu")],
    ]
    return InlineKeyboardMarkup(keyboard)


def reminder_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("🕗 08:00", callback_data="remind_8_0"),
            InlineKeyboardButton("🕘 09:00", callback_data="remind_9_0"),
            InlineKeyboardButton("🕙 10:00", callback_data="remind_10_0"),
        ],
        [
            InlineKeyboardButton("🕐 13:00", callback_data="remind_13_0"),
            InlineKeyboardButton("🕕 18:00", callback_data="remind_18_0"),
            InlineKeyboardButton("🕗 20:00", callback_data="remind_20_0"),
        ],
        [InlineKeyboardButton("❌ Выключить напоминания",
                              callback_data="remind_off")],
    ]
    return InlineKeyboardMarkup(keyboard)


def settings_keyboard():
    keyboard = [
        [InlineKeyboardButton("📊 Уровень HSK", callback_data="set_level")],
        [InlineKeyboardButton("⏰ Напоминания", callback_data="set_reminder")],
        [InlineKeyboardButton("🗑 Сбросить прогресс",
                              callback_data="reset_progress")],
        [InlineKeyboardButton("🏠 В меню", callback_data="back_menu")],
    ]
    return InlineKeyboardMarkup(keyboard)


def confirm_keyboard(action: str):
    keyboard = [
        [
            InlineKeyboardButton("✅ Да", callback_data=f"confirm_{action}"),
            InlineKeyboardButton("❌ Нет", callback_data="cancel"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)