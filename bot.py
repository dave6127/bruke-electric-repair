import os
import time
import sqlite3
import threading
from datetime import datetime
import requests
from werkzeug.security import generate_password_hash, check_password_hash

BOT_TOKEN = os.environ.get(
    "TELEGRAM_BOT_TOKEN",
    "8990404523:AAGfBgZkSAATAJNYiPpK7VCqlzApB-9y11w",
)

# Authorized Telegram Admin IDs (only these two see & access Admin Panel)
ADMIN_CHAT_IDS = {"1611244994", "8537700539"}

DB_PATH = "electric_tech.db"
UPLOAD_DIR = os.path.join("static", "uploads")
API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"

os.makedirs(UPLOAD_DIR, exist_ok=True)

HTTP = requests.Session()
HTTP.headers.update({"Connection": "keep-alive"})
DB_LOCK = threading.Lock()

USER_STATE = {}

LABELS = {
    "am": {
        "welcome_title": "ዋና መግቢያ",
        "welcome_sub": "ከታች ካሉት ቁልፎች አንዱን ይምረጡ፡፡",
        "services": "⚡ አገልግሎቶች",
        "projects": "🖼️ የሰራናቸው ስራዎች",
        "order": "📦 አገልግሎት ይዘዙ",
        "contact": "📞 አድራሻና ስልክ",
        "lang_btn": "🌐 ቋንቋ ቀይር",
        "admin_btn": "🔐 Admin Panel",
        "ask_name": "ሙሉ ስምዎን ያስገቡ፡",
        "ask_phone": "ስልክ ቁጥርዎን ያስገቡ፡",
        "ask_addr": "አድራሻዎን ያስገቡ፡",
        "ask_note": "ተጨማሪ ማብራሪያ ያስገቡ (ወይም '-' ይጻፉ)፡",
        "order_ok": "✅ ትዕዛዝዎ ተመዝግቧል! በቅርቡ እናገኝዎታለን።",
        "no_items": "ምንም መረጃ አልተገኘም።",
        "greeting": "እንኳን ደህና መጡ!",
        "about_1": "ጥራት ያለው፣ አስተማማኝ እና ፈጣን የኤሌክትሪክ ስራና ጥገና",
        "about_2": "ምጣድ፣ ስቶቭ (Stove)፣ ዋይሪንግ እና የቤት/ድርጅት ኤሌክትሪክ",
        "about_3": "በሰለጠኑ ባለሙያዎች በደህንነት የተረጋገጠ አገልግሎት",
    },
    "en": {
        "welcome_title": "Main Menu",
        "welcome_sub": "Choose an option below:",
        "services": "⚡ Services",
        "projects": "🖼️ Completed Projects",
        "order": "📦 Order Service",
        "contact": "📞 Contact & Address",
        "lang_btn": "🌐 Language",
        "admin_btn": "🔐 Admin Panel",
        "ask_name": "Enter your full name:",
        "ask_phone": "Enter your phone number:",
        "ask_addr": "Enter your address:",
        "ask_note": "Enter extra details (or '-' to skip):",
        "order_ok": "✅ Your order has been received! We will contact you soon.",
        "no_items": "No items found yet.",
        "greeting": "Welcome!",
        "about_1": "Safe, reliable, and fast electrical installation & repair",
        "about_2": "Electric mitad, stove, wiring, residential & commercial work",
        "about_3": "Certified technicians with safety-first standards",
    },
    "om": {
        "welcome_title": "Baafata Guddaa",
        "welcome_sub": "Filannoo armaan gadii keessaa filadhaa:",
        "services": "⚡ Tajaajiloota",
        "projects": "🖼️ Hojiiwwan Xumuraman",
        "order": "📦 Tajaajila Ajajaa",
        "contact": "📞 Teessoo fi Bilbila",
        "lang_btn": "🌐 Afaan Jijjiiri",
        "admin_btn": "🔐 Admin Panel",
        "ask_name": "Maqaa guutuu keessan galchaa:",
        "ask_phone": "Lakkoofsa bilbilaa keessan galchaa:",
        "ask_addr": "Teessoo keessan galchaa:",
        "ask_note": "Ibsa dabalataa galchaa (ykn '-' barreessaa):",
        "order_ok": "✅ Ajajni keessan galmaa'eera! Dhiyootti isin quunnamna.",
        "no_items": "Odeeffannoon hin argamne.",
        "greeting": "Baga nagaan dhuftan!",
        "about_1": "Hojii fi suphaa eeleetirikii qulqullinaa, amanamaa fi saffisaa",
        "about_2": "Mitaadii, istoovii, waayiriingii fi tajaajila manaa/dhaabbataa",
        "about_3": "Ogeessota leenji'aniin nageenya eeggate",
    },
}


