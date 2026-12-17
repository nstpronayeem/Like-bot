import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler,
    CallbackQueryHandler, filters,
)

# --- কনফিগারেশন ---
BOT_TOKEN = "9297096215:AAHZtQYLW0rTelGCqVVHL90RQ7ZHtGsN1Is"
ADMIN_ID = 6761241655
CHANNEL_USERNAME = "@nst_pro_nayeem"
PAYMENT_NUMBER = "01914048583"

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

user_data = {
    "balance": {},
    "lang": {},
    "waiting_add_balance": set(),
    "waiting_uid": {},
}
admin_history = []

PACKAGES = {
    "pkg_100": {"likes": 100, "price": 20},
    "pkg_220": {"likes": 220, "price": 40},
    "pkg_500": {"likes": 500, "price": 85},
}

def log_admin_action(text: str):
    admin_history.append(text)

def get_lang(user_id: int) -> str:
    return user_data["lang"].get(user_id, "bn")

def get_balance(user_id: int) -> float:
    return user_data["balance"].get(user_id, 0.0)

def add_balance(user_id: int, amount: float):
    user_data["balance"][user_id] = round(get_balance(user_id) + amount, 2)

def deduct_balance(user_id: int, amount: float) -> bool:
    current = get_balance(user_id)
    if current >= amount:
        user_data["balance"][user_id] = round(current - amount, 2)
        return True
    return False

async def is_channel_member(user_id: int, context: ContextTypes.DEFAULT_TYPE) -> bool:
    try:
        member = await context.bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=user_id)
        return member.status in ["member", "administrator", "creator"]
    except Exception:
        return False

def main_menu_markup(lang: str) -> InlineKeyboardMarkup:
    if lang == "en":
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("👤 Profile & Balance", callback_data="menu_profile")],
            [InlineKeyboardButton("👍 Like Packages", callback_data="menu_packages")],
            [InlineKeyboardButton("➕ Add Balance", callback_data="menu_add_bal")],
            [InlineKeyboardButton("🌐 Change Language", callback_data="change_lang")],
        ])
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("👤 প্রোফাইল ও ব্যালেন্স", callback_data="menu_profile")],
        [InlineKeyboardButton("👍 লাইক প্যাকেজ", callback_data="menu_packages")],
        [InlineKeyboardButton("➕ ব্যালেন্স অ্যাড", callback_data="menu_add_bal")],
        [InlineKeyboardButton("🌐 ভাষা পরিবর্তন", callback_data="change_lang")],
    ])

def packages_markup(lang: str) -> InlineKeyboardMarkup:
    rows = []
    for key, pkg in PACKAGES.items():
        label = (
            f"{pkg['likes']} Likes - ৳{pkg['price']}"
            if lang == "en"
            else f"{pkg['likes']} লাইক - ৳{pkg['price']}"
        )
        rows.append([InlineKeyboardButton(label, callback_data=f"buy_{key}")])
    back_text = "⬅️ Back to Menu" if lang == "en" else "⬅️ মূল মেনুতে ফিরুন"
    rows.append([InlineKeyboardButton(back_text, callback_data="back_menu")])
    return InlineKeyboardMarkup(rows)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not await is_channel_member(user.id, context):
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("📢 Join Channel", url="https://t.me/nst_pro_nayeem")],
            [InlineKeyboardButton("✅ Joined / Verify", callback_data="verify_join")],
        ])
        await update.message.reply_text(
            "বটটি ব্যবহার করতে আগে আমাদের চ্যানেলে জয়েন করুন, তারপর Verify বাটনে চাপ দিন:",
            reply_markup=markup,
        )
        return

    markup = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("English", callback_data="lang_en"),
            InlineKeyboardButton("বাংলা", callback_data="lang_bn"),
        ]
    ])
    await update.message.reply_text(
        "অনুগ্রহ করে আপনার ভাষা নির্বাচন করুন:\nPlease select your language:",
        reply_markup=markup,
    )

async def admin_log_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id != ADMIN_ID:
        return
    if not admin_history:
        await update.message.reply_text("এখনও কোনো অ্যাডমিন হিস্ট্রি নেই।")
        return
    recent = "\n".join(f"• {item}" for item in admin_history[-30:])
    await update.message.reply_text(f"📋 অ্যাডমিন হিস্ট্রি:\n\n{recent}")

