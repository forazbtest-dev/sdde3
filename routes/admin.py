"""مسارات admin"""
from flask import Blueprint
from flask import jsonify
from flask import request
from werkzeug.security import generate_password_hash
import sqlite3
from core.http import bad
from core.security import owner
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
    return jsonify(rows=[dict(r) for r in db().execute(sql + " ORDER BY o.id DESC", args)])


@bp.post("/api/cashier-password")
@owner
def cashier_password():
    pw = str((request.get_json(silent=True) or {}).get("password", ""))
    if len(pw) < 6:
        return bad("كلمة المرور 6 حروف على الأقل")
    db().execute("""INSERT INTO users(name,username,password,role) VALUES('الكاشير','cashier',?,'cashier')
                    ON CONFLICT(username) DO UPDATE SET password=excluded.password,role='cashier',active=1""",
                 (generate_password_hash(pw),))
    return jsonify(ok=True)


@bp.post("/api/users")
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
