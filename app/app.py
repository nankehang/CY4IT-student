# ============================================================================
#  Metro Bank / ທະນາຄານ ເມໂທ
#  ເວັບອິນເຕີເນັດແບັງຄິ້ງ (ຕົວຢ່າງສຳລັບການຮຽນການສອນ)
#
#  Internet banking web application - teaching sample
#
#  ຄຳເຕືອນ / WARNING
#  ແອັບນີ້ມີຊ່ອງໂຫວ່ດ້ານຄວາມປອດໄພຢູ່ໂດຍເຈຕະນາ ສຳລັບໃຊ້ໃນຫ້ອງຮຽນເທົ່ານັ້ນ
#  ໃຫ້ແລ່ນຢູ່ໃນເຄື່ອງຂອງທ່ານເອງ ຫ້າມນຳຂຶ້ນ internet
#
#  This application is intentionally insecure. Run it on your own machine only.
#  Never expose it to the internet.
# ============================================================================

import os
import time
from datetime import datetime
from decimal import Decimal, InvalidOperation

import pymysql
from flask import (Flask, abort, flash, g, jsonify, redirect, render_template,
                   request, session, url_for)

app = Flask(__name__)
app.secret_key = "demo-only-not-a-secret"
app.config["TEMPLATES_AUTO_RELOAD"] = True

BANK_NAME = "Metro Bank"
BANK_NAME_LO = "ທະນາຄານ ເມໂທ"
CURRENCY = "ກີບ"
HOTLINE = "021 150 900"

# ໂໝດການເຮັດວຽກ / operating mode (SAFE_MODE=1 ເພື່ອເປີດໂໝດທີ່ແກ້ແລ້ວ)
MODE = {"safe": os.getenv("SAFE_MODE", "0") == "1"}

DB_CONFIG = dict(
    host=os.getenv("DB_HOST", "db"),
    user=os.getenv("DB_USER", "root"),
    password=os.getenv("DB_PASS", "root"),
    database=os.getenv("DB_NAME", "siammetro"),
    cursorclass=pymysql.cursors.DictCursor,
    autocommit=True,
)


# --------------------------------------------------------------------------- #
#  ฐานข้อมูล
# --------------------------------------------------------------------------- #
def get_db():
    if "db" not in g:
        g.db = pymysql.connect(**DB_CONFIG)
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def run_sql(sql, params=None):
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def wait_for_db(retries=40):
    for _ in range(retries):
        try:
            pymysql.connect(**DB_CONFIG).close()
            print("[boot] database ready")
            return True
        except pymysql.err.Error as exc:
            print(f"[boot] waiting for database... ({exc})")
            time.sleep(2)
    return False


