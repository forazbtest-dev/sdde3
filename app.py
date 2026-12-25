"""البيت السوري - نظام الدفع الإلكتروني (رابط المالك)"""
import hashlib, io, json, os, secrets, sqlite3, time
from datetime import datetime, timedelta
from functools import wraps
from zoneinfo import ZoneInfo
from flask import (Flask, Response, abort, g, jsonify, redirect,
                   render_template, request, session)
import qrcode
from qrcode.image.svg import SvgPathFillImage
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash, generate_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DB_PATH") or os.path.join(BASE, "data", "albait.db")
os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
TZ = ZoneInfo("Africa/Cairo")

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS cashiers(id INTEGER PRIMARY KEY, name TEXT NOT NULL, photo TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS wallets(
  id INTEGER PRIMARY KEY, type TEXT NOT NULL CHECK(type IN('etisalat','vodafone','instapay')),
  number TEXT NOT NULL, owner TEXT NOT NULL,
  monthly INTEGER, daily INTEGER,            -- بالقروش
  opening_used INTEGER NOT NULL DEFAULT 0, opening_month TEXT,
  closed INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS operations(
  id INTEGER PRIMARY KEY, day TEXT NOT NULL, created_at TEXT NOT NULL,
  cashier_id INTEGER NOT NULL REFERENCES cashiers(id),
  wallet_id INTEGER NOT NULL REFERENCES wallets(id),
  wallet_number TEXT NOT NULL,
  order_no TEXT NOT NULL, ref TEXT NOT NULL UNIQUE,
  amount INTEGER NOT NULL CHECK(amount > 0),
  proof BLOB, proof_type TEXT, proof_sha TEXT UNIQUE,
  archived INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS ops_day ON operations(day);
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, username TEXT NOT NULL UNIQUE,
  password TEXT NOT NULL, role TEXT NOT NULL, cashier_id INTEGER, active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, created_at TEXT NOT NULL, order_no TEXT NOT NULL,
  amount INTEGER NOT NULL, wallet_id INTEGER NOT NULL, cashier_id INTEGER NOT NULL, by_uid INTEGER NOT NULL,
  driver_id INTEGER, status TEXT NOT NULL DEFAULT 'pending');
CREATE TABLE IF NOT EXISTS web_orders(id INTEGER PRIMARY KEY, token TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL,
  name TEXT NOT NULL, phone TEXT NOT NULL, kind TEXT NOT NULL, address TEXT, request TEXT NOT NULL,
  items TEXT, fee INTEGER NOT NULL DEFAULT 0, total INTEGER, wallet_id INTEGER, cashier_id INTEGER,
  driver_id INTEGER, sender TEXT, proof BLOB, proof_type TEXT, status TEXT NOT NULL DEFAULT 'new', op_id INTEGER);
CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, uid INTEGER, role TEXT, text TEXT NOT NULL, created_at TEXT NOT NULL);
"""

def connect():
    c = sqlite3.connect(DB_PATH, timeout=15, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c

def business_day(now=None):
    # اليومية من 10 ص حتى 2 بعد منتصف الليل؛ بعد 2 ص تدخل اليوم الجديد
    return ((now or datetime.now(TZ)) - timedelta(hours=2)).date().isoformat()

def init_db():
    c = connect()
    c.execute("PRAGMA journal_mode=WAL")
    c.executescript(SCHEMA)
    have = {r["name"] for r in c.execute("PRAGMA table_info(wallets)")}
    for col, typ in (("qr", "BLOB"), ("qr_type", "TEXT")):
        if col not in have:
            c.execute(f"ALTER TABLE wallets ADD COLUMN {col} {typ}")
    have = {r["name"] for r in c.execute("PRAGMA table_info(wallets)")}
    for col in ("adj_day TEXT", "adj_used INTEGER NOT NULL DEFAULT 0"):
        if col.split()[0] not in have:
            c.execute("ALTER TABLE wallets ADD COLUMN " + col)
    if "sender" not in {r["name"] for r in c.execute("PRAGMA table_info(operations)")}:
        c.execute("ALTER TABLE operations ADD COLUMN sender TEXT")
    c.execute("UPDATE users SET active=0 WHERE role='cashier' AND username!='cashier'")
    c.execute("BEGIN IMMEDIATE")
    if not c.execute("SELECT 1 FROM cashiers").fetchone():
        names = ["دكتور أحمد الشربيني", "دكتور سيف", "خالد المصري",
                 "الشيف يوسف جاد", "شيف محمد الحلو", "مدير أحمد الحسيني"]
        c.executemany("INSERT INTO cashiers(name,photo) VALUES(?,?)",
                      [(n, f"c{i}.jpg") for i, n in enumerate(names, 1)])
        m = "2026-12"
        K = 100
        # الرقمان المغلقان: أرقام وسطى مخفية في الصورة، عدّلها من صفحة أرقام التحويل
        rows = [("etisalat", "0114459•••7", "أحمد A", 200000, None, 200000, 1),
                ("etisalat", "01130281318", "محمد S", 200000, None, 20000, 0),
                ("etisalat", "01155561635", "أحمد S", 200000, None, 120000, 0),
                ("vodafone", "0101775•••2", "أحمد A", 200000, None, 200000, 1),
                ("vodafone", "01035530338", "خليل عادل", 60000, 10000, 35000, 0),
                ("vodafone", "01055808872", "خليل عادل", 60000, 10000, 30000, 0),
                ("instapay", "01010133958", "سيف سيف الدين", None, None, 0, 0)]
        c.executemany("""INSERT INTO wallets(type,number,owner,monthly,daily,opening_used,
                         opening_month,closed) VALUES(?,?,?,?,?,?,?,?)""",
                      [(t, n, o, mo and mo*K, d and d*K, u*K, m, cl) for t, n, o, mo, d, u, cl in rows])
    if not c.execute("SELECT 1 FROM settings WHERE key='password'").fetchone():
        pw = os.environ.get("ADMIN_PASSWORD") or secrets.token_urlsafe(9)
        c.execute("INSERT INTO settings VALUES('password',?)", (generate_password_hash(pw),))
        c.execute("INSERT INTO settings VALUES('secret',?)", (secrets.token_hex(32),))
        if not os.environ.get("ADMIN_PASSWORD"):
            print(f"\n*** كلمة مرور المالك (تظهر مرة واحدة): {pw}\n", flush=True)
    # الأرشيف محفوظ 5 سنوات
    cutoff = (datetime.now(TZ) - timedelta(days=5*365+1)).date().isoformat()
    c.execute("DELETE FROM operations WHERE archived=1 AND day < ?", (cutoff,))
    c.execute("COMMIT")
    secret = c.execute("SELECT value FROM settings WHERE key='secret'").fetchone()[0]
    c.close()
    return secret

app = Flask(__name__)
app.secret_key = init_db()
app.config.update(MAX_CONTENT_LENGTH=5*1024*1024, SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=os.environ.get("HTTPS") == "1",
                  PERMANENT_SESSION_LIFETIME=timedelta(days=30))
FAILS, HITS = {}, {}
if os.environ.get("TRUST_PROXY") == "1":   # خلف nginx أو استضافة: عشان كل عميل يتحسب بعنوانه
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

def db():
    if "db" not in g:
        g.db = connect()
    return g.db

@app.teardown_appcontext
def close(_):
    c = g.pop("db", None)
    if c:
        c.close()   # أي معاملة غير مكتملة تتلغي تلقائياً

@app.after_request
def headers(r):
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["X-Frame-Options"] = "DENY"
    r.headers["Referrer-Policy"] = "no-referrer"
    r.headers["Cache-Control"] = "no-store"
    return r

def admin_hash():
    return db().execute("SELECT value FROM settings WHERE key='password'").fetchone()[0]

def current_user():
    uid = session.get("uid")
    if uid is None:
        return None
    if uid == 0:
        u = dict(id=0, name="المالك", role="admin", cashier_id=None, password=admin_hash())
    else:
        u = db().execute("SELECT * FROM users WHERE id=? AND active=1", (uid,)).fetchone()
    # تغيير كلمة المرور أو إيقاف الحساب بيخرج كل الأجهزة
    return dict(u) if u and session.get("v") == u["password"][-16:] else None

def auth(*roles):
    def deco(f):
        @wraps(f)
        def w(*a, **k):
            g.user = current_user()
            if not g.user:
                if request.path.startswith("/api/"):
                    return jsonify(error="سجّل الدخول أولاً"), 401
                return redirect("/login")
            if roles and g.user["role"] not in roles:
                return jsonify(error="مش مسموح لحسابك"), 403
            if request.method == "POST" and request.headers.get("X-CSRF") != session["csrf"]:
                return jsonify(error="انتهت الجلسة، حدّث الصفحة"), 403
            return f(*a, **k)
        return w
    return deco

owner = auth("admin")

@app.route("/login", methods=["GET", "POST"])
def login():
    err = None
    if request.method == "POST":
        ip, now = request.remote_addr, time.time()
        FAILS[ip] = [t for t in FAILS.get(ip, []) if now - t < 600]
        name = request.form.get("username", "").strip().lower()
        if name == "admin":
            uid, h = 0, admin_hash()
        else:
            u = db().execute("SELECT id,password FROM users WHERE username=? AND active=1", (name,)).fetchone()
            uid, h = (u["id"], u["password"]) if u else (None, None)
        if len(FAILS[ip]) >= 5:
            err = "محاولات كثيرة، انتظر 10 دقائق"
        elif h and check_password_hash(h, request.form.get("password", "")):
            session.clear()
            session.permanent = bool(request.form.get("remember"))
            session.update(uid=uid, v=h[-16:], csrf=secrets.token_hex(16))
            return redirect("/")
        else:
            FAILS[ip].append(now)
            err = "اسم المستخدم أو كلمة المرور غير صحيحة"
    elif current_user():
        return redirect("/")
    return render_template("login.html", err=err)

@app.get("/")
@auth()
def index():
    return render_template("index.html", csrf=session["csrf"],
                           me={k: g.user[k] for k in ("id", "name", "role", "cashier_id")})

@app.get("/photo/<int:cid>")
@auth()
def photo(cid):
    r = db().execute("SELECT photo FROM cashiers WHERE id=?", (cid,)).fetchone() or abort(404)
    return app.send_static_file(r["photo"])

@app.before_request
def protect_static():
    if request.path.startswith("/static/") and not current_user():
        abort(404)

def used(c, wid, column, value):
    return c.execute(f"SELECT COALESCE(SUM(amount),0) FROM operations WHERE wallet_id=? AND {column}",
                     (wid, value)).fetchone()[0]

def spent_today(c, w, day):
    # adj_used: تصحيح المالك للمتبقي اليومي، وبيسقط مع يومية جديدة
    return used(c, w["id"], "day=?", day) + (w["adj_used"] if w["adj_day"] == day else 0)

@app.get("/api/state")
@auth()
def state():
    c, today = db(), business_day()
    me = g.user
    admin = me["role"] == "admin"
    day = (request.args.get("day") if admin else None) or today
    cols = """o.id,o.day,o.created_at,o.order_no,o.ref,o.amount,o.cashier_id,o.wallet_number,
              o.archived,o.proof IS NOT NULL has_proof,k.name cashier"""
    frm = f"SELECT {cols} FROM operations o JOIN cashiers k ON k.id=o.cashier_id WHERE o.day=?"
    all_ops = [dict(r) for r in c.execute(frm + " ORDER BY o.id DESC", (day,))]
    current = [o for o in all_ops if not (day == today and o["archived"])]
    wallets = []
    for w in c.execute("SELECT * FROM wallets ORDER BY id"):
        w = dict(w)
        spent = used(c, w["id"], "substr(day,1,7)=?", today[:7])
        if w["opening_month"] == today[:7]:
            spent += w["opening_used"]
        w["remaining"] = None if w["monthly"] is None else max(0, w["monthly"] - spent)
        w["left_day"] = None if w["daily"] is None else max(0, w["daily"] - spent_today(c, w, today))
        w["has_qr"] = w.pop("qr") is not None
        w.pop("qr_type")
        if not admin:
            w = {k: w[k] for k in ("id", "type", "number", "owner", "closed", "has_qr")}
        wallets.append(w)
    sql = """SELECT o.id,o.created_at,o.name,o.phone,o.kind,o.address,o.request,o.items,o.fee,o.total,o.wallet_id,
             o.driver_id,o.sender,o.status,o.proof IS NOT NULL has_proof,w.number,w.owner FROM web_orders o
             LEFT JOIN wallets w ON w.id=o.wallet_id
             WHERE (o.status NOT IN('paid','cancelled') OR substr(o.created_at,1,10)>=?)"""
    args = [today]
    if me["role"] == "delivery":
        sql += " AND o.kind='delivery' AND o.status IN('accepted','proof','paid') AND (o.driver_id IS NULL OR o.driver_id=?)"
        args.append(me["id"])
    orders = [dict(r) for r in c.execute(sql + " ORDER BY o.id DESC", args)]
    drivers = [dict(r) for r in c.execute("SELECT id,name FROM users WHERE role='delivery' AND active=1")]
    cashiers = [dict(r) for r in c.execute("SELECT id,name FROM cashiers ORDER BY id")]
    if not admin:
        if me["role"] == "delivery":
            current, wallets, cashiers = [], [], []
        return jsonify(today=today, day=day, ops=current, wallets=wallets,
                       cashiers=cashiers, orders=orders, drivers=drivers)
    users = [dict(r) for r in c.execute("SELECT id,name,username,role,active FROM users WHERE role='delivery' ORDER BY id")]
    has_cashier = c.execute("SELECT 1 FROM users WHERE username='cashier' AND active=1").fetchone() is not None
    return jsonify(
        orders=orders, drivers=drivers, users=users, has_cashier=has_cashier,
        today=today, day=day, ops=current, archive_ops=all_ops, wallets=wallets,
        cashiers=cashiers,
        days=[dict(r) for r in c.execute("""SELECT day,COUNT(*) n,SUM(amount) total FROM operations
              WHERE archived=1 GROUP BY day ORDER BY day DESC""")],
        saved=c.execute("SELECT COUNT(*) FROM operations").fetchone()[0],
        open_count=c.execute("SELECT COUNT(*) FROM operations WHERE archived=0").fetchone()[0])

def bad(msg, code=400):
    return jsonify(error=msg), code

def sniff(b):
    if b.startswith(b"\xff\xd8\xff"): return "image/jpeg"
    if b.startswith(b"\x89PNG\r\n\x1a\n"): return "image/png"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP": return "image/webp"

@app.post("/api/operations")
@auth("admin", "cashier")
def add_operation():
    f = request.form
    order_no, ref = f.get("order_no", "").strip()[:40], f.get("ref", "").strip().upper()[:60]
    try:
        amount = round(float(f["amount"]) * 100)
        cashier, wid = int(f["cashier_id"]), int(f["wallet_id"])
    except (KeyError, ValueError, OverflowError):
        return bad("راجع البيانات المدخلة")
    if not order_no or not ref or not 0 < amount <= 100_000_000:
        return bad("راجع رقم الأوردر ورقم العملية والمبلغ")
    img, kind, sha = None, None, None
    up = request.files.get("proof")
    if up and up.filename:
        img = up.read()
        kind = sniff(img)
        if not kind:
            return bad("صورة التحويل لازم تكون JPG أو PNG أو WEBP")
        sha = hashlib.sha256(img).hexdigest()
    c, day = db(), business_day()
    c.execute("BEGIN IMMEDIATE")   # يمنع تجاوز الحد عند التسجيل المتزامن
    w = c.execute("SELECT * FROM wallets WHERE id=?", (wid,)).fetchone()
    if not w or not c.execute("SELECT 1 FROM cashiers WHERE id=?", (cashier,)).fetchone():
        return bad("الكاشير أو الرقم غير موجود")
    if w["closed"]:
        return bad("الرقم ده مغلق")
    if c.execute("SELECT 1 FROM operations WHERE ref=?", (ref,)).fetchone():
        return bad("رقم العملية مسجل قبل كده", 409)
    if sha and c.execute("SELECT 1 FROM operations WHERE proof_sha=?", (sha,)).fetchone():
        return bad("صورة التحويل دي اتستخدمت قبل كده", 409)
    month = used(c, wid, "substr(day,1,7)=?", day[:7])
    month += w["opening_used"] if w["opening_month"] == day[:7] else 0
    if w["monthly"] is not None and month + amount > w["monthly"]:
        return bad("المبلغ يتجاوز الحد الشهري للرقم")
    if w["daily"] is not None and spent_today(c, w, day) + amount > w["daily"]:
        return bad("المبلغ يتجاوز الحد اليومي للرقم")
    c.execute("""INSERT INTO operations(day,created_at,cashier_id,wallet_id,wallet_number,order_no,
                 ref,amount,proof,proof_type,proof_sha,sender) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
              (day, datetime.now(TZ).isoformat(timespec="seconds"), cashier, wid, w["number"],
               order_no, ref, amount, img, kind, sha, f.get("sender", "").strip()[:20]))
    c.execute("COMMIT")
    return jsonify(ok=True)

