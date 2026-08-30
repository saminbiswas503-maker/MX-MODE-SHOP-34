import json
import os
import logging
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)
from flask import Flask
from threading import Thread

# Logging setup
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# CONFIGURATION
TOKEN = "8862112126:AAEt4UwQxQrmT0p5mt13jOCWJ_EO9vq8ee8"  # Bot Token
ADMIN_USER_ID = 8190985930     # Admin ID
PHONEPE_UPI_ID = "8391067251-2@ibl" # PhonePe UPI ID

# Links and Usernames
HOW_TO_USE_LINK = "https://t.me/mxmode007/60"
SUPPORT_USERNAME = "mxsaminmode"

# JSON File Paths
USERS_FILE = "users.json"
BALANCES_FILE = "balances.json"
PANELS_FILE = "panels.json"
PENDING_PAYMENTS_FILE = "pending_payments.json"
CUSTOM_PANELS_FILE = "custom_panels.json"
USER_KEYS_FILE = "user_keys.json"

def load_json(filename):
    if os.path.exists(filename):
        try:
            with open(filename, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_json(filename, data):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

user_balances = load_json(BALANCES_FILE)
user_panels = load_json(PANELS_FILE)
registered_users = load_json(USERS_FILE)
pending_payments = load_json(PENDING_PAYMENTS_FILE)
custom_panels = load_json(CUSTOM_PANELS_FILE)
user_keys = load_json(USER_KEYS_FILE)

# Flask Web Server Setup (Render & UptimeRobot Fix)
app = Flask('')

@app.route('/')
def home():
    return "MX MODE SHOP Bot is running live!"

def run_http():
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    user_id_str = str(user.id)

    if user_id_str not in registered_users:
        registered_users[user_id_str] = {
            "name": user.full_name,
            "username": user.username if user.username else "N/A"
        }
        save_json(USERS_FILE, registered_users)

    current_balance = user_balances.get(user_id_str, 0.00)

    welcome_text = (
        f"🛒 **WELCOME MX MODE SHOP ** — 🛒\n\n"
        f"✅ Hello, {user.first_name}!\n"
        f"📦 Genuine, limited-stock digital products. Instant delivery.\n\n"
        f"🌐 Wide product catalog\n"
        f"⚡ Instant delivery on payment\n"
        f"💳 Multiple payment gateways\n"
        f"⭐ 24/7 admin support\n\n"
        f"💰 **Balance: ₹{current_balance}**\n\n"
        f"_Tap any button below to begin:_"
    )

    keyboard = [
        [InlineKeyboardButton("🛒 Shop Now", callback_data="shop_now")],
        [
            InlineKeyboardButton("👤 Profile", callback_data="profile"),
            InlineKeyboardButton("➕ Add Balance", callback_data="add_balance"),
        ],
        [
            InlineKeyboardButton("🔑 My Keys", callback_data="my_keys"),
            InlineKeyboardButton("☑️ How to use", url=HOW_TO_USE_LINK),
        ],
        [
            InlineKeyboardButton("❓ Support", url=f"https://t.me/{SUPPORT_USERNAME}"),
        ],
    ]

    if user.id == ADMIN_USER_ID:
        keyboard.append([InlineKeyboardButton("📂 Admin Control Panel", callback_data="admin_panel")])

    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        query = update.callback_query
        await query.answer()
        try:
            await query.edit_message_text(
                text=welcome_text,
                reply_markup=reply_markup,
                parse_mode="Markdown",
            )
        except Exception:
            await query.message.reply_text(
                text=welcome_text,
                reply_markup=reply_markup,
                parse_mode="Markdown",
            )
    else:
        await update.message.reply_text(
            text=welcome_text,
            reply_markup=reply_markup,
            parse_mode="Markdown",
        )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    data = query.data
    user = update.effective_user
    user_id_str = str(user.id)

    if data == "shop_now":
        text = "🍎 **SELECT PANEL FOLDER** ✨\n\nSelect a panel folder below to view its details:"
        keyboard = []
        
        if custom_panels:
            for p_name in custom_panels.keys():
                keyboard.append([InlineKeyboardButton(f"📁 {p_name}", callback_data=f"folder_{p_name}")])
        else:
            keyboard.append([InlineKeyboardButton("📭 No Panels Available", callback_data="shop_now")])

        keyboard.append([InlineKeyboardButton("❌ Back to Menu", callback_data="back_to_menu")])
        await query.edit_message_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

    elif data.startswith("folder_"):
        folder_name = data.replace("folder_", "")
        if folder_name in custom_panels:
            items = custom_panels[folder_name]
            text = f"📂 **PANEL FOLDER: {folder_name}**\n\nSelect a plan below:"
            keyboard = []
            for idx, item in enumerate(items):
                btn_label = f"🌿 {item['time']} — ₹{item['price']}"
                keyboard.append([InlineKeyboardButton(btn_label, callback_data=f"item_{folder_name}_{idx}")])
            keyboard.append([InlineKeyboardButton("❌ Back", callback_data="shop_now")])
            await query.edit_message_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
        else:
            await query.answer("Folder not found!", show_alert=True)

    elif data.startswith("item_"):
        parts = data.split("_")
        folder_name = parts[1]
        idx = int(parts[2])
        if folder_name in custom_panels and len(custom_panels[folder_name]) > idx:
            item = custom_panels[folder_name][idx]
            text = (
                f"🌿 **{folder_name}** 🌿\n\n"
                f"⏳ **Duration:** {item['time']}\n"
                f"💵 **Price:** ₹{item['price']}\n"
                f"📝 **Details:** {item['details']}\n\n"
                f"✅ Stock Available!"
            )
            keyboard = [
                [InlineKeyboardButton("🛒 Buy Now", callback_data=f"buy_{folder_name}_{idx}")],
                [InlineKeyboardButton("❌ Back", callback_data=f"folder_{folder_name}")]
            ]
            await query.edit_message_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

    elif data.startswith("buy_"):
        parts = data.split("_")
        folder_name = parts[1]
        idx = int(parts[2])
        item = custom_panels[folder_name][idx]
        price = float(item['price'])
        current_bal = user_balances.get(user_id_str, 0.00)

        if current_bal >= price:
            user_balances[user_id_str] = current_bal - price
            save_json(BALANCES_FILE, user_balances)

            if user_id_str not in user_keys:
                user_keys[user_id_str] = []
            
            user_keys[user_id_str].append({
                "name": folder_name,
                "time": item['time'],
                "price": item['price'],
                "details": item['details']
            })
            save_json(USER_KEYS_FILE, user_keys)

            await query.edit_message_text(
                text="🎉 **Purchase Successful!**\n\nYour panel details have been delivered successfully. Check 'My Keys' section.",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Menu", callback_data="back_to_menu")]]),
                parse_mode="Markdown"
            )
        else:
            await query.edit_message_text(
                text="❌ **Insufficient Balance!**\n\nPlease add balance to your account using 'Add Balance' option.",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("➕ Add Balance", callback_data="add_balance"), InlineKeyboardButton("🔙 Back", callback_data="back_to_menu")]]),
                parse_mode="Markdown"
            )

    elif data == "my_keys":
        keys_list = user_keys.get(user_id_str, [])
        if keys_list:
            text = "🔑 **YOUR PURCHASED KEYS & PANELS** 🔑\n\n"
            for i, k_info in enumerate(keys_list, 1):
                text += (
                    f"--- Item #{i} ---\n"
                    f"📦 **Panel:** {k_info['name']}\n"
                    f"⏳ **Duration:** {k_info['time']}\n"
                    f"💵 **Price:** ₹{k_info['price']}\n"
                    f"📝 **Details/Key:** `{k_info['details']}`\n\n"
                )
        else:
            text = "🔑 **YOUR PURCHASED KEYS & PANELS** 🔑\n\n📭 You don't have any keys or panels yet. Buy from 'Shop Now'."

        keyboard = [[InlineKeyboardButton("❌ Back", callback_data="back_to_menu")]]
        await query.edit_message_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

    elif data == "profile":
        panel_info = user_panels.get(user_id_str)
        if panel_info:
            p_text = (
                f"📦 **Panel Name:** {panel_info['name']}\n"
                f"⏳ **Duration:** {panel_info['time']}\n"
                f"💵 **Price:** ₹{panel_info['price']}\n"
                f"📝 **Details:** {panel_info['details']}"
            )
        else:
            p_text = "No Panel Assigned"

        current_balance = user_balances.get(user_id_str, 0.00)
        text = (
            f"👤 **YOUR PROFILE**\n\n"
            f"• Name: {user.full_name}\n"
            f"• User ID: `{user.id}`\n"
            f"• Username: @{user.username if user.username else 'N/A'}\n"
            f"• Balance: ₹{current_balance}\n\n"
            f"🛠 **Active Panel Details:**\n{p_text}"
        )
        keyboard = [[InlineKeyboardButton("❌ Back", callback_data="back_to_menu")]]
        await query.edit_message_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

    elif data == "add_balance":
        context.user_data[user_id_str] = {"amount": "0"}
        text = (
            "🟢 **ADD BALANCE — ENTER AMOUNT**\n\n"
            "🟢 **Amount: ₹0**\n\n"
            "⚡ Instant Auto-Credit\n"
            "🔒 100% Secure UPI Payment\n"
            "⏱ Verified in Seconds\n\n"
            "⭐ Use the keypad below to enter amount (1 to 5000):"
        )
        keyboard = [
            [InlineKeyboardButton("1", callback_data="num_1"), InlineKeyboardButton("2", callback_data="num_2"), InlineKeyboardButton("3", callback_data="num_3")],
            [InlineKeyboardButton("4", callback_data="num_4"), InlineKeyboardButton("5", callback_data="num_5"), InlineKeyboardButton("6", callback_data="num_6")],
            [InlineKeyboardButton("7", callback_data="num_7"), InlineKeyboardButton("8", callback_data="num_8"), InlineKeyboardButton("9", callback_data="num_9")],
            [InlineKeyboardButton("🧹 Clear", callback_data="num_clear"), InlineKeyboardButton("0", callback_data="num_0"), InlineKeyboardButton("✅ Confirm", callback_data="num_confirm")],
            [InlineKeyboardButton("❌ Back", callback_data="back_to_menu")],
        ]
        await query.edit_message_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

    elif data.startswith("num_"):
        action = data.split("_")[1]
        if user_id_str not in context.user_data:
            context.user_data[user_id_str] = {"amount": "0"}
        
        current_amt = context.user_data[user_id_str]["amount"]

        if action == "clear":
            context.user_data[user_id_str]["amount"] = "0"
        elif action == "confirm":
            amt_val = float(context.user_data[user_id_str]["amount"])
            if not (1 <= amt_val <= 5000):
                await query.answer("Amount must be between ₹1 and ₹5000!", show_alert=True)
                return
            
            pay_url = f"upi://pay?pa={PHONEPE_UPI_ID}&pn=L-ZERD%20Store&am={amt_val}&cu=INR"
            qr_image_url = f"https://api.qrserver.com/v1/create-qr-code/?size=250x250&data={pay_url}"

            msg = (
                f"⚡ **PHONEPE BUSINESS AUTO QR GENERATED** ⚡\n\n"
                f"💰 Amount: ₹{amt_val}\n"
                f"Scan the QR code or click below to pay, then click 'Paid':\n\n"
                f"[Click Here to Pay via UPI]({pay_url})"
            )
            keyboard = [
                [InlineKeyboardButton("✅ Paid / Payment Done", callback_data=f"ask_utr_{amt_val}")],
                [InlineKeyboardButton("❌ Cancel", callback_data="back_to_menu")],
            ]
            await query.message.reply_photo(
                photo=qr_image_url, caption=msg, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown"
            )
            return
        else:
            if current_amt == "0":
                context.user_data[user_id_str]["amount"] = action
            else:
                new_str = current_amt + action
                if int(new_str) <= 5000:
                    context.user_data[user_id_str]["amount"] = new_str
                else:
                    await query.answer("Maximum limit is ₹5000!", show_alert=True)
                    return

        updated_amt = context.user_data[user_id_str]["amount"]
        text = (
            f"🟢 **ADD BALANCE — ENTER AMOUNT**\n\n"
            f"🟢 **Amount: ₹{updated_amt}**\n\n"
            f"⚡ Instant Auto-Credit\n"
            f"🔒 100% Secure UPI Payment\n"
            f"⏱ Verified in Seconds\n\n"
            f"⭐ Use the keypad below to enter amount (1 to 5000):"
        )
        keyboard = [
            [InlineKeyboardButton("1", callback_data="num_1"), InlineKeyboardButton("2", callback_data="num_2"), InlineKeyboardButton("3", callback_data="num_3")],
            [InlineKeyboardButton("4", callback_data="num_4"), InlineKeyboardButton("5", callback_data="num_5"), InlineKeyboardButton("6", callback_data="num_6")],
            [InlineKeyboardButton("7", callback_data="num_7"), InlineKeyboardButton("8", callback_data="num_8"), InlineKeyboardButton("9", callback_data="num_9")],
            [InlineKeyboardButton("🧹 Clear", callback_data="num_clear"), InlineKeyboardButton("0", callback_data="num_0"), InlineKeyboardButton("✅ Confirm", callback_data="num_confirm")],
            [InlineKeyboardButton("❌ Back", callback_data="back_to_menu")],
        ]
        try:
            await query.edit_message_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
        except Exception:
            pass

    elif data.startswith("ask_utr_"):
        amount = data.split("_")[2]
        context.user_data[f"waiting_utr_{user_id_str}"] = amount
        
        text = (
            f"📝 **ENTER UTR / TRANSACTION ID**\n\n"
            f"💰 Amount: ₹{amount}\n\n"
            f"Please reply to this message with your 12-digit UTR ID / Transaction Reference Number:"
        )
        keyboard = [[InlineKeyboardButton("❌ Cancel", callback_data="back_to_menu")]]
        
        await query.message.reply_text(
            text=text, 
            reply_markup=InlineKeyboardMarkup(keyboard), 
            parse_mode="Markdown"
        )
        try:
            await query.message.delete()
        except Exception:
            pass

    elif data == "admin_panel":
        if user.id != ADMIN_USER_ID:
            await query.answer("Access Denied!", show_alert=True)
            return
        text = (
            "📂 **ADMIN CONTROL PANEL FOLDER**\n\n"
            "Select a management folder below:"
        )
        keyboard = [
            [InlineKeyboardButton("⏳ Pending Payments", callback_data="view_pending_payments")],
            [InlineKeyboardButton("📢 Broadcast Message", callback_data="admin_broadcast")],
            [InlineKeyboardButton("📦 Manage Panels (Commands)", callback_data="admin_help")],
            [InlineKeyboardButton("❌ Back to Menu", callback_data="back_to_menu")],
        ]
        await query.edit_message_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

    elif data == "admin_broadcast":
        if user.id != ADMIN_USER_ID:
            return
        context.user_data[f"waiting_broadcast_{user_id_str}"] = True
        text = (
            "📢 **BROADCAST MESSAGE**\n\n"
            "Please send the message (text, photo, or caption) that you want to broadcast to all registered users:"
        )
        keyboard = [[InlineKeyboardButton("🔙 Back", callback_data="admin_panel")]]
        await query.edit_message_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

    elif data == "admin_help":
        if user.id != ADMIN_USER_ID:
            return
        text = (
            "🛠 **PANEL MANAGEMENT COMMANDS**\n\n"
            "• Add Panel to Folder:\n`/addpanel <panel_name> | <time> | <price> | <details>`\n\n"
            "• Assign Panel to User Profile:\n`/assignpanel <user_id> | <name> | <time> | <price> | <details>`\n\n"
            "• Remove Panel Folder:\n`/removefolder <panel_name>`"
        )
        keyboard = [[InlineKeyboardButton("🔙 Back", callback_data="admin_panel")]]
        await query.edit_message_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

    elif data == "view_pending_payments":
        if user.id != ADMIN_USER_ID:
            return
        
        if not pending_payments:
            text = "📂 **PENDING PAYMENTS FOLDER**\n\n📭 No pending payment requests found."
            keyboard = [[InlineKeyboardButton("🔙 Back", callback_data="admin_panel")]]
            await query.edit_message_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
            return

        text = "📂 **PENDING PAYMENTS FOLDER**\n\nSelect a request to review:"
        keyboard = []
        for req_id, p_info in pending_payments.items():
            btn_label = f"👤 {p_info['name'][:10]} — ₹{p_info['amount']}"
            keyboard.append([InlineKeyboardButton(btn_label, callback_data=f"review_{req_id}")])
        
        keyboard.append([InlineKeyboardButton("🔙 Back", callback_data="admin_panel")])
        await query.edit_message_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

    elif data.startswith("review_"):
        if user.id != ADMIN_USER_ID:
            return
        req_id = data.replace("review_", "")
        if req_id in pending_payments:
            p_info = pending_payments[req_id]
            text = (
                f"🔍 **PAYMENT REQUEST DETAILS**\n\n"
                f"• User Name: {p_info['name']}\n"
                f"• User ID: `{p_info['user_id']}`\n"
                f"• Username: @{p_info['username']}\n"
                f"• Amount: ₹{p_info['amount']}\n"
                f"• UTR ID: `{p_info.get('utr_id', 'N/A')}`\n\n"
                f"Choose an action:"
            )
            keyboard = [
                [
                    InlineKeyboardButton("✅ Approve", callback_data=f"apv_{req_id}"),
                    InlineKeyboardButton("❌ Reject", callback_data=f"rej_{req_id}")
                ],
                [InlineKeyboardButton("🔙 Back to List", callback_data="view_pending_payments")]
            ]
            await query.edit_message_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
        else:
            await query.answer("Request no longer exists!", show_alert=True)
            await button_handler(update, context)

    elif data.startswith("apv_"):
        if user.id != ADMIN_USER_ID:
            return
        req_id = data.replace("apv_", "")
        if req_id in pending_payments:
            p_info = pending_payments[req_id]
            target_user_id = str(p_info["user_id"])
            amount = float(p_info["amount"])

            current_bal = user_balances.get(target_user_id, 0.0)
            user_balances[target_user_id] = current_bal + amount
            save_json(BALANCES_FILE, user_balances)

            del pending_payments[req_id]
            save_json(PENDING_PAYMENTS_FILE, pending_payments)

            await query.answer(f"Approved ₹{amount} successfully!", show_alert=True)
            try:
                await context.bot.send_message(
                    chat_id=int(target_user_id),
                    text=f"🎉 **Payment Approved!**\n\nYour payment of ₹{amount} has been verified and added to your balance.",
                    parse_mode="Markdown"
                )
            except:
                pass

            query.data = "view_pending_payments"
            await button_handler(update, context)

    elif data.startswith("rej_"):
        if user.id != ADMIN_USER_ID:
            return
        req_id = data.replace("rej_", "")
        if req_id in pending_payments:
            p_info = pending_payments[req_id]
            target_user_id = str(p_info["user_id"])
            amount = p_info["amount"]

            del pending_payments[req_id]
            save_json(PENDING_PAYMENTS_FILE, pending_payments)

            await query.answer("Payment request rejected!", show_alert=True)
            try:
                await context.bot.send_message(
                    chat_id=int(target_user_id),
                    text=f"❌ **Payment Rejected!**\n\nYour payment of ₹{amount} was rejected by the admin. If you think this is an error, contact support.",
                    parse_mode="Markdown"
                )
            except:
                pass

            query.data = "view_pending_payments"
            await button_handler(update, context)

    elif data == "back_to_menu":
        await start(update, context)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    user_id_str = str(user.id)
    waiting_key = f"waiting_utr_{user_id_str}"
    broadcast_key = f"waiting_broadcast_{user_id_str}"

    if user.id == ADMIN_USER_ID and context.user_data.get(broadcast_key):
        context.user_data.pop(broadcast_key)
        success_count = 0
        fail_count = 0

        for uid in registered_users.keys():
            try:
                await update.message.copy(chat_id=int(uid))
                success_count += 1
            except Exception:
                fail_count += 1

        await update.message.reply_text(
            f"📢 **Broadcast Completed!**\n\n"
            f"✅ Sent successfully: {success_count}\n"
            f"❌ Failed: {fail_count}",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Admin Panel", callback_data="admin_panel")]]),
            parse_mode="Markdown"
        )
        return

    if waiting_key in context.user_data:
        amount = context.user_data.pop(waiting_key)
        utr_id = update.message.text.strip()
        
        req_id = f"{user.id}_{amount}"
        pending_payments[req_id] = {
            "user_id": user.id,
            "name": user.full_name,
            "username": user.username if user.username else "N/A",
            "amount": amount,
            "utr_id": utr_id
        }
        save_json(PENDING_PAYMENTS_FILE, pending_payments)

        await update.message.reply_text(
            text=f"✅ **Payment Request Submitted!**\n\n• Amount: ₹{amount}\n• UTR ID: `{utr_id}`\n\nYour payment has been sent to the admin for verification. Please wait a moment.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Menu", callback_data="back_to_menu")]]),
            parse_mode="Markdown"
        )

