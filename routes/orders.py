"""مسارات orders"""
from datetime import datetime
from flask import Blueprint
from flask import Response
from flask import abort
from flask import g
from flask import jsonify
from flask import request
from qrcode.image.svg import SvgPathFillImage
import hashlib
import io
import json
import os
import qrcode
from config import TZ
from core.http import bad
from core.security import auth
from database import business_day
from database import db
from services.limits import over_limit
from services.notifications import notify
from services.uploads import read_image

bp = Blueprint("orders", __name__)


@bp.post("/api/web/<int:oid>/price")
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


@bp.post("/api/web/<int:oid>/cancel")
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


@bp.post("/api/web/<int:oid>/reject-proof")
@auth("admin", "cashier")
def reject_proof(oid):
    db().execute("UPDATE web_orders SET status='accepted',proof=NULL WHERE id=? AND status='proof'", (oid,))
    return jsonify(ok=True)


@bp.post("/api/web/<int:oid>/pay")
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


@bp.get("/web-proof/<int:oid>")
@auth("admin", "cashier")
def web_proof(oid):
    r = db().execute("SELECT proof,proof_type FROM web_orders WHERE id=?", (oid,)).fetchone()
    if not r or r["proof"] is None:
        abort(404)
    return Response(r["proof"], mimetype=r["proof_type"])


@bp.get("/order-qr.svg")
@auth("admin", "cashier")
def order_link_qr():
    url = (os.environ.get("PUBLIC_URL") or request.url_root).rstrip("/") + "/order"
    buf = io.BytesIO()
    qrcode.make(url, image_factory=SvgPathFillImage).save(buf)
    return Response(buf.getvalue(), mimetype="image/svg+xml")
