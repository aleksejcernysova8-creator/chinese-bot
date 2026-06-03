# handlers/flashcards.py
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from database import Database
from data.words import get_words_up_to_level
from utils.keyboards import flashcard_keyboard, flashcard_answer_keyboard
from config import FLASHCARD_SESSION_SIZE

db = Database()


async def start_flashcards(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Начать сессию карточек"""
    user_id = update.effective_user.id
    user = db.get_user(user_id)
    
    if not user:
        db.add_user(user_id)
        user = db.get_user(user_id)

    review_words = db.get_words_for_review(user_id, limit=FLASHCARD_SESSION_SIZE)
    
    if len(review_words) < FLASHCARD_SESSION_SIZE:
        level = user['hsk_level']
        all_words = get_words_up_to_level(level)
        
        new_words = []
        for w in all_words:
            if not db.is_word_learned(user_id, w[0]):
                new_words.append({
                    'word': w[0],
                    'pinyin': w[1],
                    'translation': w[2],
                    'hsk_level': w[3],
                    'mastery_level': 0
                })
        
        random.shuffle(new_words)
        needed = FLASHCARD_SESSION_SIZE - len(review_words)
        review_words.extend(new_words[:needed])

    if not review_words:
        text = """
🎉 **Поздравляем!**

У вас нет слов для повторения!
Все слова текущего уровня изучены.

Попробуйте повысить уровень HSK!
"""
        if update.callback_query:
            await update.callback_query.message.reply_text(
                text, parse_mode='Markdown')
        else:
            await update.message.reply_text(text, parse_mode='Markdown')
        return

    random.shuffle(review_words)
    context.user_data['flashcard_session'] = review_words
    context.user_data['flashcard_index'] = 0
    context.user_data['flashcard_correct'] = 0
    context.user_data['flashcard_wrong'] = 0

    total = len(review_words)
    text = f"""
🃏 **Карточки для повторения**

📚 Слов в сессии: **{total}**

_Нажми кнопку чтобы начать!_
"""
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("▶️ Начать!", callback_data="next_card")]
    ])

    if update.callback_query:
        await update.callback_query.message.reply_text(
            text, parse_mode='Markdown', reply_markup=keyboard)
    else:
        await update.message.reply_text(
            text, parse_mode='Markdown', reply_markup=keyboard)


async def show_next_card(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать следующую карточку"""
    query = update.callback_query
    await query.answer()

    session = context.user_data.get('flashcard_session', [])
    index = context.user_data.get('flashcard_index', 0)

    if index >= len(session):
        await show_session_results(update, context)
        return

    card = session[index]
    total = len(session)
    mastery = card.get('mastery_level', 0)
    mastery_bar = get_mastery_bar(mastery)

    text = f"""
🃏 **Карточка {index + 1}/{total}**

━━━━━━━━━━━━━━━

**{card['word']}**

{mastery_bar}

━━━━━━━━━━━━━━━

_Знаете ли вы это слово?_
_Нажмите "Показать ответ" чтобы проверить_
"""
    
    try:
        await query.edit_message_text(
            text,
            parse_mode='Markdown',
            reply_markup=flashcard_keyboard(card['word'])
        )
    except Exception:
        await query.message.reply_text(
            text,
            parse_mode='Markdown',
            reply_markup=flashcard_keyboard(card['word'])
        )


async def flip_card(update: Update, context: ContextTypes.DEFAULT_TYPE, word: str):
    """Перевернуть карточку — показать ответ"""
    query = update.callback_query
    await query.answer()

    session = context.user_data.get('flashcard_session', [])
    index = context.user_data.get('flashcard_index', 0)
    
    if index >= len(session):
        return

    card = session[index]
    total = len(session)
    mastery_bar = get_mastery_bar(card.get('mastery_level', 0))

    text = f"""
🃏 **Карточка {index + 1}/{total}**

━━━━━━━━━━━━━━━

**{card['word']}**

📖 Пиньинь: **{card['pinyin']}**
🇷🇺 Перевод: **{card['translation']}**

{mastery_bar}

━━━━━━━━━━━━━━━

_Знали ли вы это слово?_
"""
    
    try:
        await query.edit_message_text(
            text,
            parse_mode='Markdown',
            reply_markup=flashcard_answer_keyboard(card['word'])
        )
    except Exception:
        await query.message.reply_text(
            text,
            parse_mode='Markdown',
            reply_markup=flashcard_answer_keyboard(card['word'])
        )


async def handle_card_answer(update: Update, context: ContextTypes.DEFAULT_TYPE,
                              word: str, knew: bool):
    """Обработка ответа на карточку"""
    query = update.callback_query
    user_id = query.from_user.id
    
    session = context.user_data.get('flashcard_session', [])
    index = context.user_data.get('flashcard_index', 0)

    if index < len(session):
        card = session[index]
        
        db.add_word_progress(
            user_id, card['word'], card['pinyin'],
            card['translation'], card.get('hsk_level', 1)
        )
        
        db.update_word_result(user_id, card['word'], knew)
        db.update_daily_stats(user_id, cards_reviewed=1)
        
        if knew:
            context.user_data['flashcard_correct'] = \
                context.user_data.get('flashcard_correct', 0) + 1
        else:
            context.user_data['flashcard_wrong'] = \
                context.user_data.get('flashcard_wrong', 0) + 1

    context.user_data['flashcard_index'] = index + 1
    
    emoji = "✅" if knew else "❌"
    await query.answer(f"{emoji} {'Отлично!' if knew else 'Ничего, повторим!'}")
    
    await show_next_card(update, context)


async def show_session_results(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Результаты сессии карточек"""
    query = update.callback_query
    
    correct = context.user_data.get('flashcard_correct', 0)
    wrong = context.user_data.get('flashcard_wrong', 0)
    total = correct + wrong

    percentage = (correct / total * 100) if total > 0 else 0

    if percentage >= 90:
        grade = "🏆 Превосходно!"
    elif percentage >= 70:
        grade = "👍 Хорошо!"
    elif percentage >= 50:
        grade = "📚 Неплохо!"
    else:
        grade = "💪 Нужно больше практики"

    text = f"""
🎉 **Сессия завершена!**

━━━━━━━━━━━━━━━

✅ Знал(а): **{correct}**
❌ Не знал(а): **{wrong}**
📈 Процент: **{percentage:.0f}%**

{grade}

━━━━━━━━━━━━━━━
"""
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 Ещё раз", callback_data="restart_cards")],
        [InlineKeyboardButton("🏠 В меню", callback_data="back_menu")],
    ])

    try:
        await query.edit_message_text(
            text, parse_mode='Markdown', reply_markup=keyboard)
    except Exception:
        await query.message.reply_text(
            text, parse_mode='Markdown', reply_markup=keyboard)


def get_mastery_bar(level: int) -> str:
    """Визуальная полоса мастерства"""
    filled = "🟩" * level
    empty = "⬜" * (5 - level)
    labels = ["Новое", "Узнаёте", "Помните", "Хорошо", "Отлично", "Мастер"]
    label = labels[min(level, 5)]
    return f"Мастерство: {filled}{empty} {label}"