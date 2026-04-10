import random
import sqlite3
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters

TOKEN = "PUT_NEW_TOKEN_HERE"
ADMIN_ID = 6507941817

# ===== قاعدة البيانات =====
conn = sqlite3.connect("bot.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS questions (
id INTEGER PRIMARY KEY AUTOINCREMENT,
text TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
user_id INTEGER PRIMARY KEY,
expiry TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS logs (
id INTEGER PRIMARY KEY AUTOINCREMENT,
user_id INTEGER,
text TEXT,
time TEXT
)
""")

conn.commit()

# ===== أدوات =====

def add_question(text):
    cursor.execute("INSERT INTO questions (text) VALUES (?)", (text,))
    conn.commit()

def get_questions():
    cursor.execute("SELECT text FROM questions")
    return [x[0] for x in cursor.fetchall()]

def delete_all_questions():
    cursor.execute("DELETE FROM questions")
    conn.commit()

def add_user(uid):
    expiry = (datetime.now() + timedelta(days=30)).isoformat()
    cursor.execute("INSERT OR REPLACE INTO users (user_id, expiry) VALUES (?, ?)", (uid, expiry))
    conn.commit()

def check_user(uid):
    if uid == ADMIN_ID:
        return True

    cursor.execute("SELECT expiry FROM users WHERE user_id=?", (uid,))
    row = cursor.fetchone()

    if not row:
        return False

    expiry = datetime.fromisoformat(row[0])
    return datetime.now() < expiry

def log(uid, text):
    cursor.execute(
        "INSERT INTO logs (user_id, text, time) VALUES (?, ?, ?)",
        (uid, text, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    conn.commit()

def get_logs():
    cursor.execute("SELECT user_id, text, time FROM logs ORDER BY id DESC LIMIT 20")
    return cursor.fetchall()

# ===== لوحة التحكم =====

def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("➕ إضافة سؤال", callback_data="add_q")],
        [InlineKeyboardButton("👤 إضافة مستخدم (+30 يوم)", callback_data="add_user")],
        [InlineKeyboardButton("📋 عرض آخر استخدام", callback_data="logs")],
        [InlineKeyboardButton("🧨 حذف كل الأسئلة", callback_data="del_all")],
    ])

# ===== start =====

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id

    if uid == ADMIN_ID:
        return await update.message.reply_text("👑 لوحة التحكم", reply_markup=main_menu())

    if not check_user(uid):
        return await update.message.reply_text("🚫 اشتراكك غير فعال أو منتهي")

    await update.message.reply_text(
        "مرحبا بك، هذا البوت مخصص للمتزوجين فقط +18\n\nاكتب (كت) للحصول على سؤال"
    )

# ===== الرسائل =====

async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text

    log(uid, text)

    if not check_user(uid):
        return await update.message.reply_text("🚫 غير مشترك")

    if text in ["كت", "كت تويت", "كتويت"]:
        q = get_questions()
        if not q:
            return await update.message.reply_text("لا توجد أسئلة")
        return await update.message.reply_text(random.choice(q))

    # إضافة سؤال
    if context.user_data.get("mode") == "add_question":
        add_question(text)
        context.user_data["mode"] = None
        return await update.message.reply_text("✅ تم إضافة السؤال")

# ===== الأزرار =====

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()

    if q.from_user.id != ADMIN_ID:
        return

    data = q.data

    if data == "add_q":
        context.user_data["mode"] = "add_question"
        return await q.edit_message_text("✍️ أرسل السؤال الآن")

    if data == "add_user":
        context.user_data["mode"] = "add_user"
        return await q.edit_message_text("👤 أرسل ID المستخدم")

    if data == "del_all":
        delete_all_questions()
        return await q.edit_message_text("🧨 تم حذف جميع الأسئلة")

    if data == "logs":
        logs = get_logs()
        text = "\n".join([f"{l[0]} | {l[1]} | {l[2]}" for l in logs])
        return await q.edit_message_text(text if text else "لا يوجد نشاط")

# ===== تشغيل =====

app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle))
app.add_handler(CallbackQueryHandler(buttons))

app.run_polling()
