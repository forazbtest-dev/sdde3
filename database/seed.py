"""البيانات الأولية (أول تشغيل بس)"""
from werkzeug.security import generate_password_hash
import os
import secrets

def seed(c):
    if not c.execute("SELECT 1 FROM cashiers").fetchone():
        names = ["دكتور أحمد الشربيني", "دكتور سيف", "خالد المصري",
                 "الشيف يوسف جاد", "شيف محمد الحلو", "مدير أحمد الحسيني"]
        c.executemany("INSERT INTO cashiers(name,photo) VALUES(?,?)",
                      [(n, f"c{i}.jpg") for i, n in enumerate(names, 1)])
        m = "2026-12"
        K = 100
        # الرقمان المغلقان: أرقام وسطى مخفية في الصورة، عدّلها من صفحة أرقام التحويل
        rows = [("etisalat", "0114459•••7", "أحمد A", 200000, None, 200000, 1),
                ("etisalat", "01130281318", "محمد S", 200000, None, 20000, 0),
                ("etisalat", "01155561635", "أحمد S", 200000, None, 120000, 0),
                ("vodafone", "0101775•••2", "أحمد A", 200000, None, 200000, 1),
                ("vodafone", "01035530338", "خليل عادل", 60000, 10000, 35000, 0),
                ("vodafone", "01055808872", "خليل عادل", 60000, 10000, 30000, 0),
                ("instapay", "01010133958", "سيف سيف الدين", None, None, 0, 0)]
        c.executemany("""INSERT INTO wallets(type,number,owner,monthly,daily,opening_used,
                         opening_month,closed) VALUES(?,?,?,?,?,?,?,?)""",
                      [(t, n, o, mo and mo*K, d and d*K, u*K, m, cl) for t, n, o, mo, d, u, cl in rows])
    if not c.execute("SELECT 1 FROM settings WHERE key='password'").fetchone():
        pw = os.environ.get("ADMIN_PASSWORD") or secrets.token_urlsafe(9)
        c.execute("INSERT INTO settings VALUES('password',?)", (generate_password_hash(pw),))
        c.execute("INSERT INTO settings VALUES('secret',?)", (secrets.token_hex(32),))
        if not os.environ.get("ADMIN_PASSWORD"):
            print(f"\n*** كلمة مرور المالك (تظهر مرة واحدة): {pw}\n", flush=True)
