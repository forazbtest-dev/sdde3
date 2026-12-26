"""الدخول والصلاحيات"""
from flask import g
from flask import jsonify
from flask import redirect
from flask import request
from flask import session
from functools import wraps
from datetime import datetime
from config import TZ
from database import db

def admin_hash():
    return db().execute("SELECT value FROM settings WHERE key='password'").fetchone()[0]


def current_user():
    uid = session.get("uid")
    if uid is None:
        return None
    if uid == 0:
        u = dict(id=0, name="المالك", role="admin", cashier_id=None, password=admin_hash())
    else:
        u = db().execute("SELECT * FROM users WHERE id=? AND active=1", (uid,)).fetchone()
    if u and uid:
        now = datetime.now(TZ)
        if not u["last_seen"] or (now - datetime.fromisoformat(u["last_seen"])).total_seconds() > 30:
            db().execute("UPDATE users SET last_seen=? WHERE id=?", (now.isoformat(timespec="seconds"), uid))
    # تغيير كلمة المرور أو إيقاف الحساب بيخرج كل الأجهزة
    return dict(u) if u and session.get("v") == u["password"][-16:] else None


def auth(*roles):
    def deco(f):
        @wraps(f)
        def w(*a, **k):
            g.user = current_user()
            if not g.user:
                if request.path.startswith("/api/"):
                    return jsonify(error="سجّل الدخول أولاً"), 401
                return redirect("/login")
            if roles and g.user["role"] not in roles:
                return jsonify(error="مش مسموح لحسابك"), 403
            if request.method == "POST" and request.headers.get("X-CSRF") != session["csrf"]:
                return jsonify(error="انتهت الجلسة، حدّث الصفحة"), 403
            return f(*a, **k)
        return w
    return deco


owner = auth("admin")
