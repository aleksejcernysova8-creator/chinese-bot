# bot.py
import logging
from telegram import Update
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, filters
)
from config import BOT_TOKEN
from database import Database
from handlers.start import start_command, help_command, handle_text_menu
from handlers.daily_word import send_daily_word, send_word_audio
from handlers.flashcards import (
    start_flashcards, show_next_card, flip_card, handle_card_answer
)
from handlers.quiz import (
    start_quiz_selection, start_quiz, handle_quiz_answer, handle_quiz_skip
)
from handlers.stats import show_stats, show_my_words
from handlers.settings import (
    show_settings, handle_level_selection, handle_set_level,
    handle_reset_progress, confirm_reset
)
from handlers.reminders import (
    show_reminder_settings, set_reminder, disable_reminder, send_reminders
)
from utils.keyboards import main_menu_keyboard

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

db = Database()


async def callback_handler(update: Update, context):
    """Единый обработчик всех callback'ов"""
    query = update.callback_query
    data = query.data
    user_id = query.from_user.id
    
    db.update_last_active(user_id)

    if data == "back_menu":
        await query.answer()
        await query.message.reply_text(
            "🏠 Главное меню",
            reply_markup=main_menu_keyboard()
        )
        return

    if data.startswith("level_"):
        level = int(data.split("_")[1])
        await handle_level_selection(update, context, level)
        return

    if data == "more_daily":
        await query.answer()
        await send_daily_word(update, context)
        return

    if data.startswith("learn_"):
        word = data[6:]
        db.add_word_progress(user_id, word, "", "", 1)
        await query.answer("✅ Добавлено в изученные!")
        return

    if data.startswith("audio_"):
        word = data[6:]
        await send_word_audio(update, context, word)
        return

    if data == "next_card":
        await show_next_card(update, context)
        return

    if data.startswith("flip_"):
        word = data[5:]
        await flip_card(update, context, word)
        return

    if data.startswith("know_"):
        word = data[5:]
        await handle_card_answer(update, context, word, True)
        return

    if data.startswith("dontknow_"):
        word = data[9:]
        await handle_card_answer(update, context, word, False)
        return

    if data == "restart_cards":
        await query.answer()
        await start_flashcards(update, context)
        return

    if data == "start_quiz":
        await start_quiz_selection(update, context)
        return

    if data.startswith("quiztype_"):
        quiz_type = data[9:]
        await start_quiz(update, context, quiz_type)
        return

    if data.startswith("quiz_skip_"):
        question_num = int(data.split("_")[2])
        await handle_quiz_skip(update, context, question_num)
        return

    if data.startswith("quiz_"):
        parts = data.split("_")
        if len(parts) == 4:
            _, question_num, selected, correct = parts
            await handle_quiz_answer(
                update, context,
                int(question_num), int(selected), int(correct)
            )
        return

    if data == "set_level":
        await handle_set_level(update, context)
        return

    if data == "set_reminder":
        await show_reminder_settings(update, context)
        return

    if data == "reset_progress":
        await handle_reset_progress(update, context)
        return

    if data == "confirm_reset":
        await confirm_reset(update, context)
        return

    if data == "cancel":
        await query.answer("Отменено")
        await query.edit_message_text("❌ Отменено")
        return

    if data.startswith("remind_"):
        if data == "remind_off":
            await disable_reminder(update, context)
            return
        
        parts = data.split("_")
        if len(parts) == 3:
            hour = int(parts[1])
            minute = int(parts[2])
            await set_reminder(update, context, hour, minute)
            return

    if data == "my_words":
        await show_my_words(update, context)
        return

    await query.answer("❓ Неизвестная команда")


def main():
    """Запуск бота"""
    print("🤖 Запускаю бота для изучения китайского языка...")
    
    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("word", 
        lambda u, c: send_daily_word(u, c)))
    application.add_handler(CommandHandler("cards", 
        lambda u, c: start_flashcards(u, c)))
    application.add_handler(CommandHandler("quiz", 
        lambda u, c: start_quiz_selection(u, c)))
    application.add_handler(CommandHandler("stats", 
        lambda u, c: show_stats(u, c)))

    application.add_handler(CallbackQueryHandler(callback_handler))

    application.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        handle_text_menu
    ))

    job_queue = application.job_queue
    if job_queue:
        job_queue.run_repeating(
            send_reminders,
            interval=60,
            first=10
        )
        print("⏰ Система напоминаний запущена")

    print("✅ Бот запущен! Нажмите Ctrl+C для остановки.")
    application.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()