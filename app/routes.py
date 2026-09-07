from flask import Blueprint, jsonify, request, render_template, session, redirect
from functools import wraps
from app.fetcher import get_candles, get_24h_stats, get_fear_greed_index, get_multi_coin_prices, get_crypto_news, get_top_coins, get_global_market, get_coin_detail, get_coin_chart
from app.indicators import run_all
from app.signals import generate_signal, get_combined_signal
from app.rules_engine import get_signal as get_rules_signal
from app.ml_model import get_signal as get_ml_signal, get_model_info
from app.trader import get_portfolio, open_trade, close_trade, close_all_positions, get_trades, reset_paper_account, get_version_stats
from app.risk_manager import get_risk_status
from app.billing import get_user_plan, set_user_plan, create_checkout_session, PLANS
from app.ib_tracker import record_click, get_click_stats, IB_REFERRAL_URL
from app.profit_share import (
    get_profit_share_status, get_invoices, is_bot_paused,
    handle_stripe_webhook as ps_stripe_webhook
)
from app.backtester import run_backtest
from app.auth import (create_user, verify_user, verify_email_token, new_verification_token,
                      get_user_by_email, setup_2fa, enable_2fa, disable_2fa, verify_2fa,
                      update_profile, change_password)
from app.email import send_verification_email, send_welcome_email
from app.crypto_keys import save_api_keys, get_api_keys, has_api_keys, delete_api_keys
from app.contact import save_message, send_contact_email, init_contact_table
init_contact_table()
import config, os, json, subprocess, signal as sig_module
from datetime import datetime, timedelta, timezone

