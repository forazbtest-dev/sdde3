"""الجرد اليومي والأسبوعي (للأدمن)"""
from datetime import date, timedelta

from flask import Blueprint, jsonify, request

from core.http import bad
from core.security import owner
from database import business_day, db

bp = Blueprint("reports", __name__)


@bp.get("/api/report")
@owner
def report():
    try:
        day = date.fromisoformat(request.args.get("date") or business_day())
    except ValueError:
        return bad("تاريخ غير صحيح")
    start = end = day
    if request.args.get("span") == "week":   # الأسبوع من السبت للجمعة
        start = day - timedelta(days=(day.weekday() - 5) % 7)
        end = start + timedelta(days=6)
    rng, c = (start.isoformat(), end.isoformat()), db()

    def rows(sql):
        return [dict(r) for r in c.execute(sql, rng)]

    web = """FROM web_orders w LEFT JOIN cashiers k ON k.id=w.cashier_id LEFT JOIN users u ON u.id=w.driver_id
             LEFT JOIN operations o ON o.id=w.op_id
             WHERE w.status='paid' AND COALESCE(w.paid_day,o.day) BETWEEN ? AND ?"""
    money = """SELECT day,cashier_id,amount e,0 cash FROM operations WHERE day BETWEEN ?1 AND ?2
               UNION ALL SELECT paid_day,cashier_id,0,total FROM web_orders
               WHERE status='paid' AND method='cod' AND paid_day BETWEEN ?1 AND ?2"""
    sums = "COUNT(*) n, SUM(e) electronic, SUM(cash) cash, SUM(e+cash) total"
    return jsonify(
        start=rng[0], end=rng[1],
        days=rows(f"SELECT day name,{sums} FROM ({money}) GROUP BY day ORDER BY day"),
        cashiers=rows(f"SELECT k.name,{sums} FROM ({money}) m JOIN cashiers k ON k.id=m.cashier_id GROUP BY k.id"),
        wallets=rows("""SELECT wallet_number name,COUNT(*) n,SUM(amount) total FROM operations
                        WHERE day BETWEEN ? AND ? GROUP BY wallet_number"""),
        drivers=rows(f"""SELECT COALESCE(u.name,'الإدارة') name,COUNT(*) n,SUM(w.fee) fee,
                         SUM(CASE WHEN w.method='cod' THEN w.total ELSE 0 END) cash {web} AND w.kind='delivery' GROUP BY u.id"""),
        pending=c.execute("SELECT COUNT(*) FROM web_orders WHERE status NOT IN('paid','cancelled')").fetchone()[0])