def ensure_schema():
    """เติมตาราง/คอลัมน์ที่เพิ่มเข้ามาทีหลัง ให้ volume เก่าใช้ต่อได้ไม่ต้อง down -v

    ข้อมูลตั้งต้นทั้งหมดอยู่ใน db/init.sql ซึ่งรันครั้งเดียวตอน volume ยังว่าง
    ฟังก์ชันนี้คือทางหนีไฟสำหรับเครื่องที่ volume ถูกสร้างไว้ก่อนหน้านี้แล้ว
    """
    conn = pymysql.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS tickets (
                  id INT AUTO_INCREMENT PRIMARY KEY,
                  user_id INT NOT NULL,
                  subject VARCHAR(120) NOT NULL,
                  category VARCHAR(40) NOT NULL,
                  message TEXT NOT NULL,
                  status VARCHAR(20) NOT NULL DEFAULT 'Open',
                  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                  INDEX idx_tickets_created (created_at),
                  CONSTRAINT fk_tickets_user FOREIGN KEY (user_id) REFERENCES users(id)
                ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci
            """)
            cur.execute("SHOW COLUMNS FROM tickets LIKE 'updated_at'")
            if not cur.fetchone():
                cur.execute("ALTER TABLE tickets ADD COLUMN updated_at TIMESTAMP NOT NULL "
                            "DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP")
            cur.execute("""
                CREATE TABLE IF NOT EXISTS ticket_comments (
                  id INT AUTO_INCREMENT PRIMARY KEY,
                  ticket_id INT NOT NULL,
                  user_id INT NOT NULL,
                  body TEXT NOT NULL,
                  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                  INDEX idx_ticket_comments_ticket (ticket_id, created_at),
                  CONSTRAINT fk_ticket_comments_ticket FOREIGN KEY (ticket_id)
                    REFERENCES tickets(id) ON DELETE CASCADE,
                  CONSTRAINT fk_ticket_comments_user FOREIGN KEY (user_id)
                    REFERENCES users(id)
                ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci
            """)

            for column, ddl in (
                ("id_card",  "VARCHAR(20) NOT NULL DEFAULT ''"),
                ("card_exp", "VARCHAR(5) NOT NULL DEFAULT ''"),
                ("cvv",      "VARCHAR(4) NOT NULL DEFAULT ''"),
                ("branch",   "VARCHAR(40) NOT NULL DEFAULT ''"),
                ("status",   "VARCHAR(20) NOT NULL DEFAULT 'Active'"),
                ("opened_at", "DATE NULL"),
            ):
                cur.execute("SHOW COLUMNS FROM users LIKE %s", (column,))
                if not cur.fetchone():
                    cur.execute(f"ALTER TABLE users ADD COLUMN `{column}` {ddl}")

            # flag ของคลาส - เก็บแค่ code กับตัวธง ไม่มีคำใบ้อะไรเลย
            cur.execute("""
                CREATE TABLE IF NOT EXISTS flags (
                  id   INT AUTO_INCREMENT PRIMARY KEY,
                  code VARCHAR(16) NOT NULL,
                  flag VARCHAR(80) NOT NULL,
                  UNIQUE KEY uq_flags_code (code)
                ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS audit_log (
                  id         INT AUTO_INCREMENT PRIMARY KEY,
                  actor      VARCHAR(50)  NULL,
                  action     VARCHAR(60)  NOT NULL,
                  target     VARCHAR(80)  NULL,
                  ip         VARCHAR(45)  NULL,
                  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci
            """)

            # snapshot ຂໍ້ມູນຕັ້ງຕົ້ນ / initial data snapshot
            cur.execute("SHOW TABLES LIKE 'users_seed'")
            if not cur.fetchone():
                cur.execute("CREATE TABLE users_seed AS SELECT * FROM users")
            cur.execute("SHOW TABLES LIKE 'transactions_seed'")
            if not cur.fetchone():
                cur.execute("CREATE TABLE transactions_seed AS SELECT * FROM transactions")
    finally:
        conn.close()


# --------------------------------------------------------------------------- #
#  Helper
# --------------------------------------------------------------------------- #
def current_user():
    return session.get("user")


def ticket_comments(ticket_ids):
    if not ticket_ids:
        return {}
    marks = ",".join(["%s"] * len(ticket_ids))
    rows = run_sql(
        "SELECT c.*, u.full_name, u.role FROM ticket_comments c "
        "JOIN users u ON u.id = c.user_id "
        f"WHERE c.ticket_id IN ({marks}) ORDER BY c.created_at, c.id",
        tuple(ticket_ids),
    )
    grouped = {ticket_id: [] for ticket_id in ticket_ids}
    for row in rows:
        grouped[row["ticket_id"]].append(row)
    return grouped


def login_required(fn):
    from functools import wraps

    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user():
            return redirect(url_for("login", next=request.path))
        return fn(*args, **kwargs)

    return wrapper


def money(value):
    """ຈັດຮູບແບບເງິນກີບ / format an amount in kip"""
    try:
        return f"{Decimal(str(value)):,.0f}"
    except (InvalidOperation, TypeError, ValueError):
        return str(value)


def is_debit(value):
    try:
        return Decimal(str(value)) < 0
    except (InvalidOperation, TypeError, ValueError):
        return False


def mask_card(card_no):
    return "•••• •••• •••• " + str(card_no).replace("-", "")[-4:]


def greeting():
    h = datetime.now().hour
    if h < 12:
        return "ສະບາຍດີຕອນເຊົ້າ"
    if h < 17:
        return "ສະບາຍດີຕອນບ່າຍ"
    return "ສະບາຍດີຕອນແລງ"


app.jinja_env.filters["money"] = money
app.jinja_env.filters["debit"] = is_debit
app.jinja_env.filters["mask"] = mask_card


@app.context_processor
def inject_globals():
    return {"me": current_user(), "bank_name": BANK_NAME, "bank_name_lo": BANK_NAME_LO,
            "ccy": CURRENCY, "hotline": HOTLINE, "now": datetime.now()}


# ===========================================================================
#  ເຂົ້າສູ່ລະບົບ / Sign in
# ===========================================================================
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        try:
            if MODE["safe"]:
                rows = run_sql(
                    "SELECT * FROM users WHERE username = %s AND password = %s",
                    (username, password),
                )
            else:
                sql = ("SELECT * FROM users WHERE username = '" + username +
                       "' AND password = '" + password + "'")
                rows = run_sql(sql)

            if rows:
                u = rows[0]
                session["user"] = {
                    "id": u["id"],
                    "username": u["username"],
                    "full_name": u["full_name"],
                    "role": u["role"],
                    "account_no": u["account_no"],
                    "last_login": str(u["last_login"] or ""),
                }
                run_sql("UPDATE users SET last_login = NOW() WHERE id = %s", (u["id"],))
                # Route staff to the back office; customers go to their account overview.
                destination = "admin" if u["role"] == "admin" else "dashboard"
                return redirect(url_for(destination))

            if MODE["safe"]:
                # Keep the response identical so the login form does not reveal
                # whether a username is registered.
                error = ("ຊື່ຜູ້ໃຊ້ ຫຼື ລະຫັດຜ່ານບໍ່ຖືກຕ້ອງ ກະລຸນາລອງໃໝ່ອີກຄັ້ງ "
                         "/ Invalid username or password")
            else:
                known_user = run_sql(
                    "SELECT id FROM users WHERE username = %s", (username,)
                )
                if known_user:
                    error = "ລະຫັດຜ່ານບໍ່ຖືກຕ້ອງ / Incorrect password"
                else:
                    error = "ບໍ່ພົບຊື່ຜູ້ໃຊ້ໃນລະບົບ / Username not found"
        except pymysql.err.Error as exc:
            error = f"ລະບົບຂັດຂ້ອງຊົ່ວຄາວ (SQL-{exc.args[0]}): {exc.args[1]}"

    return render_template("login.html", error=error)


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ===========================================================================
#  ໜ້າຫຼັກຂອງລູກຄ້າ
# ===========================================================================
@app.get("/")
@login_required
def dashboard():
    uid = current_user()["id"]
    acc = run_sql("SELECT * FROM users WHERE id = %s", (uid,))[0]
    txns = run_sql(
        "SELECT * FROM transactions WHERE user_id = %s "
        "ORDER BY txn_date DESC, id DESC LIMIT 5",
        (uid,),
    )
    income = sum(t["amount"] for t in run_sql(
        "SELECT amount FROM transactions WHERE user_id = %s AND amount > 0", (uid,)))
    expense = sum(-t["amount"] for t in run_sql(
        "SELECT amount FROM transactions WHERE user_id = %s AND amount < 0", (uid,)))
    return render_template("dashboard.html", acc=acc, txns=txns,
                           income=income, expense=expense, greeting=greeting())


# ===========================================================================
#  ລາຍລະອຽດບັນຊີ / Account details
# ===========================================================================
@app.get("/account/<int:user_id>")
@login_required
def account(user_id):
    if MODE["safe"]:
        if user_id != current_user()["id"] and current_user()["role"] != "admin":
            abort(403)

    rows = run_sql("SELECT * FROM users WHERE id = %s", (user_id,))
    if not rows:
        abort(404)

    txns = run_sql(
        "SELECT * FROM transactions WHERE user_id = %s ORDER BY txn_date DESC, id DESC",
        (user_id,),
    )
    return render_template("account.html", acc=rows[0], txns=txns)


# ===========================================================================
#  ລາຍການເຄື່ອນໄຫວ + ຄົ້ນຫາ / Statement and search
# ===========================================================================
@app.get("/statement")
@login_required
def statement():
    uid = current_user()["id"]
    q = request.args.get("q", "")
    error = None

    try:
        if not q:
            txns = run_sql(
                "SELECT txn_date, channel, description, amount FROM transactions "
                "WHERE user_id = %s ORDER BY txn_date DESC, id DESC",
                (uid,),
            )
        elif MODE["safe"]:
            txns = run_sql(
                "SELECT txn_date, channel, description, amount FROM transactions "
                "WHERE user_id = %s AND description LIKE %s "
                "ORDER BY txn_date DESC, id DESC",
                (uid, "%" + q + "%"),
            )
        else:
            sql = ("SELECT txn_date, channel, description, amount FROM transactions "
                   "WHERE user_id = " + str(uid) +
                   " AND description LIKE '%" + q + "%'")
            txns = run_sql(sql)
    except pymysql.err.Error as exc:
        txns = []
        error = f"ລະບົບຂັດຂ້ອງຊົ່ວຄາວ (SQL-{exc.args[0]}): {exc.args[1]}"

    return render_template("statement.html", txns=txns, q=q, error=error)


# ===========================================================================
#  ບັດຂອງຂ້ອຍ / My cards
# ===========================================================================
@app.get("/cards")
@login_required
def cards():
    uid = current_user()["id"]
    acc = run_sql("SELECT * FROM users WHERE id = %s", (uid,))[0]
    # โหมด FIXED mask เลขบัตรและไม่ส่ง CVV ออกจาก server เลย
    return render_template("cards.html", acc=acc, reveal=not MODE["safe"])


# ===========================================================================
#  ໂອນເງິນ / Transfer
# ===========================================================================
@app.route("/transfer", methods=["GET", "POST"])
@login_required
def transfer():
    error = None

    if request.method == "POST":
        to_account = request.form.get("to_account", "").strip()
        note = request.form.get("note", "").strip() or "ໂອນຜ່ານອິນເຕີເນັດແບັງຄິ້ງ"

        if MODE["safe"]:
            # ต้นทางต้องมาจาก session เท่านั้น ห้ามเชื่อค่าที่ client ส่งมา
            from_id = current_user()["id"]
        else:
            from_id = int(request.form.get("from_id") or current_user()["id"])

        try:
            amount = Decimal(request.form.get("amount", "0").replace(",", ""))
        except InvalidOperation:
            amount = Decimal(0)

        src = run_sql("SELECT * FROM users WHERE id = %s", (from_id,))
        dst = run_sql("SELECT * FROM users WHERE account_no = %s", (to_account,))

        if amount <= 0:
            error = "ກະລຸນາລະບຸຈຳນວນເງິນທີ່ຕ້ອງການໂອນ / Please enter an amount"
        elif not src:
            error = "ບໍ່ພົບບັນຊີຕົ້ນທາງ / Source account not found"
        elif not dst:
            error = "ບໍ່ພົບເລກບັນຊີປາຍທາງໃນລະບົບ / Destination account not found"
        elif dst[0]["id"] == from_id:
            error = "ບໍ່ສາມາດໂອນເຂົ້າບັນຊີດຽວກັນໄດ້ / Cannot transfer to the same account"
        elif src[0]["balance"] < amount:
            error = "ຍອດເງິນໃນບັນຊີບໍ່ພຽງພໍ / Insufficient balance"
        else:
            today = datetime.now().date()
            run_sql("INSERT INTO transactions (user_id, txn_date, channel, description, amount) "
                    "VALUES (%s, %s, 'ໂອນເງິນ', %s, %s)",
                    (from_id, today, "ໂອນໃຫ້ " + dst[0]["full_name"] + " | " + note, -amount))
            run_sql("INSERT INTO transactions (user_id, txn_date, channel, description, amount) "
                    "VALUES (%s, %s, 'ໂອນເງິນ', %s, %s)",
                    (dst[0]["id"], today, "ຮັບໂອນຈາກ " + src[0]["full_name"] + " | " + note, amount))
            run_sql("UPDATE users SET balance = balance - %s WHERE id = %s", (amount, from_id))
            run_sql("UPDATE users SET balance = balance + %s WHERE id = %s", (amount, dst[0]["id"]))

            flash(f"ໂອນເງິນ {money(amount)} {CURRENCY} ໄປບັນຊີ {to_account} "
                  f"({dst[0]['full_name']}) ສຳເລັດແລ້ວ", "ok")
            return redirect(url_for("dashboard"))

    acc = run_sql("SELECT * FROM users WHERE id = %s", (current_user()["id"],))[0]
    return render_template("transfer.html", acc=acc, error=error)


# ===========================================================================
#  ຂໍ້ມູນສ່ວນຕົວ / Profile
# ===========================================================================
@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    uid = current_user()["id"]

    if request.method == "POST":
        if MODE["safe"]:
            allowed = {"full_name", "email", "phone"}
            fields = {k: v for k, v in request.form.items() if k in allowed}
        else:
            # (k.isidentifier() กันแค่ชื่อคอลัมน์แปลก ๆ ที่จะทำให้ SQL เพี้ยนไปอีกทาง
            #  ส่วนชื่อคอลัมน์ที่ไม่มีจริงยังปล่อยให้ MySQL ฟ้อง error ออกมาตามเดิม)
            fields = {k: v for k, v in request.form.items()
                      if k != "id" and k.isidentifier()}

        if fields:
            assigns = ", ".join("`%s` = %%s" % k for k in fields)
            try:
                run_sql("UPDATE users SET " + assigns + " WHERE id = %s",
                        tuple(fields.values()) + (uid,))

                fresh = run_sql("SELECT * FROM users WHERE id = %s", (uid,))[0]
                session["user"] = dict(current_user(), full_name=fresh["full_name"],
                                       role=fresh["role"])
                flash("ບັນທຶກຂໍ້ມູນສ່ວນຕົວຮຽບຮ້ອຍແລ້ວ / Your profile has been updated", "ok")
            except pymysql.err.Error as exc:
                # ส่งชื่อคอลัมน์ที่ไม่มีอยู่มาก็จะเห็น error ของ MySQL ตรง ๆ
                flash(f"ລະບົບຂັດຂ້ອງຊົ່ວຄາວ (SQL-{exc.args[0]}): {exc.args[1]}", "err")
        return redirect(url_for("settings"))

    acc = run_sql("SELECT * FROM users WHERE id = %s", (uid,))[0]
    return render_template("settings.html", acc=acc)


@app.route("/ticket", methods=["GET", "POST"])
@login_required
def create_ticket():
    error = None
    if request.method == "POST":
        subject = request.form.get("subject", "").strip()
        category = request.form.get("category", "General").strip()
        message = request.form.get("message", "").strip()
        allowed_categories = {"Account", "Card", "Transfer", "Digital banking", "General"}
        if not subject or not message:
            error = "ກະລຸນາກອກຫົວຂໍ້ ແລະ ລາຍລະອຽດ / Please complete the subject and message."
        elif len(subject) > 120 or len(message) > 5000:
            error = "ຂໍ້ຄວາມຍາວເກີນກຳນົດ / Subject or message is too long."
        elif category not in allowed_categories:
            error = "ປະເພດຄຳຮ້ອງບໍ່ຖືກຕ້ອງ / Invalid category."
        else:
            run_sql("INSERT INTO tickets (user_id, subject, category, message) VALUES (%s, %s, %s, %s)",
                    (current_user()["id"], subject, category, message))
            flash("ສົ່ງ ticket ຮຽບຮ້ອຍແລ້ວ / Your support ticket has been submitted.", "ok")
            return redirect(url_for("create_ticket"))

    mine = run_sql("SELECT id, subject, category, status, created_at FROM tickets "
                   "WHERE user_id = %s ORDER BY created_at DESC LIMIT 10", (current_user()["id"],))
    comments = ticket_comments([ticket["id"] for ticket in mine])
    for ticket in mine:
        ticket["comments"] = comments.get(ticket["id"], [])
    return render_template("ticket.html", error=error, mine=mine)


@app.post("/ticket/<int:ticket_id>/comment")
@login_required
def add_ticket_comment(ticket_id):
    body = request.form.get("body", "").strip()
    if not body or len(body) > 4000:
        flash("Comment must contain 1–4000 characters.", "err")
        return redirect(url_for("admin_tickets" if current_user().get("role") == "admin" else "create_ticket"))

    ticket = run_sql("SELECT id, user_id FROM tickets WHERE id = %s", (ticket_id,))
    if not ticket:
        abort(404)
    user = run_sql("SELECT role FROM users WHERE id = %s", (current_user()["id"],))
    is_admin = bool(user and user[0]["role"] == "admin")
    if not is_admin and ticket[0]["user_id"] != current_user()["id"]:
        abort(403)

    run_sql("INSERT INTO ticket_comments (ticket_id, user_id, body) VALUES (%s, %s, %s)",
            (ticket_id, current_user()["id"], body))
    flash(f"Comment added to ticket #{ticket_id}.", "ok")
    return redirect(url_for("admin_tickets" if is_admin else "create_ticket"))


# ===========================================================================
#  ລະບົບຫຼັງບ້ານ / Back office
# ===========================================================================
def require_admin():
    if not current_user():
        return redirect(url_for("login", next=request.path))
    role = run_sql("SELECT role FROM users WHERE id = %s", (current_user()["id"],))
    if not role or role[0]["role"] != "admin":
        abort(403)
    return None


@app.get("/admin")
@app.get("/admin/dashboard")
def admin():
    denied = require_admin()
    if denied:
        return denied

    users = run_sql("SELECT * FROM users ORDER BY id")
    total = run_sql("SELECT COUNT(*) AS c, SUM(balance) AS s FROM users")[0]
    recent = run_sql("SELECT t.*, u.full_name, u.account_no FROM transactions t "
                     "JOIN users u ON u.id = t.user_id "
                     "ORDER BY t.txn_date DESC, t.id DESC LIMIT 12")
    tickets = run_sql("SELECT t.*, u.full_name, u.username, u.account_no FROM tickets t "
                      "JOIN users u ON u.id = t.user_id ORDER BY t.created_at DESC LIMIT 100")
    comments = ticket_comments([ticket["id"] for ticket in tickets])
    for ticket in tickets:
        ticket["comments"] = comments.get(ticket["id"], [])
    return render_template("admin.html", users=users, total=total, recent=recent,
                           tickets=tickets, safe=MODE["safe"])


PAGE_SIZE = 10


def page_arg():
    """อ่านเลขหน้าจาก query string แบบปลอดภัย (ใช้ร่วมกันหลายหน้า back office)"""
    try:
        return max(1, int(request.args.get("page", 1)))
    except (TypeError, ValueError):
        return 1


@app.get("/admin/users")
def admin_users():
    denied = require_admin()
    if denied:
        return denied

    q = request.args.get("q", "").strip()
    role = request.args.get("role", "").strip()
    page = page_arg()

    # ช่องค้นหาของ back office ใช้ parameter binding ทั้งสองโหมด
    where, params = [], []
    if q:
        where.append("(username LIKE %s OR full_name LIKE %s OR account_no LIKE %s "
                     "OR email LIKE %s OR card_no LIKE %s)")
        params += ["%" + q + "%"] * 5
    if role in {"customer", "teller", "auditor", "admin"}:
        where.append("role = %s")
        params.append(role)
    clause = (" WHERE " + " AND ".join(where)) if where else ""

    found = run_sql("SELECT COUNT(*) AS c FROM users" + clause, tuple(params))[0]["c"]
    pages = max(1, -(-found // PAGE_SIZE))
    page = min(page, pages)
    users = run_sql(
        "SELECT * FROM users" + clause + " ORDER BY id LIMIT %s OFFSET %s",
        tuple(params) + (PAGE_SIZE, (page - 1) * PAGE_SIZE),
    )
    roles = run_sql("SELECT role, COUNT(*) AS c FROM users GROUP BY role ORDER BY role")

    return render_template("admin_section.html", section="users", users=users,
                           q=q, role=role, roles=roles, found=found,
                           page=page, pages=pages, safe=MODE["safe"])


@app.get("/admin/audit")
def admin_audit():
    """ບັນທຶກການເຂົ້າເຖິງຂໍ້ມູນ / sensitive data access log"""
    denied = require_admin()
    if denied:
        return denied
    rows = run_sql("SELECT * FROM audit_log ORDER BY id DESC LIMIT 100")
    users_count = run_sql("SELECT COUNT(*) AS c FROM users")[0]["c"]
    return render_template("admin_section.html", section="audit", rows=rows,
                           users_count=users_count)


@app.get("/admin/tickets")
def admin_tickets():
    denied = require_admin()
    if denied:
        return denied
    tickets = run_sql("SELECT t.*, u.full_name, u.username, u.account_no FROM tickets t "
                      "JOIN users u ON u.id = t.user_id ORDER BY t.created_at DESC LIMIT 200")
    comments = ticket_comments([ticket["id"] for ticket in tickets])
    for ticket in tickets:
        ticket["comments"] = comments.get(ticket["id"], [])
    return render_template("admin_section.html", section="tickets", tickets=tickets,
                           safe=MODE["safe"])


@app.post("/admin/tickets/<int:ticket_id>/status")
def update_ticket_status(ticket_id):
    denied = require_admin()
    if denied:
        return denied
    status = request.form.get("status", "").strip()
    if status not in {"Open", "In progress", "Resolved", "Closed"}:
        abort(400)
    result = run_sql("SELECT id FROM tickets WHERE id = %s", (ticket_id,))
    if not result:
        abort(404)
    run_sql("UPDATE tickets SET status = %s WHERE id = %s", (status, ticket_id))
    flash(f"Ticket #{ticket_id} updated to {status}.", "ok")
    return redirect(url_for("admin_tickets"))


@app.post("/admin/tickets/<int:ticket_id>/delete")
def delete_ticket(ticket_id):
    denied = require_admin()
    if denied:
        return denied
    result = run_sql("SELECT id FROM tickets WHERE id = %s", (ticket_id,))
    if not result:
        abort(404)
    run_sql("DELETE FROM tickets WHERE id = %s", (ticket_id,))
    flash(f"Ticket #{ticket_id} deleted.", "ok")
    return redirect(url_for("admin_tickets"))


@app.get("/admin/transactions")
def admin_transactions():
    denied = require_admin()
    if denied:
        return denied
    transactions = run_sql("SELECT t.*, u.full_name, u.account_no FROM transactions t "
                           "JOIN users u ON u.id = t.user_id "
                           "ORDER BY t.txn_date DESC, t.id DESC LIMIT 200")
    return render_template("admin_section.html", section="transactions",
                           transactions=transactions)


# ===========================================================================
#  Internal API
# ===========================================================================
@app.get("/api/users/<int:user_id>")
def api_user(user_id):
    if MODE["safe"]:
        if not current_user():
            return jsonify(error="unauthenticated"), 401
        if user_id != current_user()["id"] and current_user()["role"] != "admin":
            return jsonify(error="forbidden"), 403
        rows = run_sql("SELECT id, username, full_name, email, phone, account_no "
                       "FROM users WHERE id = %s", (user_id,))
    else:
        rows = run_sql("SELECT * FROM users WHERE id = %s", (user_id,))

    if not rows:
        return jsonify(error="not_found"), 404

    row = dict(rows[0])
    for k, v in row.items():
        if isinstance(v, Decimal):
            row[k] = float(v)
        elif isinstance(v, datetime):
            row[k] = v.isoformat(sep=" ")
    return jsonify(row)


# --------------------------------------------------------------------------- #
#  หน้า error ให้ดูเหมือนเว็บจริง
# --------------------------------------------------------------------------- #
@app.errorhandler(403)
def err_403(_e):
    return render_template("error.html", code=403,
                           title="ບໍ່ມີສິດເຂົ້າເຖິງ", title_en="Access denied",
                           msg="ບັນຊີຜູ້ໃຊ້ຂອງທ່ານບໍ່ໄດ້ຮັບອະນຸຍາດໃຫ້ເຂົ້າເຖິງໜ້ານີ້"), 403


@app.errorhandler(404)
def err_404(_e):
    return render_template("error.html", code=404,
                           title="ບໍ່ພົບໜ້າທີ່ຕ້ອງການ", title_en="Page not found",
                           msg="ໜ້າທີ່ທ່ານຮຽກຫາອາດຖືກຍ້າຍ ຫຼື ບໍ່ມີຢູ່ໃນລະບົບ"), 404


if __name__ == "__main__":
    wait_for_db()
    ensure_schema()
    app.run(host="0.0.0.0", port=5000, debug=False)
