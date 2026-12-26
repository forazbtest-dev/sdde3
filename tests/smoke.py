"""اختبار سريع للدورة كلها: python tests/smoke.py"""
import io, os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.update(DB_PATH=os.path.join(tempfile.mkdtemp(), "t.db"), ADMIN_PASSWORD="secret123")
from PIL import Image
import app

def shot(n):
    b = io.BytesIO(); Image.new("RGB", (400, 700), (n, 9, 9)).save(b, "PNG"); b.seek(0); return (b, "s.png")

def login(u, p):
    c = app.app.test_client(); c.post("/login", data=dict(username=u, password=p))
    return c, {"X-CSRF": re.search(r'BOOT\d="([0-9a-f]{32})"', c.get("/").get_data(as_text=True))[1]}

a, A = login("admin", "secret123")
for u, role in (("c1", "cashier"), ("d1", "delivery")):
    assert a.post("/api/users", data=dict(name=u, username=u, password="123456", role=role, photo=shot(1)), headers=A).status_code == 200
c, C = login("c1", "123456"); d, D = login("d1", "123456"); u = app.app.test_client()
assert c.post("/api/shift", json={"on": True}, headers=C).status_code == 200

def order(method, wallet, img):
    t = u.post("/order", data=dict(name="x", phone="01000000000", kind="delivery", address="a", request="a", method=method)).json["token"]
    i = u.get("/order/" + t).json["id"]
    r = c.post(f"/api/web/{i}/price", json=dict(items=[["a", 80]], fee=20, wallet_id=wallet), headers=C)
    if r.status_code == 200:
        u.post(f"/order/{t}/answer", data={"ok": "1"})
    return i, r.status_code

assert order("instapay", 2, 1)[1] == 400          # كاش لعميل إنستا
assert order("cash", 7, 1)[1] == 400              # إنستا لعميل كاش
i, s = order("cash", 2, 1); assert s == 200
assert d.post(f"/api/web/{i}/pay", data={"sender": "010", "proof": shot(50)}, headers=D).status_code == 200
assert d.get("/api/state").json["orders"][0]["status"] == "proof"
pay = dict(sender="010", ref="r1", verified="1")
assert c.post(f"/api/web/{i}/pay", data={**pay, "received": "90"}, headers=C).status_code == 400
assert c.post(f"/api/web/{i}/pay", data={**pay, "received": "100"}, headers=C).status_code == 200
j, _ = order("cash", 2, 1)
assert d.post(f"/api/web/{j}/pay", data={"sender": "010", "proof": shot(50)}, headers=D).status_code == 400  # صورة مكررة
users = a.get("/api/state").json["users"]; assert any(x["online"] and x["shift_start"] for x in users)
assert a.get("/api/invoices").json["rows"][0]["fee"] == 2000
print("OK")
