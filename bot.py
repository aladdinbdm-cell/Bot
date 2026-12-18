import os
import logging
from flask import Flask, request
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    CallbackContext,
    filters,
)

# ─── Configuration ───
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
SECRET_ADMIN_CODE = "234234109"
MAX_STRIKES = 2

# In-memory storage (For persistent storage, connect to a JSON/Database file)
ADMINS = ["YOUR_TELEGRAM_ID_HERE"]  # Telegram User ID Integers
USER_STRIKES = {}
BLOCKED_USERS = set()
BOT_ENABLED = True
BROADCAST_MSG = ""
LINKS = {
    "gift": "https://example.com/gift",
    "help": "https://example.com/help",
    "admin": "https://example.com/admin",
}

# Webhook URL for Render
RENDER_URL = os.getenv("RENDER_EXTERNAL_URL", "https://your-app.onrender.com")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Mock Data for Slots (Info -> Link)
SLOTS_DATA = {
    "instagram": {
        "1": {"info": "IG Account Info 1", "link": "https://example.com/ig1"},
        "2": {"info": "IG Account Info 2", "link": "https://example.com/ig2"},
    },
    "facebook": {
        "1": {"info": "FB Account Info 1", "link": "https://example.com/fb1"},
    },
    # Add other categories as needed
}

tap_memory = {}

# ─── Keyboards ───


def get_main_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("❤️ সেল", callback_data="main_sell"),
            InlineKeyboardButton("💚 ক্রয়", callback_data="main_buy"),
        ],
        [
            InlineKeyboardButton("🩷 উপহার", callback_data="main_gift"),
            InlineKeyboardButton("❤️ সাহায্য", callback_data="main_help"),
        ],
        [
            InlineKeyboardButton("🩷 আমি নতুন", callback_data="main_newbie"),
            InlineKeyboardButton("💚 প্রয়োজনীয় অ্যাপস", callback_data="main_apps"),
        ],
        [InlineKeyboardButton("❤️ অ্যাডমিন প্যানেল", callback_data="main_admin")],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_sell_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("Instagram", callback_data="sell_cat_instagram"),
            InlineKeyboardButton("Facebook", callback_data="sell_cat_facebook"),
        ],
        [InlineKeyboardButton("⬅️ মূল মেনু", callback_data="main_menu")],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_buy_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("Buy VPN", callback_data="buy_cat_vpn"),
            InlineKeyboardButton("Buy Proxy", callback_data="buy_cat_proxy"),
        ],
        [InlineKeyboardButton("⬅️ মূল মেনু", callback_data="main_menu")],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_apps_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("Clone App", callback_data="app_cat_clone"),
            InlineKeyboardButton("Free VPN", callback_data="app_cat_vpn"),
        ],
        [InlineKeyboardButton("⬅️ মূল মেনু", callback_data="main_menu")],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_slots_keyboard(category):
    keyboard = []
    # Dynamic buttons based on SLOTS_DATA
    if category in SLOTS_DATA:
        for idx in SLOTS_DATA[category].keys():
            keyboard.append(
                [
                    InlineKeyboardButton(
                        f"স্লট {idx}", callback_data=f"slot_{category}_{idx}"
                    )
                ]
            )
    keyboard.append([InlineKeyboardButton("⬅️ পেছনে", callback_data="main_sell")])
    return InlineKeyboardMarkup(keyboard)


# ─── Handlers ───