@app.get("/proof/<int:oid>")
@auth("admin", "cashier")
def proof(oid):
    r = db().execute("SELECT proof,proof_type FROM operations WHERE id=?", (oid,)).fetchone()
    if not r or r["proof"] is None:
        abort(404)
    return Response(r["proof"], mimetype=r["proof_type"])

@app.post("/api/rollover")
@owner
def rollover():
    n = db().execute("UPDATE operations SET archived=1 WHERE archived=0").rowcount
    return jsonify(ok=True, moved=n)

@app.post("/api/wallets/<int:wid>")
@owner
def edit_wallet(wid):
    j = request.get_json(silent=True) or {}
    c = db()
    if "closed" in j:
        c.execute("UPDATE wallets SET closed=? WHERE id=?", (1 if j["closed"] else 0, wid))
    if "owner" in j:
        name = str(j["owner"]).strip()[:60]
        if not name:
            return bad("اكتب اسم صاحب الرقم")
    if "number" in j:
        n = str(j["number"]).strip()
        if not (len(n) == 11 and n.isascii() and n.isdigit()):
            return bad("الرقم لازم يكون 11 رقم")
        c.execute("UPDATE wallets SET number=? WHERE id=?", (n, wid))
    if "owner" in j:
        c.execute("UPDATE wallets SET owner=? WHERE id=?", (name, wid))
    return jsonify(ok=True)

