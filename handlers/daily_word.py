# handlers/daily_word.py
import random
from telegram import Update
from telegram.ext import ContextTypes
from database import Database
from data.words import get_words_up_to_level
from utils.keyboards import daily_word_keyboard
from utils.audio import generate_audio, cleanup_audio

db = Database()


async def send_daily_word(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отправить слово дня"""
    user_id = update.effective_user.id
    user = db.get_user(user_id)
    
    if not user:
        db.add_user(user_id)
        user = db.get_user(user_id)

    level = user['hsk_level']
    words = get_words_up_to_level(level)
    
    today_words = db.get_today_daily_words(user_id)
    available_words = [w for w in words if w[0] not in today_words]
    
    if not available_words:
        available_words = words

    not_learned = [w for w in available_words if not db.is_word_learned(user_id, w[0])]
    
    if not_learned:
        word_data = random.choice(not_learned)
    else:
        word_data = random.choice(available_words)

    hanzi, pinyin, translation, hsk = word_data

    db.add_daily_word(user_id, hanzi)
    db.add_word_progress(user_id, hanzi, pinyin, translation, hsk)
    db.update_daily_stats(user_id, words_learned=1)

    mastery_emoji = get_mastery_emoji(user_id, hanzi)
    
    text = f"""
🇨🇳 **Слово дня**

━━━━━━━━━━━━━━━

  **{hanzi}**

  📖 Пиньинь: **{pinyin}**
  🇷🇺 Перевод: **{translation}**
  📊 Уровень: HSK {hsk}
  {mastery_emoji}

━━━━━━━━━━━━━━━

💡 _Попробуйте составить предложение с этим словом!_
"""

    if update.callback_query:
        await update.callback_query.message.reply_text(
            text,
            parse_mode='Markdown',
            reply_markup=daily_word_keyboard(hanzi)
        )
    else:
        await update.message.reply_text(
            text,
            parse_mode='Markdown',
            reply_markup=daily_word_keyboard(hanzi)
        )


async def send_word_audio(update: Update, context: ContextTypes.DEFAULT_TYPE, 
                          word: str):
    """Отправить аудио произношение"""
    query = update.callback_query
    await query.answer("🔊 Генерирую произношение...")
    
    audio_path = generate_audio(word)
    
    if audio_path:
        try:
            with open(audio_path, 'rb') as audio_file:
                await query.message.reply_voice(
                    voice=audio_file,
                    caption=f"🔊 Произношение: **{word}**",
                    parse_mode='Markdown'
                )
        finally:
            cleanup_audio(audio_path)
    else:
        await query.message.reply_text(
            "⚠️ Не удалось сгенерировать аудио."
        )


def get_mastery_emoji(user_id: int, word: str) -> str:
    """Эмодзи уровня мастерства"""
    conn = db.get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT mastery_level FROM word_progress WHERE user_id = ? AND word = ?",
        (user_id, word)
    )
    row = cursor.fetchone()
    conn.close()

    if not row:
        return "⬜ Новое слово"

    level = row['mastery_level']
    emojis = {
        0: "⬜ Новое",
        1: "🟨 Узнаёте",
        2: "🟧 Помните",
        3: "🟩 Хорошо",
        4: "🟦 Отлично",
        5: "⭐ Мастер"
    }
    return emojis.get(level, "⬜ Новое")