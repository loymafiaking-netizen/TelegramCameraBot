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
WEBSITE_URL = os.getenv("WEBSITE_URL")

DATABASE = "users.db"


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

    # Create a unique token for each user
    token = secrets.token_urlsafe(32)

    # Save Telegram account information
    save_user(user, token)

    # Create a personal website link
    personal_link = (
        f"{WEBSITE_URL.rstrip('/')}/?token={token}"
    )

    message = (
        f"سلام {user.first_name} عزیز!\n\n"
        "به ربات ما خوش آمدید.\n\n"
        "برای ورود به وب‌سایت و گرفتن عکس، "
        "روی لینک اختصاصی زیر کلیک کنید:\n\n"
        f"{personal_link}\n\n"
        "با فعال‌کردن دوربین و تأیید ارسال عکس، "
        "تصویر و اطلاعات حساب تلگرام شما برای مدیر ربات ارسال می‌شود."
    )

    await update.effective_message.reply_text(
        message,
        disable_web_page_preview=True
    )


create_database()

app = Application.builder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))

print("Bot is running...")

app.run_polling()
