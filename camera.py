import os

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes
)

TOKEN = os.getenv("BOT_TOKEN")

WEBSITE_URL = os.getenv("WEBSITE_URL")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    message = (
        "سلام! به ربات ما خوش آمدید.\n\n"
        "برای ورود به وب‌سایت و گرفتن عکس، "
        "روی لینک زیر کلیک کنید:\n\n"
        f"{WEBSITE_URL}\n\n"
        "برای عکس‌برداری باید اجازه دسترسی "
        "به دوربین را بدهید و خودتان دکمه "
        "گرفتن عکس را فشار دهید."
    )

    await update.message.reply_text(
        message,
        disable_web_page_preview=True
    )


app = Application.builder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))

print("Bot is running...")

app.run_polling()