bp = Blueprint('main', __name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ── Auth helpers ──────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('user_id'):
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Not authenticated'}), 401
            return redirect('/login')
        from flask import make_response
        resp = make_response(f(*args, **kwargs))
        resp.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        resp.headers['Pragma'] = 'no-cache'
        return resp
    return decorated

def strategy_lab_required(f):
    """Like login_required, but additionally requires the account's email to
    be on the Strategy Lab allowlist (app/strategy_lab_allowlist.py).
    Strategy Lab exposes internal trading-strategy performance data that
    isn't meant for every signed-up account — signup stays open; this only
    gates access to strategy-lab pages/APIs once logged in. A logged-in,
    non-allowlisted account gets an explicit 403 (page or JSON, matching
    login_required's split), not a silent redirect."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('user_id'):
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Not authenticated'}), 401
            return redirect('/login')
        from app.auth import get_user
        from app.strategy_lab_allowlist import is_allowed
        user = get_user(session['user_id'])
        if not user or not is_allowed(user.get('email')):
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Not authorized for Strategy Lab'}), 403
            return render_template('not_authorized.html'), 403
        from flask import make_response
        resp = make_response(f(*args, **kwargs))
        resp.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        resp.headers['Pragma'] = 'no-cache'
        return resp
    return decorated

def current_user_id():
    return session.get('user_id')


# ── Auth routes ───────────────────────────────
@bp.route('/login')
@bp.route('/en/login')
@bp.route('/de/login')
def login_page():
    if session.get('user_id'):
        return redirect('/')
    import app.i18n as i18n
    lang = i18n.resolve_lang(request.path)
    lang_urls = i18n.toggle_urls(i18n.page_urls('en')['login'], i18n.page_urls('de')['login'])
    return render_template('login.html', lang=lang, t=i18n.t('login', lang),
                           urls=i18n.page_urls(lang), lang_urls=lang_urls)

@bp.route('/signup')
@bp.route('/en/signup')
@bp.route('/de/signup')
def signup_page():
    if session.get('user_id'):
        return redirect('/')
    import app.i18n as i18n
    lang = i18n.resolve_lang(request.path)
    lang_urls = i18n.toggle_urls(i18n.page_urls('en')['signup'], i18n.page_urls('de')['signup'])
    return render_template('signup.html', lang=lang, t=i18n.t('signup', lang),
                           nav=i18n.nav(lang), urls=i18n.page_urls(lang), lang_urls=lang_urls)

@bp.route('/api/auth/signup', methods=['POST'])
def api_signup():
    import app.i18n as i18n
    data       = request.json
    username   = (data.get('username')  or '').strip()
    email      = (data.get('email')     or '').strip()
    password   = (data.get('password')  or '')
    full_name  = (data.get('full_name') or '').strip()
    phone      = (data.get('phone')     or '').strip()
    address    = (data.get('address')   or '').strip()
    country    = (data.get('country')   or '').strip()
    preferred_language = data.get('preferred_language') or i18n.resolve_lang(request.path)

    if not all([username, email, password]):
        return jsonify({'ok': False, 'error': 'Username, email and password are required'})
    if len(password) < 6:
        return jsonify({'ok': False, 'error': 'Password must be at least 6 characters'})

    result = create_user(username, email, password, full_name, phone, address,
                          country, preferred_language)
    if result['ok']:
        import config as _cfg
        if _cfg.EMAIL_VERIFICATION_REQUIRED:
            send_verification_email(result['email'], result['token'], username,
                                     lang=result['preferred_language'])
            return jsonify({'ok': True, 'verify': True, 'email': result['email']})
        return jsonify({'ok': True, 'redirect': '/login'})
    return jsonify(result)

@bp.route('/verify-email/<token>')
@bp.route('/en/verify-email/<token>')
@bp.route('/de/verify-email/<token>')
def verify_email(token):
    import app.i18n as i18n
    lang = i18n.resolve_lang(request.path)
    lang_urls = i18n.toggle_urls(f'/verify-email/{token}', f'/de/verify-email/{token}')
    t = i18n.t('verify_email', lang)
    urls = i18n.page_urls(lang)

    result = verify_email_token(token)
    if result == 'expired':
        return render_template('verify_email.html', status='expired', lang=lang, t=t, urls=urls, lang_urls=lang_urls)
    if not result:
        return render_template('verify_email.html', status='invalid', lang=lang, t=t, urls=urls, lang_urls=lang_urls)
    try:
        send_welcome_email(result['email'], result.get('username', ''),
                            lang=result.get('preferred_language') or 'en')
    except Exception:
        pass
    return render_template('verify_email.html', status='success', username=result.get('username', ''),
                           lang=lang, t=t, urls=urls, lang_urls=lang_urls)

@bp.route('/api/auth/resend-verification', methods=['POST'])
def api_resend_verification():
    data  = request.json
    email = (data.get('email') or '').strip().lower()
    if not email:
        return jsonify({'ok': False, 'error': 'Email required'})
    token = new_verification_token(email)
    if token:
        u     = get_user_by_email(email)
        uname = u['username'] if u else email
        ulang = (u.get('preferred_language') if u else None) or 'en'
        send_verification_email(email, token, uname, lang=ulang)
    return jsonify({'ok': True, 'message': 'If that email exists and is unverified, a new link has been sent.'})

@bp.route('/api/auth/login', methods=['POST'])
def api_login():
    data = request.json
    user = verify_user(data.get('email', ''), data.get('password', ''))
    if not user:
        return jsonify({'ok': False, 'error': 'Invalid email or password'})
    import config as _cfg
    if _cfg.EMAIL_VERIFICATION_REQUIRED and not user.get('email_verified'):
        return jsonify({'ok': False, 'unverified': True,
                        'error': 'Please verify your email before logging in.',
                        'email': user['email']})
    if user.get('totp_enabled'):
        session['pending_2fa_user'] = user['id']
        return jsonify({'ok': True, 'needs_2fa': True})
    session['user_id']  = user['id']
    session['username'] = user['username']
    session['email']    = user['email']
    needs_onboarding = not user.get('onboarding_done')
    return jsonify({'ok': True, 'needs_onboarding': needs_onboarding})

@bp.route('/api/auth/logout', methods=['POST'])
def api_logout():
    session.clear()
    return jsonify({'ok': True})

@bp.route('/logout')
def logout_page():
    session.clear()
    return redirect('/')




# ── 2FA routes ────────────────────────────────
@bp.route('/2fa-verify')
@bp.route('/en/2fa-verify')
@bp.route('/de/2fa-verify')
def twofa_verify_page():
    if not session.get('pending_2fa_user'):
        return redirect('/login')
    import app.i18n as i18n
    lang = i18n.resolve_lang(request.path)
    lang_urls = i18n.toggle_urls(i18n.page_urls('en')['twofa_verify'], i18n.page_urls('de')['twofa_verify'])
    return render_template('2fa_verify.html', lang=lang, t=i18n.t('twofa_verify', lang),
                           urls=i18n.page_urls(lang), lang_urls=lang_urls)

@bp.route('/api/auth/2fa/verify', methods=['POST'])
def api_2fa_verify():
    """Complete login for a user who has 2FA pending."""
    pending_id = session.get('pending_2fa_user')
    if not pending_id:
        return jsonify({'ok': False, 'error': 'No pending 2FA session'})
    code = (request.json or {}).get('code', '')
    if not verify_2fa(pending_id, code):
        return jsonify({'ok': False, 'error': 'Invalid code — try again'})
    from app.auth import get_user
    user = get_user(pending_id)
    session.pop('pending_2fa_user', None)
    session['user_id']  = user['id']
    session['username'] = user['username']
    session['email']    = user['email']
    return jsonify({'ok': True, 'needs_onboarding': not user.get('onboarding_done')})

@bp.route('/api/auth/2fa/setup', methods=['POST'])
@login_required
def api_2fa_setup():
    """Generate a new TOTP secret and return QR code (not yet active)."""
    return jsonify(setup_2fa(current_user_id()))

@bp.route('/api/auth/2fa/enable', methods=['POST'])
@login_required
def api_2fa_enable():
    """Activate 2FA after verifying the first code from the authenticator."""
    code = (request.json or {}).get('code', '')
    return jsonify(enable_2fa(current_user_id(), code))

@bp.route('/api/auth/2fa/disable', methods=['POST'])
@login_required
def api_2fa_disable():
    """Disable 2FA — requires current TOTP code to confirm."""
    code = (request.json or {}).get('code', '')
    return jsonify(disable_2fa(current_user_id(), code))

@bp.route('/api/auth/2fa/status')
@login_required
def api_2fa_status():
    from app.auth import get_user
    user = get_user(current_user_id())
    return jsonify({'enabled': bool(user and user.get('totp_enabled'))})


# ── API key routes ────────────────────────────
@bp.route('/api/user/api-keys', methods=['POST'])
@login_required
def api_save_keys():
    """Encrypt and store the user's Kraken API keys."""
    data       = request.json or {}
    api_key    = (data.get('api_key')    or '').strip()
    api_secret = (data.get('api_secret') or '').strip()
    if not api_key or not api_secret:
        return jsonify({'ok': False, 'error': 'Both api_key and api_secret are required'})
    return jsonify(save_api_keys(current_user_id(), api_key, api_secret))

@bp.route('/api/user/api-keys', methods=['DELETE'])
@login_required
def api_delete_keys():
    delete_api_keys(current_user_id())
    return jsonify({'ok': True})

@bp.route('/api/user/api-keys/status')
@login_required
def api_keys_status():
    return jsonify({'has_keys': has_api_keys(current_user_id())})


# ── Broker credentials (Phase 1: storage + UI only, not wired into
#    trading execution) ────────────────────────
@bp.route('/broker-keys')
@bp.route('/en/broker-keys')
@bp.route('/de/broker-keys')
@login_required
def broker_keys_page():
    import app.i18n as i18n
    lang = i18n.resolve_lang(request.path)
    lang_urls = i18n.toggle_urls(i18n.page_urls('en')['broker_keys'], i18n.page_urls('de')['broker_keys'])
    return render_template('broker_keys.html', server_ip=config.SERVER_PUBLIC_IP,
                           lang=lang, t=i18n.t('broker_keys', lang), lang_urls=lang_urls,
                           referral_links=i18n.REFERRAL_LINKS)

@bp.route('/api/broker/pairs')
@login_required
def api_broker_pairs():
    from app.broker_credentials import list_available_pairs
    return jsonify({'ok': True, 'pairs': list_available_pairs(), 'server_ip': config.SERVER_PUBLIC_IP})

@bp.route('/api/broker/connections')
@login_required
def api_broker_connections():
    from app.broker_credentials import list_connections
    return jsonify({'ok': True, 'connections': list_connections(current_user_id())})

@bp.route('/api/broker/connect', methods=['POST'])
@login_required
def api_broker_connect():
    from app.broker_credentials import connect_or_reconnect
    data = request.json or {}
    result = connect_or_reconnect(
        current_user_id(),
        broker=data.get('broker', ''),
        pair=data.get('pair', ''),
        api_key=data.get('api_key', ''),
        secret_key=data.get('secret_key', ''),
        passphrase=data.get('passphrase', ''),
        ip_address=request.remote_addr or '',
    )
    status_code = 429 if result.get('rate_limited') else (200 if result.get('ok') else 400)
    return jsonify(result), status_code

@bp.route('/api/broker/reverify/<int:cred_id>', methods=['POST'])
@login_required
def api_broker_reverify(cred_id):
    from app.broker_credentials import reverify
    result = reverify(cred_id, current_user_id(), ip_address=request.remote_addr or '')
    status_code = 429 if result.get('rate_limited') else (200 if result.get('ok') else 400)
    return jsonify(result), status_code

@bp.route('/api/broker/disconnect', methods=['POST'])
@login_required
def api_broker_disconnect():
    from app.broker_credentials import disconnect
    data = request.json or {}
    cred_id = data.get('id')
    if not cred_id:
        return jsonify({'ok': False, 'error': 'Missing connection id'}), 400
    result = disconnect(
        int(cred_id), current_user_id(),
        password=data.get('password', ''),
        totp_code=data.get('totp_code'),
        ip_address=request.remote_addr or '',
    )
    return jsonify(result), (200 if result.get('ok') else 401)


# ── Client portfolio dashboard (Phase 3) ───────
# Every function below operates on current_user_id() (the session's own
# user) only — app.portfolio_view's own queries are WHERE user_id=?
# throughout, same discipline as broker_credentials.py, so there is no
# credential-id or user-id parameter anywhere here a caller could
# manipulate to reach another user's data (the IDOR case Phase 1 was
# already checked against).
@bp.route('/live-portfolio')
@bp.route('/en/live-portfolio')
@bp.route('/de/live-portfolio')
@login_required
def live_portfolio_page():
    import app.i18n as i18n
    lang = i18n.resolve_lang(request.path)
    lang_urls = i18n.toggle_urls(i18n.page_urls('en')['live_portfolio'], i18n.page_urls('de')['live_portfolio'])
    return render_template('live_portfolio.html', lang=lang, t=i18n.t('live_portfolio', lang), lang_urls=lang_urls)

@bp.route('/api/live-portfolio/overview')
@login_required
def api_live_portfolio_overview():
    from app.portfolio_view import get_portfolio_overview
    return jsonify({'ok': True, 'connections': get_portfolio_overview(current_user_id())})

@bp.route('/api/live-portfolio/history')
@login_required
def api_live_portfolio_history():
    from app.portfolio_view import get_closed_trades, get_user_summary
    limit = min(max(request.args.get('limit', 100, type=int) or 100, 1), 500)
    return jsonify({
        'ok': True,
        'trades': get_closed_trades(current_user_id(), limit=limit),
        'summary': get_user_summary(current_user_id()),
    })

@bp.route('/api/live-portfolio/report')
@login_required
def api_live_portfolio_report():
    """On-demand PDF export (Phase 4). period comes from the client
    (daily/weekly/monthly, validated against a fixed allowlist below); the
    identity behind the report is ALWAYS current_user_id() — the session's
    own user, matching every other route in this section. There is no
    user_id/credential_id parameter here a client could pass to fetch
    someone else's report (the IDOR case this whole section is built
    around — see the block comment above live_portfolio_page()).

    Report language is the account's stored preferred_language, not the
    request path's lang — same precedent as transactional email (see
    send_verification_email's lang=ulang call above); app.report_pdf's
    module docstring has the full rationale."""
    from app.report_pdf import generate_portfolio_report_pdf
    from app.auth import get_user
    from flask import Response

    period = request.args.get('period', 'monthly')
    if period not in ('daily', 'weekly', 'monthly'):
        period = 'monthly'
    user_id = current_user_id()
    user = get_user(user_id) or {}
    lang = user.get('preferred_language') or 'en'

    pdf_bytes, filename = generate_portfolio_report_pdf(user_id, period, lang)
    return Response(
        pdf_bytes,
        mimetype='application/pdf',
        headers={'Content-Disposition': f'attachment; filename="{filename}"'},
    )


# ── Profile ───────────────────────────────────
@bp.route('/api/user/profile')
@login_required
def api_get_profile():
    from app.auth import get_user
    user = get_user(current_user_id())
    if not user:
        return jsonify({'ok': False, 'error': 'User not found'}), 404
    return jsonify({
        'ok':        True,
        'username':  user.get('username', ''),
        'email':     user.get('email', ''),
        'full_name': user.get('full_name') or '',
        'phone':     user.get('phone') or '',
        'address':   user.get('address') or '',
    })

@bp.route('/api/user/profile', methods=['POST'])
@login_required
def api_update_profile():
    data      = request.json or {}
    full_name = (data.get('full_name') or '').strip()
    phone     = (data.get('phone')     or '').strip()
    address   = (data.get('address')   or '').strip()
    email     = (data.get('email')     or '').strip()
    if not email:
        return jsonify({'ok': False, 'error': 'Email is required'})
    result = update_profile(current_user_id(), full_name, phone, address, email)
    if result['ok']:
        session['email'] = email
    return jsonify(result)

@bp.route('/api/user/change-password', methods=['POST'])
@login_required
def api_change_password():
    data             = request.json or {}
    current_password = data.get('current_password', '')
    new_password     = data.get('new_password', '')
    if not current_password or not new_password:
        return jsonify({'ok': False, 'error': 'Both current and new password are required'})
    return jsonify(change_password(current_user_id(), current_password, new_password))


# ── Onboarding ────────────────────────────────
@bp.route('/onboarding')
@bp.route('/en/onboarding')
@bp.route('/de/onboarding')
@login_required
def onboarding_page():
    from app.auth import get_user
    import app.i18n as i18n
    lang = i18n.resolve_lang(request.path)
    user = get_user(current_user_id())
    if user and user.get('onboarding_done'):
        return redirect(i18n.page_urls(lang)['home'])
    lang_urls = i18n.toggle_urls(i18n.page_urls('en')['onboarding'], i18n.page_urls('de')['onboarding'])
    return render_template('onboarding.html', lang=lang, t=i18n.t('onboarding', lang),
                           urls=i18n.page_urls(lang), lang_urls=lang_urls,
                           legal_placeholder_disclosure=i18n.LEGAL_PLACEHOLDER_DISCLOSURE)

@bp.route('/api/onboarding/complete', methods=['POST'])
@login_required
def api_onboarding_complete():
    import sqlite3 as _sq
    conn = _sq.connect(os.path.join(BASE_DIR, 'data', 'users.db'))
    conn.execute('UPDATE users SET onboarding_done=1 WHERE id=?', (current_user_id(),))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})


