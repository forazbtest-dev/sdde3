"""تهيئة قاعدة البيانات وقت التشغيل"""
from database.migrations import migrate
from database.seed import seed
from datetime import datetime
from datetime import timedelta
import os
import sqlite3
from config import DB_PATH
from config import LEGACY_DB
from config import TZ
from database import connect

def move_legacy_db():
    # ينسخ القاعدة القديمة من data/ مرة واحدة، والأصلية بتفضل نسخة احتياطية
    if os.environ.get("DB_PATH") or os.path.exists(DB_PATH) or not os.path.exists(LEGACY_DB):
        return
    old, new = sqlite3.connect(LEGACY_DB), sqlite3.connect(DB_PATH + ".tmp")
    old.backup(new)
    old.close()
    new.close()
    os.replace(DB_PATH + ".tmp", DB_PATH)


def init_db():
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    move_legacy_db()
    c = connect()
    c.execute("PRAGMA journal_mode=WAL")
    with open(os.path.join(os.path.dirname(__file__), "schema.sql"), encoding="utf-8") as f:
        c.executescript(f.read())
    migrate(c)
    c.execute("BEGIN IMMEDIATE")
    seed(c)
    # الأرشيف محفوظ 5 سنوات
    cutoff = (datetime.now(TZ) - timedelta(days=5*365+1)).date().isoformat()
    c.execute("DELETE FROM operations WHERE archived=1 AND day < ?", (cutoff,))
    c.execute("COMMIT")
    c.execute("COMMIT")
    secret = c.execute("SELECT value FROM settings WHERE key='secret'").fetchone()[0]
    c.close()
    return secret
