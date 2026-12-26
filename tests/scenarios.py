"""سيناريوهات صعبة: python tests/scenarios.py"""
import os, threading
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "smoke.py"), encoding="utf-8").read())
import random

def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)

def new(method="cod", kind="delivery", **k):
    d = dict(name="x", phone="01000000000", kind=kind, address="a", request="a", method=method, **k)
    return u.post("/order", data=d)

def price(i, cl=None, H=None, **k):
    return (cl or c).post(f"/api/web/{i}/price", json={"items": [["a", 50]], "fee": 10, **k}, headers=H or C)

check("نقدي للاستلام مرفوض", new(kind="pickup").status_code == 400)
check("رقم عربي مقبول", u.post("/order", data=dict(name="x", phone="٠١٠٠٠٠٠٠٠٠٠", kind="pickup", request="a", method="cash")).status_code == 200)
t = new().json["token"]; i = u.get("/order/" + t).json["id"]
check("تسعير نقدي من غير محفظة", price(i).status_code == 200)
check("تحصيل قبل موافقة العميل مرفوض", d.post(f"/api/web/{i}/collect", headers=D).status_code == 404)
u.post(f"/order/{t}/answer", data={"ok": "1"})
check("رفع صورة لطلب نقدي مرفوض", d.post(f"/api/web/{i}/pay", data={"sender": "1", "proof": shot(77)}, headers=D).status_code == 400)
check("الكاشير ما يحصلش نقدي", c.post(f"/api/web/{i}/collect", headers=C).status_code == 403)
codes = []
def go():
    x, H = login("d1", "123456")
    codes.append(x.post(f"/api/web/{i}/collect", headers=H).status_code)
ts = [threading.Thread(target=go) for _ in range(8)]; [x.start() for x in ts]; [x.join() for x in ts]
check("التحصيل مرة واحدة حتى مع 8 ضغطات", codes.count(200) == 1)
r = a.get("/api/report?span=week").json
check("الجرد: تحويل 100 + نقدي 60", sum(x["total"] for x in r["days"]) == 16000 and r["drivers"])
check("الجرد للأدمن بس", c.get("/api/report").status_code == 403)
check("تاريخ غلط", a.get("/api/report?date=zz").status_code == 400)
check("النقدي في فواتيري", any(x["wallet_number"] == "نقدي" for x in a.get("/api/invoices").json["rows"]))
check("الكاشير ما يسجلش عملية يدوي", c.post("/api/operations", data={}, headers=C).status_code == 403)
t2 = new().json["token"]
check("العميل يلغي قبل التسعير", u.post(f"/order/{t2}/answer", data={"ok": "0"}).status_code == 200)
check("موافقة على طلب ملغي مرفوضة", u.post(f"/order/{t2}/answer", data={"ok": "1"}).status_code == 409)
dup = a.post("/api/users", data=dict(name="z", username="z1", password="123456", role="cashier", cashier_id="1"), headers=A)
dup2 = a.post("/api/users", data=dict(name="z", username="z2", password="123456", role="cashier", cashier_id="1"), headers=A)
check("حسابين لنفس الكاشير مرفوض", dup2.status_code == 409)
big = io.BytesIO(); Image.effect_noise((2100, 2100), 90).convert("RGB").save(big, "PNG")
t3 = new("cash").json["token"]; i3 = u.get("/order/" + t3).json["id"]; price(i3, wallet_id=2); u.post(f"/order/{t3}/answer", data={"ok": "1"})
big.seek(0)
check("صورة كاميرا كبيرة (%.0f ميجا)" % (len(big.getvalue()) / 1e6), u.post(f"/order/{t3}/proof", data={"sender": "1", "proof": (big, "b.png")}).status_code == 200)
assert c.post("/logout", headers=C).status_code == 200
me = [x for x in a.get("/api/state").json["users"] if x["username"] == "c1"][0]
check("الخروج يظهر للأدمن", not me["online"] and me["logout_at"] and not me["shift_start"])
# قيم عشوائية على كل المسارات: ما ينفعش أي خطأ 500
junk = ["", "0", "-1", "abc", "9" * 30, "nan", "inf", None, [], {}, "' OR 1=1 --"]
bad500 = []
for rule in app.app.url_map.iter_rules():
    if rule.endpoint == "static": continue
    path = rule.rule.replace("<int:wid>", "2").replace("<int:oid>", "1").replace("<int:uid>", "99").replace("<int:cid>", "1").replace("<token>", t)
    if path == "/logout": continue
    for _ in range(25):
        body = {k: random.choice(junk) for k in random.sample(["monthly", "daily", "left", "items", "fee", "wallet_id", "cashier_id", "driver_id", "amount", "ref", "sender", "received", "active", "password", "closed", "number", "owner", "name", "phone", "kind", "method", "from", "date"], 9)}
        if "POST" in rule.methods:
            kw = {"json": body} if random.random() < .5 else {"data": {k: str(v) for k, v in body.items()}}
            code = a.post(path, headers=A, **kw).status_code
        else:
            code = a.get(path, query_string={k: str(v) for k, v in body.items()}).status_code
        if code >= 500: bad500.append((path, body))
check("مفيش أخطاء 500 مع بيانات عشوائية", not bad500)
for x in bad500[:4]: print(x)
