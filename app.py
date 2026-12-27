import os
import sqlite3
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-in-production-2026")

UPLOAD_FOLDER = os.path.join("static", "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}
DB_PATH = "electric_tech.db"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5MB max upload


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()

    # Admin table
    c.execute("""
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)

    # Business Settings table
    c.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            business_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            address TEXT NOT NULL,
            email TEXT NOT NULL
        )
    """)

    # Services table
    c.execute("""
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

    # Projects (Completed works) table
    c.execute("""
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

    # Customer Orders table
    c.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            service_name TEXT NOT NULL,
            address TEXT DEFAULT '',
            note TEXT DEFAULT '',
            status TEXT DEFAULT 'Pending',
            created_at TEXT NOT NULL
        )
    """)

    # Seed default admin: admin / admin123
    c.execute("SELECT COUNT(*) FROM admin")
    if c.fetchone()[0] == 0:
        c.execute(
            "INSERT INTO admin (username, password_hash) VALUES (?, ?)",
            ("admin", generate_password_hash("admin123")),
        )

    # Seed default settings
    c.execute("SELECT COUNT(*) FROM settings")
    if c.fetchone()[0] == 0:
        c.execute(
            """INSERT INTO settings (id, business_name, phone, address, email)
               VALUES (1, ?, ?, ?, ?)""",
            (
                "ብርሃን ኤሌክትሪክ ቴክኒክ",
                "+251 911 00 00 00",
                "አዲስ አበባ፣ ኢትዮጵያ",
                "info@birhanelectric.et",
            ),
        )

    # Seed sample services
    c.execute("SELECT COUNT(*) FROM services")
    if c.fetchone()[0] == 0:
        sample_services = [
            (
                "የምጣድ ስራ እና ጥገና",
                "Electric Mitad Repair & Setup",
                "Hojii fi Suphaa Eeleetirikii Mitaadii",
                "ማንኛውንም አይነት የኤሌክትሪክ ምጣድ በጥራት እንጠግናለን።",
                "We repair and install all types of electric mitad safely.",
                "Mitaadii eeleetirikii gosa hundaa qulqullinaan ni suphina.",
                "",
            ),
            (
                "የስቶቭ (Stove) ስራ",
                "Electric Stove Repair",
                "Hojii fi Suphaa Istoovii",
                "የኤሌክትሪክ ስቶቭ እና ምድጃ ፈጣን ጥገና።",
                "Fast and reliable electric stove and cooker repair.",
                "Suphaa istoovii fi eelee eeleetirikii saffisaa.",
                "",
            ),
        ]
        c.executemany(
            """INSERT INTO services (title_am, title_en, title_om, desc_am, desc_en, desc_om, image)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            sample_services,
        )

    conn.commit()
    conn.close()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return jsonify({"error": "Unauthorized"}), 401
        return f(*args, **kwargs)
    return decorated


def save_uploaded_file(file):
    if file and file.filename and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        unique_name = f"{int(datetime.now().timestamp())}_{filename}"
        filepath = os.path.join(app.config["UPLOAD_FOLDER"], unique_name)
        file.save(filepath)
        return f"/static/uploads/{unique_name}"
    return None


@app.route("/")
def index():
    return render_template("index.html")


# --- Public Data API ---
@app.route("/api/data", methods=["GET"])
def get_all_data():
    conn = get_db()
    settings = dict(conn.execute("SELECT * FROM settings WHERE id = 1").fetchone())
    services = [dict(r) for r in conn.execute("SELECT * FROM services ORDER BY id DESC").fetchall()]
    projects = [dict(r) for r in conn.execute("SELECT * FROM projects ORDER BY id DESC").fetchall()]
    conn.close()
    return jsonify({
        "settings": settings,
        "services": services,
        "projects": projects,
        "is_admin": bool(session.get("admin_logged_in")),
        "admin_username": session.get("admin_username", ""),
    })


# --- Customer Order API ---
@app.route("/api/orders", methods=["POST"])
def create_order():
    data = request.json or {}
    name = data.get("customer_name", "").strip()
    phone = data.get("phone", "").strip()
    service = data.get("service_name", "").strip()
    address = data.get("address", "").strip()
    note = data.get("note", "").strip()

    if not name or not phone or not service:
        return jsonify({"error": "Name, phone, and service are required"}), 400

    conn = get_db()
    conn.execute(
        """INSERT INTO orders (customer_name, phone, service_name, address, note, status, created_at)
           VALUES (?, ?, ?, ?, ?, 'Pending', ?)""",
        (name, phone, service, address, note, datetime.now().strftime("%Y-%m-%d %H:%M")),
    )
    conn.commit()
    conn.close()
    return jsonify({"message": "Order received successfully!"}), 201


# --- Admin Auth API ---
@app.route("/api/admin/login", methods=["POST"])
def admin_login():
    data = request.json or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")

    conn = get_db()
    admin = conn.execute("SELECT * FROM admin WHERE username = ?", (username,)).fetchone()
    conn.close()

    if admin and check_password_hash(admin["password_hash"], password):
        session["admin_logged_in"] = True
        session["admin_id"] = admin["id"]
        session["admin_username"] = admin["username"]
        return jsonify({"success": True, "username": admin["username"]})
    return jsonify({"error": "Invalid username or password"}), 401


@app.route("/api/admin/logout", methods=["POST"])
def admin_logout():
    session.clear()
    return jsonify({"success": True})