# ── Public performance page ───────────────────
# Risk-metric helpers and the expensive pooled computation now live in
# app.performance_data (shared with scripts/build_performance_cache.py,
# which precomputes api_performance()'s result on a cron interval — see
# that module's docstring).
@bp.route('/performance')
@bp.route('/en/performance')
@bp.route('/de/performance')
def performance_page():
    from app.performance_changelog import CHANGELOG
    import app.i18n as i18n
    last_updated = CHANGELOG[0]['date'] if CHANGELOG else None
    lang = i18n.resolve_lang(request.path)
    lang_urls = i18n.toggle_urls(i18n.page_urls('en')['performance'], i18n.page_urls('de')['performance'])
    return render_template('performance.html', last_updated=last_updated,
                           lang=lang, t=i18n.t('performance', lang), nav=i18n.nav(lang),
                           urls=i18n.page_urls(lang), lang_urls=lang_urls,
                           legal_placeholder_disclosure=i18n.LEGAL_PLACEHOLDER_DISCLOSURE,
                           legal_placeholder_performance_disclaimer=i18n.LEGAL_PLACEHOLDER_PERFORMANCE_DISCLAIMER)


@bp.route('/performance/changelog')
@bp.route('/en/performance/changelog')
@bp.route('/de/performance/changelog')
def performance_changelog_page():
    from app.performance_changelog import CHANGELOG
    import app.i18n as i18n
    lang = i18n.resolve_lang(request.path)
    lang_urls = i18n.toggle_urls(i18n.page_urls('en')['performance_changelog'], i18n.page_urls('de')['performance_changelog'])
    return render_template('performance_changelog.html', changelog=CHANGELOG,
                           lang=lang, t=i18n.t('performance_changelog', lang), nav=i18n.nav(lang),
                           urls=i18n.page_urls(lang), lang_urls=lang_urls)

@bp.route('/api/performance')
def api_performance():
    """Public endpoint — real paper-trading results for the market-making
    cohort shown on /performance: 8 pairs on MEXC plus 2 pairs on WEEX,
    pooled into one combined book. The actual computation
    (app.performance_data.compute_performance_data) is expensive — O(total
    pooled trades), ~22k+ round trips and growing — so it is NOT run here.
    It runs every 5 min from cron (scripts/build_performance_cache.py) and
    this route just serves that cached result, which is why this needs no
    per-request work beyond a file read."""
    from app.performance_data import get_cached_performance
    return jsonify(get_cached_performance())


@bp.route('/performance/<path:pair>')
@bp.route('/en/performance/<path:pair>')
@bp.route('/de/performance/<path:pair>')
def performance_detail_page(pair):
    """Public detail page for one of the 10 live market-making pairs listed
    on /performance (8 MEXC + 2 WEEX). Reuses the exact same
    get_live_research_detail() functions as the internal /strategy-lab
    detail pages (app/live_research.py / app/live_research_weex.py) — same
    data source, same per-trade adjustment-model wiring — just a public
    template. Deliberately restricted to the 10 base live pairs (exact
    match against PAIRS, not the flexible cohort/matrix key resolution the
    internal pages support) since only bare pairs are linked from
    /performance; those cohort/matrix instance pages stay internal-only.

    <pair> in the URL is a generic slug ('pair-a'..'pair-j'), never the real
    ticker — resolved back to the real symbol server-side (see
    app/pair_anonymizer.py). A raw ticker in this position no longer
    resolves to anything, by design."""
    from app.live_research import get_live_research_detail as mexc_detail, PAIRS as MEXC_PAIRS
    from app.live_research_weex import get_live_research_detail as weex_detail, PAIRS as WEEX_PAIRS
    from app.pair_anonymizer import resolve_slug, scrub, slug_for_key
    from app.performance_data import _within_last_24h, _breakdown_totals_pct
    import json as _json

    key = resolve_slug(pair)
    if key in MEXC_PAIRS:
        detail = mexc_detail(key)
    elif key in WEEX_PAIRS:
        detail = weex_detail(key)
    else:
        detail = None
    if not detail:
        return redirect('/performance')

    last_24h_closed = _within_last_24h(detail['closed_trades'])
    detail['last_24h'] = {
        'closed_count':  len(last_24h_closed),
        'open_count':    1 if detail.get('open_position') else 0,
        'breakdown':     _breakdown_totals_pct(last_24h_closed),
        'closed_trades': last_24h_closed,
    }

    # "Weakest performer" flag for the "What you should know" section —
    # derived from the same cached cohort win rates shown on /performance
    # (lowest win rate among pairs with a settled win rate), never a
    # hardcoded pair, so this tracks reality if the ranking ever changes.
    from app.performance_data import get_cached_performance
    cohort_pairs = get_cached_performance().get('pairs') or []
    rated = [p for p in cohort_pairs if p.get('win_rate') is not None]
    weakest_slug = min(rated, key=lambda p: p['win_rate'])['slug'] if rated else None
    detail['is_weakest'] = (weakest_slug == slug_for_key(key))

    detail = scrub(detail)

    import app.i18n as i18n
    lang = i18n.resolve_lang(request.path)
    lang_urls = i18n.toggle_urls(f'/performance/{pair}', f'/de/performance/{pair}')
    return render_template('performance_detail.html', pair=detail,
                           equity_json=_json.dumps(detail['equity']),
                           equity_adjusted_json=_json.dumps(detail.get('equity_adjusted') or []),
                           win_rate_curve_json=_json.dumps(detail.get('win_rate_curve') or []),
                           connect_href=i18n.page_urls(lang)['broker_keys'],
                           lang=lang, t=i18n.t('performance_detail', lang), nav=i18n.nav(lang),
                           urls=i18n.page_urls(lang), lang_urls=lang_urls,
                           legal_placeholder_disclosure=i18n.LEGAL_PLACEHOLDER_DISCLOSURE,
                           referral_link=i18n.REFERRAL_LINKS.get(detail['exchange']))


# ── Pages ─────────────────────────────────────
@bp.route('/')
@bp.route('/en')
@bp.route('/de')
def home():
    if session.get('user_id'):
        return redirect('/dashboard')
    from app.performance_data import get_cached_performance
    import app.i18n as i18n
    d = get_cached_performance()
    stats = {
        'pairs_count':  len(d.get('pairs') or []),
        'total_trades': d.get('total_trades'),
        'days_running': d.get('days_running'),
    }
    lang = i18n.resolve_lang(request.path)
    lang_urls = i18n.toggle_urls(i18n.page_urls('en')['home'], i18n.page_urls('de')['home'])
    return render_template('landing.html', stats=stats, lang=lang, t=i18n.t('landing', lang),
                           nav=i18n.nav(lang), urls=i18n.page_urls(lang), lang_urls=lang_urls,
                           legal_placeholder_disclosure=i18n.LEGAL_PLACEHOLDER_DISCLOSURE)

