"""مسارات wallets"""
from flask import Blueprint
from flask import jsonify
from flask import request
from core.http import bad
from core.security import auth
from core.security import owner
from database import business_day
from database import db
from services.limits import used
from services.uploads import qr_response
from services.uploads import sniff

bp = Blueprint("wallets", __name__)


@bp.post("/api/wallets/<int:wid>")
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


@bp.post("/api/wallets/<int:wid>/limits")
@owner
def wallet_limits(wid):
    j, c = request.get_json(silent=True) or {}, db()
    try:
        monthly, daily, left = (None if str(j.get(k, "")).strip() == "" else round(float(j[k]) * 100)
                                for k in ("monthly", "daily", "left"))
    except (ValueError, TypeError, OverflowError):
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


@bp.post("/api/wallets/<int:wid>/qr")
@owner
def upload_qr(wid):
    up = request.files.get("qr")
    img = up.read() if up else b""
    if not sniff(img):
        return bad("صورة الـ QR لازم تكون JPG أو PNG أو WEBP")
    db().execute("UPDATE wallets SET qr=?,qr_type=? WHERE id=?", (img, sniff(img), wid))
    return jsonify(ok=True)


@bp.get("/qr/<int:wid>")
@auth()
def qr(wid):
    return qr_response(wid)
