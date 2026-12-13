
import os
import sqlite3
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters
)

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = 8510722085

# Karta ma'lumotlarini shu yerga o'zing kirit
CARD_NUMBER = 5614682107985097
CARD_NAME = "Surayyo Shomrodova"

PACKAGES = {
    100: 10990,
    200: 21990,
    300: 33990,
    400: 43990,
    500: 54990,
    1000: 109990,
    1500: 164990,
    2000: 219990,
    3000: 329990
}

db = sqlite3.connect("bot.db", check_same_thread=False)
db.execute("""CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    balance INTEGER DEFAULT 0
)""")
db.execute("""CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    amount INTEGER,
    gold INTEGER,
    status TEXT DEFAULT 'pending'
)""")
db.commit()


def money(n):
    return f"{n:,}".replace(",", " ") + " so'm"


def get_balance(uid):
    db.execute("INSERT OR IGNORE INTO users(user_id) VALUES(?)", (uid,))
    db.commit()
    return db.execute(
        "SELECT balance FROM users WHERE user_id=?", (uid,)
    ).fetchone()[0]


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("💎 Gold sotib olish", callback_data="buy")],
        [InlineKeyboardButton("💰 Balansni to'ldirish", callback_data="deposit")],
        [InlineKeyboardButton("👛 Balansim", callback_data="balance")]
    ]
    await update.message.reply_text(
        "🤍 ESEY DONAT BOT\n\nStandoff 2 Gold do'koniga xush kelibsiz!",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id

    if q.data == "buy":
        keyboard = [
            [InlineKeyboardButton(
                f"{g} Gold — {money(p)}",
                callback_data=f"gold:{g}"
            )]
            for g, p in PACKAGES.items()
        ]
        await q.message.reply_text(
            "💎 Gold paketini tanlang:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif q.data == "deposit":
        context.user_data["waiting_amount"] = True
        await q.message.reply_text(
            "💰 Balansga qancha so'm kiritmoqchisiz?\n"
            "Summani raqam bilan yuboring. Masalan: 50000"
        )

    elif q.data == "balance":
        balance = get_balance(uid)
        await q.message.reply_text(
            f"💰 Balansingiz: {money(balance)}"
        )

    elif q.data.startswith("gold:"):
        gold = int(q.data.split(":")[1])
        price = PACKAGES[gold]
        balance = get_balance(uid)

        if balance < price:
            await q.message.reply_text(
                f"Balansingiz yetarli emas.\n"
                f"Narxi: {money(price)}\n"
                f"Balansingiz: {money(balance)}\n\n"
                "Avval balansni to'ldiring."
            )
            return

        db.execute(
            "UPDATE users SET balance=balance-? WHERE user_id=?",
            (price, uid)
        )
        cur = db.execute(
            "INSERT INTO orders(user_id, amount, gold, status) "
            "VALUES(?,?,?,'paid')",
            (uid, price, gold)
        )
        order_id = cur.lastrowid
        db.commit()

        await q.message.reply_text(
            f"✅ Buyurtmangiz qabul qilindi!\n"
            f"Buyurtma: #{order_id}\n"
            f"Gold: {gold}\n"
            f"To'lov: {money(price)}\n\n"
            "Gold yetkazib berilishi uchun admin bilan bog'laning: "
            "@easy69uz"
        )
        await context.bot.send_message(
            ADMIN_ID,
            f"🛒 Yangi Gold buyurtmasi!\n"
            f"Buyurtma: #{order_id}\n"
            f"Mijoz ID: {uid}\nGold: {gold}\n"
            f"Narxi: {money(price)}"
        )


async def text_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get("waiting_amount"):
        return

    try:
        amount = int(update.message.text.replace(" ", ""))
        if amount < 1000:
            raise ValueError
    except ValueError:
        await update.message.reply_text(
            "❌ Summani to'g'ri kiriting. Eng kamida 1000 so'm."
        )
        return

    context.user_data["waiting_amount"] = False
    context.user_data["deposit_amount"] = amount

    await update.message.reply_text(
        f"💳 To'lov uchun karta:\n\n"
        f"Karta: {CARD_NUMBER}\n"
        f"Ega: {CARD_NAME}\n\n"
        f"To'lov summasi: {money(amount)}\n\n"
        "Pul o'tkazgach, chek rasmini shu yerga yuboring."
    )


async def receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    amount = context.user_data.get("deposit_amount")

    if not amount or not update.message.photo:
        return

    uid = update.effective_user.id
    cur = db.execute(
        "INSERT INTO orders(user_id, amount, gold, status) "
        "VALUES(?,?,0,'pending')",
        (uid, amount)
    )
    order_id = cur.lastrowid
    db.commit()

    context.user_data.pop("deposit_amount", None)

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Tasdiqlash", callback_data=f"approve:{order_id}"),
            InlineKeyboardButton("❌ Rad etish", callback_data=f"reject:{order_id}")
        ]
    ])

    await context.bot.send_photo(
        ADMIN_ID,
        photo=update.message.photo[-1].file_id,
        caption=(
            f"🧾 Yangi to'lov cheki\n"
            f"Buyurtma: #{order_id}\n"
            f"Mijoz ID: {uid}\n"
            f"Summa: {money(amount)}"
        ),
        reply_markup=keyboard
    )

    await update.message.reply_text(
        "✅ Chekingiz adminga yuborildi.\n"
        "Tekshirilgach, balansingiz to'ldiriladi."
    )


async def admin_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if q.from_user.id != ADMIN_ID:
        await q.answer("Siz admin emassiz!", show_alert=True)
        return

    await q.answer()
    action, order_id = q.data.split(":")
    order_id = int(order_id)

    order = db.execute(
        "SELECT user_id, amount, status FROM orders WHERE id=?",
        (order_id,)
    ).fetchone()

    if not order or order[2] != "pending":
        await q.message.reply_text("Bu buyurtma allaqachon ko'rib chiqilgan.")
        return

    uid, amount, status = order

    if action == "approve":
        db.execute(
            "UPDATE users SET balance=balance+? WHERE user_id=?",
            (amount, uid)
        )
        db.execute(
            "UPDATE orders SET status='approved' WHERE id=?",
            (order_id,)
        )
        db.commit()
        await context.bot.send_message(
            uid,
            f"✅ To'lov tasdiqlandi!\n"
            f"Balansingizga {money(amount)} qo'shildi."
        )
        await q.message.reply_text("✅ To'lov tasdiqlandi.")

    elif action == "reject":
        db.execute(
            "UPDATE orders SET status='rejected' WHERE id=?",
            (order_id,)
        )
        db.commit()
        await context.bot.send_message(
            uid,
            "❌ To'lov chekingiz rad etildi. "
            "Admin bilan bog'laning: @easy69uz"
        )
        await q.message.reply_text("❌ To'lov rad etildi.")


def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN topilmadi")

    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(
        admin_action, pattern=r"^(approve|reject):"
    ))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(
        filters.PHOTO, receipt
    ))
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND, text_message
    ))
    app.run_polling()


if __name__ == "__main__":
    main()