@app.post("/logout")
@auth()
def logout():
    session.clear()
    return jsonify(ok=True)

def notify(c, text, uid=None, role=None):
    c.execute("INSERT INTO notes(uid,role,text,created_at) VALUES(?,?,?,?)",
              (uid, role, text, datetime.now(TZ).isoformat(timespec="seconds")))

def over_limit(c, w, day, amount):
    month = used(c, w["id"], "substr(day,1,7)=?", day[:7])
    month += w["opening_used"] if w["opening_month"] == day[:7] else 0
    return ((w["monthly"] is not None and month + amount > w["monthly"]) or
            (w["daily"] is not None and spent_today(c, w, day) + amount > w["daily"]))

def read_image(field):
    up = request.files.get(field)
    img = up.read() if up and up.filename else None
    return (img, sniff(img)) if img else (None, None)

def find(token):
    return db().execute("SELECT * FROM web_orders WHERE token=?", (token,)).fetchone() or abort(404)

@app.get("/order")
def order_page():
    return render_template("order.html")

@app.post("/order")
def order_new():
    ip, now, f = request.remote_addr, time.time(), request.form
    HITS[ip] = [t for t in HITS.get(ip, []) if now - t < 600]
    if len(HITS[ip]) >= 30:
        return bad("طلبات كتير، استنى شوية", 429)
    name, phone = f.get("name", "").strip()[:60], f.get("phone", "").strip()[:15]
    kind, address = f.get("kind"), f.get("address", "").strip()[:200]
    text = f.get("request", "").strip()[:800]
    if not name or not text or not (phone.isdigit() and len(phone) == 11) or kind not in ("pickup", "delivery") or (kind == "delivery" and not address):
        return bad("اكتب الاسم ورقم الموبايل (11 رقم) والطلب، والعنوان لو توصيل")
    token, c = secrets.token_urlsafe(16), db()
    c.execute("INSERT INTO web_orders(token,created_at,name,phone,kind,address,request) VALUES(?,?,?,?,?,?,?)",
              (token, datetime.now(TZ).isoformat(timespec="seconds"), name, phone, kind, address, text))
    HITS[ip].append(now)
    for role in ("cashier", "admin"):
        notify(c, f"طلب جديد من {name}", role=role)
    return jsonify(token=token)

