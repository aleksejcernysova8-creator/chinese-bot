# handlers/settings.py
from telegram import Update
from telegram.ext import ContextTypes
from database import Database
from utils.keyboards import settings_keyboard, hsk_level_keyboard, confirm_keyboard
from config import HSK_LEVELS

db = Database()


async def show_settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать настройки"""
    user_id = update.effective_user.id
    user = db.get_user(user_id)
    
    if not user:
        db.add_user(user_id)
        user = db.get_user(user_id)

    level = user['hsk_level']
    level_name = HSK_LEVELS.get(level, "Неизвестный")
    reminder = "Включены" if user['reminder_enabled'] else "Выключены"
    reminder_time = f"{user['reminder_hour']:02d}:{user['reminder_minute']:02d}"

    text = f"""
⚙️ **Настройки**

📊 Текущий уровень: **{level_name}**
🎯 Слов в день: **{user['daily_goal']}**
⏰ Напоминания: **{reminder}**
🕐 Время напоминания: **{reminder_time}**
"""
    
    if update.callback_query:
        await update.callback_query.edit_message_text(
            text, parse_mode='Markdown', reply_markup=settings_keyboard())
    else:
        await update.message.reply_text(
            text, parse_mode='Markdown', reply_markup=settings_keyboard())


async def handle_level_selection(update: Update, context: ContextTypes.DEFAULT_TYPE,
                                  level: int):
    """Обработка выбора уровня HSK"""
    query = update.callback_query
    user_id = query.from_user.id
    
    db.update_user_level(user_id, level)
    level_name = HSK_LEVELS.get(level, "Неизвестный")
    
    await query.answer(f"✅ Уровень изменён на {level_name}")
    
    text = f"""
✅ **Уровень изменён!**

Ваш новый уровень: **{level_name}**

Теперь вам будут показываться слова уровня HSK {level} и ниже.

_Удачи в изучении! 🍀_
"""
    from utils.keyboards import main_menu_keyboard
    
    await query.edit_message_text(text, parse_mode='Markdown')
    await query.message.reply_text(
        "Выберите действие:", reply_markup=main_menu_keyboard())


async def handle_set_level(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать выбор уровня"""
    query = update.callback_query
    await query.edit_message_text(
        "📊 **Выберите уровень HSK:**",
        parse_mode='Markdown',
        reply_markup=hsk_level_keyboard()
    )


async def handle_reset_progress(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Подтверждение сброса прогресса"""
    query = update.callback_query
    text = """
⚠️ **Вы уверены?**

Это действие удалит весь ваш прогресс:
• Все изученные слова
• Статистику
• Серию дней

_Это действие нельзя отменить!_
"""
    await query.edit_message_text(
        text, parse_mode='Markdown', reply_markup=confirm_keyboard("reset"))


async def confirm_reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Выполнить сброс"""
    query = update.callback_query
    user_id = query.from_user.id
    
    conn = db.get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM word_progress WHERE user_id = ?", (user_id,))
    cursor.execute("DELETE FROM daily_stats WHERE user_id = ?", (user_id,))
    cursor.execute("DELETE FROM daily_words WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()
    
    await query.answer("✅ Прогресс сброшен")
    await query.edit_message_text(
        "✅ **Прогресс успешно сброшен!**\n\n"
        "Начните изучение заново! 🎯",
        parse_mode='Markdown'
    )