# handlers/quiz.py
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from database import Database
from data.words import get_words_up_to_level
from utils.keyboards import quiz_keyboard, quiz_type_keyboard
from config import QUIZ_SIZE

db = Database()


async def start_quiz_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Выбор типа квиза"""
    text = """
📝 **Выберите тип теста:**

🇨🇳→🇷🇺 — Угадай перевод по иероглифу
🇷🇺→🇨🇳 — Угадай иероглиф по переводу
📝 — Угадай иероглиф по пиньинь
🔀 — Все типы вперемешку
"""
    
    if update.callback_query:
        await update.callback_query.message.reply_text(
            text, parse_mode='Markdown', reply_markup=quiz_type_keyboard())
    else:
        await update.message.reply_text(
            text, parse_mode='Markdown', reply_markup=quiz_type_keyboard())


async def start_quiz(update: Update, context: ContextTypes.DEFAULT_TYPE,
                     quiz_type: str = "cn_ru"):
    """Начать квиз"""
    query = update.callback_query
    user_id = query.from_user.id
    user = db.get_user(user_id)
    
    if not user:
        db.add_user(user_id)
        user = db.get_user(user_id)

    level = user['hsk_level']
    words = get_words_up_to_level(level)

    if len(words) < 4:
        await query.message.reply_text(
            "⚠️ Недостаточно слов для квиза. Нужно минимум 4 слова.")
        return

    random.shuffle(words)
    quiz_words = words[:QUIZ_SIZE]
    
    questions = []
    for i, word_data in enumerate(quiz_words):
        hanzi, pinyin, translation, hsk = word_data
        
        wrong_words = [w for w in words if w[0] != hanzi]
        random.shuffle(wrong_words)
        wrong_options = wrong_words[:3]
        
        if quiz_type == "cn_ru":
            question = f"Что означает **{hanzi}** ({pinyin})?"
            correct_answer = translation
            options = [translation] + [w[2] for w in wrong_options]
        elif quiz_type == "ru_cn":
            question = f"Как по-китайски **«{translation}»**?"
            correct_answer = hanzi
            options = [hanzi] + [w[0] for w in wrong_options]
        elif quiz_type == "pinyin_cn":
            question = f"Какой иероглиф читается как **{pinyin}**?"
            correct_answer = hanzi
            options = [hanzi] + [w[0] for w in wrong_options]
        else:
            q_type = random.choice(["cn_ru", "ru_cn", "pinyin_cn"])
            if q_type == "cn_ru":
                question = f"Что означает **{hanzi}** ({pinyin})?"
                correct_answer = translation
                options = [translation] + [w[2] for w in wrong_options]
            elif q_type == "ru_cn":
                question = f"Как по-китайски **«{translation}»**?"
                correct_answer = hanzi
                options = [hanzi] + [w[0] for w in wrong_options]
            else:
                question = f"Какой иероглиф читается как **{pinyin}**?"
                correct_answer = hanzi
                options = [hanzi] + [w[0] for w in wrong_options]

        random.shuffle(options)
        correct_idx = options.index(correct_answer)
        
        questions.append({
            'question': question,
            'options': options,
            'correct_idx': correct_idx,
            'correct_answer': correct_answer,
            'word': hanzi,
            'pinyin': pinyin,
            'translation': translation,
        })

    context.user_data['quiz_questions'] = questions
    context.user_data['quiz_index'] = 0
    context.user_data['quiz_correct'] = 0
    context.user_data['quiz_wrong'] = 0

    await query.answer()
    await send_quiz_question(update, context)


async def send_quiz_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отправить вопрос квиза"""
    questions = context.user_data.get('quiz_questions', [])
    index = context.user_data.get('quiz_index', 0)
    
    if index >= len(questions):
        await show_quiz_results(update, context)
        return

    q = questions[index]
    total = len(questions)
    correct = context.user_data.get('quiz_correct', 0)
    wrong = context.user_data.get('quiz_wrong', 0)

    text = f"""
📝 **Вопрос {index + 1}/{total}**
✅ {correct}  ❌ {wrong}

━━━━━━━━━━━━━━━

{q['question']}

━━━━━━━━━━━━━━━
"""
    
    keyboard = quiz_keyboard(q['options'], q['correct_idx'], index)

    query = update.callback_query
    try:
        await query.edit_message_text(
            text, parse_mode='Markdown', reply_markup=keyboard)
    except Exception:
        await query.message.reply_text(
            text, parse_mode='Markdown', reply_markup=keyboard)


async def handle_quiz_answer(update: Update, context: ContextTypes.DEFAULT_TYPE,
                              question_num: int, selected: int, correct: int):
    """Обработка ответа на вопрос квиза"""
    query = update.callback_query
    user_id = query.from_user.id
    
    questions = context.user_data.get('quiz_questions', [])
    
    if question_num >= len(questions):
        await query.answer("Квиз уже завершён")
        return

    q = questions[question_num]
    is_correct = (selected == correct)

    db.add_word_progress(
        user_id, q['word'], q['pinyin'], q['translation'], 1)
    db.update_word_result(user_id, q['word'], is_correct)

    if is_correct:
        context.user_data['quiz_correct'] = \
            context.user_data.get('quiz_correct', 0) + 1
        await query.answer("✅ Правильно! 🎉")
    else:
        context.user_data['quiz_wrong'] = \
            context.user_data.get('quiz_wrong', 0) + 1
        correct_answer = q['correct_answer']
        await query.answer(f"❌ Неправильно! Ответ: {correct_answer}")

    context.user_data['quiz_index'] = question_num + 1
    await send_quiz_question(update, context)


async def handle_quiz_skip(update: Update, context: ContextTypes.DEFAULT_TYPE,
                            question_num: int):
    """Пропуск вопроса"""
    query = update.callback_query
    
    context.user_data['quiz_wrong'] = \
        context.user_data.get('quiz_wrong', 0) + 1
    context.user_data['quiz_index'] = question_num + 1
    
    await query.answer("⏩ Пропущено")
    await send_quiz_question(update, context)


async def show_quiz_results(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Результаты квиза"""
    query = update.callback_query
    user_id = query.from_user.id
    
    correct = context.user_data.get('quiz_correct', 0)
    wrong = context.user_data.get('quiz_wrong', 0)
    total = correct + wrong
    
    percentage = (correct / total * 100) if total > 0 else 0

    db.update_daily_stats(user_id, quiz_correct=correct, quiz_total=total)

    if percentage >= 90:
        grade_emoji = "🏆"
        grade_text = "Превосходно!"
    elif percentage >= 70:
        grade_emoji = "🥈"
        grade_text = "Хорошо!"
    elif percentage >= 50:
        grade_emoji = "🥉"
        grade_text = "Неплохо"
    else:
        grade_emoji = "📚"
        grade_text = "Нужно подучить"

    text = f"""
{grade_emoji} **Результаты квиза**

━━━━━━━━━━━━━━━

✅ Правильно: **{correct}**
❌ Неправильно: **{wrong}**
📊 Результат: **{percentage:.0f}%**

**{grade_text}**

━━━━━━━━━━━━━━━
"""

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 Ещё раз", callback_data="start_quiz")],
        [InlineKeyboardButton("🏠 В меню", callback_data="back_menu")],
    ])

    try:
        await query.edit_message_text(
            text, parse_mode='Markdown', reply_markup=keyboard)
    except Exception:
        await query.message.reply_text(
            text, parse_mode='Markdown', reply_markup=keyboard)