@app.get("/order/<token>")
def order_status(token):
    o, c = find(token), db()
    out = {k: o[k] for k in ("id", "name", "kind", "request", "items", "fee", "total", "status")}
    if o["status"] == "accepted":
        w = c.execute("SELECT number,owner,qr IS NOT NULL has_qr FROM wallets WHERE id=? AND closed=0",
                      (o["wallet_id"],)).fetchone()
        out["wallet"] = dict(w) if w else None
    return jsonify(out)

@app.get("/order/<token>/qr")
def order_qr(token):
    o = find(token)
    return qr_response(o["wallet_id"]) if o["status"] == "accepted" else abort(404)

@app.post("/order/<token>/answer")
def order_answer(token):
    o, c = find(token), db()
    status = "accepted" if request.form.get("ok") == "1" else "cancelled"
    if not c.execute("UPDATE web_orders SET status=? WHERE id=? AND status='priced'", (status, o["id"])).rowcount:
        return bad("الطلب اتغير، حدّث الصفحة", 409)
    text = f"طلب {o['id']}: العميل {'وافق على السعر' if status == 'accepted' else 'رفض السعر'}"
    notify(c, text, role="cashier")
    if status == "accepted" and o["kind"] == "delivery":
        notify(c, f"أوردر توصيل رقم {o['id']}", uid=o["driver_id"], role=None if o["driver_id"] else "delivery")
    return jsonify(ok=True)

