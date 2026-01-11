import telebot
from telebot import types
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
import os
from datetime import datetime
import pytz

# ===================== CONFIG =====================
TOKEN = "8535922524:AAFlutE2gB5dDZXbf8DIQOzMQtbu7dYp2lE"
ADMIN_IDS = [5913958185, 6548615329]

CREATOR_LINK = "https://dustovmath.rf.gd/creator.html"
TAKER_LINK = "https://dustovmath.rf.gd/taker.html"

FONT_PATH = "assets/font.ttf"
IMG_PATH = "assets/cert.png"
TEXT_COLOR = "white"

TZ = pytz.timezone("Asia/Tashkent")

# Majburiy kanallar
CHANNELS = [
    {"id": "@inspiringuz",   "name": "InspiringUZ"},
    {"id": "@dustov_math",   "name": "Dustov Math"}
]

# ===================== TEST SETTINGS =====================
TEST_LINK = None
TEST_START = None
TEST_END = None
TEST_BUTTON_NAME = "Testga kirish"

# ===================== INIT =====================
bot = telebot.TeleBot(TOKEN, parse_mode="HTML")

os.makedirs("data", exist_ok=True)
os.makedirs("temp", exist_ok=True)

# ===================== USERS =====================
def save_user(uid):
    path = "data/users.txt"
    if not os.path.exists(path):
        open(path, "w").close()
    with open(path, "r+") as f:
        users = f.read().splitlines()
        if str(uid) not in users:
            f.write(str(uid) + "\n")

# ===================== SUBSCRIPTION CHECK =====================
def is_subscribed(user_id):
    for channel in CHANNELS:
        try:
            member = bot.get_chat_member(channel["id"], user_id)
            if member.status in ['left', 'kicked', 'restricted', None]:
                return False
        except Exception:
            # Bot admin emas yoki kanal mavjud emas
            pass
    return True

def get_subscription_keyboard():
    kb = types.InlineKeyboardMarkup(row_width=1)
    for ch in CHANNELS:
        kb.add(types.InlineKeyboardButton(
            f"➤ {ch['name']} ga obuna bo'lish",
            url=f"https://t.me/{ch['id'][1:]}"
        ))
    kb.add(types.InlineKeyboardButton("✅ Tekshirish", callback_data="check_subscription"))
    return kb

# ===================== MENUS =====================
def main_menu():
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("➕ Test yaratish", url=CREATOR_LINK))
    kb.add(types.InlineKeyboardButton("📝 Test ishlash", url=TAKER_LINK))
    kb.add(types.InlineKeyboardButton("🎓 Sertifikat olish", callback_data="get_cert"))
    return kb

def admin_menu():
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("🧪 Test qo‘shish", callback_data="add_test"))
    kb.add(types.InlineKeyboardButton("📢 Broadcast", callback_data="broadcast"))
    kb.add(types.InlineKeyboardButton("📊 Excel yuklash", callback_data="upload_xls"))
    return kb

# ===================== START & MAIN LOGIC =====================
def send_welcome(chat_id, user_id):
    save_user(user_id)
    
    if test_active_now():
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton(TEST_BUTTON_NAME, url=TEST_LINK))
        bot.send_message(
            chat_id,
            "👋 Xush kelibsiz!\n\n📝 Testga kiring 👇",
            reply_markup=kb
        )
    else:
        bot.send_message(
            chat_id,
            "👋 Assalomu alaykum!\nQuyidagi menyudan foydalaning:",
            reply_markup=main_menu()
        )
    
    if user_id in ADMIN_IDS:
        bot.send_message(
            chat_id,
            "🔐 Admin panel",
            reply_markup=admin_menu()
        )

@bot.message_handler(commands=["start"])
def start(m):
    if not is_subscribed(m.from_user.id):
        channels_list = "\n".join([f"• {ch['name']}  {ch['id']}" for ch in CHANNELS])
        
        text = (
            "❗ Botdan to‘liq foydalanish uchun quyidagi kanallarga obuna bo‘ling:\n\n"
            f"{channels_list}\n\n"
            "Obuna bo‘lib bo‘lgach «Tekshirish» tugmasini bosing!"
        )
        
        bot.send_message(
            m.chat.id,
            text,
            reply_markup=get_subscription_keyboard(),
            disable_web_page_preview=True
        )
        return

    send_welcome(m.chat.id, m.from_user.id)

# ===================== CALLBACKS =====================
@bot.callback_query_handler(func=lambda c: True)
def callbacks(c):
    bot.answer_callback_query(c.id)

    if c.data == "get_cert":
        bot.send_message(c.message.chat.id, "🆔 ID raqamingizni yuboring:")

    elif c.data == "add_test" and c.from_user.id in ADMIN_IDS:
        bot.send_message(c.message.chat.id, "🔗 Test linkini yuboring:")
        bot.register_next_step_handler(c.message, set_test_link)

    elif c.data == "broadcast" and c.from_user.id in ADMIN_IDS:
        bot.send_message(c.message.chat.id, "📢 Broadcast xabarini yuboring:")
        bot.register_next_step_handler(c.message, do_broadcast)

    elif c.data == "upload_xls" and c.from_user.id in ADMIN_IDS:
        bot.send_message(c.message.chat.id, "📊 Excel faylni yuboring (.xlsx/.xls)")

    elif c.data == "check_subscription":
        if is_subscribed(c.from_user.id):
            try:
                bot.delete_message(c.message.chat.id, c.message.message_id)
            except:
                pass

            send_welcome(c.message.chat.id, c.from_user.id)

            bot.send_message(
                c.message.chat.id,
                "✅ Obuna tasdiqlandi!\nEndi botdan to‘liq foydalanishingiz mumkin 🎉"
            )
        else:
            bot.answer_callback_query(
                c.id,
                "Hali barcha kanallarga obuna bo‘lmadingiz 😕",
                show_alert=True
            )

