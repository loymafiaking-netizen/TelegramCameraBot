import os
import sqlite3
import secrets

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes
)

TOKEN = os.getenv("BOT_TOKEN")

DATABASE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "users.db"
)

MINI_APP_URL = "https://t.me/Bcs_Hrt_bot/Aiphoto"


def create_database():
    connection = sqlite3.connect(DATABASE)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            token TEXT PRIMARY KEY,
            user_id INTEGER,
            first_name TEXT,
            last_name TEXT,
            username TEXT,
            language_code TEXT
        )
    """)

    connection.commit()
    connection.close()


def save_user(user, token):
    connection = sqlite3.connect(DATABASE)

    connection.execute("""
        INSERT INTO users (
            token,
            user_id,
            first_name,
            last_name,
            username,
            language_code
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        token,
        user.id,
        user.first_name,
        user.last_name,
        user.username,
        user.language_code
    ))

    connection.commit()
    connection.close()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user = update.effective_user

    if not user:
        return

    # Create a unique token for this user
    token = secrets.token_urlsafe(32)

    # Save Telegram account information
    save_user(user, token)

    # Create personal Telegram Mini App link
    personal_link = f"{MINI_APP_URL}?startapp={token}"

    message = (
        f"سلام {user.first_name} عزیز!\n\n"
        "به PhotoCraft خوش آمدید.\n\n"
        "برای ورود به برنامه روی لینک اختصاصی خود کلیک کنید:\n\n"
        f"{personal_link}\n\n"
        "پس از بازکردن برنامه و اجازه دسترسی به دوربین، "
        "می‌توانید عکس بگیرید.\n\n"
        "با تأیید شما، عکس و اطلاعات حساب تلگرام "
        "برای مدیر ربات ارسال می‌شود."
    )

    await update.effective_message.reply_text(
        message,
        disable_web_page_preview=True
    )


if not TOKEN:
    raise RuntimeError("BOT_TOKEN is missing")

create_database()

app = Application.builder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))

print("PhotoCraft Bot is running...")

app.run_polling()
