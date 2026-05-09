import random
import string
import time
import hashlib
import hmac
import base64
import struct
import telebot
from telebot import types
import sqlite3
from datetime import datetime

# ================= CONFIG =================

TOKEN = "8619212784:AAGlNXEebORVmQVNxQhUcruesskKrN2iSgQ"
ADMIN_ID = 8061525743
CHANNEL_USERNAME = "@https://t.me/DailyReportUpdate"
SUPPORT_ID = "@Tanjim_admin_support"

bot = telebot.TeleBot(TOKEN, parse_mode="HTML")

# ================= DATABASE =================

def init_db():
    conn = sqlite3.connect("users.db")
    cur = conn.cursor()

    cur.execute("""CREATE TABLE IF NOT EXISTS users (  
        user_id INTEGER PRIMARY KEY,  
        username TEXT,  
        balance REAL DEFAULT 0,  
        invites INTEGER DEFAULT 0,  
        referral_earnings REAL DEFAULT 0,  
        referrer_id INTEGER,  
        joined_at TEXT,  
        last_task_date TEXT  
    )""")  
      
    cur.execute("""CREATE TABLE IF NOT EXISTS tasks (  
        id INTEGER PRIMARY KEY AUTOINCREMENT,  
        user_id INTEGER,  
        task_username TEXT,  
        password TEXT,  
        fa_secret TEXT,  
        timestamp TEXT  
    )""")  
      
    cur.execute("""CREATE TABLE IF NOT EXISTS withdrawals (  
        id INTEGER PRIMARY KEY AUTOINCREMENT,  
        user_id INTEGER,  
        nagad_number TEXT,  
        amount REAL,  
        status TEXT DEFAULT 'Pending',  
        timestamp TEXT  
    )""")  
      
    conn.commit()  
    conn.close()

init_db()

# ================= HELPERS =================

def generate_username():
    chars = string.ascii_lowercase + string.digits
    return ''.join(random.choices(chars, k=6)) + ''.join(random.choices(string.ascii_lowercase, k=8))

def clean_secret(secret):
    return ''.join(c for c in secret if c.isalnum()).upper()