@bp.route('/dashboard')
@login_required
def dashboard():
    uid  = current_user_id()
    coin = getattr(config, 'DEFAULT_COIN', 'PI_XBTUSD')

    def _m(n):
        try:    return f'${float(n):,.2f}'
        except: return '$—'
    def _pp(n, signed=False):
        try:
            v = float(n); px = ('+' if v >= 0 else '') if signed else ''
            return f'{px}{v:.2f}%'
        except: return '—'
    def _nd(n, d=1):
        try:    return f'{float(n):.{d}f}'
        except: return '—'
    def _bar(pnl, lim):
        try:    return round(min(abs(float(pnl)) / max(abs(float(lim)), 0.01) * 100, 100), 1)
        except: return 0.0
    def _bcls(pct, weekly=False):
        if pct > 80: return 'bg-red-500'
        if pct > 50: return 'bg-yellow-500'
        return 'bg-blue-500' if weekly else 'bg-green-500'
    def _scls(s):
        if s == 'BUY':  return 'bg-green-600/40 text-green-300'
        if s == 'SELL': return 'bg-red-600/40 text-red-300'
        return 'bg-gray-700 text-gray-400'

    try:    port  = get_portfolio(user_id=uid)
    except: port  = {}
    try:    risk  = get_risk_status(user_id=uid)
    except: risk  = {}
    try:    stats = get_24h_stats(coin)
    except: stats = {}
    try:    fg    = get_fear_greed_index()
    except: fg    = {}
    try:    mlm   = get_model_info()
    except: mlm   = {}
    try:    sig   = get_combined_signal(coin)
    except: sig   = {}

    # Candle data embedded in page so chart renders without an API call
    try:
        import json as _json
        _df = get_candles(coin, interval='5m', limit=250)
        if _df is not None and not _df.empty:
            candles_json = _json.dumps([{
                'time': int(r['time'].timestamp()),
                'open': float(r['open']), 'high': float(r['high']),
                'low':  float(r['low']),  'close': float(r['close']),
                'volume': float(r['volume']),
            } for _, r in _df.iterrows()])
        else:
            candles_json = '[]'
    except Exception:
        candles_json = '[]'

    pnl_f  = float(port.get('total_pnl')  or 0)
    dp_f   = float(risk.get('daily_pnl')  or 0)
    wp_f   = float(risk.get('weekly_pnl') or 0)
    ver_a  = (sig.get('version_a') or {})
    ver_b  = (sig.get('version_b') or {})
    ml_s   = (sig.get('ml')        or {})
    rules  = (sig.get('rules')     or {})
    db_pct = _bar(dp_f, risk.get('daily_limit'))
    wb_pct = _bar(wp_f, risk.get('weekly_limit'))

    sv = dict(
        balance       = _m(port.get('balance')),
        pnl           = ('+' if pnl_f >= 0 else '') + f'${pnl_f:,.2f}',
        pnl_cls       = 'text-green-400' if pnl_f >= 0 else 'text-red-400',
        pnl_pct       = _pp(port.get('total_pnl_pct'), signed=True),
        trades        = f"{port.get('total_trades', 0)} trades",
        winrate       = f"{port.get('win_rate', 0)}%",
        wl            = f"{port.get('wins', 0)} W / {port.get('losses', 0)} L",
        fg_val        = str(fg['value']) if fg and fg.get('value') is not None else '—',
        fg_label      = (fg.get('label') or '—') if fg else '—',
        price         = _m(stats.get('price')),
        change        = _pp(stats.get('change_pct'), signed=True),
        change_up     = float(stats.get('change_pct') or 0) >= 0,
        high          = _m(stats.get('high_24h')),
        low           = _m(stats.get('low_24h')),
        vol           = f"{int(float(stats.get('volume_24h') or 0)):,}" if stats.get('volume_24h') else '—',
        sig_signal    = sig.get('signal') or 'HOLD',
        sig_badge_cls = 'buy-badge' if sig.get('signal') == 'BUY' else ('sell-badge' if sig.get('signal') == 'SELL' else 'hold-badge'),
        sig_reason    = sig.get('reason') or '—',
        sig_reasons   = list(rules.get('reasons') or sig.get('reasons') or []),
        sig_version   = sig.get('version'),
        ver_a_sig     = ver_a.get('signal') or 'HOLD',
        ver_a_cls     = _scls(ver_a.get('signal')),
        ver_a_reason  = ver_a.get('reason') or '—',
        ver_b_sig     = ver_b.get('signal') or 'HOLD',
        ver_b_cls     = _scls(ver_b.get('signal')),
        ver_b_reason  = ver_b.get('reason') or '—',
        ml_sig        = ml_s.get('signal') or '—',
        ml_conf       = f"({_nd(float(ml_s.get('confidence') or 0)*100, 0)}%)" if ml_s.get('confidence') is not None else '',
        rules_sig     = rules.get('signal') or '—',
        rsi           = _nd(rules.get('rsi')),
        risk_ok       = bool(risk.get('allowed', True)),
        risk_ok_cls   = 'bg-green-500/20 border border-green-500/40 text-green-400' if risk.get('allowed', True) else 'bg-red-500/20 border border-red-500/40 text-red-400',
        risk_dp       = ('+$' if dp_f >= 0 else '-$') + f'{abs(dp_f):.2f}',
        risk_dp_cls   = 'text-green-400' if dp_f >= 0 else 'text-red-400',
        risk_dl       = f"Limit: ${abs(float(risk.get('daily_limit') or 0)):,.0f}",
        risk_db_pct   = db_pct,
        risk_db_cls   = _bcls(db_pct),
        risk_wp       = ('+$' if wp_f >= 0 else '-$') + f'{abs(wp_f):.2f}',
        risk_wp_cls   = 'text-green-400' if wp_f >= 0 else 'text-red-400',
        risk_wl       = f"Limit: ${abs(float(risk.get('weekly_limit') or 0)):,.0f}",
        risk_wb_pct   = wb_pct,
        risk_wb_cls   = _bcls(wb_pct, weekly=True),
        risk_pos      = f"{risk.get('open_positions', 0)} / {risk.get('max_positions', 3)}",
        risk_dd       = _nd(risk.get('drawdown_pct')) + '%',
        risk_dd_cls   = 'text-red-400' if float(risk.get('drawdown_pct') or 0) > 10 else 'text-white',
        risk_block    = (risk.get('block_reason') or None) if not risk.get('allowed') else None,
        ml_name       = (mlm.get('model_name') or '—') if mlm else '—',
        ml_acc        = f"{float(mlm.get('accuracy') or 0)*100:.1f}%" if (mlm and mlm.get('accuracy')) else '—',
        ml_samples    = f"{int(mlm.get('n_samples') or 0):,} candles" if (mlm and mlm.get('n_samples')) else '—',
        ml_status     = 'Loaded' if (mlm and mlm.get('loaded')) else 'Not loaded',
        ml_status_cls = 'text-green-400' if (mlm and mlm.get('loaded')) else 'text-red-400',
    )
    return render_template('index.html', sv=sv, candles_json=candles_json)

@bp.route('/portfolio')
@login_required
def portfolio():
    return render_template('portfolio.html')

@bp.route('/history')
@login_required
def history():
    return render_template('history.html')

@bp.route('/backtest')
@login_required
def backtest_page():
    return render_template('backtest.html')

@bp.route('/account')
@login_required
def account_page():
    from app.auth import get_user
    return render_template('account.html', current_user=get_user(current_user_id()))

@bp.route('/settings')
@login_required
def settings_page():
    return render_template('settings.html')

@bp.route('/settings/2fa')
@login_required
def twofa_setup_page():
    return render_template('2fa_setup.html')


@bp.route('/how-it-works')
@bp.route('/en/how-it-works')
@bp.route('/de/how-it-works')
def how_it_works():
    import app.i18n as i18n
    lang = i18n.resolve_lang(request.path)
    lang_urls = i18n.toggle_urls(i18n.page_urls('en')['how_it_works'], i18n.page_urls('de')['how_it_works'])
    return render_template('how_it_works.html', lang=lang, t=i18n.t('how_it_works', lang), nav=i18n.nav(lang),
                           urls=i18n.page_urls(lang), lang_urls=lang_urls,
                           legal_placeholder_disclosure=i18n.LEGAL_PLACEHOLDER_DISCLOSURE)

@bp.route('/methodology')
@bp.route('/en/methodology')
@bp.route('/de/methodology')
def methodology_page():
    import app.i18n as i18n
    lang = i18n.resolve_lang(request.path)
    lang_urls = i18n.toggle_urls(i18n.page_urls('en')['methodology'], i18n.page_urls('de')['methodology'])
    return render_template('methodology.html', lang=lang, t=i18n.t('methodology', lang),
                           nav=i18n.nav(lang), urls=i18n.page_urls(lang), lang_urls=lang_urls,
                           legal_placeholder_disclosure=i18n.LEGAL_PLACEHOLDER_DISCLOSURE)

@bp.route('/faq')
@bp.route('/en/faq')
@bp.route('/de/faq')
def faq_page():
    import app.i18n as i18n
    lang = i18n.resolve_lang(request.path)
    lang_urls = i18n.toggle_urls(i18n.page_urls('en')['faq'], i18n.page_urls('de')['faq'])
    return render_template('faq.html', lang=lang, t=i18n.t('faq', lang), nav=i18n.nav(lang),
                           urls=i18n.page_urls(lang), lang_urls=lang_urls,
                           faq_answer_placeholder=i18n.LEGAL_PLACEHOLDER_FAQ_ANSWER,
                           legal_placeholder_disclosure=i18n.LEGAL_PLACEHOLDER_DISCLOSURE)

@bp.route('/legal/terms')
@bp.route('/en/legal/terms')
@bp.route('/de/legal/terms')
def legal_terms():
    import app.i18n as i18n
    lang = i18n.resolve_lang(request.path)
    lang_urls = i18n.toggle_urls(i18n.page_urls('en')['terms'], i18n.page_urls('de')['terms'])
    return render_template('legal/terms.html', lang=lang, t=i18n.t('terms', lang),
                           nav=i18n.nav(lang), urls=i18n.page_urls(lang), lang_urls=lang_urls)

