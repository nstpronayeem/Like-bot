import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters, CallbackQueryHandler
)
import requests

# --- কনফিগারেশন ---
BOT_TOKEN = "9297096215:AAHZtQYLW0rTeIGCqVVHL9ORQ7ZhTGsN1Is"
ADMIN_ID = 6761241655
SMM_API_URL = "https://your-smm-panel.com/api/v2"
SMM_API_KEY = "fx_live_9KDE5zODYy3kSvnApL4LFXiu8ukH1Wik"
PAYMENT_NUMBER = "01914048583"

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

user_data = {
    "balance": {},
    "orders": {},
    "daily_likes": {}
}

def get_user_balance(user_id):
    return user_data["balance"].get(user_id, 0.0)

def deduct_balance(user_id, amount):
    if user_data["balance"].get(user_id, 0.0) >= amount:
        user_data["balance"][user_id] -= amount
        return True
    return False

def call_smm_api(service_id, link, quantity):
    payload = {
        "key": SMM_API_KEY,
        "action": "add",
        "service": service_id,
        "link": link,
        "quantity": quantity
    }
    try:
        response = requests.post(SMM_API_URL, data=payload)
        return response.json()
    except Exception as e:
        logging.error(f"SMM API Error: {e}")
        return None

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    keyboard = [
        [InlineKeyboardButton("প্যাকেজ দেখুন", callback_data="packages")],
        [InlineKeyboardButton("আমার ব্যালেন্স", callback_data="balance")],
        [InlineKeyboardButton("বিকাশ/নগদ পেমেন্ট", callback_data="payment_info")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        f"স্বাগতম {user.first_name}! আমাদের লাইক সার্ভিসে আপনাকে স্বাগতম। নিচে আপনার প্রয়োজনীয় অপশন চাপুন।",
        reply_markup=reply_markup
    )

async def payment_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    text = (
        f"বিকাশ ও নগদ নম্বর: <b>{PAYMENT_NUMBER}</b>\n\n"
        "নিয়মাবলী:\n"
        "১. উপরে দেওয়া নম্বরে পেমেন্ট সম্পূর্ণ করুন।\n"
        "২. টাকা পাঠানোর পর ট্রানজিশন আইডি (TrxID) সহ অ্যাডমিনকে মেসেজ দিন।\n"
        "৩. অ্যাডমিন কনফার্ম করার পর আপনার ব্যালেন্সে টাকা যুক্ত হবে।"
    )
    await query.edit_message_text(text=text, parse_mode='HTML')

async def check_balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    balance = get_user_balance(user_id)
    await query.edit_message_text(text=f"আপনার বর্তমান ব্যালেন্স: {balance} টাকা")

async def show_packages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    keyboard = [
        [InlineKeyboardButton("১ দিন - ২২০ লাইক - ৮ টাকা", callback_data="pkg_1d")],
        [InlineKeyboardButton("৭ দিন - ১,৫৪০ লাইক - ৫৬ টাকা", callback_data="pkg_7d")],
        [InlineKeyboardButton("১৫ দিন - ৩,৩০০ লাইক - ১২০ টাকা", callback_data="pkg_15d")],
        [InlineKeyboardButton("৩০ দিন - ৬,৬০০ লাইক - ২৪০ টাকা", callback_data="pkg_30d")],
        [InlineKeyboardButton("৯০ দিন - ১৯,৮০০ লাইক - ৭২০ টাকা", callback_data="pkg_90d")],
        [InlineKeyboardButton("মেইন মেনু", callback_data="main_menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text="নিচের প্যাকেজগুলো থেকে আপনার পছন্দেরটি বেছে নিন:", reply_markup=reply_markup)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "main_menu":
        keyboard = [
            [InlineKeyboardButton("প্যাকেজ দেখুন", callback_data="packages")],
            [InlineKeyboardButton("আমার ব্যালেন্স", callback_data="balance")],
            [InlineKeyboardButton("বিকাশ/নগদ পেমেন্ট", callback_data="payment_info")]
        ]
        await query.edit_message_text(text="মূল মেনু:", reply_markup=InlineKeyboardMarkup(keyboard))
    elif data == "balance":
        await check_balance(update, context)
    elif data == "payment_info":
        await payment_info(update, context)
    elif data == "packages":
        await show_packages(update, context)
    elif data.startswith("pkg_"):
        price_map = {
            "pkg_1d": 8,
            "pkg_7d": 56,
            "pkg_15d": 120,
            "pkg_30d": 240,
            "pkg_90d": 720
        }
        price = price_map.get(data, 0)
        user_id = query.from_user.id

        if deduct_balance(user_id, price):
            context.user_data["selected_package"] = data
            await query.edit_message_text(text="পেমেন্ট সফল হয়েছে! দয়া করে আপনার ফ্রি ফায়ার প্রোফাইল বা পোস্টের লিংকটি পাঠান।")
            context.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, get_link))
        else:
            await query.edit_message_text(text="আপনার ব্যালেন্স অপর্যাপ্ত। দয়া করে আগে ব্যালেন্স রিচার্জ করুন।")

async def get_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    link = update.message.text
    pkg = context.user_data.get("selected_package")

    quantities = {
        "pkg_1d": 220,
        "pkg_7d": 1540,
        "pkg_15d": 3300,
        "pkg_30d": 6600,
        "pkg_90d": 19800
    }

    needed_qty = quantities.get(pkg, 220)

    api_res = call_smm_api(service_id=1, link=link, quantity=needed_qty)

    if api_res and "order" in api_res:
        await update.message.reply_text(f"আপনার অর্ডারটি সফলভাবে গ্রহণ করা হয়েছে! অর্ডার আইডি: {api_res['order']}")
    else:
        await update.message.reply_text("অর্ডার প্রসেস করতে সমস্যা হয়েছে। দয়া করে অ্যাডমিনের সাথে যোগাযোগ করুন।")

    context.application.remove_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, get_link))