# ===================== TEST SETUP =====================
def set_test_link(m):
    global TEST_LINK
    TEST_LINK = m.text.strip()
    bot.send_message(m.chat.id, "🕒 Boshlanish vaqtini yuboring\nFormat: 2025-12-26 18:00")
    bot.register_next_step_handler(m, set_test_start)

def set_test_start(m):
    global TEST_START
    try:
        TEST_START = TZ.localize(datetime.strptime(m.text.strip(), "%Y-%m-%d %H:%M"))
        bot.send_message(m.chat.id, "🕘 Tugash vaqtini yuboring\nFormat: 2025-12-26 20:00")
        bot.register_next_step_handler(m, set_test_end)
    except:
        bot.send_message(m.chat.id, "❌ Noto‘g‘ri format! Misol: 2025-12-26 18:00")

def set_test_end(m):
    global TEST_END
    try:
        TEST_END = TZ.localize(datetime.strptime(m.text.strip(), "%Y-%m-%d %H:%M"))
        bot.send_message(
            m.chat.id,
            "✅ Test muvaffaqiyatli qo‘shildi!\n"
            f"⏰ {TEST_START.strftime('%d.%m.%Y %H:%M')} — {TEST_END.strftime('%H:%M')}"
        )
    except:
        bot.send_message(m.chat.id, "❌ Noto‘g‘ri format! Misol: 2025-12-26 20:00")

def test_active_now():
    if not all([TEST_LINK, TEST_START, TEST_END]):
        return False
    now = datetime.now(TZ)
    return TEST_START <= now <= TEST_END

# ===================== BROADCAST =====================
def do_broadcast(m):
    count = 0
    with open("data/users.txt", "r") as f:
        for line in f:
            try:
                uid = int(line.strip())
                bot.send_message(uid, m.text)
                count += 1
            except:
                pass
    bot.send_message(m.chat.id, f"✅ Yuborildi: {count} ta foydalanuvchiga")

# ===================== FILE UPLOAD =====================
@bot.message_handler(content_types=["document"])
def handle_file(m):
    if m.chat.id not in ADMIN_IDS:
        return
    try:
        file_info = bot.get_file(m.document.file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        path = "data/cert.xlsx"
        with open(path, "wb") as f:
            f.write(downloaded_file)
        bot.send_message(m.chat.id, "✅ Excel fayl saqlandi")
    except Exception as e:
        bot.send_message(m.chat.id, f"Xatolik yuz berdi: {str(e)}")

# ===================== CERTIFICATE =====================
@bot.message_handler(func=lambda m: m.text.isdigit())
def generate_cert(m):
    try:
        df = pd.read_excel("data/cert.xlsx", engine="openpyxl")
    except:
        try:
            df = pd.read_html("data/cert.xlsx")[0]
        except:
            bot.send_message(m.chat.id, "❌ Excel faylni o‘qib bo‘lmadi")
            return

    uid = int(m.text)
    row = df[df.iloc[:, 0] == uid]
    
    if row.empty:
        bot.send_message(m.chat.id, "❌ ID topilmadi")
        return

    name = str(row.iloc[0, 1])
    raw_score = float(row.iloc[0, 4])
    alg_score = float(row.iloc[0, 2])
    geo_score = float(row.iloc[0, 3])
    level = str(row.iloc[0, 5]).strip()
    
    percent = 100 if level in ["A", "A+"] else round((raw_score / 65) * 100)

    try:
        img = Image.open(IMG_PATH).convert("RGB")
        draw = ImageDraw.Draw(img)
        font_mid = ImageFont.truetype(FONT_PATH, 62)
        font_small = ImageFont.truetype(FONT_PATH, 44)

        draw.text((680, 726), name, fill=TEXT_COLOR, font=font_mid)
        draw.text((950, 1191), f"{percent}%", fill=TEXT_COLOR, font=font_mid)
        draw.text((980, 840), level, fill=TEXT_COLOR, font=font_mid)
        draw.text((950, 970), str(alg_score), fill=TEXT_COLOR, font=font_mid)
        draw.text((950, 1090), str(geo_score), fill=TEXT_COLOR, font=font_mid)
        draw.text((950, 1280), str(raw_score), fill=TEXT_COLOR, font=font_mid)
        
        date_text = datetime.now(TZ).strftime("%d.%m.%Y")
        draw.text((340, 1780), date_text, fill=TEXT_COLOR, font=font_small)

        path = f"temp/cert_{m.chat.id}.png"
        img.save(path)
        
        with open(path, "rb") as photo:
            bot.send_photo(m.chat.id, photo)
        
        # os.remove(path)  # xohlasangiz faylni o'chirish mumkin

    except Exception as e:
        bot.send_message(m.chat.id, f"Sertifikat yaratishda xato: {str(e)}")

# ===================== RUN =====================
if __name__ == "__main__":
    print("🤖 Bot ishga tushdi...")
    bot.infinity_polling(skip_pending=True)