@bp.route('/legal/privacy')
@bp.route('/en/legal/privacy')
@bp.route('/de/legal/privacy')
def legal_privacy():
    import app.i18n as i18n
    lang = i18n.resolve_lang(request.path)
    lang_urls = i18n.toggle_urls(i18n.page_urls('en')['privacy'], i18n.page_urls('de')['privacy'])
    return render_template('legal/privacy.html', lang=lang, t=i18n.t('privacy', lang),
                           nav=i18n.nav(lang), urls=i18n.page_urls(lang), lang_urls=lang_urls)

@bp.route('/legal/risk')
@bp.route('/en/legal/risk')
@bp.route('/de/legal/risk')
def legal_risk():
    import app.i18n as i18n
    lang = i18n.resolve_lang(request.path)
    lang_urls = i18n.toggle_urls(i18n.page_urls('en')['risk'], i18n.page_urls('de')['risk'])
    return render_template('legal/risk.html', lang=lang, t=i18n.t('risk', lang),
                           nav=i18n.nav(lang), urls=i18n.page_urls(lang), lang_urls=lang_urls)

@bp.route('/pricing')
@bp.route('/en/pricing')
@bp.route('/de/pricing')
def pricing_page():
    import app.i18n as i18n
    lang = i18n.resolve_lang(request.path)
    lang_urls = i18n.toggle_urls(i18n.page_urls('en')['pricing'], i18n.page_urls('de')['pricing'])
    return render_template('pricing.html', plans=PLANS, lang=lang, t=i18n.t('pricing', lang),
                           nav=i18n.nav(lang), urls=i18n.page_urls(lang), lang_urls=lang_urls,
                           legal_placeholder_disclosure=i18n.LEGAL_PLACEHOLDER_DISCLOSURE)

@bp.route('/billing')
@login_required
def billing_page():
    return render_template('billing.html')

@bp.route('/logs')
@login_required
def logs_page():
    return render_template('logs.html')

@bp.route('/markets')
@login_required
def markets_page():
    return render_template('markets.html')


# ── API: Market Data ──────────────────────────
@bp.route('/api/prices')
@login_required
def api_prices():
    return jsonify(get_multi_coin_prices())

@bp.route('/api/candles')
def api_candles():
    symbol   = request.args.get('symbol', config.DEFAULT_COIN)
    interval = request.args.get('interval', config.TIMEFRAME)
    limit_map = {'1m':300,'3m':300,'5m':250,'15m':200,'30m':150,'1h':150,'2h':100,'4h':100,'1d':100}
    limit = limit_map.get(interval, 200)
    df = get_candles(symbol, interval=interval, limit=limit)
    if df is None:
        return jsonify({'error': 'Failed to fetch candles'}), 500
    candles = []
    for _, row in df.iterrows():
        candles.append({'time': int(row['time'].timestamp()), 'open': row['open'],
                        'high': row['high'], 'low': row['low'], 'close': row['close'], 'volume': row['volume']})
    return jsonify(candles)

@bp.route('/api/signal')
@login_required
def api_signal():
    symbol   = request.args.get('symbol', config.DEFAULT_COIN)
    interval = request.args.get('interval', config.TIMEFRAME)
    df = get_candles(symbol, interval=interval)
    if df is None:
        return jsonify({'error': 'Failed to fetch data'}), 500
    _, latest = run_all(df)
    return jsonify(generate_signal(latest))

@bp.route('/api/rules-signal')
@login_required
def api_rules_signal():
    symbol = request.args.get('symbol', config.DEFAULT_COIN)
    return jsonify(get_rules_signal(symbol))


@bp.route('/api/ml-signal')
@login_required
def api_ml_signal():
    symbol = request.args.get('symbol', config.DEFAULT_COIN)
    return jsonify(get_ml_signal(symbol))


@bp.route('/api/ml-info')
@login_required
def api_ml_info():
    return jsonify(get_model_info())


@bp.route('/api/combined-signal')
@login_required
def api_combined_signal():
    symbol = request.args.get('symbol', config.DEFAULT_COIN)
    return jsonify(get_combined_signal(symbol))


@bp.route('/api/version-stats')
@login_required
def api_version_stats():
    return jsonify(get_version_stats(user_id=current_user_id()))


@bp.route('/api/risk-status')
@login_required
def api_risk_status():
    data = get_risk_status(user_id=current_user_id())
    # 'lab' carries per-strategy Strategy Lab P&L/drawdown data — only attach
    # it for allowlisted accounts, same gate as /strategy-lab itself, since
    # this route is otherwise general-purpose and not under strategy_lab_required.
    from app.auth import get_user
    from app.strategy_lab_allowlist import is_allowed
    user = get_user(session['user_id']) if session.get('user_id') else None
    if user and is_allowed(user.get('email')):
        try:
            from app.strategy_lab import get_lab_risk_status
            data['lab'] = get_lab_risk_status()
        except Exception:
            pass
    return jsonify(data)


@bp.route('/api/account-balance')
@login_required
def api_account_balance():
    if config.TRADING_MODE != 'live':
        return jsonify({'status': 'paper', 'message': 'Set TRADING_MODE=live in .env to see Kraken balance'})
    from app.kraken_trader import get_account_balance
    return jsonify(get_account_balance())


# ── Billing ───────────────────────────────────────────────────────────────────

@bp.route('/api/billing/plan')
@login_required
def api_billing_plan():
    return jsonify(get_user_plan(current_user_id()))

@bp.route('/api/billing/checkout', methods=['POST'])
@login_required
def api_billing_checkout():
    plan        = request.json.get('plan', 'pro')
    base        = request.host_url.rstrip('/')
    success_url = f"{base}/settings?upgraded=1"
    cancel_url  = f"{base}/pricing"
    result      = create_checkout_session(current_user_id(), plan, success_url, cancel_url)
    return jsonify(result)

@bp.route('/api/stripe/webhook', methods=['POST'])
def api_stripe_webhook():
    sig    = request.headers.get('Stripe-Signature', '')
    result = ps_stripe_webhook(request.get_data(), sig)
    return jsonify(result), (200 if result.get('status') == 'ok' else 400)


# ── Profit-share API ──────────────────────────────────────────────────────────

@bp.route('/api/profit-share/status')
@login_required
def api_profit_share_status():
    return jsonify(get_profit_share_status(user_id=current_user_id()))

@bp.route('/api/profit-share/invoices')
@login_required
def api_profit_share_invoices():
    return jsonify(get_invoices(user_id=current_user_id(), limit=24))

@bp.route('/api/profit-share/paused')
@login_required
def api_profit_share_paused():
    paused = is_bot_paused(user_id=current_user_id())
    return jsonify({'paused': paused})


# ── IC Markets IB Referral ────────────────────────────────────────────────────

@bp.route('/go/icmarkets')
@login_required
def ib_redirect():
    """Track the click then redirect to IC Markets IB referral URL."""
    record_click(
        user_id    = current_user_id(),
        ip_address = request.remote_addr,
        referrer   = request.referrer,
        user_agent = request.user_agent.string,
    )
    return redirect(IB_REFERRAL_URL)


# ── Contact ───────────────────────────────────────────────────────────────────

@bp.route('/contact')
@bp.route('/en/contact')
@bp.route('/de/contact')
def contact_page():
    import app.i18n as i18n
    lang = i18n.resolve_lang(request.path)
    lang_urls = i18n.toggle_urls(i18n.page_urls('en')['contact'], i18n.page_urls('de')['contact'])
    return render_template('contact.html', lang=lang, t=i18n.t('contact', lang), nav=i18n.nav(lang),
                           urls=i18n.page_urls(lang), lang_urls=lang_urls)

@bp.route('/api/contact', methods=['POST'])
def api_contact():
    data    = request.get_json(silent=True) or {}
    name    = (data.get('name')    or '').strip()
    email   = (data.get('email')   or '').strip()
    subject = (data.get('subject') or '').strip()
    message = (data.get('message') or '').strip()

    if not name or not email or not message:
        return jsonify({'ok': False, 'error': 'Name, email and message are required.'})

    save_message(name, email, subject, message)
    send_contact_email(name, email, subject, message)
    return jsonify({'ok': True})


# ── Admin ─────────────────────────────────────────────────────────────────────

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        uid = session.get('user_id')
        if not uid:
            return redirect('/login')
        from app.auth import get_user
        user = get_user(uid)
        if not user or not user.get('is_admin'):
            return jsonify({'error': 'Admin only'}), 403
        return f(*args, **kwargs)
    return decorated

@bp.route('/admin')
@admin_required
def admin_dashboard():
    return render_template('admin.html')

@bp.route('/api/admin/users')
@admin_required
def api_admin_users():
    import sqlite3
    db = os.path.join(BASE_DIR, 'data', 'users.db')
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        'SELECT id, username, email, email_verified, plan, plan_expires_at, '
        'profit_share_pct, is_admin, created_at FROM users ORDER BY created_at DESC'
    ).fetchall()
    conn.close()
    users = []
    for r in rows:
        u = dict(r)
        # attach portfolio summary
        from app.trader import get_portfolio
        try:
            p = get_portfolio(user_id=r['id'])
            u['balance']     = p['balance']
            u['total_pnl']   = p['total_pnl']
            u['total_trades'] = p['total_trades']
        except Exception:
            u['balance'] = u['total_pnl'] = u['total_trades'] = 0
        users.append(u)
    return jsonify(users)

