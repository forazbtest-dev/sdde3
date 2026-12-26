"""مسارات auth"""
from flask import Blueprint
from flask import Response
from flask import g
from flask import jsonify
from flask import redirect
from flask import render_template
from flask import request
from flask import session
from werkzeug.security import check_password_hash
import secrets
import time
from core.security import admin_hash
from core.security import auth
from core.security import current_user
from datetime import datetime
from config import TZ
from database import db

bp = Blueprint("auth", __name__)
FAILS = {}


@bp.route("/login", methods=["GET", "POST"])
def login():
    err = None
    if request.method == "POST":
        ip, now = request.remote_addr, time.time()
        FAILS[ip] = [t for t in FAILS.get(ip, []) if now - t < 600]
        name = request.form.get("username", "").strip().lower()
        if name == "admin":
            uid, h = 0, admin_hash()
        else:
            u = db().execute("SELECT id,password FROM users WHERE username=? AND active=1", (name,)).fetchone()
            uid, h = (u["id"], u["password"]) if u else (None, None)
        if len(FAILS[ip]) >= 5:
            err = "محاولات كثيرة، انتظر 10 دقائق"
        elif h and check_password_hash(h, request.form.get("password", "")):
            session.clear()
            session.permanent = bool(request.form.get("remember"))
            session.update(uid=uid, v=h[-16:], csrf=secrets.token_hex(16))
            return redirect("/")
        else:
            FAILS[ip].append(now)
            err = "اسم المستخدم أو كلمة المرور غير صحيحة"
    elif current_user():
        return redirect("/")
    return render_template("login.html", err=err)


@bp.get("/")
@auth()
def index():
    return render_template("index.html", csrf=session["csrf"],
                           me={k: g.user[k] for k in ("id", "name", "role", "cashier_id")})


@bp.post("/logout")
@auth()
def logout():
    if g.user["id"]:
        now = datetime.now(TZ).isoformat(timespec="seconds")
        db().execute("UPDATE users SET last_seen=?,logout_at=?,shift_start=NULL WHERE id=?", (now, now, g.user["id"]))
    session.clear()
    return jsonify(ok=True)


@bp.get("/sw.js")
def sw():
    js = """self.addEventListener('notificationclick',e=>{e.notification.close();
e.waitUntil(clients.matchAll({type:'window'}).then(l=>l[0]?l[0].focus():clients.openWindow('/')))})"""
    return Response(js, mimetype="application/javascript")
