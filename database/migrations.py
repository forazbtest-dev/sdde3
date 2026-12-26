"""ترقيات قاعدة البيانات. أي عمود جديد يتضاف هنا."""


def migrate(c):
    have = {r["name"] for r in c.execute("PRAGMA table_info(wallets)")}
    for col, typ in (("qr", "BLOB"), ("qr_type", "TEXT")):
        if col not in have:
            c.execute(f"ALTER TABLE wallets ADD COLUMN {col} {typ}")
    have = {r["name"] for r in c.execute("PRAGMA table_info(wallets)")}
    for col in ("adj_day TEXT", "adj_used INTEGER NOT NULL DEFAULT 0"):
        if col.split()[0] not in have:
            c.execute("ALTER TABLE wallets ADD COLUMN " + col)
    if "sender" not in {r["name"] for r in c.execute("PRAGMA table_info(operations)")}:
        c.execute("ALTER TABLE operations ADD COLUMN sender TEXT")
    c.execute("UPDATE users SET active=0 WHERE role='cashier' AND cashier_id IS NULL")   # الحساب الموحد القديم
    for table, cols in (("users", ("last_seen TEXT", "shift_start TEXT", "logout_at TEXT")),
                        ("cashiers", ("photo_blob BLOB", "photo_type TEXT")),
                        ("web_orders", ("method TEXT", "pix TEXT", "flags TEXT", "paid_day TEXT")),
                        ("operations", ("pix TEXT",))):
        have = {r["name"] for r in c.execute(f"PRAGMA table_info({table})")}
        for col in cols:
            if col.split()[0] not in have:
                c.execute(f"ALTER TABLE {table} ADD COLUMN {col}")
    c.execute("CREATE INDEX IF NOT EXISTS ops_pix ON operations(pix)")
