"""البيت السوري - نقطة تشغيل الموقع"""
import gzip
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
    app.config.update(MAX_CONTENT_LENGTH=15 * 1024 * 1024, SESSION_COOKIE_HTTPONLY=True,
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
        if request.path.startswith(PUBLIC_STATIC):
            r.headers["Cache-Control"] = "public, max-age=300"
            r.direct_passthrough = False
        else:
            r.headers["Cache-Control"] = "no-store"
        text = r.mimetype.startswith("text/") or r.mimetype in ("application/json", "application/javascript")
        if r.status_code == 200 and text and "gzip" in request.headers.get("Accept-Encoding", ""):
            data = r.get_data()
            if len(data) > 1000:
                r.set_data(gzip.compress(data, 5))
                r.headers["Content-Encoding"] = "gzip"
                r.headers["Vary"] = "Accept-Encoding"
        return r

    @app.before_request
    def protect_static():
        # صور الموظفين للمسجلين بس؛ ملفات التصميم والسكربت متاحة لصفحة العميل
        path = posixpath.normpath(request.path)
        if path.startswith("/static/") and not path.startswith(PUBLIC_STATIC) and not current_user():
            abort(404)

    @app.errorhandler(413)
    def too_big(_):
        return {"error": "الصورة كبيرة أوي، الحد 15 ميجا"}, 413

    for bp in BLUEPRINTS:
        app.register_blueprint(bp)
    return app


app = create_app()

if __name__ == "__main__":
    from waitress import serve
    serve(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 5000)),
          threads=6, connection_limit=1000, backlog=1024)