@bp.route('/api/admin/ib-stats')
@admin_required
def api_ib_stats():
    return jsonify(get_click_stats())

@bp.route('/api/admin/set-plan', methods=['POST'])
@admin_required
def api_admin_set_plan():
    data   = request.json
    uid    = data.get('user_id')
    plan   = data.get('plan', 'free')
    months = data.get('months')
    pshare = float(data.get('profit_share_pct', 0.20))
    if not uid:
        return jsonify({'ok': False, 'error': 'user_id required'})
    ok = set_user_plan(int(uid), plan, months=months, profit_share_pct=pshare)
    return jsonify({'ok': ok})

@bp.route('/api/admin/stats')
@admin_required
def api_admin_stats():
    import sqlite3
    db   = os.path.join(BASE_DIR, 'data', 'users.db')
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    users     = conn.execute('SELECT id, plan FROM users WHERE email_verified=1').fetchall()
    conn.close()
    plan_counts = {'free': 0, 'pro': 0, 'managed': 0}
    total_pnl  = 0.0
    for u in users:
        plan_counts[u['plan'] or 'free'] = plan_counts.get(u['plan'] or 'free', 0) + 1
        try:
            from app.trader import get_portfolio
            p = get_portfolio(user_id=u['id'])
            total_pnl += p['total_pnl']
        except Exception:
            pass
    return jsonify({
        'total_users': len(users),
        'plan_counts': plan_counts,
        'total_platform_pnl': round(total_pnl, 2),
    })

@bp.route('/api/admin/verify-user', methods=['POST'])
@admin_required
def api_admin_verify_user():
    import sqlite3
    uid = (request.json or {}).get('user_id')
    if not uid:
        return jsonify({'ok': False, 'error': 'user_id required'})
    db = os.path.join(BASE_DIR, 'data', 'users.db')
    conn = sqlite3.connect(db)
    conn.execute(
        'UPDATE users SET email_verified=1, verification_token=NULL, token_expires_at=NULL WHERE id=?',
        (uid,)
    )
    conn.commit()
    conn.close()
    return jsonify({'ok': True})

@bp.route('/api/admin/verification-link')
@admin_required
def api_admin_verification_link():
    import sqlite3
    uid = request.args.get('user_id')
    if not uid:
        return jsonify({'ok': False, 'error': 'user_id required'})
    db = os.path.join(BASE_DIR, 'data', 'users.db')
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        'SELECT email, verification_token, email_verified FROM users WHERE id=?', (uid,)
    ).fetchone()
    conn.close()
    if not row:
        return jsonify({'ok': False, 'error': 'User not found'})
    if row['email_verified']:
        return jsonify({'ok': False, 'error': 'User is already verified'})
    if not row['verification_token']:
        token = new_verification_token(row['email'])
    else:
        token = row['verification_token']
    base = request.host_url.rstrip('/')
    link = f"{base}/verify-email/{token}"
    return jsonify({'ok': True, 'link': link, 'email': row['email']})


@bp.route('/api/admin/backup-status')
@admin_required
def api_admin_backup_status():
    import glob as _glob
    backup_dir = '/home/deploy/backups'
    try:
        db_files  = sorted(_glob.glob(os.path.join(backup_dir, 'users_*.db')))
        json_files = sorted(_glob.glob(os.path.join(backup_dir, 'state_*.json')))
        all_files = db_files + json_files
        count     = len(all_files)
        last_time = None
        total_kb  = 0
        if db_files:
            mtime     = os.path.getmtime(db_files[-1])
            last_time = datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M UTC')
        for f in all_files:
            try:
                total_kb += os.path.getsize(f) / 1024
            except Exception:
                pass
        return jsonify({
            'ok':        True,
            'count':     count,
            'last_time': last_time or 'Never',
            'total_kb':  round(total_kb, 1),
            'dir':       backup_dir,
        })
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e), 'count': 0, 'last_time': 'Unknown'})


@bp.route('/api/fear-greed')
def api_fear_greed():
    return jsonify(get_fear_greed_index())

@bp.route('/api/stats/<symbol>')
def api_stats(symbol):
    return jsonify(get_24h_stats(symbol))

@bp.route('/api/news')
@login_required
def api_news():
    return jsonify(get_crypto_news(limit=8))


# ── Strategy Lab ──────────────────────────────
# Real ticker names are the primary display here — this whole section sits
# behind strategy_lab_required (email allowlist), unlike /performance below
# which is public and stays anonymized-only (see app/pair_anonymizer.py,
# still used there). Every pair identifier on /strategy-lab additionally
# shows its anonymized label alongside the real ticker (e.g.
# "MINAUSDT (Pair A)") purely for cross-reference with /performance — same
# mapping, sourced from app/pair_anonymizer.py, never duplicated here.
def _add_display_labels(rows, id_key='pair'):
    """Add the anonymized cross-reference label next to each row's real
    pair identifier, without touching the identifier itself or adding a
    URL slug — /strategy-lab's URLs stay real-ticker."""
    from app.pair_anonymizer import anonymize_instance_id
    label_field = 'anon_instance_label' if id_key == 'instance_id' else 'anon_label'
    for row in rows:
        row[label_field] = anonymize_instance_id(row[id_key])
    return rows


@bp.route('/strategy-lab')
@strategy_lab_required
def strategy_lab_page():
    from app.pair_anonymizer import label_for, REAL_SYMBOLS
    pair_labels = {sym: label_for(sym) for sym in REAL_SYMBOLS}
    return render_template('strategy_lab.html', pair_labels=pair_labels)

@bp.route('/api/strategy-lab/public-stats')
def api_strategy_lab_public_stats():
    """Public — aggregate only, used on /performance page."""
    from app.strategy_lab import get_all_stats
    return jsonify(get_all_stats())

@bp.route('/api/strategy-lab/stats')
@strategy_lab_required
def api_strategy_lab_stats():
    from app.strategy_lab import get_all_stats
    return jsonify(get_all_stats())

@bp.route('/api/strategy-lab/regime')
@strategy_lab_required
def api_strategy_lab_regime():
    from app.strategy_lab import get_regime
    return jsonify(get_regime())

@bp.route('/api/strategy-lab/live-research')
@strategy_lab_required
def api_strategy_lab_live_research():
    """Read-only stats for MINA/SFP/XYO/GOAT/XPR/PIPPIN/S/NIL — separate MEXC market-making research system."""
    from app.live_research import get_live_research_stats
    return jsonify(_add_display_labels(get_live_research_stats(), 'pair'))

@bp.route('/api/strategy-lab/live-research-cohort')
@strategy_lab_required
def api_strategy_lab_live_research_cohort():
    """Read-only stats for the 42-instance spread-width forward-test cohort
    (7 pairs x 6 widths, started 2026-08-22) — same source system as
    live-research above, disjoint set of state keys."""
    from app.live_research import get_cohort_stats
    return jsonify(_add_display_labels(get_cohort_stats(), 'instance_id'))

@bp.route('/api/strategy-lab/live-research-hold-spread-matrix')
@strategy_lab_required
def api_strategy_lab_live_research_hold_spread_matrix():
    """Read-only stats for the 70-instance hold-window x spread-width
    forward-test matrix (7 pairs x 5 hold windows x 2 widths, started
    2026-08-23) — same source system as live-research above, disjoint set
    of state keys from both the live pairs and the spread-width cohort."""
    from app.live_research import get_hold_spread_matrix_stats
    return jsonify(_add_display_labels(get_hold_spread_matrix_stats(), 'instance_id'))

@bp.route('/api/strategy-lab/live-research-nil-cohort')
@strategy_lab_required
def api_strategy_lab_live_research_nil_cohort():
    """Read-only stats for NILUSDT's own 6-instance spread-width cohort
    (started 2026-08-23) — same source system as live-research above,
    disjoint set of state keys from the original 42-instance cohort (NIL
    is not one of that cohort's 7 pairs)."""
    from app.live_research import get_nil_cohort_stats
    return jsonify(_add_display_labels(get_nil_cohort_stats(), 'instance_id'))

@bp.route('/api/strategy-lab/live-research-nil-hold-spread-matrix')
@strategy_lab_required
def api_strategy_lab_live_research_nil_hold_spread_matrix():
    """Read-only stats for NILUSDT's own 10-instance hold-window x
    spread-width matrix (started 2026-08-23) — disjoint set of state keys
    from the original 70-instance matrix (NIL is not one of that matrix's
    7 pairs)."""
    from app.live_research import get_nil_hold_spread_matrix_stats
    return jsonify(_add_display_labels(get_nil_hold_spread_matrix_stats(), 'instance_id'))

