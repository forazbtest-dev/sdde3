"""مسارات admin"""
from flask import Blueprint
from flask import jsonify
from flask import request
from werkzeug.security import generate_password_hash
import sqlite3
from core.http import bad
from core.security import owner
from datetime import datetime
from flask import g
from config import TZ
from core.security import auth
from services.uploads import read_image
from database import db

bp = Blueprint("admin", __name__)


@bp.get("/api/invoices")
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
    rows = [dict(r) for r in db().execute(sql, args)]
    # طلبات النقدي مالهاش رقم محفظة، فبتختفي لو بتفلتر برقم
    if not a.get("num"):
        sql = """SELECT o.id,o.created_at,o.id order_no,'' ref,o.total amount,'نقدي' wallet_number,'' sender,0 has_proof,
                 k.name cashier,o.name customer,o.kind,o.fee,o.items,u.name driver FROM web_orders o
                 JOIN cashiers k ON k.id=o.cashier_id LEFT JOIN users u ON u.id=o.driver_id
                 WHERE o.method='cod' AND o.status='paid'"""
        args = []
        for key, cond in (("from", "substr(o.created_at,1,16)>=?"), ("to", "substr(o.created_at,1,16)<=?"),
                          ("cashier", "o.cashier_id=?"), ("kind", "o.kind=?")):
            if a.get(key):
                sql += " AND " + cond
                args.append(a[key])
        rows += [dict(r) for r in db().execute(sql, args)]
    return jsonify(rows=sorted(rows, key=lambda r: r["created_at"], reverse=True))


@bp.post("/api/users")
@owner
def add_user():
    f, c = request.form, db()
    name, user = f.get("name", "").strip()[:60], f.get("username", "").strip().lower()[:30]
    pw, role = f.get("password", ""), f.get("role")
    if not name or not user or user == "admin" or len(pw) < 6 or role not in ("cashier", "delivery"):
        return bad("اكتب الاسم واسم المستخدم وكلمة مرور 6 حروف على الأقل")
    img, kind = read_image("photo")
    if img and not kind:
        return bad("الصورة لازم تكون JPG أو PNG أو WEBP")
    c.execute("BEGIN IMMEDIATE")
    if c.execute("SELECT 1 FROM users WHERE username=?", (user,)).fetchone():
        return bad("اسم المستخدم موجود", 409)
    cid = None
    if role == "cashier":
        cid = f.get("cashier_id", "")
        if not cid:
            cid = c.execute("INSERT INTO cashiers(name,photo) VALUES(?,'')", (name,)).lastrowid
        elif not c.execute("SELECT 1 FROM cashiers WHERE id=?", (cid,)).fetchone():
            return bad("الكاشير غير موجود")
        elif c.execute("SELECT 1 FROM users WHERE cashier_id=?", (cid,)).fetchone():
            return bad("الكاشير ده ليه حساب", 409)
        if img:
            c.execute("UPDATE cashiers SET photo_blob=?,photo_type=? WHERE id=?", (img, kind, cid))
    c.execute("INSERT INTO users(name,username,password,role,cashier_id) VALUES(?,?,?,?,?)",
              (name, user, generate_password_hash(pw), role, cid))
    c.execute("COMMIT")
    return jsonify(ok=True)


@bp.post("/api/users/<int:uid>/photo")
@owner
def user_photo(uid):
    img, kind = read_image("photo")
    if not kind:
        return bad("الصورة لازم تكون JPG أو PNG أو WEBP")
    db().execute("UPDATE cashiers SET photo_blob=?,photo_type=? WHERE id=(SELECT cashier_id FROM users WHERE id=?)",
                 (img, kind, uid))
    return jsonify(ok=True)


@bp.post("/api/shift")
@auth("cashier")
def shift():
    on = (request.get_json(silent=True) or {}).get("on")
    db().execute("UPDATE users SET shift_start=? WHERE id=?",
                 (datetime.now(TZ).isoformat(timespec="seconds") if on else None, g.user["id"]))
    return jsonify(ok=True)


@bp.post("/api/users/<int:uid>")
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
