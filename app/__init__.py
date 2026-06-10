from flask import Flask, session, jsonify


def create_app():
    app = Flask(__name__, template_folder="../templates", static_folder="../static")

    from app.auth import init_db, get_secret_key
    app.secret_key = get_secret_key()
    init_db()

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
        # Stricter limits on auth endpoints (applied in routes via decorator)
        app.extensions['limiter'] = limiter
    except ImportError:
        pass   # flask-limiter not installed — skip silently

    from app.routes import bp
    app.register_blueprint(bp)

    # Stricter per-route rate limits (applied after blueprint so view functions exist)
    if 'limiter' in app.extensions:
        _lim = app.extensions['limiter']
        _lim.limit("5 per minute")(app.view_functions['main.api_login'])
        _lim.limit("3 per hour")(app.view_functions['main.api_signup'])

    # ── Security headers ─────────────────────────────────────────────────────
    @app.after_request
    def add_security_headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options']        = 'SAMEORIGIN'
        response.headers['X-XSS-Protection']       = '1; mode=block'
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