@bp.route('/strategy-lab/live-research/<path:pair>')
@strategy_lab_required
def live_research_detail_page(pair):
    """Detail page for any live-research instance key — a bare pair
    ("MINAUSDT"), a spread-width cohort instance ("MINAUSDT-0.9"), or a
    hold/spread matrix instance ("MINAUSDT-0.9-1h"). <path:pair> (rather
    than the default string converter) so no instance key format is at risk
    of being misrouted. Real ticker in the URL — this page is behind
    strategy_lab_required, unlike the public /performance equivalent."""
    from app.live_research import get_live_research_detail
    from app.pair_anonymizer import anonymize_instance_id
    import json as _json
    detail = get_live_research_detail(pair)
    if not detail:
        return redirect('/strategy-lab')
    detail['anon_label'] = anonymize_instance_id(detail['pair'])
    return render_template('live_research_detail.html',
                           pair=detail, equity_json=_json.dumps(detail['equity']),
                           equity_adjusted_json=_json.dumps(detail.get('equity_adjusted') or []),
                           win_rate_curve_json=_json.dumps(detail.get('win_rate_curve') or []))

@bp.route('/api/strategy-lab/live-research/<path:pair>/detail')
@strategy_lab_required
def api_strategy_lab_live_research_detail(pair):
    from app.live_research import get_live_research_detail
    from app.pair_anonymizer import anonymize_instance_id
    detail = get_live_research_detail(pair)
    if not detail:
        return jsonify({'error': 'Not found'}), 404
    detail['anon_label'] = anonymize_instance_id(detail['pair'])
    return jsonify(detail)

@bp.route('/api/strategy-lab/live-research-weex')
@strategy_lab_required
def api_strategy_lab_live_research_weex():
    """Read-only stats for NODLUSDT/CAPINFRAUSDT — separate WEEX spot
    market-making research system (different exchange, different fee
    schedule than the MEXC live-research above; see app/live_research_weex.py)."""
    from app.live_research_weex import get_live_research_stats
    return jsonify(_add_display_labels(get_live_research_stats(), 'pair'))

@bp.route('/api/strategy-lab/live-research-weex-cohort')
@strategy_lab_required
def api_strategy_lab_live_research_weex_cohort():
    """Read-only stats for the 12-instance NODLUSDT/CAPINFRAUSDT
    spread-width forward-test cohort (started 2026-08-23) — same WEEX
    source system as live-research-weex above, disjoint set of state
    keys."""
    from app.live_research_weex import get_cohort_stats
    return jsonify(_add_display_labels(get_cohort_stats(), 'instance_id'))

@bp.route('/api/strategy-lab/live-research-weex-hold-spread-matrix')
@strategy_lab_required
def api_strategy_lab_live_research_weex_hold_spread_matrix():
    """Read-only stats for the 20-instance NODLUSDT/CAPINFRAUSDT
    hold-window x spread-width forward-test matrix (started 2026-08-23) —
    same WEEX source system, disjoint set of state keys from both the live
    pairs and the spread-width cohort."""
    from app.live_research_weex import get_hold_spread_matrix_stats
    return jsonify(_add_display_labels(get_hold_spread_matrix_stats(), 'instance_id'))

@bp.route('/strategy-lab/live-research-weex/<path:pair>')
@strategy_lab_required
def live_research_weex_detail_page(pair):
    """Detail page for a WEEX live-research pair (NODLUSDT / CAPINFRAUSDT).
    Separate route from live_research_detail_page (MEXC) since the two
    systems' pair symbols aren't guaranteed disjoint long-term and the
    fee/params come from a different source file."""
    from app.live_research_weex import get_live_research_detail
    from app.pair_anonymizer import anonymize_instance_id
    import json as _json
    detail = get_live_research_detail(pair)
    if not detail:
        return redirect('/strategy-lab')
    detail['anon_label'] = anonymize_instance_id(detail['pair'])
    return render_template('live_research_detail.html',
                           pair=detail, equity_json=_json.dumps(detail['equity']),
                           equity_adjusted_json=_json.dumps(detail.get('equity_adjusted') or []),
                           win_rate_curve_json=_json.dumps(detail.get('win_rate_curve') or []))

@bp.route('/api/strategy-lab/live-research-weex/<path:pair>/detail')
@strategy_lab_required
def api_strategy_lab_live_research_weex_detail(pair):
    from app.live_research_weex import get_live_research_detail
    from app.pair_anonymizer import anonymize_instance_id
    detail = get_live_research_detail(pair)
    if not detail:
        return jsonify({'error': 'Not found'}), 404
    detail['anon_label'] = anonymize_instance_id(detail['pair'])
    return jsonify(detail)

@bp.route('/api/strategy-lab/toggle/<int:strategy_id>', methods=['POST'])
@strategy_lab_required
def api_strategy_lab_toggle(strategy_id):
    from app.strategy_lab import toggle_strategy
    result = toggle_strategy(strategy_id)
    if result is None:
        return jsonify({'ok': False, 'error': 'Strategy not found'}), 404
    return jsonify({'ok': True, 'is_active': result})

@bp.route('/api/strategy-lab/reset/<int:strategy_id>', methods=['POST'])
@strategy_lab_required
def api_strategy_lab_reset(strategy_id):
    from app.strategy_lab import reset_strategy
    ok = reset_strategy(strategy_id)
    return jsonify({'ok': ok})


@bp.route('/api/strategy-lab/volatile-pause/toggle', methods=['POST'])
@strategy_lab_required
def api_lab_volatile_pause_toggle():
    from app.strategy_lab import toggle_volatile_pause
    return jsonify(toggle_volatile_pause())


@bp.route('/api/strategy-lab/volatile-pause/hours', methods=['POST'])
@strategy_lab_required
def api_lab_volatile_pause_hours():
    from app.strategy_lab import set_volatile_pause_hours
    hours = request.get_json(silent=True, force=True) or {}
    return jsonify(set_volatile_pause_hours(hours.get('hours', 4)))


@bp.route('/api/strategy-lab/drawdown-threshold', methods=['POST'])
@strategy_lab_required
def api_lab_global_drawdown_threshold():
    from app.strategy_lab import set_global_drawdown_threshold
    body = request.get_json(silent=True, force=True) or {}
    return jsonify(set_global_drawdown_threshold(body.get('threshold', 2000)))


@bp.route('/strategy-lab/<int:strategy_id>')
@strategy_lab_required
def strategy_detail_page(strategy_id):
    from app.strategy_lab import get_strategy_detail
    import json as _json
    detail = get_strategy_detail(strategy_id)
    if not detail:
        return redirect('/strategy-lab')
    return render_template('strategy_detail.html',
                           strategy=detail,
                           equity_json=_json.dumps(detail['equity']))

@bp.route('/api/strategy-lab/<int:strategy_id>/detail')
@strategy_lab_required
def api_strategy_detail(strategy_id):
    from app.strategy_lab import get_strategy_detail
    from app.fetcher import get_current_price
    detail = get_strategy_detail(strategy_id)
    if not detail:
        return jsonify({'error': 'Not found'}), 404
    # Enrich open positions with live price + unrealised PnL
    for pos in detail['positions']:
        price = get_current_price(pos.get('symbol'))
        if price:
            pos['current_price'] = price
            qty = pos.get('quantity', 0)
            if pos['side'] == 'BUY':
                pos['unrealised_pnl'] = round((price - pos['entry_price']) * qty, 2)
            else:
                pos['unrealised_pnl'] = round((pos['entry_price'] - price) * qty, 2)
        else:
            pos['current_price']  = None
            pos['unrealised_pnl'] = None
    return jsonify(detail)

@bp.route('/api/markets')
def api_markets():
    return jsonify(get_top_coins(100))

@bp.route('/api/markets/global')
@login_required
def api_markets_global():
    return jsonify(get_global_market())

@bp.route('/coin/<coin_id>')
@login_required
def coin_detail(coin_id):
    return render_template('coin_detail.html', coin_id=coin_id)

@bp.route('/api/coin/<coin_id>')
@login_required
def api_coin_detail(coin_id):
    data = get_coin_detail(coin_id)
    if not data:
        return jsonify({'error': 'Not found'}), 404
    return jsonify(data)

@bp.route('/api/coin/<coin_id>/chart')
@login_required
def api_coin_chart(coin_id):
    days = request.args.get('days', 7)
    data = get_coin_chart(coin_id, days)
    if not data:
        return jsonify({'error': 'Not found'}), 404
    return jsonify(data)


# ── API: Portfolio & Trading ──────────────────
@bp.route('/api/portfolio')
@login_required
def api_portfolio():
    p = get_portfolio(user_id=current_user_id())
    # Attach version stats + risk status inline for one-shot dashboard load
    p['version_stats'] = get_version_stats(user_id=current_user_id())
    from app.risk_manager import get_risk_status
    p['risk'] = get_risk_status(user_id=current_user_id())
    return jsonify(p)

@bp.route('/api/trades')
@login_required
def api_trades():
    limit = int(request.args.get('limit', 50))
    return jsonify(get_trades(limit, user_id=current_user_id()))

@bp.route('/api/trade/open', methods=['POST'])
@login_required
def api_open_trade():
    data   = request.json
    symbol = data.get('symbol', config.DEFAULT_COIN)
    side   = data.get('side')
    price  = data.get('price')
    signal = data.get('signal', {})
    if not all([side, price]):
        return jsonify({'error': 'Missing side or price'}), 400
    return jsonify(open_trade(symbol, side, float(price), signal, user_id=current_user_id()))