@app.post("/order/<token>/proof")
def order_proof(token):
    o, c = find(token), db()
    img, kind = read_image("proof")
    sender = request.form.get("sender", "").strip()[:30]
    if not kind or not sender:
        return bad("اكتب الرقم اللي حولت منه وارفع صورة التحويل (JPG أو PNG أو WEBP)")
    if not c.execute("UPDATE web_orders SET status='proof',sender=?,proof=?,proof_type=? WHERE id=? AND status='accepted'",
                     (sender, img, kind, o["id"])).rowcount:
        return bad("الطلب اتغير، حدّث الصفحة", 409)
    notify(c, f"طلب {o['id']}: العميل رفع صورة التحويل", role="cashier")
    return jsonify(ok=True)

@app.post("/api/web/<int:oid>/price")
@auth("admin", "cashier")
def price_order(oid):
    j, c = request.get_json(silent=True) or {}, db()
    try:
        items = [[str(n)[:100], round(float(p) * 100)] for n, p in j["items"]]
        fee = round(float(j.get("fee") or 0) * 100)
        wid, cashier = int(j["wallet_id"]), int(j["cashier_id"])
        driver = int(j["driver_id"]) if j.get("driver_id") else None
        total = sum(p for _, p in items) + fee
    except (KeyError, ValueError, TypeError, OverflowError):
        return bad("اكتب سعر كل صنف")
    if not items or min(p for _, p in items) < 0 or fee < 0 or not 0 < total <= 100_000_000:
        return bad("راجع الأسعار")
    c.execute("BEGIN IMMEDIATE")
    w = c.execute("SELECT * FROM wallets WHERE id=? AND closed=0", (wid,)).fetchone()
    if not w or not c.execute("SELECT 1 FROM cashiers WHERE id=?", (cashier,)).fetchone():
        return bad("اختار الكاشير ورقم مفتوح")
    waiting = c.execute("""SELECT COALESCE(SUM(total),0) FROM web_orders WHERE wallet_id=? AND id!=?
                           AND status IN('priced','accepted','proof')""", (wid, oid)).fetchone()[0]
    if over_limit(c, w, business_day(), total + waiting):
        return bad("المبلغ يتجاوز حد الرقم، اختار رقم تاني")
    if not c.execute("""UPDATE web_orders SET items=?,fee=?,total=?,wallet_id=?,cashier_id=?,driver_id=?,status='priced'
                        WHERE id=? AND status IN('new','priced')""",
                     (json.dumps(items, ensure_ascii=False), fee, total, wid, cashier, driver, oid)).rowcount:
        return bad("الطلب اتغير", 409)
    c.execute("COMMIT")
    return jsonify(ok=True)