async def start(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    if user_id in BLOCKED_USERS:
        await update.message.reply_text("🚫 আপনি এই বট থেকে ব্লকড।")
        return

    if BROADCAST_MSG:
        await update.message.reply_text(f"📢 ঘোষণা: {BROADCAST_MSG}")

    msg = (
        "স্বাগতম! নিচের মেনু থেকে আপনার অপশন বেছে নিন।"
        if BOT_ENABLED
        else "বট সাময়িকভাবে বন্ধ আছে।"
    )
    await update.message.reply_text(msg, reply_markup=get_main_keyboard())


async def button_handler(update: Update, context: CallbackContext):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    if user_id in BLOCKED_USERS:
        await query.edit_message_text("🚫 আপনি ব্লকড।")
        return

    data = query.data

    if data == "main_menu":
        await query.edit_message_text(
            "মূল মেনু:", reply_markup=get_main_keyboard()
        )
    elif data == "main_sell":
        await query.edit_message_text("সেল ক্যাটাগরি:", reply_markup=get_sell_keyboard())
    elif data == "main_buy":
        await query.edit_message_text("ক্রয় ক্যাটাগরি:", reply_markup=get_buy_keyboard())
    elif data == "main_gift":
        await query.edit_message_text(
            f"উপহার পেতে এখানে যান: {LINKS['gift']}",
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("🔙", callback_data="main_menu")]]
            ),
        )
    elif data == "main_help":
        await query.edit_message_text(
            f"সাহায্য: {LINKS['help']}",
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("🔙", callback_data="main_menu")]]
            ),
        )
    elif data == "main_newbie":
        await query.edit_message_text(
            "আমি নতুন ইউজারদের জন্য টিউটোরিয়াল...",
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("🔙", callback_data="main_menu")]]
            ),
        )
    elif data == "main_apps":
        await query.edit_message_text(
            "প্রয়োজনীয় অ্যাপস:", reply_markup=get_apps_keyboard()
        )
    elif data.startswith("sell_cat_"):
        cat = data.split("_")[2]
        await query.edit_message_text(
            f"{cat.upper()} স্লট নির্বাচন করুন:",
            reply_markup=get_slots_keyboard(cat),
        )
    elif data.startswith("slot_"):
        parts = data.split("_")
        cat = parts[1]
        idx = parts[2]
        key = f"{user_id}_{cat}_{idx}"

        # 2-tap logic: 1st tap = info, 2nd tap = link
        if tap_memory.get(key) != True:
            tap_memory[key] = True
            info_text = SLOTS_DATA[cat][idx]["info"]
            await query.edit_message_text(
                f"তথ্য: {info_text}\n\nসরাসরি লিংকে যেতে আবার চাপ দিন।",
                reply_markup=InlineKeyboardMarkup(
                    [[InlineKeyboardButton("লিংকে যান", callback_data=data)]]
                ),
            )
        else:
            tap_memory[key] = False
            link_url = SLOTS_DATA[cat][idx]["link"]
            await query.edit_message_text(
                f"লিংক: {link_url}",
                reply_markup=InlineKeyboardMarkup(
                    [[InlineKeyboardButton("🔙", callback_data="main_menu")]]
                ),
            )
    elif data == "main_admin":
        if user_id in ADMINS:
            await query.edit_message_text(
                "অ্যাডমিন প্যানেল সক্রিয়। কমান্ড ব্যবহার করুন: /admin_off, /broadcast <text>",
                reply_markup=InlineKeyboardMarkup(
                    [[InlineKeyboardButton("🔙", callback_data="main_menu")]]
                ),
            )
        else:
            await query.edit_message_text(
                "যাচাই করতে কোডটি মেসেজে লিখুন।"
            )


async def message_handler(update: Update, context: CallbackContext):
    text = update.message.text
    user_id = update.effective_user.id
    username = update.effective_user.username or "Unknown"

    if user_id in BLOCKED_USERS:
        return

    # Admin verification logic
    if text == SECRET_ADMIN_CODE:
        if len(ADMINS) < 2:
            ADMINS.append(user_id)
            await update.message.reply_text(
                f"✅ স্বাগতম অ্যাডমিন @{username}! আপনার স্লট সংরক্ষিত হয়েছে।"
            )
        else:
            await update.message.reply_text(
                "❌ ২ জন অ্যাডমিন অলরেডি যুক্ত আছেন।"
            )
        return

    # General message handling (Strikes logic)
    if user_id not in ADMINS:
        strikes = USER_STRIKES.get(user_id, 0) + 1
        USER_STRIKES[user_id] = strikes
        if strikes >= MAX_STRIKES:
            BLOCKED_USERS.add(user_id)
            await update.message.reply_text(
                "🚫 আপনি নিয়ম ভঙ্গের কারণে ব্লক হয়েছেন।"
            )
        else:
            await update.message.reply_text(
                f"সতর্কতা: {strikes}/{MAX_STRIKES} স্ট্রাইক।"
            )


async def admin_broadcast(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    if user_id not in ADMINS:
        return
    global BROADCAST_MSG
    BROADCAST_MSG = " ".join(context.args)
    await update.message.reply_text("📢 ঘোষণা আপডেট করা হয়েছে।")


# ─── Flask Webhook Route ───
@app.route("/webhook", methods=["POST"])
def webhook():
    return "OK"


# ─── Main Execution ───
if __name__ == "__main__":
    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(
        CommandHandler("broadcast", admin_broadcast, filters=filters.COMMAND)
    )
    application.add_handler(CallbackQueryHandler(button_handler))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler)
    )

    # For Local Testing (Polling)
    # application.run_polling()

    # For Render (Webhook)
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
