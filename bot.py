
import os
from telegram import (
    Update,
    ReplyKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

keyboard = [
    ["🛒 Gold sotib olish"],
    ["💰 Balans", "📦 Buyurtmalar"],
    ["🎁 Promokod", "🆘 Yordam"],
]

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🔥 ESEY DONAT BOTGA XUSH KELIBSIZ!\n\n"
        "Standoff 2 Gold buyurtma botimiz.\n"
        "Kerakli bo‘limni tanlang 👇",
        reply_markup=ReplyKeyboardMarkup(
            keyboard, resize_keyboard=True
        )
    )

async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user = update.effective_user

    if text == "🛒 Gold sotib olish":
        context.user_data["ordering"] = True
        await update.message.reply_text(
            "🎮 Standoff 2 Gold buyurtmasi uchun:\n"
            "Gold miqdorini va o‘yin ID raqamingizni yuboring."
        )

    elif context.user_data.get("ordering"):
        context.user_data["ordering"] = False

        await update.message.reply_text(
            "✅ Buyurtmangiz qabul qilindi!\n"
            "Admin tez orada siz bilan bog‘lanadi."
        )

        if ADMIN_ID:
            await context.bot.send_message(
                chat_id=ADMIN_ID,
                text=(
                    f"🛒 Yangi buyurtma!\n"
                    f"Ism: {user.full_name}\n"
                    f"Username: @{user.username}\n"
                    f"Ma'lumot: {text}"
                )
            )

    elif text == "💰 Balans":
        await update.message.reply_text(
            "💰 Balansingiz: 0 so‘m"
        )

    elif text == "📦 Buyurtmalar":
        await update.message.reply_text(
            "📦 Buyurtmalaringiz hozircha yo‘q."
        )

    elif text == "🎁 Promokod":
        await update.message.reply_text(
            "🎁 Promokodingizni yuboring."
        )

    elif text == "🆘 Yordam":
        await update.message.reply_text(
            "🆘 Yordam uchun admin bilan bog‘laning."
        )

    else:
        await update.message.reply_text(
            "Menyudan kerakli bo‘limni tanlang 😊"
        )

def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN sozlanmagan!")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler)
    )

    print("ESEY BOT ISHLAMOQDA!")
    app.run_polling()

if __name__ == "__main__":
    main()
