# handlers/reminders.py
import random
from telegram import Update
from telegram.ext import ContextTypes
from database import Database
from utils.keyboards import reminder_keyboard

db = Database()

MOTIVATIONAL_MESSAGES = [
    "🐉 Каждый иероглиф — шаг к мастерству!",
    "🏯 Великая стена начинается с одного камня!",
    "🎋 Бамбук растёт медленно, но достигает небес!",
    "🍵 Время для чашки чая и новых слов!",
    "📚 10 минут сейчас = 100 слов завтра!",
    "🔥 Не прерывай серию! Ты можешь!",
    "🌸 Путь в тысячу ли начинается с первого шага",
    "💪 Ты уже знаешь больше, чем вчера!",
    "🎯 Маленький шаг каждый день — большой результат!",
    "🌟 加油! (jiā yóu) — Вперёд!",
]


async def show_reminder_settings(update: Update, 
                                  context: ContextTypes.DEFAULT_TYPE):
    """Настройки напоминаний"""
    user_id = update.effective_user.id
    user = db.get_user(user_id)
    
    if not user:
        db.add_user(user_id)
        user = db.get_user(user_id)

    status = "✅ Включены" if user['reminder_enabled'] else "❌ Выключены"
    current_time = f"{user['reminder_hour']:02d}:{user['reminder_minute']:02d}"

    text = f"""
⏰ **Настройка напоминаний**

Статус: **{status}**
Текущее время: **{current_time}**

Выберите удобное время для ежедневного напоминания:
"""
    
    if update.callback_query:
        await update.callback_query.edit_message_text(
            text, parse_mode='Markdown', reply_markup=reminder_keyboard())
    else:
        await update.message.reply_text(
            text, parse_mode='Markdown', reply_markup=reminder_keyboard())


async def set_reminder(update: Update, context: ContextTypes.DEFAULT_TYPE,
                       hour: int, minute: int):
    """Установить напоминание"""
    query = update.callback_query
    user_id = query.from_user.id
    
    db.update_reminder(user_id, hour, minute, True)
    
    await query.answer(f"✅ Напоминание установлено на {hour:02d}:{minute:02d}")
    await query.edit_message_text(
        f"✅ **Напоминание установлено!**\n\n"
        f"Каждый день в **{hour:02d}:{minute:02d}** я буду "
        f"напоминать вам о занятиях! 🎯",
        parse_mode='Markdown'
    )


async def disable_reminder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Выключить напоминания"""
    query = update.callback_query
    user_id = query.from_user.id
    
    db.update_reminder(user_id, 9, 0, False)
    
    await query.answer("❌ Напоминания выключены")
    await query.edit_message_text(
        "❌ **Напоминания выключены**\n\n"
        "Вы можете включить их снова в любое время.",
        parse_mode='Markdown'
    )


async def send_reminders(context: ContextTypes.DEFAULT_TYPE):
    """Отправка напоминаний (вызывается по расписанию)"""
    from datetime import datetime
    
    now = datetime.now()
    current_hour = now.hour
    current_minute = now.minute
    
    users = db.get_users_with_reminders()
    
    for user in users:
        if (user['reminder_hour'] == current_hour and 
            abs(user['reminder_minute'] - current_minute) <= 1):
            
            today_stats = db.get_today_stats(user['user_id'])
            streak = today_stats.get('streak_days', 0)
            words_today = today_stats.get('words_learned', 0)
            
            motivation = random.choice(MOTIVATIONAL_MESSAGES)
            
            if words_today > 0:
                status = f"📚 Сегодня вы уже выучили **{words_today}** слов! Продолжайте!"
            else:
                status = "📚 Сегодня вы ещё не занимались. Самое время начать!"
            
            streak_text = ""
            if streak > 0:
                streak_text = f"\n🔥 Серия: **{streak}** дней подряд! Не прерывайте!"
            
            text = f"""
⏰ **Время учить китайский!**

{motivation}

{status}
{streak_text}

_Нажмите «Слово дня» чтобы начать!_ 📖
"""
            try:
                await context.bot.send_message(
                    chat_id=user['user_id'],
                    text=text,
                    parse_mode='Markdown'
                )
            except Exception as e:
                print(f"Ошибка отправки напоминания {user['user_id']}: {e}")