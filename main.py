import os
import asyncio
import nest_asyncio
nest_asyncio.apply()

from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import SessionPasswordNeededError
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    CallbackQueryHandler,
    filters
)

# --- متغيرات البيئة ---
BOT_TOKEN = os.environ.get("BOT_TOKEN")
api_id = int(os.environ.get("API_ID"))
api_hash = os.environ.get("API_HASH")

client = None
waiting_for = None
SESSION_TEXT = None

# --- أوامر البوت ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🤖 جاهز\n\n/login — لتسجيل الدخول واستخراج السيشن")

async def login(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global waiting_for
    waiting_for = "phone"
    await update.message.reply_text("📱 أرسل رقمك بصيغة دولية\nمثال: +9647xxxxxxx")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global client, waiting_for, SESSION_TEXT
    text = update.message.text.strip()

    if waiting_for == "phone":
        client = TelegramClient(StringSession(), api_id, api_hash)
        await client.connect()
        await client.send_code_request(text)
        context.user_data["phone"] = text
        waiting_for = "code"
        await update.message.reply_text("🔐 أرسل كود التحقق")
        return

    if waiting_for == "code":
        try:
            await client.sign_in(phone=context.user_data["phone"], code=text)
        except SessionPasswordNeededError:
            waiting_for = "password"
            await update.message.reply_text("🔒 الحساب مفعل عليه 2FA\nأرسل كلمة المرور")
            return
        SESSION_TEXT = client.session.save()
        waiting_for = None
        await send_session(update)
        return

    if waiting_for == "password":
        try:
            await client.sign_in(password=text)
            SESSION_TEXT = client.session.save()
            waiting_for = None
            await send_session(update)
            return
        except Exception as e:
            await update.message.reply_text(f"❌ كلمة المرور غير صحيحة\n{e}")
            return

async def send_session(update: Update):
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📋 انسخ السيشن", callback_data="copy_session")]
    ])
    await update.message.reply_text(
        f"✅ تم تسجيل الدخول\n\nSESSION STRING:\n`{SESSION_TEXT}`",
        parse_mode="Markdown",
        reply_markup=keyboard
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "copy_session" and SESSION_TEXT:
        await query.message.reply_text(
            f"📌 SESSION STRING:\n`{SESSION_TEXT}`",
            parse_mode="Markdown"
        )

# --- تشغيل البوت ---
async def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("login", login))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(CallbackQueryHandler(button_handler))
    await app.run_polling()

asyncio.get_event_loop().run_until_complete(main())