def is_authorized_admin(chat_id):
    return str(chat_id) in ADMIN_CHAT_IDS


def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=15, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_schema():
    with DB_LOCK:
        conn = get_db()
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS admin (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                business_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                address TEXT NOT NULL,
                email TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS services (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title_am TEXT NOT NULL,
                title_en TEXT NOT NULL,
                title_om TEXT NOT NULL,
                desc_am TEXT DEFAULT '',
                desc_en TEXT DEFAULT '',
                desc_om TEXT DEFAULT '',
                image TEXT DEFAULT ''
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title_am TEXT NOT NULL,
                title_en TEXT NOT NULL,
                title_om TEXT NOT NULL,
                desc_am TEXT DEFAULT '',
                desc_en TEXT DEFAULT '',
                desc_om TEXT DEFAULT '',
                image TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                service_name TEXT NOT NULL,
                address TEXT DEFAULT '',
                note TEXT DEFAULT '',
                status TEXT DEFAULT 'Pending',
                created_at TEXT NOT NULL,
                notified INTEGER DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS bot_sessions (
                chat_id TEXT PRIMARY KEY,
                lang TEXT DEFAULT 'am',
                is_admin INTEGER DEFAULT 0,
                admin_user TEXT DEFAULT ''
            )
        """)

        cols = [r["name"] for r in conn.execute("PRAGMA table_info(orders)").fetchall()]
        if "notified" not in cols:
            conn.execute("ALTER TABLE orders ADD COLUMN notified INTEGER DEFAULT 0")

        if conn.execute("SELECT COUNT(*) FROM admin").fetchone()[0] == 0:
            conn.execute(
                "INSERT INTO admin (username, password_hash) VALUES (?, ?)",
                ("admin", generate_password_hash("admin123")),
            )

        if conn.execute("SELECT COUNT(*) FROM settings").fetchone()[0] == 0:
            conn.execute(
                """INSERT INTO settings (id, business_name, phone, address, email)
                   VALUES (1, ?, ?, ?, ?)""",
                (
                    "ብሩክ ኤሌክትሪክ ጥገና",
                    "+251 911 00 00 00",
                    "አዳማ፣ ኢትዮጵያ",
                    "info@brukelectric.et",
                ),
            )

        conn.commit()
        conn.close()


def state_for(chat_id):
    cid = str(chat_id)
    if cid in USER_STATE:
        return USER_STATE[cid]

    with DB_LOCK:
        conn = get_db()
        row = conn.execute("SELECT * FROM bot_sessions WHERE chat_id=?", (cid,)).fetchone()
        conn.close()

    st = {
        "lang": row["lang"] if row else "am",
        "admin": bool(row["is_admin"]) if (row and is_authorized_admin(cid)) else False,
        "admin_user": row["admin_user"] if (row and is_authorized_admin(cid)) else "",
        "step": None,
        "temp": {},
    }
    USER_STATE[cid] = st
    return st


def save_session(chat_id, st):
    cid = str(chat_id)
    with DB_LOCK:
        conn = get_db()
        conn.execute(
            """INSERT INTO bot_sessions (chat_id, lang, is_admin, admin_user)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(chat_id) DO UPDATE SET
                 lang=excluded.lang,
                 is_admin=excluded.is_admin,
                 admin_user=excluded.admin_user""",
            (cid, st["lang"], 1 if st["admin"] else 0, st["admin_user"]),
        )
        conn.commit()
        conn.close()


def welcome_box_html(settings, lang):
    L = LABELS[lang]
    biz = settings["business_name"] if settings else "Electric Tech"
    phone = settings["phone"] if settings else ""
    addr = settings["address"] if settings else ""
    return (
        f"<blockquote>"
        f"⚡ <b>{biz}</b>\n"
        f"<b>{L['greeting']}</b>\n"
        f"━━━━━━━━━━━━━━\n"
        f"• {L['about_1']}\n"
        f"• {L['about_2']}\n"
        f"• {L['about_3']}\n"
        f"━━━━━━━━━━━━━━\n"
        f"📞 <code>{phone}</code>  |  📍 {addr}"
        f"</blockquote>\n\n"
        f"<i>{L['welcome_sub']}</i>"
    )


def card_box_html(title, subtitle=""):
    sub = f"\n{subtitle}" if subtitle else ""
    return f"<blockquote>✦ <b>{title}</b>{sub}</blockquote>"


def main_keyboard(chat_id, lang, is_admin=False):
    L = LABELS[lang]
    rows = [
        [L["services"], L["projects"]],
        [L["order"], L["contact"]],
        [L["lang_btn"]],
    ]
    if is_authorized_admin(chat_id):
        rows[-1].append(L["admin_btn"])
        if is_admin:
            rows.insert(2, ["📋 Orders (Admin)", "➕ Add Service/Project"])
            rows.append(["⚙️ Settings", "🔑 Change Login / Logout"])
    return {"keyboard": rows, "resize_keyboard": True}


def tg_call(method, **kwargs):
    try:
        r = HTTP.post(f"{API_URL}/{method}", json=kwargs, timeout=12)
        return r.json()
    except Exception as e:
        print("TG error:", e)
        return None


def send_welcome_menu(chat_id, settings, lang, is_admin=False):
    tg_call(
        "sendMessage",
        chat_id=chat_id,
        text=welcome_box_html(settings, lang),
        parse_mode="HTML",
        reply_markup=main_keyboard(chat_id, lang, is_admin),
    )


def send_card_menu(chat_id, title, subtitle, lang, is_admin=False):
    tg_call(
        "sendMessage",
        chat_id=chat_id,
        text=card_box_html(title, subtitle),
        parse_mode="HTML",
        reply_markup=main_keyboard(chat_id, lang, is_admin),
    )


def send_text(chat_id, text, reply_markup=None):
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    tg_call("sendMessage", **payload)


def send_photo_url_or_path(chat_id, img_path, caption):
    local = img_path.lstrip("/") if img_path else ""
    if local and os.path.exists(local):
        try:
            with open(local, "rb") as f:
                HTTP.post(
                    f"{API_URL}/sendPhoto",
                    data={"chat_id": chat_id, "caption": caption, "parse_mode": "HTML"},
                    files={"photo": f},
                    timeout=15,
                )
            return
        except Exception as e:
            print("Photo send error:", e)
    send_text(chat_id, caption)


def download_photo(file_id):
    info = tg_call("getFile", file_id=file_id)
    if not info or not info.get("ok"):
        return ""
    file_path = info["result"]["file_path"]
    ext = os.path.splitext(file_path)[1] or ".jpg"
    fname = f"bot_{int(time.time())}{ext}"
    out_path = os.path.join(UPLOAD_DIR, fname)
    content = HTTP.get(
        f"https://api.telegram.org/file/bot{BOT_TOKEN}/{file_path}",
        timeout=15,
    ).content
    with open(out_path, "wb") as f:
        f.write(content)
    return f"/static/uploads/{fname}"


def notify_new_orders_once():
    if not ADMIN_CHAT_IDS:
        return
    with DB_LOCK:
        conn = get_db()
        rows = conn.execute("SELECT * FROM orders WHERE notified = 0 ORDER BY id ASC").fetchall()
        if not rows:
            conn.close()
            return
        ids = [o["id"] for o in rows]
        conn.close()

    for o in rows:
        txt = (
            f"<blockquote>"
            f"🔔 <b>አዲስ ትዕዛዝ (#{o['id']})</b>\n"
            f"👤 ስም: <b>{o['customer_name']}</b>\n"
            f"📞 ስልክ: <code>{o['phone']}</code>\n"
            f"⚡ አገልግሎት: {o['service_name']}\n"
            f"📍 አድራሻ: {o['address'] or '-'}\n"
            f"📝 ማብራሪያ: {o['note'] or '-'}\n"
            f"🕒 {o['created_at']}"
            f"</blockquote>"
        )
        kb = {"inline_keyboard": [[{"text": "✅ Mark Completed", "callback_data": f"done:{o['id']}"}]]}
        for admin_id in ADMIN_CHAT_IDS:
            send_text(admin_id, txt, reply_markup=kb)

    with DB_LOCK:
        conn = get_db()
        conn.executemany("UPDATE orders SET notified = 1 WHERE id = ?", [(i,) for i in ids])
        conn.commit()
        conn.close()


def watcher_thread():
    while True:
        try:
            notify_new_orders_once()
        except Exception as e:
            print("Watcher error:", e)
        time.sleep(2)


def handle_callback(cb):
    cb_id = cb["id"]
    chat_id = cb["message"]["chat"]["id"]
    msg_id = cb["message"]["message_id"]
    data = cb.get("data", "")

    if data.startswith("done:"):
        if not is_authorized_admin(chat_id):
            tg_call("answerCallbackQuery", callback_query_id=cb_id, text="Unauthorized", show_alert=True)
            return
        oid = int(data.split(":", 1)[1])
        with DB_LOCK:
            conn = get_db()
            conn.execute("UPDATE orders SET status='Completed' WHERE id=?", (oid,))
            conn.commit()
            conn.close()
        tg_call("answerCallbackQuery", callback_query_id=cb_id, text=f"Order #{oid} Completed!")
        tg_call(
            "editMessageReplyMarkup",
            chat_id=chat_id,
            message_id=msg_id,
            reply_markup={"inline_keyboard": []},
        )


def handle_message(msg):
    chat_id = msg["chat"]["id"]
    st = state_for(chat_id)
    lang = st["lang"]
    L = LABELS[lang]
    text = (msg.get("text") or "").strip()
    is_auth = is_authorized_admin(chat_id)

    # Photo upload during admin add flow
    if msg.get("photo") and st["step"] in ("add_srv_photo", "add_prj_photo") and is_auth:
        photo_id = msg["photo"][-1]["file_id"]
        img_url = download_photo(photo_id)
        t = st["temp"]
        with DB_LOCK:
            conn = get_db()
            if st["step"] == "add_srv_photo":
                conn.execute(
                    """INSERT INTO services (title_am,title_en,title_om,desc_am,desc_en,desc_om,image)
                       VALUES (?,?,?,?,?,?,?)""",
                    (t["am"], t["en"], t["om"], t["desc"], t["desc"], t["desc"], img_url),
                )
                done_msg = "✅ አገልግሎት ከነፎቶው ተጨምሯል።"
            else:
                conn.execute(
                    """INSERT INTO projects (title_am,title_en,title_om,desc_am,desc_en,desc_om,image,created_at)
                       VALUES (?,?,?,?,?,?,?,?)""",
                    (
                        t["am"],
                        t["en"],
                        t["om"],
                        t["desc"],
                        t["desc"],
                        t["desc"],
                        img_url,
                        datetime.now().strftime("%Y-%m-%d"),
                    ),
                )
                done_msg = "✅ ፕሮጀክት ከነፎቶው ተጨምሯል።"
            conn.commit()
            conn.close()
        st["step"] = None
        st["temp"] = {}
        send_text(chat_id, done_msg, main_keyboard(chat_id, lang, st["admin"]))
        return

    # Multi-step flows
    if st["step"]:
        step = st["step"]
        if step == "order_name":
            st["temp"]["name"] = text
            st["step"] = "order_phone"
            send_text(chat_id, L["ask_phone"])
            return
        if step == "order_phone":
            st["temp"]["phone"] = text
            st["step"] = "order_addr"
            send_text(chat_id, L["ask_addr"])
            return
        if step == "order_addr":
            st["temp"]["addr"] = text
            st["step"] = "order_note"
            send_text(chat_id, L["ask_note"])
            return
        if step == "order_note":
            note = "" if text == "-" else text
            t = st["temp"]
            with DB_LOCK:
                conn = get_db()
                conn.execute(
                    """INSERT INTO orders (customer_name,phone,service_name,address,note,status,created_at,notified)
                       VALUES (?,?,?,?,?,'Pending',?,0)""",
                    (
                        t["name"],
                        t["phone"],
                        t["service"],
                        t["addr"],
                        note,
                        datetime.now().strftime("%Y-%m-%d %H:%M"),
                    ),
                )
                conn.commit()
                conn.close()
            st["step"] = None
            st["temp"] = {}
            send_text(chat_id, L["order_ok"], main_keyboard(chat_id, lang, st["admin"]))
            threading.Thread(target=notify_new_orders_once, daemon=True).start()
            return

        if step == "order_pick_service":
            st["temp"] = {"service": text}
            st["step"] = "order_name"
            send_text(chat_id, L["ask_name"], {"remove_keyboard": True})
            return

        if is_auth:
            if step == "admin_user":
                st["temp"]["user"] = text
                st["step"] = "admin_pass"
                send_text(chat_id, "Password ያስገቡ፡")
                return
            if step == "admin_pass":
                with DB_LOCK:
                    conn = get_db()
                    admin = conn.execute("SELECT * FROM admin WHERE username=?", (st["temp"]["user"],)).fetchone()
                    conn.close()
                st["step"] = None
                st["temp"] = {}
                if admin and check_password_hash(admin["password_hash"], text):
                    st["admin"] = True
                    st["admin_user"] = admin["username"]
                    save_session(chat_id, st)
                    send_card_menu(chat_id, "Admin Panel", f"Welcome {admin['username']}", lang, True)
                else:
                    send_text(chat_id, "❌ Invalid credentials.", main_keyboard(chat_id, lang, False))
                return

            if step == "set_biz":
                with DB_LOCK:
                    conn = get_db()
                    conn.execute("UPDATE settings SET business_name=? WHERE id=1", (text,))
                    conn.commit()
                    conn.close()
                st["step"] = None
                send_text(chat_id, "✅ የድርጅት ስም ተቀይሯል።", main_keyboard(chat_id, lang, True))
                return

            if step == "set_phone":
                with DB_LOCK:
                    conn = get_db()
                    conn.execute("UPDATE settings SET phone=? WHERE id=1", (text,))
                    conn.commit()
                    conn.close()
                st["step"] = None
                send_text(chat_id, "✅ ስልክ ተቀይሯል።", main_keyboard(chat_id, lang, True))
                return

            if step == "chg_user":
                st["temp"]["new_user"] = text
                st["step"] = "chg_pass"
                send_text(chat_id, "አዲስ Password ያስገቡ (ወይም '-' ይተዉ)፡")
                return
            if step == "chg_pass":
                new_user = st["temp"]["new_user"]
                with DB_LOCK:
                    conn = get_db()
                    row = conn.execute("SELECT * FROM admin WHERE username=?", (st["admin_user"],)).fetchone()
                    new_hash = row["password_hash"] if text == "-" else generate_password_hash(text)
                    conn.execute(
                        "UPDATE admin SET username=?, password_hash=? WHERE id=?",
                        (new_user, new_hash, row["id"]),
                    )
                    conn.commit()
                    conn.close()
                st["admin_user"] = new_user
                st["step"] = None
                st["temp"] = {}
                save_session(chat_id, st)
                send_text(chat_id, "✅ Admin Username/Password ተቀይሯል።", main_keyboard(chat_id, lang, True))
                return

            if step in ("add_srv_meta", "add_prj_meta"):
                parts = [p.strip() for p in text.split("|")]
                st["temp"] = {
                    "am": parts[0] if len(parts) > 0 else "አዲስ",
                    "en": parts[1] if len(parts) > 1 else (parts[0] if parts else "New"),
                    "om": parts[2] if len(parts) > 2 else (parts[0] if parts else "Haaraa"),
                    "desc": parts[3] if len(parts) > 3 else "",
                }
                st["step"] = "add_srv_photo" if step == "add_srv_meta" else "add_prj_photo"
                send_text(chat_id, "ፎቶ ይላኩ (ወይም /skip ይበሉ)፡")
                return

    if text == "/skip" and st["step"] in ("add_srv_photo", "add_prj_photo") and is_auth:
        t = st["temp"]
        with DB_LOCK:
            conn = get_db()
            if st["step"] == "add_srv_photo":
                conn.execute(
                    """INSERT INTO services (title_am,title_en,title_om,desc_am,desc_en,desc_om,image)
                       VALUES (?,?,?,?,?,?,?)""",
                    (t["am"], t["en"], t["om"], t["desc"], t["desc"], t["desc"], ""),
                )
            else:
                conn.execute(
                    """INSERT INTO projects (title_am,title_en,title_om,desc_am,desc_en,desc_om,image,created_at)
                       VALUES (?,?,?,?,?,?,?,?)""",
                    (
                        t["am"],
                        t["en"],
                        t["om"],
                        t["desc"],
                        t["desc"],
                        t["desc"],
                        "",
                        datetime.now().strftime("%Y-%m-%d"),
                    ),
                )
            conn.commit()
            conn.close()
        st["step"] = None
        st["temp"] = {}
        send_text(chat_id, "✅ ተመዝግቧል።", main_keyboard(chat_id, lang, True))
        return

    # Commands & Menu buttons
    if text in ("/start", "/menu", L["welcome_title"]):
        st["step"] = None
        with DB_LOCK:
            conn = get_db()
            s = conn.execute("SELECT * FROM settings WHERE id=1").fetchone()
            conn.close()
        send_welcome_menu(chat_id, s, lang, st["admin"] if is_auth else False)
        return

    if text == L["lang_btn"]:
        kb = {
            "keyboard": [["አማርኛ", "English", "Afaan Oromoo"], [L["welcome_title"]]],
            "resize_keyboard": True,
        }
        send_text(chat_id, "🌐 ቋንቋ ይምረጡ / Choose Language:", kb)
        return

    if text in ("አማርኛ", "English", "Afaan Oromoo"):
        st["lang"] = {"አማርኛ": "am", "English": "en", "Afaan Oromoo": "om"}[text]
        save_session(chat_id, st)
        with DB_LOCK:
            conn = get_db()
            s = conn.execute("SELECT * FROM settings WHERE id=1").fetchone()
            conn.close()
        send_welcome_menu(chat_id, s, st["lang"], st["admin"] if is_auth else False)
        return

    if text == L["services"]:
        with DB_LOCK:
            conn = get_db()
            rows = conn.execute("SELECT * FROM services ORDER BY id DESC").fetchall()
            conn.close()
        if not rows:
            send_text(chat_id, L["no_items"])
            return
        for r in rows:
            cap = f"⚡ <b>{r[f'title_{lang}'] or r['title_am']}</b>\n{r[f'desc_{lang}'] or r['desc_am']}"
            send_photo_url_or_path(chat_id, r["image"], cap)
        return

    if text == L["projects"]:
        with DB_LOCK:
            conn = get_db()
            rows = conn.execute("SELECT * FROM projects ORDER BY id DESC").fetchall()
            conn.close()
        if not rows:
            send_text(chat_id, L["no_items"])
            return
        for r in rows:
            cap = f"🖼️ <b>{r[f'title_{lang}'] or r['title_am']}</b>\n{r[f'desc_{lang}'] or r['desc_am']}"
            send_photo_url_or_path(chat_id, r["image"], cap)
        return

    if text == L["order"]:
        with DB_LOCK:
            conn = get_db()
            rows = conn.execute("SELECT * FROM services ORDER BY id DESC").fetchall()
            conn.close()
        titles = [r[f"title_{lang}"] or r["title_am"] for r in rows] or ["Electric Service"]
        kb = {"keyboard": [[t] for t in titles] + [[L["welcome_title"]]], "resize_keyboard": True}
        st["step"] = "order_pick_service"
        send_text(chat_id, L["order"] + ":", kb)
        return

    if text == L["contact"]:
        with DB_LOCK:
            conn = get_db()
            s = conn.execute("SELECT * FROM settings WHERE id=1").fetchone()
            conn.close()
        if s:
            send_text(
                chat_id,
                f"<blockquote>🏢 <b>{s['business_name']}</b>\n📞 <code>{s['phone']}</code>\n📍 {s['address']}\n✉️ {s['email']}</blockquote>",
            )
        return

    # Admin Panel (only for authorized IDs)
    if text == L["admin_btn"] and is_auth:
        if st["admin"]:
            send_card_menu(chat_id, "Admin Panel", f"Signed in: {st['admin_user']}", lang, True)
        else:
            st["step"] = "admin_user"
            send_text(chat_id, "🔐 Admin Username ያስገቡ፡")
        return

    if is_auth and st["admin"]:
        if text == "📋 Orders (Admin)":
            with DB_LOCK:
                conn = get_db()
                rows = conn.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 10").fetchall()
                conn.close()
            if not rows:
                send_text(chat_id, "No orders.")
                return
            for o in rows:
                txt = (
                    f"<blockquote>#{o['id']} | <b>{o['customer_name']}</b> ({o['phone']})\n"
                    f"⚡ {o['service_name']} | <b>{o['status']}</b></blockquote>"
                )
                kb = {"inline_keyboard": [[{"text": "✅ Done", "callback_data": f"done:{o['id']}"}]]} if o["status"] != "Completed" else None
                send_text(chat_id, txt, reply_markup=kb)
            return

        if text.startswith("/done "):
            oid = text.split(" ", 1)[1].strip()
            if oid.isdigit():
                with DB_LOCK:
                    conn = get_db()
                    conn.execute("UPDATE orders SET status='Completed' WHERE id=?", (int(oid),))
                    conn.commit()
                    conn.close()
                send_text(chat_id, f"✅ Order #{oid} Completed.")
            return

        if text == "➕ Add Service/Project":
            kb = {"keyboard": [["+ Service", "+ Project"], [L["welcome_title"]]], "resize_keyboard": True}
            send_text(chat_id, "ምን ይጨመር?", kb)
            return

        if text in ("+ Service", "+ Project"):
            st["step"] = "add_srv_meta" if text == "+ Service" else "add_prj_meta"
            send_text(chat_id, "ቅርጸት: <code>አማርኛ | English | Oromoo | መግለጫ</code>")
            return

        if text == "⚙️ Settings":
            kb = {"keyboard": [["Set Name", "Set Phone"], [L["welcome_title"]]], "resize_keyboard": True}
            send_text(chat_id, "Settings:", kb)
            return

        if text == "Set Name":
            st["step"] = "set_biz"
            send_text(chat_id, "አዲስ የድርጅት ስም ያስገቡ፡")
            return

        if text == "Set Phone":
            st["step"] = "set_phone"
            send_text(chat_id, "አዲስ ስልክ ቁጥር ያስገቡ፡")
            return

        if text == "🔑 Change Login / Logout":
            kb = {"keyboard": [["Change Admin Login", "Logout Admin"], [L["welcome_title"]]], "resize_keyboard": True}
            send_text(chat_id, "Account:", kb)
            return

        if text == "Change Admin Login":
            st["step"] = "chg_user"
            send_text(chat_id, "አዲስ Admin Username ያስገቡ፡")
            return

        if text == "Logout Admin":
            st["admin"] = False
            st["admin_user"] = ""
            save_session(chat_id, st)
            with DB_LOCK:
                conn = get_db()
                s = conn.execute("SELECT * FROM settings WHERE id=1").fetchone()
                conn.close()
            send_welcome_menu(chat_id, s, lang, False)
            return

    with DB_LOCK:
        conn = get_db()
        s = conn.execute("SELECT * FROM settings WHERE id=1").fetchone()
        conn.close()
    send_welcome_menu(chat_id, s, lang, st["admin"] if is_auth else False)


def run_bot():
    ensure_schema()
    threading.Thread(target=watcher_thread, daemon=True).start()
    offset = None
    print(f"Bot is running... Authorized Admins: {sorted(ADMIN_CHAT_IDS)}")
    while True:
        try:
            params = {"timeout": 35, "allowed_updates": ["message", "callback_query"]}
            if offset is not None:
                params["offset"] = offset
            res = HTTP.get(f"{API_URL}/getUpdates", params=params, timeout=45).json()
            for upd in res.get("result", []):
                offset = upd["update_id"] + 1
                if upd.get("message"):
                    threading.Thread(target=handle_message, args=(upd["message"],), daemon=True).start()
                elif upd.get("callback_query"):
                    threading.Thread(target=handle_callback, args=(upd["callback_query"],), daemon=True).start()
        except Exception as e:
            print("Loop error:", e)
            time.sleep(1.5)


if __name__ == "__main__":
    run_bot()
