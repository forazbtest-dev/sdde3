"""الإشعارات"""
from datetime import datetime
from config import TZ

def notify(c, text, uid=None, role=None):
    c.execute("INSERT INTO notes(uid,role,text,created_at) VALUES(?,?,?,?)",
              (uid, role, text, datetime.now(TZ).isoformat(timespec="seconds")))