def get_totp_code(secret):
    try:
        clean_sec = clean_secret(secret)
        key = base64.b32decode(clean_sec + '=' * ((8 - len(clean_sec) % 8) % 8))
        counter = struct.pack('>Q', int(time.time() // 30))
        hmac_hash = hmac.new(key, counter, hashlib.sha1).digest()
        offset = hmac_hash[-1] & 0x0F
        code = (struct.unpack('>I', hmac_hash[offset:offset+4])[0] & 0x7FFFFFFF) % 1000000
        return f"{code:06d}"
    except:
        return "❌ Invalid Secret Key"

def is_joined(user_id):
    try:
        member = bot.get_chat_member(CHANNEL_USERNAME, user_id)
        return member.status in ["member", "administrator", "creator"]
    except:
        return False

def get_referral_link(user_id):
    return f"https://t.me/{bot.get_me().username}?start=ref_{user_id}"

# ================= MENUS =================

def menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add("📋 কাজ", "💰 ব্যালেন্স")
    markup.add("🏦 টাকা উতোলন", "🏆 লিডারবোর্ড")
    markup.add("🎁 Invite & Earn", "📞 সাপোর্ট")
    return markup

def admin_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add("👤 ইউজারনেম", "🔑 পাসওয়ার্ড")
    markup.add("🔐 2FA", "👥 রেফার")
    markup.add("✅ অ্যাপ্রোভ অল", "❌ ক্যানসেল অল")
    markup.add("📜 উইথড্র হিস্টরি", "📊 চেক স্ট্যাটাস")
    markup.add("🗑️ ক্লিয়ার অল")
    return markup

# ================= START =================

@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    username = message.from_user.username or "NoUsername"
    referrer_id = None

    if len(message.text.split()) > 1:  
        param = message.text.split()[1]  
        if param.startswith("ref_"):  
            try:  
                referrer_id = int(param[4:])  
                if referrer_id == user_id:  
                    referrer_id = None  
            except:  
                referrer_id = None  

    if not is_joined(user_id):  
        btn = types.InlineKeyboardMarkup()  
        btn.add(types.InlineKeyboardButton("🔗 Join Channel", url=f"https://t.me/{CHANNEL_USERNAME.replace('@','')}"))  
        btn.add(types.InlineKeyboardButton("✅ Check", callback_data="check"))  
        bot.send_message(message.chat.id, "⚠️ প্রথমে চ্যানেলে জয়েন করুন", reply_markup=btn)  
        return

    conn = sqlite3.connect("users.db")  
    cur = conn.cursor()  
    cur.execute("""INSERT OR IGNORE INTO users   
                   (user_id, username, referrer_id, joined_at)   
                   VALUES (?,?,?,?)""",   
                (user_id, username, referrer_id, datetime.now().isoformat()))  
      
    if referrer_id:  
        cur.execute("UPDATE users SET invites = invites + 1 WHERE user_id=?", (referrer_id,))  
      
    conn.commit()  
    conn.close()  

    if user_id == ADMIN_ID:  
        bot.send_message(message.chat.id, "👑 Welcome Admin", reply_markup=admin_menu())  
    else:  
        bot.send_message(message.chat.id, f"👋 Welcome {username}", reply_markup=menu())

# ================= USER BUTTONS =================

@bot.message_handler(func=lambda m: m.text == "📋 কাজ")
def task(message):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("💠 ইন্সটাগ্রাম 2FA (৳3.10)", callback_data="ig_2fa"))
    bot.send_message(message.chat.id, "⚡️ যেকোনো একটি কাজ সিলেক্ট করুন⏬", reply_markup=markup)

@bot.message_handler(func=lambda m: m.text == "💰 ব্যালেন্স")
def balance(message):
    conn = sqlite3.connect("users.db")
    cur = conn.cursor()
    cur.execute("SELECT balance FROM users WHERE user_id=?", (message.from_user.id,))
    data = cur.fetchone()
    bal = data[0] if data else 0
    conn.close()
    bot.send_message(message.chat.id, f"💰 আপনার ব্যালেন্স: {bal:.2f}৳")

@bot.message_handler(func=lambda m: m.text == "🏦 টাকা উতোলন")
def withdraw(message):
    conn = sqlite3.connect("users.db")
    cur = conn.cursor()
    cur.execute("SELECT balance FROM users WHERE user_id=?", (message.from_user.id,))
    data = cur.fetchone()
    bal = data[0] if data else 0
    conn.close()

    if bal < 50:  
        return bot.send_message(message.chat.id, "❌ উত্তোলনের জন্য ন্যূনতম ৫০ টাকা লাগবে।")  
      
    msg = bot.send_message(message.chat.id, "📱 আপনার নগদ নাম্বার লিখুন:")  
    bot.register_next_step_handler(msg, process_withdraw)

def process_withdraw(message):
    number = message.text.strip()
    user_id = message.from_user.id
    conn = sqlite3.connect("users.db")
    cur = conn.cursor()
    cur.execute("INSERT INTO withdrawals (user_id, nagad_number, amount, timestamp) VALUES (?,?,?,?)",
    (user_id, number, 50, datetime.now().isoformat()))
    cur.execute("UPDATE users SET balance = balance - 50 WHERE user_id=?", (user_id,))
    conn.commit()
    conn.close()
    bot.send_message(message.chat.id, "✅ উত্তোলন রিকোয়েস্ট সাবমিট হয়েছে। অ্যাডমিন চেক করবে।")

@bot.message_handler(func=lambda m: m.text == "🎁 Invite & Earn")
def invite_earn(message):
    user_id = message.from_user.id
    ref_link = get_referral_link(user_id)

    conn = sqlite3.connect("users.db")  
    cur = conn.cursor()  
    cur.execute("SELECT invites, referral_earnings FROM users WHERE user_id=?", (user_id,))  
    data = cur.fetchone()  
    invites = data[0] if data else 0  
    ref_earn = data[1] if data else 0  
    conn.close()  

    text = f"""
🎉 <b>Invite & Earn</b>

👥 Invited: <b>{invites}</b>
💰 Referral Income: <b>৳{ref_earn:.2f}</b>

🔗 Referral Link:
<code>{ref_link}</code>

প্রতি টাস্কে ০.২১ টাকা পাবেন।
"""
    bot.send_message(message.chat.id, text)

@bot.message_handler(func=lambda m: m.text == "📞 সাপোর্ট")
def support(message):
    bot.send_message(message.chat.id, f"🛠 সাপোর্ট:\n{SUPPORT_ID}")

@bot.message_handler(func=lambda m: m.text == "🏆 লিডারবোর্ড")
def leaderboard(message):
    conn = sqlite3.connect("users.db")
    cur = conn.cursor()
    cur.execute("SELECT username, balance FROM users ORDER BY balance DESC LIMIT 10")
    rows = cur.fetchall()
    conn.close()

    text = "🏆 <b>টপ ১০ ইউজার</b>\n\n"  
    for i, (uname, bal) in enumerate(rows, 1):  
        text += f"{i}. @{uname or 'N/A'} → ৳{bal:.2f}\n"  
    bot.send_message(message.chat.id, text)

# ================= ADMIN BUTTONS =================

@bot.message_handler(func=lambda m: m.from_user.id == ADMIN_ID)
def admin_handler(message):
    text = message.text
    if text == "👥 রেফার":
        conn = sqlite3.connect("users.db")
        cur = conn.cursor()
        cur.execute("""SELECT user_id, username, invites, referral_earnings, balance
        FROM users WHERE invites > 0 ORDER BY invites DESC""")
        rows = cur.fetchall()
        conn.close()
        if not rows:
            return bot.send_message(message.chat.id, "কেউ রেফার করেনি।")
        for row in rows:
            uid, uname, inv, ref_earn, bal = row
            bot.send_message(message.chat.id, f"""
👤 ID: <code>{uid}</code>
👤 Username: @{uname or 'N/A'}
👥 Refer: {inv}
💰 Ref Earn: ৳{ref_earn:.2f}
💵 Balance: ৳{bal:.2f}
""")

    elif text == "📊 চেক স্ট্যাটাস":  
        today = datetime.now().date().isoformat()  
        conn = sqlite3.connect("users.db")  
        cur = conn.cursor()  
          
        cur.execute("SELECT COUNT(*) FROM users")  
        total = cur.fetchone()[0]  
          
        cur.execute("SELECT COUNT(DISTINCT user_id) FROM tasks WHERE date(timestamp) = date('now')")  
        today_task = cur.fetchone()[0]  
          
        cur.execute("SELECT COUNT(*) FROM users WHERE last_task_date != ? OR last_task_date IS NULL", (today,))  
        no_task = cur.fetchone()[0]  
          
        cur.execute("SELECT SUM(balance) FROM users")  
        total_earn = cur.fetchone()[0] or 0  

        bot.send_message(message.chat.id, f"""
📊 <b>স্ট্যাটাস</b>

👥 মোট ইউজার: <b>{total}</b>
✅ আজকে কাজ করেছে: <b>{today_task}</b>
❌ আজকে কাজ করেনি: <b>{no_task}</b>
💰 মোট ইনকাম: <b>৳{total_earn:.2f}</b>
""")

    elif text == "📜 উইথড্র হিস্টরি":  
        conn = sqlite3.connect("users.db")  
        cur = conn.cursor()  
        cur.execute("""SELECT w.id, u.user_id, u.username, w.nagad_number, w.amount, w.status   
                       FROM withdrawals w JOIN users u ON w.user_id = u.user_id   
                       WHERE w.status = 'Pending' ORDER BY w.id DESC""")  
        rows = cur.fetchall()  
        conn.close()  

        if not rows:  
            return bot.send_message(message.chat.id, "কোনো পেন্ডিং উইথড্র নেই।")  
          
        for row in rows:  
            wid, uid, uname, num, amt, status = row  
            markup = types.InlineKeyboardMarkup(row_width=2)  
            markup.add(  
                types.InlineKeyboardButton("✅ Approve", callback_data=f"w_app_{wid}_{uid}"),  
                types.InlineKeyboardButton("❌ Cancel", callback_data=f"w_can_{wid}_{uid}")  
            )  
            bot.send_message(message.chat.id, f"""
🆔 User: <code>{uid}</code>
👤 @{uname}
📱 {num}
💰 Amount: ৳{amt}
""", reply_markup=markup)

    else:  
        bot.send_message(message.chat.id, "✅ এই ফিচার শীঘ্রই পুরোপুরি আপডেট করা হবে।")

# ================= TASK & APPROVE =================

@bot.callback_query_handler(func=lambda call: call.data == "ig_2fa")
def ig_2fa(call):
    username = generate_username()
    password = "omor1212"
    text = f"""
👤 <b>Username:</b> <code>{username}</code>
🔓 <b>Password:</b> <code>{password}</code>

2FA Enable করে Secret Key পাঠান।
"""
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔐 2FA Secret Key আছে", callback_data=f"has2fa_{username}"))
    bot.send_message(call.message.chat.id, text, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("has2fa_"))
def ask_secret_key(call):
    username = call.data.split("_", 1)[1]
    msg = bot.send_message(call.message.chat.id, "🔑 2FA Secret Key পেস্ট করুন:")
    bot.register_next_step_handler(msg, process_secret_key, username)

def process_secret_key(message, username):
    secret_key = message.text.strip()
    user_id = message.from_user.id
    current_code = get_totp_code(secret_key)

    conn = sqlite3.connect("users.db")  
    cur = conn.cursor()  
    cur.execute("INSERT INTO tasks (user_id, task_username, password, fa_secret, timestamp) VALUES (?,?,?,?,?)",  
                (user_id, username, "omor1212", secret_key, datetime.now().isoformat()))  
    conn.commit()  
    conn.close()

    markup = types.InlineKeyboardMarkup(row_width=2)  
    markup.add(  
        types.InlineKeyboardButton("✅ Complete", callback_data=f"comp_{user_id}_{username}"),  
        types.InlineKeyboardButton("❌ Cancel", callback_data=f"canc_{user_id}")  
    )  

    bot.send_message(ADMIN_ID, f"""
🆕 নতুন টাস্ক
👤 Username: <code>{username}</code>
🔑 Secret: <code>{secret_key}</code>
🆔 User ID: <code>{user_id}</code>
""", reply_markup=markup)

    bot.send_message(message.chat.id, f"✅ সাবমিট হয়েছে। Current Code: <code>{current_code}</code>")

bot.polling(none_stop=True)

