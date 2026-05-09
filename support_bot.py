"""
Zyvo Support Bot
================
Користувач надсилає звернення → адмін отримує в ЛС → може відповісти через бота.

Залежності:
    pip install python-telegram-bot==20.*

Налаштування:
    1. Створіть бота через @BotFather, скопіюйте токен.
    2. Дізнайтесь свій Telegram ID (наприклад через @userinfobot).
    3. Замініть BOT_TOKEN і ADMIN_ID нижче.
    4. Запустіть: python support_bot.py
"""

import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

# ─── Налаштування ────────────────────────────────────────────────────────────

BOT_TOKEN = "8698447049:AAHzImrAomSArHyq_BIy0AODCLDet4NGAYk"   # Токен від @BotFather
ADMIN_ID  = 7587315110              # Ваш числовий Telegram ID

# ─── Стани розмови ───────────────────────────────────────────────────────────

WAITING_MESSAGE = 1

# ─── Лічильник тікетів (у пам'яті; замініть на БД за потреби) ───────────────

ticket_counter = 0
# {ticket_id: {"user_id": ..., "username": ..., "text": ...}}
tickets: dict[int, dict] = {}

# ─── Логування ───────────────────────────────────────────────────────────────

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


# ─── Хендлери користувача ────────────────────────────────────────────────────

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Привітання та запит тексту звернення."""
    await update.message.reply_text(
        "👋 Вітаємо в підтримці Zyvo!\n\n"
        "Опишіть вашу проблему або запитання — і ми зв'яжемося з вами якнайшвидше.\n\n"
        "✍️ Напишіть повідомлення прямо зараз:"
    )
    return WAITING_MESSAGE


async def receive_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Отримати звернення, надіслати адміну, підтвердити користувачу."""
    global ticket_counter
    ticket_counter += 1
    ticket_id = ticket_counter

    user = update.effective_user
    text = update.message.text

    # Зберігаємо тікет
    tickets[ticket_id] = {
        "user_id": user.id,
        "username": user.username or user.full_name,
        "text": text,
    }

    # ── Повідомлення адміну ──
    username_display = f"@{user.username}" if user.username else user.full_name
    admin_text = (
        f"📩 <b>Нове звернення #{ticket_id}</b>\n\n"
        f"👤 Від: {username_display} (<code>{user.id}</code>)\n\n"
        f"💬 <b>Текст:</b>\n{text}"
    )
    reply_button = InlineKeyboardMarkup([
        [InlineKeyboardButton(f"↩️ Відповісти на #{ticket_id}", callback_data=f"reply:{ticket_id}")]
    ])
    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=admin_text,
        parse_mode="HTML",
        reply_markup=reply_button,
    )

    # ── Підтвердження користувачу ──
    await update.message.reply_text(
        f"✅ Ваше звернення прийнято!\n\n"
        f"🎫 <b>Номер тікету: #{ticket_id}</b>\n\n"
        f"Наша команда розгляне його та відповість вам тут. "
        f"Дякуємо за звернення! 🙏",
        parse_mode="HTML",
    )
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text("❌ Звернення скасовано. Якщо потрібна допомога — напишіть /start")
    return ConversationHandler.END


# ─── Хендлери адміна ─────────────────────────────────────────────────────────

async def reply_button_pressed(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Адмін натиснув 'Відповісти' — зберігаємо ticket_id і просимо текст."""
    query = update.callback_query
    await query.answer()

    if update.effective_user.id != ADMIN_ID:
        await query.answer("⛔ Тільки для адміна.", show_alert=True)
        return

    ticket_id = int(query.data.split(":")[1])
    context.user_data["replying_to"] = ticket_id

    await query.message.reply_text(
        f"✏️ Введіть відповідь на тікет <b>#{ticket_id}</b>:",
        parse_mode="HTML",
    )


async def admin_reply(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Надіслати відповідь адміна користувачу."""
    if update.effective_user.id != ADMIN_ID:
        return

    ticket_id = context.user_data.get("replying_to")
    if not ticket_id or ticket_id not in tickets:
        await update.message.reply_text("⚠️ Спочатку натисніть кнопку 'Відповісти' під тікетом.")
        return

    ticket = tickets[ticket_id]
    reply_text = update.message.text

    # Надсилаємо відповідь користувачу
    await context.bot.send_message(
        chat_id=ticket["user_id"],
        text=(
            f"💬 <b>Відповідь від підтримки Zyvo</b>\n\n"
            f"🎫 Тікет <b>#{ticket_id}</b>:\n\n"
            f"{reply_text}\n\n"
            f"Якщо є ще питання — надішліть /start"
        ),
        parse_mode="HTML",
    )

    await update.message.reply_text(f"✅ Відповідь на тікет #{ticket_id} надіслана!")
    context.user_data.pop("replying_to", None)


# ─── Запуск бота ─────────────────────────────────────────────────────────────

def main() -> None:
    app = Application.builder().token(BOT_TOKEN).build()

    # Розмова з користувачем
    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            WAITING_MESSAGE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_message)
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(conv)

    # Кнопка відповіді адміна
    app.add_handler(CallbackQueryHandler(reply_button_pressed, pattern=r"^reply:\d+$"))

    # Текстова відповідь адміна (поза ConversationHandler)
    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND & filters.User(ADMIN_ID),
            admin_reply,
        )
    )

    logger.info("Бот запущено. Натисніть Ctrl+C для зупинки.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
