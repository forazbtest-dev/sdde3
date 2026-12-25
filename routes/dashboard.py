"""مسارات dashboard"""
from flask import Blueprint
from flask import abort
from flask import current_app
from flask import g
from flask import jsonify
from flask import request
from core.security import auth
from database import business_day
from database import db
from services.limits import spent_today
from services.limits import used

bp = Blueprint("dashboard", __name__)


@bp.get("/api/state")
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


@bp.get("/api/notes")
@auth()
def notes():
    u = g.user
    rows = db().execute("""SELECT id,text,created_at FROM notes WHERE uid=? OR (uid IS NULL AND role=?)
                           ORDER BY id DESC LIMIT 20""", (u["id"], u["role"]))
    return jsonify(notes=[dict(r) for r in rows])


@bp.get("/photo/<int:cid>")
@auth()
def photo(cid):
    r = db().execute("SELECT photo FROM cashiers WHERE id=?", (cid,)).fetchone() or abort(404)
    return current_app.send_static_file(r["photo"])