async def cmd_addpanel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_USER_ID:
        return
    full_text = " ".join(context.args)
    parts = [p.strip() for p in full_text.split("|")]
    if len(parts) < 4:
        await update.message.reply_text("❌ Correct format:\n`/addpanel <panel_name> | <time> | <price> | <details>`", parse_mode="Markdown")
        return
    try:
        pname, ptime, pprice, pdetails = parts[0], parts[1], parts[2], parts[3]
        
        if pname not in custom_panels:
            custom_panels[pname] = []
        
        custom_panels[pname].append({
            "time": ptime,
            "price": pprice,
            "details": pdetails
        })
        save_json(CUSTOM_PANELS_FILE, custom_panels)
        await update.message.reply_text(f"✅ Panel successfully added to folder **{pname}**!", parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}")

async def cmd_assignpanel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_USER_ID:
        return
    full_text = " ".join(context.args)
    parts = [p.strip() for p in full_text.split("|")]
    if len(parts) < 5:
        await update.message.reply_text("❌ Correct format:\n`/assignpanel <user_id> | <panel_name> | <time> | <price> | <details>`", parse_mode="Markdown")
        return
    try:
        uid_str, pname, ptime, pprice, pdetails = parts[0], parts[1], parts[2], parts[3], parts[4]
        user_panels[uid_str] = {"name": pname, "time": ptime, "price": pprice, "details": pdetails}
        save_json(PANELS_FILE, user_panels)

        if uid_str not in user_keys:
            user_keys[uid_str] = []
        user_keys[uid_str].append({
            "name": pname,
            "time": ptime,
            "price": pprice,
            "details": pdetails
        })
        save_json(USER_KEYS_FILE, user_keys)

        await update.message.reply_text(f"✅ Panel Assigned & Saved to User Keys Successfully for `{uid_str}`!", parse_mode="Markdown")
    except Exception as ec:
        await update.message.reply_text(f"❌ Error: {ec}")

async def cmd_removefolder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_USER_ID:
        return
    args = context.args
    if len(args) < 1:
        await update.message.reply_text("Use: /removefolder <panel_name>")
        return
    folder_name = " ".join(args)
    if folder_name in custom_panels:
        del custom_panels[folder_name]
        save_json(CUSTOM_PANELS_FILE, custom_panels)
        await update.message.reply_text(f"✅ Panel folder `{folder_name}` removed successfully.", parse_mode="Markdown")
        return
    await update.message.reply_text("❌ Folder not found.")

def main() -> None:
    # Start Flask server in background thread for Render Web Service
    Thread(target=run_http, daemon=True).load = None # type: ignore
    flask_thread = Thread(target=run_http, daemon=True)
    flask_thread.start()

    application = ApplicationBuilder().token(TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("addpanel", cmd_addpanel))
    application.add_handler(CommandHandler("assignpanel", cmd_assignpanel))
    application.add_handler(CommandHandler("removefolder", cmd_removefolder))
    application.add_handler(CallbackQueryHandler(button_handler))
    application.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, handle_message))

    logger.info("Bot is running perfectly with Flask Web Server...")
    application.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()