@app.route("/api/admin/change-credentials", methods=["POST"])
@login_required
def change_credentials():
    data = request.json or {}
    current_password = data.get("current_password", "")
    new_username = data.get("new_username", "").strip()
    new_password = data.get("new_password", "").strip()

    conn = get_db()
    admin = conn.execute("SELECT * FROM admin WHERE id = ?", (session["admin_id"],)).fetchone()
    if not admin or not check_password_hash(admin["password_hash"], current_password):
        conn.close()
        return jsonify({"error": "Current password is incorrect"}), 400

    if not new_username:
        conn.close()
        return jsonify({"error": "Username cannot be empty"}), 400

    new_hash = generate_password_hash(new_password) if new_password else admin["password_hash"]
    try:
        conn.execute(
            "UPDATE admin SET username = ?, password_hash = ? WHERE id = ?",
            (new_username, new_hash, admin["id"]),
        )
        conn.commit()
        session["admin_username"] = new_username
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": "Username already taken"}), 400
    conn.close()
    return jsonify({"success": True, "username": new_username})


# --- Admin Settings API ---
@app.route("/api/admin/settings", methods=["PUT"])
@login_required
def update_settings():
    data = request.json or {}
    conn = get_db()
    conn.execute(
        """UPDATE settings SET business_name = ?, phone = ?, address = ?, email = ? WHERE id = 1""",
        (
            data.get("business_name", ""),
            data.get("phone", ""),
            data.get("address", ""),
            data.get("email", ""),
        ),
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True})


# --- Admin Orders API ---
@app.route("/api/admin/orders", methods=["GET"])
@login_required
def list_orders():
    conn = get_db()
    orders = [dict(r) for r in conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()]
    conn.close()
    return jsonify(orders)


@app.route("/api/admin/orders/<int:order_id>", methods=["PUT"])
@login_required
def update_order_status(order_id):
    status = (request.json or {}).get("status", "Completed")
    conn = get_db()
    conn.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
    conn.commit()
    conn.close()
    return jsonify({"success": True})


@app.route("/api/admin/orders/<int:order_id>", methods=["DELETE"])
@login_required
def delete_order(order_id):
    conn = get_db()
    conn.execute("DELETE FROM orders WHERE id = ?", (order_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})


# --- Admin Services CRUD (with Image Upload & Edit) ---
@app.route("/api/admin/services", methods=["POST"])
@login_required
def add_service():
    image_url = save_uploaded_file(request.files.get("image")) or ""
    conn = get_db()
    conn.execute(
        """INSERT INTO services (title_am, title_en, title_om, desc_am, desc_en, desc_om, image)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            request.form.get("title_am", ""),
            request.form.get("title_en", ""),
            request.form.get("title_om", ""),
            request.form.get("desc_am", ""),
            request.form.get("desc_en", ""),
            request.form.get("desc_om", ""),
            image_url,
        ),
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True}), 201


@app.route("/api/admin/services/<int:service_id>", methods=["PUT"])
@login_required
def edit_service(service_id):
    conn = get_db()
    existing = conn.execute("SELECT * FROM services WHERE id = ?", (service_id,)).fetchone()
    if not existing:
        conn.close()
        return jsonify({"error": "Not found"}), 404

    image_url = save_uploaded_file(request.files.get("image")) or existing["image"]
    conn.execute(
        """UPDATE services
           SET title_am=?, title_en=?, title_om=?, desc_am=?, desc_en=?, desc_om=?, image=?
           WHERE id=?""",
        (
            request.form.get("title_am", existing["title_am"]),
            request.form.get("title_en", existing["title_en"]),
            request.form.get("title_om", existing["title_om"]),
            request.form.get("desc_am", existing["desc_am"]),
            request.form.get("desc_en", existing["desc_en"]),
            request.form.get("desc_om", existing["desc_om"]),
            image_url,
            service_id,
        ),
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True})


@app.route("/api/admin/services/<int:service_id>", methods=["DELETE"])
@login_required
def delete_service(service_id):
    conn = get_db()
    conn.execute("DELETE FROM services WHERE id = ?", (service_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})


# --- Admin Projects CRUD (with Image Upload & Edit) ---
@app.route("/api/admin/projects", methods=["POST"])
@login_required
def add_project():
    image_url = save_uploaded_file(request.files.get("image")) or ""
    conn = get_db()
    conn.execute(
        """INSERT INTO projects (title_am, title_en, title_om, desc_am, desc_en, desc_om, image, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            request.form.get("title_am", ""),
            request.form.get("title_en", ""),
            request.form.get("title_om", ""),
            request.form.get("desc_am", ""),
            request.form.get("desc_en", ""),
            request.form.get("desc_om", ""),
            image_url,
            datetime.now().strftime("%Y-%m-%d"),
        ),
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True}), 201


@app.route("/api/admin/projects/<int:project_id>", methods=["PUT"])
@login_required
def edit_project(project_id):
    conn = get_db()
    existing = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not existing:
        conn.close()
        return jsonify({"error": "Not found"}), 404

    image_url = save_uploaded_file(request.files.get("image")) or existing["image"]
    conn.execute(
        """UPDATE projects
           SET title_am=?, title_en=?, title_om=?, desc_am=?, desc_en=?, desc_om=?, image=?
           WHERE id=?""",
        (
            request.form.get("title_am", existing["title_am"]),
            request.form.get("title_en", existing["title_en"]),
            request.form.get("title_om", existing["title_om"]),
            request.form.get("desc_am", existing["desc_am"]),
            request.form.get("desc_en", existing["desc_en"]),
            request.form.get("desc_om", existing["desc_om"]),
            image_url,
            project_id,
        ),
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True})


@app.route("/api/admin/projects/<int:project_id>", methods=["DELETE"])
@login_required
def delete_project(project_id):
    conn = get_db()
    conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})


if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
