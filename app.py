"""البيت السوري - نقطة تشغيل الموقع"""
import os
import posixpath
from datetime import timedelta

from flask import Flask, abort, request
from werkzeug.middleware.proxy_fix import ProxyFix

from core.security import current_user
from database import close, init_db
from routes import BLUEPRINTS

PUBLIC_STATIC = ("/static/css/", "/static/js/")


def create_app():
    app = Flask(__name__)
    app.secret_key = init_db()
    app.config.update(MAX_CONTENT_LENGTH=5 * 1024 * 1024, SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE="Lax",
                      SESSION_COOKIE_SECURE=os.environ.get("HTTPS") == "1",
                      PERMANENT_SESSION_LIFETIME=timedelta(days=30))
    if os.environ.get("TRUST_PROXY") == "1":
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    app.teardown_appcontext(close)

    @app.after_request
    def headers(r):
        r.headers["X-Content-Type-Options"] = "nosniff"
        r.headers["X-Frame-Options"] = "DENY"
        r.headers["Referrer-Policy"] = "no-referrer"
        r.headers["Cache-Control"] = "no-store"
        return r

    @app.before_request
    def protect_static():
        # صور الموظفين للمسجلين بس؛ ملفات التصميم والسكربت متاحة لصفحة العميل
        path = posixpath.normpath(request.path)
        if path.startswith("/static/") and not path.startswith(PUBLIC_STATIC) and not current_user():
            abort(404)

    for bp in BLUEPRINTS:
        app.register_blueprint(bp)
    return app


app = create_app()

if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 5000)))