async def approve_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("এই কমান্ডটি শুধুমাত্র অ্যাডমিনের জন্য।")
        return

    args = context.args
    if len(args) != 2:
        await update.message.reply_text("ব্যবহারবিধি: /approve <user_id> <amount>")
        return

    target_user_id = int(args[0])
    amount = float(args[1])

    user_data["balance"][target_user_id] = user_data["balance"].get(target_user_id, 0.0) + amount
    await update.message.reply_text(f"ব্যবহারকারী {target_user_id}-এর ব্যালেন্সে {amount} টাকা যুক্ত করা হয়েছে।")

def main():
    application = ApplicationBuilder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("approve", approve_payment))
    application.add_handler(CallbackQueryHandler(button_handler))

    application.run_polling()

if __name__ == '__main__':
    logging.info("বট চালু হচ্ছে...")
    main()
    import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters, CallbackQueryHandler
)
import requests

# --- কনফিগারেশন ---
BOT_TOKEN = "9297096215:AAHZtQYLW0rTeIGCqVVHL9ORQ7ZhTGsN1Is"
ADMIN_ID = 6761241655
SMM_API_URL = "https://your-smm-panel.com/api/v2"
SMM_API_KEY = "fx_live_9KDE5zODYy3kSvnApL4LFXiu8ukH1Wik"
PAYMENT_NUMBER = "01914048583"

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

user_data = {
    "balance": {},
    "orders": {},
    "daily_likes": {}
}

def get_user_balance(user_id):
    return user_data["balance"].get(user_id, 0.0)

def deduct_balance(user_id, amount):
    if user_data["balance"].get(user_id, 0.0) >= amount:
        user_data["balance"][user_id] -= amount
        return True
    return False

