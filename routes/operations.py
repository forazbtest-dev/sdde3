"""مسارات operations"""
from datetime import datetime
from flask import Blueprint
from flask import Response
from flask import abort
from flask import jsonify
from flask import request
import hashlib
from config import TZ
from core.http import bad
from core.security import auth
from core.security import owner
from flask import g
from services.fraud import inspect
from database import business_day
from database import db
from services.limits import spent_today
from services.limits import used
from services.uploads import sniff

bp = Blueprint("operations", __name__)


@bp.post("/api/operations")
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
    if g.user["role"] == "cashier":
        cashier = g.user["cashier_id"]
    pix = None
    if img:
        try:
            pix = inspect(c, img)[0]
        except ValueError as e:
            return bad(str(e))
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
                 ref,amount,proof,proof_type,proof_sha,sender,pix) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
              (day, datetime.now(TZ).isoformat(timespec="seconds"), cashier, wid, w["number"],
               order_no, ref, amount, img, kind, sha, f.get("sender", "").strip()[:20], pix))
    c.execute("COMMIT")
    return jsonify(ok=True)


@bp.get("/proof/<int:oid>")
@auth("admin", "cashier")
def proof(oid):
    r = db().execute("SELECT proof,proof_type FROM operations WHERE id=?", (oid,)).fetchone()
    if not r or r["proof"] is None:
        abort(404)
    return Response(r["proof"], mimetype=r["proof_type"])


@bp.post("/api/rollover")
@owner
def rollover():
    n = db().execute("UPDATE operations SET archived=1 WHERE archived=0").rowcount
    return jsonify(ok=True, moved=n)