async def add_user_bal_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # ব্যবহার: /addbal <user_id> <amount>
    if update.effective_user.id != ADMIN_ID:
        return
    try:
        target_id = int(context.args[0])
        amount = float(context.args[1])
        add_balance(target_id, amount)
        msg = f"ইউজার {target_id}-এর ব্যালেন্সে ৳{amount} যোগ করা হয়েছে।"
        log_admin_action(msg)
        await update.message.reply_text(msg)
    except Exception:
        await update.message.reply_text("ব্যবহার: /addbal <user_id> <amount>")

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    data = query.data

    if data == "verify_join":
        if await is_channel_member(user_id, context):
            markup = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("English", callback_data="lang_en"),
                    InlineKeyboardButton("বাংলা", callback_data="lang_bn"),
                ]
            ])
            await query.edit_message_text(
                "ভেরিফিকেশন সফল হয়েছে! ভাষা নির্বাচন করুন:\nVerified! Select your language:",
                reply_markup=markup,
            )
        else:
            await query.answer("আপনি এখনও চ্যানেলে জয়েন করেননি!", show_alert=True)
        return

    if data in ("lang_en", "lang_bn", "change_lang"):
        if data == "change_lang":
            markup = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("English", callback_data="lang_en"),
                    InlineKeyboardButton("বাংলা", callback_data="lang_bn"),
                ]
            ])
            await query.edit_message_text(
                "ভাষা নির্বাচন করুন / Select language:",
                reply_markup=markup,
            )
            return
        lang = "en" if data == "lang_en" else "bn"
        user_data["lang"][user_id] = lang
        text = "Main Menu:" if lang == "en" else "মূল মেনু:"
        await query.edit_message_text(text, reply_markup=main_menu_markup(lang))
        return

    lang = get_lang(user_id)

    if data == "back_menu":
        text = "Main Menu:" if lang == "en" else "মূল মেনু:"
        await query.edit_message_text(text, reply_markup=main_menu_markup(lang))

    elif data == "menu_profile":
        bal = get_balance(user_id)
        if lang == "en":
            text = f"👤 Profile\n🆔 ID: {user_id}\n💰 Balance: ৳{bal}"
            back_btn = "⬅️ Back to Menu"
        else:
            text = f"👤 প্রোফাইল\n🆔 আইডি: {user_id}\n💰 ব্যালেন্স: ৳{bal}"
            back_btn = "⬅️ মূল মেনুতে ফিরুন"
        await query.edit_message_text(
            text,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(back_btn, callback_data="back_menu")]]),
        )

    elif data == "menu_packages":
        text = "Select a Like Package:" if lang == "en" else "একটি লাইক প্যাকেজ নির্বাচন করুন:"
        await query.edit_message_text(text, reply_markup=packages_markup(lang))

    elif data.startswith("buy_"):
        pkg_key = data.replace("buy_", "")
        pkg = PACKAGES.get(pkg_key)
        if not pkg:
            return
        if not deduct_balance(user_id, pkg["price"]):
            alert_msg = "Insufficient balance!" if lang == "en" else "পর্যাপ্ত ব্যালেন্স নেই!"
            await query.answer(alert_msg, show_alert=True)
            return
        user_data["waiting_uid"][user_id] = pkg
        prompt = (
            f"Package selected ({pkg['likes']} Likes). Now send the target UID:"
            if lang == "en"
            else f"প্যাকেজ নির্বাচিত ({pkg['likes']} লাইক)। এবার টার্গেট UID পাঠান:"
        )
        await query.edit_message_text(prompt)

    elif data == "menu_add_bal":
        user_data["waiting_add_bal"].add(user_id)
        if lang == "en":
            text = (
                f"Send money to: {PAYMENT_NUMBER}\n"
                "Then send your TrxID or payment details here:"
            )
        else:
            text = (
                f"এই নম্বরে টাকা পাঠান: {PAYMENT_NUMBER}\n"
                "তারপর আপনার TrxID বা পেমেন্টের তথ্য এখানে পাঠান:"
            )
        await query.edit_message_text(text)

async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = user.id
    lang = get_lang(user_id)
    msg_text = update.message.text.strip()

    if user_id in user_data["waiting_add_bal"]:
        user_data["waiting_add_bal"].discard(user_id)
        log_msg = f"ব্যালেন্স রিকোয়েস্ট — ইউজার: {user_id} (@{user.username or 'N/A'}), তথ্য: {msg_text}"
        log_admin_action(log_msg)
        await context.bot.send_message(chat_id=ADMIN_ID, text=f"🔔 {log_msg}\nযোগ করতে: /addbal {user_id} <amount>")
        reply = (
            "Your payment info has been sent to admin."
            if lang == "en"
            else "আপনার পেমেন্টের তথ্য অ্যাডমিনের কাছে পাঠানো হয়েছে।"
        )
        await update.message.reply_text(reply)
        return

    if user_id in user_data["waiting_uid"]:
        pkg = user_data["waiting_uid"].pop(user_id)
        log_msg = f"অর্ডার — ইউজার: {user_id}, UID: {msg_text}, প্যাকেজ: {pkg['likes']} লাইক (৳{pkg['price']})"
        log_admin_action(log_msg)
        await context.bot.send_message(chat_id=ADMIN_ID, text=f"🛒 {log_msg}")
        reply = (
            f"Order received for UID {msg_text} ({pkg['likes']} Likes)!"
            if lang == "en"
            else f"UID {msg_text}-এর জন্য ({pkg['likes']} লাইক) অর্ডার গ্রহণ করা হয়েছে!"
        )
        await update.message.reply_text(reply, reply_markup=main_menu_markup(lang))

def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("adminlog", admin_log_cmd))
    app.add_handler(CommandHandler("addbal", add_user_bal_cmd))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))
    app.run_polling()

if __name__ == "__main__":
    main()
