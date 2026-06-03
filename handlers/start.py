# handlers/start.py
from telegram import Update
from telegram.ext import ContextTypes
from database import Database
from utils.keyboards import main_menu_keyboard, hsk_level_keyboard

db = Database()


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start"""
    user = update.effective_user
    db.add_user(user.id, user.username, user.first_name)

    welcome_text = f"""
🇨🇳 **Добро пожаловать, {user.first_name}!**

Я — бот для изучения китайского языка! 🐉

Вот что я умею:

📚 **Слово дня** — ежедневные новые иероглифы
🃏 **Карточки** — flashcards для запоминания
📝 **Квиз** — тесты на знание слов
📊 **Статистика** — отслеживай свой прогресс
🔊 **Произношение** — слушай как звучат слова
⏰ **Напоминания** — не забывай заниматься

Для начала выбери свой уровень HSK:
"""
    
    await update.message.reply_text(
        welcome_text,
        parse_mode='Markdown',
        reply_markup=hsk_level_keyboard()
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /help"""
    help_text = """
📖 **Справка по боту**

**Команды:**
/start — Начать сначала
/word — Слово дня
/cards — Карточки для повторения
/quiz — Пройти тест
/stats — Моя статистика
/help — Эта справка

**Уровни HSK:**
🌱 HSK 1 — Начальный
🌿 HSK 2 — Элементарный
🌳 HSK 3 — Средний
🎋 HSK 4 — Продвинутый средний
🎍 HSK 5 — Продвинутый
🏯 HSK 6 — Свободный

**Совет:** занимайтесь каждый день хотя бы 10 минут! 🎯
"""
    await update.message.reply_text(
        help_text,
        parse_mode='Markdown',
        reply_markup=main_menu_keyboard()
    )


async def handle_text_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка нажатий кнопок меню"""
    text = update.message.text
    user_id = update.effective_user.id
    
    db.update_last_active(user_id)

    if text == "📚 Слово дня":
        from handlers.daily_word import send_daily_word
        await send_daily_word(update, context)
    elif text == "🃏 Карточки":
        from handlers.flashcards import start_flashcards
        await start_flashcards(update, context)
    elif text == "📝 Квиз":
        from handlers.quiz import start_quiz_selection
        await start_quiz_selection(update, context)
    elif text == "📊 Статистика":
        from handlers.stats import show_stats
        await show_stats(update, context)
    elif text == "⚙️ Настройки":
        from handlers.settings import show_settings
        await show_settings(update, context)
    elif text == "⏰ Напоминания":
        from handlers.reminders import show_reminder_settings
        await show_reminder_settings(update, context)
    elif text == "📖 Мои слова":
        from handlers.stats import show_my_words
        await show_my_words(update, context)
    elif text == "ℹ️ Помощь":
        await help_command(update, context)