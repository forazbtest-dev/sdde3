"""الاتصال بقاعدة البيانات"""
from datetime import datetime
from datetime import timedelta
from flask import g
import sqlite3
from config import DB_PATH
from config import TZ

def connect():
    c = sqlite3.connect(DB_PATH, timeout=15, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA synchronous=NORMAL")
    return c


def business_day(now=None):
    # اليومية من 10 ص حتى 2 بعد منتصف الليل؛ بعد 2 ص تدخل اليوم الجديد
    return ((now or datetime.now(TZ)) - timedelta(hours=2)).date().isoformat()


def db():
    if "db" not in g:
        g.db = connect()
    return g.db


def close(_):
    c = g.pop("db", None)
    if c:
        c.close()   # أي معاملة غير مكتملة تتلغي تلقائياً