@bp.route('/api/trade/close', methods=['POST'])
@login_required
def api_close_trade():
    data  = request.json
    symbol = data.get('symbol', config.DEFAULT_COIN)
    price  = data.get('price')
    if not price:
        return jsonify({'error': 'Missing price'}), 400
    return jsonify(close_trade(symbol, float(price), reason='manual', user_id=current_user_id()))

@bp.route('/api/trade/reset', methods=['POST'])
@login_required
def api_reset():
    return jsonify(reset_paper_account(user_id=current_user_id()))


# ── API: Backtesting ──────────────────────────
@bp.route('/api/backtest')
@login_required
def api_backtest():
    symbol = request.args.get('symbol', config.DEFAULT_COIN)
    limit  = int(request.args.get('limit', 500))
    return jsonify(run_backtest(symbol, candle_limit=limit))


# ── API: Bot Control ──────────────────────────
def _pid_file():
    return os.path.join(BASE_DIR, 'data', 'bot.pid')

@bp.route('/api/health')
def api_health():
    """Public health-check endpoint — used by uptime monitors and nginx."""
    from app.ml_model import get_model_info
    from app.fetcher import get_current_price
    import time as _t
    bot_running = False
    pid_file = _pid_file()
    if os.path.exists(pid_file):
        try:
            with open(pid_file) as f:
                pid = int(f.read().strip())
            import signal as _sig
            os.kill(pid, 0)
            bot_running = True
        except Exception:
            pass
    price = get_current_price()
    model = get_model_info()
    return jsonify({
        'status':       'ok',
        'bot_running':  bot_running,
        'price':        price,
        'model_loaded': model.get('loaded', False),
        'model_acc':    model.get('accuracy'),
        'trading_mode': config.TRADING_MODE,
        'timestamp':    int(_t.time()),
    })


@bp.route('/api/bot/status')
def api_bot_status():
    pid_file = _pid_file()
    running, pid = False, None
    if os.path.exists(pid_file):
        try:
            with open(pid_file) as f:
                pid = int(f.read().strip())
            os.kill(pid, 0)
            running = True
        except (ProcessLookupError, ValueError):
            os.remove(pid_file)
    return jsonify({'running': running, 'pid': pid})

@bp.route('/api/bot/start', methods=['POST'])
@login_required
def api_bot_start():
    pid_file   = _pid_file()
    log_file   = os.path.join(BASE_DIR, config.LOG_FILE)
    bot_script = os.path.join(BASE_DIR, 'bot.py')

    if os.path.exists(pid_file):
        try:
            with open(pid_file) as f:
                pid = int(f.read().strip())
            os.kill(pid, 0)
            return jsonify({'status': 'error', 'message': 'Bot already running'})
        except (ProcessLookupError, ValueError):
            os.remove(pid_file)

    os.makedirs(os.path.join(BASE_DIR, 'data'), exist_ok=True)
    log_handle = open(log_file, 'a')
    proc = subprocess.Popen(['python3', bot_script], stdout=log_handle, stderr=log_handle, cwd=BASE_DIR)
    with open(pid_file, 'w') as f:
        f.write(str(proc.pid))
    return jsonify({'status': 'ok', 'pid': proc.pid})

@bp.route('/api/bot/stop', methods=['POST'])
@login_required
def api_bot_stop():
    pid_file = _pid_file()
    if not os.path.exists(pid_file):
        return jsonify({'status': 'error', 'message': 'Bot not running'})
    try:
        with open(pid_file) as f:
            pid = int(f.read().strip())
        os.kill(pid, sig_module.SIGTERM)
        os.remove(pid_file)
        return jsonify({'status': 'ok'})
    except (ProcessLookupError, ValueError):
        if os.path.exists(pid_file):
            os.remove(pid_file)
        return jsonify({'status': 'ok', 'message': 'Already stopped'})


# ── API: Logs ─────────────────────────────────
@bp.route('/api/logs')
@login_required
def api_logs():
    log_file = os.path.join(BASE_DIR, config.LOG_FILE)
    try:
        with open(log_file) as f:
            lines = f.readlines()
        return jsonify({'logs': [l.rstrip() for l in lines[-200:]]})
    except FileNotFoundError:
        return jsonify({'logs': []})

@bp.route('/api/logs/clear', methods=['POST'])
@login_required
def api_logs_clear():
    log_file = os.path.join(BASE_DIR, config.LOG_FILE)
    open(log_file, 'w').close()
    return jsonify({'status': 'ok'})


# ── API: Settings ─────────────────────────────
def _settings_file(user_id=None):
    if user_id:
        return os.path.join(BASE_DIR, 'data', 'users', str(user_id), 'settings.json')
    return os.path.join(BASE_DIR, 'data', 'settings.json')

def _load_settings(user_id=None):
    path = _settings_file(user_id)
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return {}

@bp.route('/api/settings', methods=['GET'])
@login_required
def api_get_settings():
    o = _load_settings(current_user_id())
    return jsonify({
        'coins':            o.get('coins',            config.COINS),
        'default_coin':     o.get('default_coin',     config.DEFAULT_COIN),
        'timeframe':        o.get('timeframe',        config.TIMEFRAME),
        'risk_per_trade':   o.get('risk_per_trade',   config.RISK_PER_TRADE),
        'stop_loss_pct':    o.get('stop_loss_pct',    config.STOP_LOSS_PCT),
        'take_profit_pct':  o.get('take_profit_pct',  config.TAKE_PROFIT_PCT),
        'rsi_oversold':              o.get('rsi_oversold',              config.RSI_OVERSOLD),
        'rsi_overbought':            o.get('rsi_overbought',            config.RSI_OVERBOUGHT),
        'atr_sl_mult':               o.get('atr_sl_mult',               config.ATR_SL_MULT),
        'atr_tp_mult':               o.get('atr_tp_mult',               config.ATR_TP_MULT),
        'trailing_start_mult':       o.get('trailing_start_mult',       config.TRAILING_START_MULT),
        'trailing_sl_mult':          o.get('trailing_sl_mult',          config.TRAILING_SL_MULT),
        'ml_confidence_threshold':   o.get('ml_confidence_threshold',   config.ML_CONFIDENCE_THRESHOLD),
        'ml_confirm_threshold':      o.get('ml_confirm_threshold',      config.ML_CONFIRM_THRESHOLD),
        'max_open_positions':        o.get('max_open_positions',        config.MAX_OPEN_POSITIONS),
        'telegram_enabled':          o.get('telegram_enabled',          config.TELEGRAM_ENABLED),
        'telegram_token':            o.get('telegram_token',            config.TELEGRAM_BOT_TOKEN),
        'telegram_chat_id':          o.get('telegram_chat_id',          config.TELEGRAM_CHAT_ID),
        'trading_mode':              config.TRADING_MODE,
        'use_testnet':               o.get('use_testnet',               config.USE_TESTNET),
    })

@bp.route('/api/settings', methods=['POST'])
@login_required
def api_save_settings():
    data    = request.json
    uid     = current_user_id()
    allowed = [
        'timeframe', 'risk_per_trade', 'stop_loss_pct', 'take_profit_pct',
        'rsi_oversold', 'rsi_overbought',
        'atr_sl_mult', 'atr_tp_mult', 'trailing_start_mult', 'trailing_sl_mult',
        'ml_confidence_threshold', 'ml_confirm_threshold', 'max_open_positions',
        'telegram_enabled', 'telegram_token', 'telegram_chat_id',
    ]

    # Save per-user settings
    user_path = _settings_file(uid)
    os.makedirs(os.path.dirname(user_path), exist_ok=True)
    current = _load_settings(uid)
    for key in allowed:
        if key in data:
            current[key] = data[key]
    with open(user_path, 'w') as f:
        json.dump(current, f, indent=2)

    # Also write to global data/settings.json so the bot process picks it up
    global_path = os.path.join(BASE_DIR, 'data', 'settings.json')
    try:
        global_s = {}
        if os.path.exists(global_path):
            with open(global_path) as f:
                global_s = json.load(f)
        for key in allowed:
            if key in data:
                global_s[key] = data[key]
        with open(global_path, 'w') as f:
            json.dump(global_s, f, indent=2)
    except Exception:
        pass

    return jsonify({'status': 'ok', 'message': 'Settings saved. Restart the bot for changes to take effect.'})


# ── Notifications ─────────────────────────────────────────────────────────────

@bp.route('/api/notifications')
@login_required
def api_notifications():
    from app.notifications import get_recent, count_unread
    uid   = current_user_id()
    items = get_recent(uid, limit=20)
    unread = count_unread(uid)
    return jsonify({'unread': unread, 'items': items})


@bp.route('/api/notifications/read-all', methods=['POST'])
@login_required
def api_notifications_read_all():
    from app.notifications import mark_all_read
    mark_all_read(current_user_id())
    return jsonify({'status': 'ok'})


@bp.route('/api/notifications/<int:notif_id>/read', methods=['POST'])
@login_required
def api_notification_read(notif_id):
    from app.notifications import mark_read
    mark_read(notif_id, current_user_id())
    return jsonify({'status': 'ok'})
