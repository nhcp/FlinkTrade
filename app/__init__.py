import os
from flask import Flask, session, jsonify
from werkzeug.middleware.proxy_fix import ProxyFix


def create_app():
    app = Flask(__name__, template_folder="../templates", static_folder="../static")

    from app.auth import init_db, get_secret_key
    app.secret_key = os.getenv('SECRET_KEY') or get_secret_key()

    # ── Session cookie config (required behind Cloudflare + Nginx) ────────────
    app.config['SESSION_COOKIE_SECURE']   = True
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    app.config['SESSION_COOKIE_NAME']     = 'flinktrade_session'

    # ── ProxyFix: trust Cloudflare/Nginx forwarded headers ───────────────────
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    init_db()
    from app.notifications import ensure_table as _ensure_notif_table
    _ensure_notif_table()

    # ── Rate limiting ────────────────────────────────────────────────────────
    try:
        from flask_limiter import Limiter
        from flask_limiter.util import get_remote_address
        limiter = Limiter(
            key_func=get_remote_address,
            app=app,
            default_limits=["200 per minute"],
            storage_uri="memory://",
        )
        app.extensions['limiter'] = limiter
    except ImportError:
        pass

    from app.routes import bp
    app.register_blueprint(bp)

    if 'limiter' in app.extensions:
        _lim = app.extensions['limiter']
        _lim.limit("5 per minute")(app.view_functions['main.api_login'])
        _lim.limit("3 per hour")(app.view_functions['main.api_signup'])

    # ── Security + cache headers ──────────────────────────────────────────────
    @app.after_request
    def add_security_headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options']        = 'SAMEORIGIN'
        response.headers['X-XSS-Protection']       = '1; mode=block'
        # Prevent Cloudflare from caching any Flask response (HTML, redirects, API)
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        return response

    @app.context_processor
    def inject_user():
        user_id = session.get('user_id')
        if user_id:
            return {'current_user': {
                'id':       user_id,
                'username': session.get('username', 'User'),
                'email':    session.get('email', ''),
            }}
        return {'current_user': None}

    return app
