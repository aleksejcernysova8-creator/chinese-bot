# handlers/stats.py
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from database import Database
from data.words import get_words_up_to_level

db = Database()


async def show_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать статистику пользователя"""
    user_id = update.effective_user.id
    user = db.get_user(user_id)
    
    if not user:
        db.add_user(user_id)
        user = db.get_user(user_id)

    today_stats = db.get_today_stats(user_id)
    total_stats = db.get_total_stats(user_id)
    
    learned_count = db.get_learned_words_count(user_id)
    mastered_count = db.get_mastered_words_count(user_id)
    
    level = user['hsk_level']
    total_words_in_level = len(get_words_up_to_level(level))
    
    progress = (learned_count / total_words_in_level * 100) \
        if total_words_in_level > 0 else 0
    progress_bar = create_progress_bar(progress)
    
    streak = today_stats.get('streak_days', 0)
    streak_emoji = "🔥" * min(streak, 7) if streak > 0 else "💤"

    text = f"""
📊 **Ваша статистика**

━━━ 🎯 Сегодня ━━━
📚 Новых слов: **{today_stats.get('words_learned', 0)}**
🃏 Карточек: **{today_stats.get('cards_reviewed', 0)}**
📝 Квиз: **{today_stats.get('quiz_correct', 0)}/{today_stats.get('quiz_total', 0)}**

━━━ 📈 Всего ━━━
📚 Изучено слов: **{learned_count}**
⭐ Освоено (мастер): **{mastered_count}**
📅 Дней обучения: **{total_stats.get('total_days', 0)}**

━━━ 📊 Прогресс HSK {level} ━━━
{progress_bar}
**{learned_count}** / **{total_words_in_level}** слов ({progress:.0f}%)

━━━ 🔥 Серия ━━━
{streak_emoji}
**{streak}** дней подряд!
"""

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📖 Мои слова", callback_data="my_words")],
        [InlineKeyboardButton("🏠 В меню", callback_data="back_menu")],
    ])

    if update.callback_query:
        try:
            await update.callback_query.edit_message_text(
                text, parse_mode='Markdown', reply_markup=keyboard)
        except Exception:
            await update.callback_query.message.reply_text(
                text, parse_mode='Markdown', reply_markup=keyboard)
    else:
        await update.message.reply_text(
            text, parse_mode='Markdown', reply_markup=keyboard)


async def show_my_words(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать изученные слова"""
    user_id = update.effective_user.id
    learned = db.get_learned_words(user_id)

    if not learned:
        text = "📖 У вас пока нет изученных слов.\nНачните с раздела «Слово дня»! 📚"
        if update.callback_query:
            await update.callback_query.message.reply_text(text)
        else:
            await update.message.reply_text(text)
        return

    mastery_groups = {}
    for word in learned:
        m = word['mastery_level']
        mastery_groups.setdefault(m, []).append(word)

    text = f"📖 **Мои слова** ({len(learned)} всего)\n\n"

    mastery_labels = {
        0: "⬜ Новые",
        1: "🟨 Узнаёте",
        2: "🟧 Помните",
        3: "🟩 Хорошо знаете",
        4: "🟦 Отлично знаете",
        5: "⭐ Мастер"
    }

    for level in sorted(mastery_groups.keys(), reverse=True):
        words = mastery_groups[level]
        label = mastery_labels.get(level, "❓")
        text += f"\n**{label}** ({len(words)}):\n"
        
        for w in words[:10]:
            text += f"  {w['word']} ({w['pinyin']}) — {w['translation']}\n"
        
        if len(words) > 10:
            text += f"  _...и ещё {len(words) - 10} слов_\n"

    if update.callback_query:
        try:
            await update.callback_query.edit_message_text(
                text, parse_mode='Markdown')
        except Exception:
            for i in range(0, len(text), 4000):
                await update.callback_query.message.reply_text(
                    text[i:i+4000], parse_mode='Markdown')
    else:
        await update.message.reply_text(text, parse_mode='Markdown')


def create_progress_bar(percentage: float, length: int = 10) -> str:
    """Создать визуальный прогресс-бар"""
    filled = int(percentage / 100 * length)
    empty = length - filled
    bar = "🟩" * filled + "⬜" * empty
    return f"[{bar}]"