def call_smm_api(service_id, link, quantity):
    payload = {
        "key": SMM_API_KEY,
        "action": "add",
        "service": service_id,
        "link": link,
        "quantity": quantity
    }
    try:
        response = requests.post(SMM_API_URL, data=payload)
        return response.json()
    except Exception as e:
        logging.error(f"SMM API Error: {e}")
        return None

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    keyboard = [
        [InlineKeyboardButton("প্যাকেজ দেখুন", callback_data="packages")],
        [InlineKeyboardButton("আমার ব্যালেন্স", callback_data="balance")],
        [InlineKeyboardButton("বিকাশ/নগদ পেমেন্ট", callback_data="payment_info")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        f"স্বাগতম {user.first_name}! আমাদের লাইক সার্ভিসে আপনাকে স্বাগতম। নিচে আপনার প্রয়োজনীয় অপশন চাপুন।",
        reply_markup=reply_markup
    )

async def payment_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    text = (
        f"বিকাশ ও নগদ নম্বর: <b>{PAYMENT_NUMBER}</b>\n\n"
        "নিয়মাবলী:\n"
        "১. উপরে দেওয়া নম্বরে পেমেন্ট সম্পূর্ণ করুন।\n"
        "২. টাকা পাঠানোর পর ট্রানজিশন আইডি (TrxID) সহ অ্যাডমিনকে মেসেজ দিন।\n"
        "৩. অ্যাডমিন কনফার্ম করার পর আপনার ব্যালেন্সে টাকা যুক্ত হবে।"
    )
    await query.edit_message_text(text=text, parse_mode='HTML')

async def check_balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    balance = get_user_balance(user_id)
    await query.edit_message_text(text=f"আপনার বর্তমান ব্যালেন্স: {balance} টাকা")

async def show_packages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    keyboard = [
        [InlineKeyboardButton("১ দিন - ২২০ লাইক - ৮ টাকা", callback_data="pkg_1d")],
        [InlineKeyboardButton("৭ দিন - ১,৫৪০ লাইক - ৫৬ টাকা", callback_data="pkg_7d")],
        [InlineKeyboardButton("১৫ দিন - ৩,৩০০ লাইক - ১২০ টাকা", callback_data="pkg_15d")],
        [InlineKeyboardButton("৩০ দিন - ৬,৬০০ লাইক - ২৪০ টাকা", callback_data="pkg_30d")],
        [InlineKeyboardButton("৯০ দিন - ১৯,৮০০ লাইক - ৭২০ টাকা", callback_data="pkg_90d")],
        [InlineKeyboardButton("মেইন মেনু", callback_data="main_menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text="নিচের প্যাকেজগুলো থেকে আপনার পছন্দেরটি বেছে নিন:", reply_markup=reply_markup)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "main_menu":
        keyboard = [
            [InlineKeyboardButton("প্যাকেজ দেখুন", callback_data="packages")],
            [InlineKeyboardButton("আমার ব্যালেন্স", callback_data="balance")],
            [InlineKeyboardButton("বিকাশ/নগদ পেমেন্ট", callback_data="payment_info")]
        ]
        await query.edit_message_text(text="মূল মেনু:", reply_markup=InlineKeyboardMarkup(keyboard))
    elif data == "balance":
        await check_balance(update, context)
    elif data == "payment_info":
        await payment_info(update, context)
    elif data == "packages":
        await show_packages(update, context)
    elif data.startswith("pkg_"):
        price_map = {
            "pkg_1d": 8,
            "pkg_7d": 56,
            "pkg_15d": 120,
            "pkg_30d": 240,
            "pkg_90d": 720
        }
        price = price_map.get(data, 0)
        user_id = query.from_user.id

        if deduct_balance(user_id, price):
            context.user_data["selected_package"] = data
            await query.edit_message_text(text="পেমেন্ট সফল হয়েছে! দয়া করে আপনার ফ্রি ফায়ার প্রোফাইল বা পোস্টের লিংকটি পাঠান।")
            context.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, get_link))
        else:
            await query.edit_message_text(text="আপনার ব্যালেন্স অপর্যাপ্ত। দয়া করে আগে ব্যালেন্স রিচার্জ করুন।")

async def get_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    link = update.message.text
    pkg = context.user_data.get("selected_package")

    quantities = {
        "pkg_1d": 220,
        "pkg_7d": 1540,
        "pkg_15d": 3300,
        "pkg_30d": 6600,
        "pkg_90d": 19800
    }

    needed_qty = quantities.get(pkg, 220)

    api_res = call_smm_api(service_id=1, link=link, quantity=needed_qty)

    if api_res and "order" in api_res:
        await update.message.reply_text(f"আপনার অর্ডারটি সফলভাবে গ্রহণ করা হয়েছে! অর্ডার আইডি: {api_res['order']}")
    else:
        await update.message.reply_text("অর্ডার প্রসেস করতে সমস্যা হয়েছে। দয়া করে অ্যাডমিনের সাথে যোগাযোগ করুন।")

    context.application.remove_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, get_link))

async def approve_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("এই কমান্ডটি শুধুমাত্র অ্যাডমিনের জন্য।")
        return

    args = context.args
    if len(args) != 2:
        await update.message.reply_text("ব্যবহারবিধি: /approve <user_id> <amount>")
        return

    target_user_id = int(args[0])
    amount = float(args[1])

    user_data["balance"][target_user_id] = user_data["balance"].get(target_user_id, 0.0) + amount
    await update.message.reply_text(f"ব্যবহারকারী {target_user_id}-এর ব্যালেন্সে {amount} টাকা যুক্ত করা হয়েছে।")

def main():
    application = ApplicationBuilder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("approve", approve_payment))
    application.add_handler(CallbackQueryHandler(button_handler))

    application.run_polling()

if __name__ == '__main__':
    logging.info("বট চালু হচ্ছে...") 
    main()