@app.post("/api/web/<int:oid>/cancel")
@auth("admin", "cashier")
def cancel_order(oid):
    c = db()
    o = c.execute("SELECT * FROM web_orders WHERE id=?", (oid,)).fetchone()
    if not o or o["status"] in ("paid", "cancelled"):
        return bad("الطلب مش متاح", 404)
    c.execute("UPDATE web_orders SET status='cancelled' WHERE id=?", (oid,))
    if o["kind"] == "delivery" and o["status"] in ("accepted", "proof"):
        notify(c, f"أوردر {oid} اتلغى", uid=o["driver_id"], role=None if o["driver_id"] else "delivery")
    return jsonify(ok=True)

@app.post("/api/web/<int:oid>/reject-proof")
@auth("admin", "cashier")
def reject_proof(oid):
    db().execute("UPDATE web_orders SET status='accepted',proof=NULL WHERE id=? AND status='proof'", (oid,))
    return jsonify(ok=True)

@app.post("/api/web/<int:oid>/pay")
@auth()
def pay_order(oid):
    c, f = db(), request.form
    ref, sender = f.get("ref", "").strip().upper()[:60], f.get("sender", "").strip()[:30]
    if not ref or not sender:
        return bad("اكتب رقم العملية والرقم اللي اتحول منه")
    img, kind = read_image("proof")
    if img and not kind:
        return bad("صورة التحويل لازم تكون JPG أو PNG أو WEBP")
    c.execute("BEGIN IMMEDIATE")
    o = c.execute("SELECT * FROM web_orders WHERE id=? AND status IN('accepted','proof')", (oid,)).fetchone()
    mine = o and (g.user["role"] != "delivery" or (o["kind"] == "delivery" and o["driver_id"] in (None, g.user["id"])))
    if not mine:
        return bad("الطلب مش متاح", 404)
    if not img:
        img, kind = o["proof"], o["proof_type"]
    sha = hashlib.sha256(img).hexdigest() if img else None
    if c.execute("SELECT 1 FROM operations WHERE ref=? OR proof_sha=?", (ref, sha)).fetchone():
        return bad("رقم العملية أو الصورة مسجلين قبل كده", 409)
    w = c.execute("SELECT * FROM wallets WHERE id=?", (o["wallet_id"],)).fetchone()
    day = business_day()
    if over_limit(c, w, day, o["total"]):
        notify(c, f"تنبيه: الرقم {w['number']} عدّى الحد", role="admin")
    op = c.execute("""INSERT INTO operations(day,created_at,cashier_id,wallet_id,wallet_number,order_no,ref,amount,
                      proof,proof_type,proof_sha,sender) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                   (day, datetime.now(TZ).isoformat(timespec="seconds"), o["cashier_id"], w["id"], w["number"],
                    str(oid), ref, o["total"], img, kind, sha, sender)).lastrowid
    driver = g.user["id"] if g.user["role"] == "delivery" else o["driver_id"]
    c.execute("UPDATE web_orders SET status='paid',sender=?,op_id=?,driver_id=?,proof=NULL WHERE id=?", (sender, op, driver, oid))
    for role in ("admin", "cashier"):
        notify(c, f"طلب {oid} اتسجل مدفوع", role=role)
    c.execute("COMMIT")
    return jsonify(ok=True)

@app.get("/web-proof/<int:oid>")
@auth("admin", "cashier")
def web_proof(oid):
    r = db().execute("SELECT proof,proof_type FROM web_orders WHERE id=?", (oid,)).fetchone()
    if not r or r["proof"] is None:
        abort(404)
    return Response(r["proof"], mimetype=r["proof_type"])

@app.get("/api/invoices")
@owner
def invoices():
    a = request.args
    sql = """SELECT o.id,o.created_at,o.order_no,o.ref,o.amount,o.wallet_number,o.sender,o.proof IS NOT NULL has_proof,
             k.name cashier,w.name customer,w.kind,w.fee,w.items,u.name driver FROM operations o
             JOIN cashiers k ON k.id=o.cashier_id LEFT JOIN web_orders w ON w.op_id=o.id
             LEFT JOIN users u ON u.id=w.driver_id WHERE 1=1"""
    args = []
    for key, cond in (("from", "substr(o.created_at,1,16)>=?"), ("to", "substr(o.created_at,1,16)<=?"),
                      ("cashier", "o.cashier_id=?"), ("kind", "COALESCE(w.kind,'manual')=?")):
        if a.get(key):
            sql += " AND " + cond
            args.append(a[key])
    if a.get("num"):
        sql += " AND (instr(o.wallet_number,?) OR instr(COALESCE(o.sender,''),?))"
        args += [a["num"], a["num"]]
    return jsonify(rows=[dict(r) for r in db().execute(sql + " ORDER BY o.id DESC", args)])

@app.post("/api/cashier-password")
@owner
def cashier_password():
    pw = str((request.get_json(silent=True) or {}).get("password", ""))
    if len(pw) < 6:
        return bad("كلمة المرور 6 حروف على الأقل")
    db().execute("""INSERT INTO users(name,username,password,role) VALUES('الكاشير','cashier',?,'cashier')
                    ON CONFLICT(username) DO UPDATE SET password=excluded.password,role='cashier',active=1""",
                 (generate_password_hash(pw),))
    return jsonify(ok=True)

@app.get("/order-qr.svg")
@auth("admin", "cashier")
def order_link_qr():
    url = (os.environ.get("PUBLIC_URL") or request.url_root).rstrip("/") + "/order"
    buf = io.BytesIO()
    qrcode.make(url, image_factory=SvgPathFillImage).save(buf)
    return Response(buf.getvalue(), mimetype="image/svg+xml")

@app.get("/api/notes")
@auth()
def notes():
    u = g.user
    rows = db().execute("""SELECT id,text,created_at FROM notes WHERE uid=? OR (uid IS NULL AND role=?)
                           ORDER BY id DESC LIMIT 20""", (u["id"], u["role"]))
    return jsonify(notes=[dict(r) for r in rows])

def qr_response(wid):
    r = db().execute("SELECT qr,qr_type FROM wallets WHERE id=?", (wid,)).fetchone()
    if not r or r["qr"] is None:
        abort(404)
    return Response(r["qr"], mimetype=r["qr_type"])

@app.get("/qr/<int:wid>")
@auth()
def qr(wid):
    return qr_response(wid)

@app.post("/api/wallets/<int:wid>/qr")
@owner
def upload_qr(wid):
    up = request.files.get("qr")
    img = up.read() if up else b""
    if not sniff(img):
        return bad("صورة الـ QR لازم تكون JPG أو PNG أو WEBP")
    db().execute("UPDATE wallets SET qr=?,qr_type=? WHERE id=?", (img, sniff(img), wid))
    return jsonify(ok=True)

@app.post("/api/users")
@owner
def add_user():
    j, c = request.get_json(silent=True) or {}, db()
    name, user = str(j.get("name", "")).strip()[:60], str(j.get("username", "")).strip().lower()[:30]
    pw, role = str(j.get("password", "")), j.get("role")
    if not name or not user or user in ("admin", "cashier") or len(pw) < 6:
        return bad("اكتب الاسم واسم مستخدم (غير admin و cashier) وكلمة مرور 6 حروف على الأقل")
    try:
        c.execute("INSERT INTO users(name,username,password,role) VALUES(?,?,?,'delivery')",
                  (name, user, generate_password_hash(pw)))
    except sqlite3.IntegrityError:
        return bad("اسم المستخدم موجود", 409)
    return jsonify(ok=True)

@app.post("/api/users/<int:uid>")
@owner
def edit_user(uid):
    j = request.get_json(silent=True) or {}
    if "active" in j:
        db().execute("UPDATE users SET active=? WHERE id=?", (1 if j["active"] else 0, uid))
    if "password" in j:
        if len(str(j["password"])) < 6:
            return bad("كلمة المرور 6 حروف على الأقل")
        db().execute("UPDATE users SET password=? WHERE id=?", (generate_password_hash(str(j["password"])), uid))
    return jsonify(ok=True)

@app.post("/api/wallets/<int:wid>/limits")
@owner
def wallet_limits(wid):
    j, c = request.get_json(silent=True) or {}, db()
    try:
        monthly, daily, left = (None if str(j.get(k, "")).strip() == "" else round(float(j[k]) * 100)
                                for k in ("monthly", "daily", "left"))
    except (ValueError, OverflowError):
        return bad("اكتب أرقام صحيحة")
    if any(v is not None and not 0 <= v <= 10_000_000_000 for v in (monthly, daily, left)):
        return bad("راجع المبالغ")
    if left is not None and (daily is None or left > daily):
        return bad("المتبقي اليومي لازم يكون أقل من أو يساوي الحد اليومي")
    c.execute("BEGIN IMMEDIATE")
    if not c.execute("UPDATE wallets SET monthly=?,daily=? WHERE id=?", (monthly, daily, wid)).rowcount:
        return bad("الرقم مش موجود", 404)
    if left is not None:
        day = business_day()
        c.execute("UPDATE wallets SET adj_day=?,adj_used=? WHERE id=?",
                  (day, daily - left - used(c, wid, "day=?", day), wid))
    c.execute("COMMIT")
    return jsonify(ok=True)

@app.get("/sw.js")
def sw():
    js = """self.addEventListener('notificationclick',e=>{e.notification.close();
e.waitUntil(clients.matchAll({type:'window'}).then(l=>l[0]?l[0].focus():clients.openWindow('/')))})"""
    return Response(js, mimetype="application/javascript")

if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 5000)))
