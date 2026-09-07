import os
import time
from flask import Flask, session, jsonify, request
from werkzeug.middleware.proxy_fix import ProxyFix
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST, CollectorRegistry, multiprocess

http_requests_total = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"]
)

http_request_duration_seconds = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["endpoint"]
)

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

    from app.broker_credentials import init_tables as _init_broker_cred_tables
    _init_broker_cred_tables()

    from app.live_execution import init_tables as _init_live_execution_tables
    _init_live_execution_tables()

    from app.portfolio_view import init_tables as _init_portfolio_view_tables
    _init_portfolio_view_tables()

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

    # ── Persistent language preference ────────────────────────────────────
    # Landing on an explicit /de/... or /en/... URL records that choice in
    # the session (a signed cookie — app.secret_key is already set above),
    # so it survives across requests. A later request for a BARE path
    # (no prefix — e.g. an internal link nobody remembered to make
    # lang-aware, a stale bookmark, or the browser back button) is
    # redirected to its /de/ equivalent if one is registered and the
    # session prefers German; otherwise it renders English as always. No
    # stored preference + a bare path = English, unchanged from before —
    # see app/i18n.py's page_urls()/toggle_urls()/de_equivalent_path().
    from app.i18n import path_lang_prefix, de_equivalent_path
    from flask import redirect as _redirect

    @app.before_request
    def sync_lang_preference():
        prefix = path_lang_prefix(request.path)
        if prefix:
            session['lang'] = prefix
            return
        if request.method == 'GET' and session.get('lang') == 'de':
            target = de_equivalent_path(app, request.path)
            if target:
                if request.query_string:
                    target = f"{target}?{request.query_string.decode()}"
                return _redirect(target)

    if 'limiter' in app.extensions:
        _lim = app.extensions['limiter']
        _lim.limit("5 per minute")(app.view_functions['main.api_login'])
        _lim.limit("3 per hour")(app.view_functions['main.api_signup'])
        # Coarse per-IP backstop on top of broker_credentials.py's own
        # per-user 5/hour counter (which is the authoritative limit — see
        # RATE_LIMIT_MAX_ATTEMPTS there). This just blunts a single IP
        # hammering the endpoint across many accounts.
        _lim.limit("20 per hour")(app.view_functions['main.api_broker_connect'])
        _lim.limit("20 per hour")(app.view_functions['main.api_broker_reverify'])
        # Coarse per-IP backstop on top of app.portfolio_view's own
        # per-credential 8s cache (the authoritative rate limit there) —
        # blunts a single IP hammering the live-fetch endpoint directly
        # (bypassing the page's own reload cadence) across many accounts.
        _lim.limit("30 per minute")(app.view_functions['main.api_live_portfolio_overview'])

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

    # ── Prometheus metrics ──────────────────────────────────────────────────
    @app.before_request
    def start_metrics_timer():
        request._metrics_start_time = time.time()

    @app.after_request
    def record_metrics(response):
        if hasattr(request, "_metrics_start_time"):
            latency = time.time() - request._metrics_start_time
            http_request_duration_seconds.labels(endpoint=request.path).observe(latency)
        http_requests_total.labels(
            method=request.method,
            endpoint=request.path,
            status=response.status_code
        ).inc()
        return response

    @app.route("/metrics")
    def metrics():
        registry = CollectorRegistry()
        multiprocess.MultiProcessCollector(registry)
        return generate_latest(registry), 200, {"Content-Type": CONTENT_TYPE_LATEST}

    return app
