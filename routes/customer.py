"""مسارات customer"""
from datetime import datetime
from flask import Blueprint
from flask import abort
from flask import jsonify
from flask import render_template
from flask import request
import secrets
import time
from config import TZ
from core.http import bad
from database import db
from services.notifications import notify
from services.uploads import qr_response
from services.uploads import read_image

bp = Blueprint("customer", __name__)
HITS = {}


def find(token):
    return db().execute("SELECT * FROM web_orders WHERE token=?", (token,)).fetchone() or abort(404)


@bp.get("/order")
def order_page():
    return render_template("order.html")


@bp.post("/order")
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


@bp.get("/order/<token>")
def order_status(token):
    o, c = find(token), db()
    out = {k: o[k] for k in ("id", "name", "kind", "request", "items", "fee", "total", "status")}
    if o["status"] == "accepted":
        w = c.execute("SELECT number,owner,qr IS NOT NULL has_qr FROM wallets WHERE id=? AND closed=0",
                      (o["wallet_id"],)).fetchone()
        out["wallet"] = dict(w) if w else None
    return jsonify(out)


@bp.get("/order/<token>/qr")
def order_qr(token):
    o = find(token)
    return qr_response(o["wallet_id"]) if o["status"] == "accepted" else abort(404)


@bp.post("/order/<token>/answer")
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


@bp.post("/order/<token>/proof")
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
