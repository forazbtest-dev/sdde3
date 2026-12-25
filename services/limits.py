"""حدود المحافظ"""


def used(c, wid, column, value):
    return c.execute(f"SELECT COALESCE(SUM(amount),0) FROM operations WHERE wallet_id=? AND {column}",
                     (wid, value)).fetchone()[0]


def spent_today(c, w, day):
    # adj_used: تصحيح المالك للمتبقي اليومي، وبيسقط مع يومية جديدة
    return used(c, w["id"], "day=?", day) + (w["adj_used"] if w["adj_day"] == day else 0)


def over_limit(c, w, day, amount):
    month = used(c, w["id"], "substr(day,1,7)=?", day[:7])
    month += w["opening_used"] if w["opening_month"] == day[:7] else 0
    return ((w["monthly"] is not None and month + amount > w["monthly"]) or
            (w["daily"] is not None and spent_today(c, w, day) + amount > w["daily"]))
