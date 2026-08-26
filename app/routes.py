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
def login_page():
    if session.get('user_id'):
        return redirect('/')
    return render_template('login.html')

@bp.route('/signup')
def signup_page():
    if session.get('user_id'):
        return redirect('/')
    return render_template('signup.html')

@bp.route('/api/auth/signup', methods=['POST'])
def api_signup():
    data      = request.json
    username  = (data.get('username')  or '').strip()
    email     = (data.get('email')     or '').strip()
    password  = (data.get('password')  or '')
    full_name = (data.get('full_name') or '').strip()
    phone     = (data.get('phone')     or '').strip()
    address   = (data.get('address')   or '').strip()

    if not all([username, email, password]):
        return jsonify({'ok': False, 'error': 'Username, email and password are required'})
    if len(password) < 6:
        return jsonify({'ok': False, 'error': 'Password must be at least 6 characters'})

    result = create_user(username, email, password, full_name, phone, address)
    if result['ok']:
        import config as _cfg
        if _cfg.EMAIL_VERIFICATION_REQUIRED:
            send_verification_email(result['email'], result['token'], username)
            return jsonify({'ok': True, 'verify': True, 'email': result['email']})
        return jsonify({'ok': True, 'redirect': '/login'})
    return jsonify(result)

@bp.route('/verify-email/<token>')
def verify_email(token):
    result = verify_email_token(token)
    if result == 'expired':
        return render_template('verify_email.html', status='expired')
    if not result:
        return render_template('verify_email.html', status='invalid')
    try:
        send_welcome_email(result['email'], result.get('username', ''))
    except Exception:
        pass
    return render_template('verify_email.html', status='success', username=result.get('username', ''))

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
        send_verification_email(email, token, uname)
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
def twofa_verify_page():
    if not session.get('pending_2fa_user'):
        return redirect('/login')
    return render_template('2fa_verify.html')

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
@login_required
def onboarding_page():
    from app.auth import get_user
    user = get_user(current_user_id())
    if user and user.get('onboarding_done'):
        return redirect('/')
    return render_template('onboarding.html')

@bp.route('/api/onboarding/complete', methods=['POST'])
@login_required
def api_onboarding_complete():
    import sqlite3 as _sq
    conn = _sq.connect(os.path.join(BASE_DIR, 'data', 'users.db'))
    conn.execute('UPDATE users SET onboarding_done=1 WHERE id=?', (current_user_id(),))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})


# ── Public performance page — risk-metric helpers ─────────────────────────
# Read-only stats computed from existing trade records for /performance.
# No trading logic, pair data, or clocks touched.

# Fixed notional per fill, uniform across every pooled trade on both MEXC
# and WEEX (see app.live_research / app.live_research_weex's own params) —
# the basis for dollar-weighting the pooled headline stat in
# api_performance() below.
NOTIONAL_USDT_PER_FILL = 50

def _days_running(first_iso):
    """Whole days from an ISO UTC timestamp (with or without trailing 'Z')
    to now. Never 0 once there's at least one trade, so the UI never
    divides by zero."""
    if not first_iso:
        return 0
    try:
        first = datetime.fromisoformat(first_iso.replace('Z', '+00:00'))
        now = datetime.now(first.tzinfo) if first.tzinfo else datetime.now()
        return max(1, (now - first).days)
    except Exception:
        return 0


def _max_consecutive_losses(returns):
    worst = cur = 0
    for r in returns:
        if r < 0:
            cur += 1
            worst = max(worst, cur)
        else:
            cur = 0
    return worst


def _within_last_24h(trades):
    """Trades whose closed_time_utc falls in the trailing 24h window from
    now, newest first. Excludes anything with an unparseable/missing
    closed_time_utc rather than guessing it belongs in the window."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    out = []
    for t in trades:
        ct = t.get('closed_time_utc')
        if not ct:
            continue
        try:
            dt = datetime.fromisoformat(ct.replace('Z', '+00:00'))
        except Exception:
            continue
        if dt >= cutoff:
            out.append(t)
    out.sort(key=lambda t: t['closed_time_utc'], reverse=True)
    return out


def _breakdown_totals_pct(trades):
    """Gross/Fee/Slippage/Net % totals for a set of trades, same convention
    as _settled_totals in app.live_research: only trades whose
    net_pct_adjusted has actually settled contribute (a still-pending
    forced close is counted separately as pending_count, never assumed
    zero-cost). Percentage sums — same unit as realized_pnl_pct_adjusted
    used elsewhere on a single pair's page."""
    settled = [t for t in trades if t.get('net_pct_adjusted') is not None]
    pending = sum(1 for t in trades if t.get('net_pct_adjusted') is None)
    if not settled:
        return None
    return {
        'gross_pct':     round(sum(t['gross_pct'] for t in settled), 3),
        'fee_pct':       round(sum(t['fee_pct'] for t in settled), 3),
        'slippage_pct':  round(sum(t.get('slippage_pct') or 0 for t in settled), 3),
        'net_pct':       round(sum(t['net_pct_adjusted'] for t in settled), 3),
        'pending_count': pending,
    }


def _breakdown_totals_usd(trades, notional):
    """Dollar equivalent of _breakdown_totals_pct, at a fixed notional per
    trade — same dollar-weighted methodology as the rest of /performance's
    pooled figures (see the headline-stat comment in api_performance)."""
    settled = [t for t in trades if t.get('net_pct_adjusted') is not None]
    pending = sum(1 for t in trades if t.get('net_pct_adjusted') is None)
    if not settled:
        return None
    return {
        'gross_usd':     round(sum(t['gross_pct'] / 100 * notional for t in settled), 2),
        'fee_usd':       round(sum(t['fee_pct'] / 100 * notional for t in settled), 2),
        'slippage_usd':  round(sum((t.get('slippage_pct') or 0) / 100 * notional for t in settled), 2),
        'net_usd':       round(sum(t['net_pct_adjusted'] / 100 * notional for t in settled), 2),
        'pending_count': pending,
    }


def _sharpe_sortino(trade_returns):
    """Per-trade Sharpe/Sortino (mean / stdev of individual trade returns).
    Deliberately NOT annualized: trades fire on signals, not on a fixed
    interval, so scaling by sqrt(252) or similar would imply a precision
    the sample doesn't support. Always paired with n in the response so
    it's read next to its own sample size, not as a standalone figure."""
    n = len(trade_returns)
    if n < 5:
        return {'sharpe': None, 'sortino': None, 'n': n}
    mean = sum(trade_returns) / n
    var  = sum((r - mean) ** 2 for r in trade_returns) / (n - 1)
    std  = var ** 0.5
    sharpe = round(mean / std, 2) if std > 0 else None
    downside = [r for r in trade_returns if r < 0]
    if len(downside) >= 2:
        dstd = (sum(r ** 2 for r in downside) / len(downside)) ** 0.5
        sortino = round(mean / dstd, 2) if dstd > 0 else None
    else:
        sortino = None
    return {'sharpe': sharpe, 'sortino': sortino, 'n': n}


# ── Public performance page ───────────────────
@bp.route('/performance')
def performance_page():
    from app.performance_changelog import CHANGELOG
    last_updated = CHANGELOG[0]['date'] if CHANGELOG else None
    return render_template('performance.html', last_updated=last_updated)


@bp.route('/performance/changelog')
def performance_changelog_page():
    from app.performance_changelog import CHANGELOG
    return render_template('performance_changelog.html', changelog=CHANGELOG)

@bp.route('/api/performance')
def api_performance():
    """Public endpoint — real paper-trading results for the market-making
    cohort shown on /performance: 8 pairs on MEXC (app.live_research) plus
    2 pairs on WEEX (app.live_research_weex). Those modules only read their
    source systems' already-computed state files
    (/home/deploy/research/crypto_mm_mexc and .../crypto_mm_weex) — this
    route pools their per-trade results into one combined book. Distinct
    from the DCA bot and Strategy Lab elsewhere in this app."""
    from app.live_research import get_live_research_detail as mexc_detail, PAIRS as MEXC_PAIRS
    from app.live_research_weex import get_live_research_detail as weex_detail, PAIRS as WEEX_PAIRS

    pair_details, pooled_trades, starts = [], [], []

    for pair in MEXC_PAIRS:
        d = mexc_detail(pair)
        if not d:
            continue
        pair_details.append(d)
        pooled_trades.extend(d['closed_trades'])
        if d.get('start_date_utc'):
            starts.append(d['start_date_utc'])

    for pair in WEEX_PAIRS:
        d = weex_detail(pair)
        if not d:
            continue
        pair_details.append(d)
        pooled_trades.extend(d['closed_trades'])
        if d.get('start_date_utc'):
            starts.append(d['start_date_utc'])

    if not pooled_trades:
        return jsonify({
            'total_trades': 0, 'win_rate': 0, 'cumulative_net_pct': 0,
            'avg_trade_pct': 0, 'best_trade_pct': 0, 'worst_trade_pct': 0,
            'max_drawdown_pct': 0, 'sharpe': None, 'sortino': None,
            'risk_sample_n': 0, 'max_consecutive_losses': 0,
            'total_dollar_pnl': 0, 'equity_curve': [],
            'cumulative_net_pct_adjusted': None, 'adjusted_trades_n': 0,
            'avg_trade_pct_adjusted': None, 'best_trade_pct_adjusted': None,
            'worst_trade_pct_adjusted': None, 'max_drawdown_pct_adjusted': None,
            'sharpe_adjusted': None, 'sortino_adjusted': None,
            'risk_sample_n_adjusted': 0, 'max_consecutive_losses_adjusted': None,
            'total_dollar_pnl_adjusted': None, 'equity_curve_adjusted': [],
            'win_rate_curve': [],
            'days_running': 0, 'first_trade_date': None,
            'pairs': [], 'notional_usdt_per_fill': 50,
            'last_24h': {'closed_count': 0, 'open_count': 0, 'breakdown': None,
                         'closed_trades': [], 'open_positions': []},
        })

    pooled_trades.sort(key=lambda t: t['closed_time_utc'])

    total_trades = len(pooled_trades)

    # Dollar-weighted pooled return — chosen over an equal-weighted average
    # of the 10 pairs' own cumulative % because every trade across both
    # exchanges already shares the same fixed $50 notional (see
    # notional_usdt_per_fill), so dollar-weighting is directly supported by
    # existing data rather than an invented allocation split. The previous
    # version summed every trade's raw net_pct across all 10 independent
    # pairs (e.g. ~294%) — that implicitly treats the pool as one $50 stake
    # reused 518 times with zero cost of capital, not 518 independent $50
    # bets, and is not a real portfolio return. Correct dollar-weighted
    # return = total $ P&L / total $ deployed (each trade puts its own $50
    # at risk), which for a uniform per-trade notional reduces exactly to
    # the mean of each trade's own net_pct — verified by hand against each
    # pair's own (cumulative % / trade count) figure, which lands in the
    # same 0.3-0.8% band as this pooled result, not the old ~294%.
    total_dollar_deployed = total_trades * NOTIONAL_USDT_PER_FILL
    total_dollar_pnl = sum(t['net_pct'] / 100 * NOTIONAL_USDT_PER_FILL for t in pooled_trades)
    cumulative_net_pct = round(total_dollar_pnl / total_dollar_deployed * 100, 3)
    avg_trade_pct   = cumulative_net_pct  # same quantity: dollar-weighted mean == per-trade mean given uniform $50 sizing
    best_trade_pct  = round(max(t['net_pct'] for t in pooled_trades), 4)
    worst_trade_pct = round(min(t['net_pct'] for t in pooled_trades), 4)

    # Pooled equity curve — cumulative DOLLAR P&L in time order, at the
    # same fixed $50/trade notional used above. Dollars (not a re-summed
    # %) because % is only additive across trades that share one common
    # base — true here per-trade, but the curve needs a running total, and
    # a dollar total is unambiguous where a running "cumulative %" isn't
    # (see the headline-stat comment above for why the previous % version
    # was misleading).
    running_dollar = peak_dollar = 0.0
    max_dd_dollar = 0.0
    seen_ts = {}
    for t in pooled_trades:
        running_dollar = round(running_dollar + t['net_pct'] / 100 * NOTIONAL_USDT_PER_FILL, 2)
        peak_dollar = max(peak_dollar, running_dollar)
        max_dd_dollar = max(max_dd_dollar, peak_dollar - running_dollar)
        try:
            ts = int(datetime.fromisoformat(t['closed_time_utc'].replace('Z', '+00:00')).timestamp())
        except Exception:
            continue
        seen_ts[ts] = running_dollar   # keep latest value per timestamp
    equity = [{'time': ts, 'value': v} for ts, v in sorted(seen_ts.items())]
    # Expressed as % of total $ deployed, same denominator as the headline
    # return above, so the two figures are directly comparable.
    max_drawdown_pct = round(max_dd_dollar / total_dollar_deployed * 100, 4)

    trade_returns = [t['net_pct'] / 100 for t in pooled_trades]
    risk = _sharpe_sortino(trade_returns)
    max_consec = _max_consecutive_losses(trade_returns)

    # Real settled equivalents of every stat above — same dollar-weighted
    # methodology, restricted to trades that have actually settled
    # (net_pct itself for a complete round-trip; net_pct minus real
    # depth-modeled slippage for a forced close, once its adjustment cron
    # run has picked it up — see app/live_research.py / app/
    # live_research_weex.py's _load_adjustments/_apply_settlement).
    # /performance renders ONLY these settled figures (raw stays in this
    # response, just unused by the page) — a pair like NODLUSDT can have a
    # positive raw sum but a negative real-slippage-adjusted one, so every
    # figure here is computed from net_pct_adjusted directly rather than
    # derived from (or assumed same-signed as) the raw figures above.
    adjusted_trades = [t for t in pooled_trades if t.get('net_pct_adjusted') is not None]
    if adjusted_trades:
        total_dollar_deployed_adj = len(adjusted_trades) * NOTIONAL_USDT_PER_FILL
        total_dollar_pnl_adj = sum(t['net_pct_adjusted'] / 100 * NOTIONAL_USDT_PER_FILL for t in adjusted_trades)
        cumulative_net_pct_adjusted = round(total_dollar_pnl_adj / total_dollar_deployed_adj * 100, 3)
        avg_trade_pct_adjusted   = cumulative_net_pct_adjusted
        best_trade_pct_adjusted  = round(max(t['net_pct_adjusted'] for t in adjusted_trades), 4)
        worst_trade_pct_adjusted = round(min(t['net_pct_adjusted'] for t in adjusted_trades), 4)

        # Win rate off the same real settled figure — a still-pending
        # forced close (excluded from adjusted_trades) contributes to
        # neither wins nor the denominator, same as app/live_research.py's
        # _win_rate().
        win_rate = round(sum(1 for t in adjusted_trades if t['net_pct_adjusted'] > 0) / len(adjusted_trades) * 100, 1)

        running_dollar_adj = peak_dollar_adj = 0.0
        max_dd_dollar_adj = 0.0
        seen_ts_adj = {}
        # Cumulative win rate over time — same "as of this trade's close"
        # logic as the equity curve below, tracking win rate instead of
        # $P&L. adjusted_trades is already sorted by closed_time_utc
        # (inherited from pooled_trades above), so this is a running
        # count over the same sequence, deduping same-timestamp trades to
        # their latest value exactly like the equity curve does.
        wins_so_far = 0
        seen_ts_wr = {}
        for i, t in enumerate(adjusted_trades):
            running_dollar_adj = round(running_dollar_adj + t['net_pct_adjusted'] / 100 * NOTIONAL_USDT_PER_FILL, 2)
            peak_dollar_adj = max(peak_dollar_adj, running_dollar_adj)
            max_dd_dollar_adj = max(max_dd_dollar_adj, peak_dollar_adj - running_dollar_adj)
            if t['net_pct_adjusted'] > 0:
                wins_so_far += 1
            try:
                ts = int(datetime.fromisoformat(t['closed_time_utc'].replace('Z', '+00:00')).timestamp())
            except Exception:
                continue
            seen_ts_adj[ts] = running_dollar_adj
            seen_ts_wr[ts] = round(wins_so_far / (i + 1) * 100, 1)
        equity_adjusted = [{'time': ts, 'value': v} for ts, v in sorted(seen_ts_adj.items())]
        win_rate_curve = [{'time': ts, 'value': v} for ts, v in sorted(seen_ts_wr.items())]
        max_drawdown_pct_adjusted = round(max_dd_dollar_adj / total_dollar_deployed_adj * 100, 4)
        total_dollar_pnl_adjusted = round(total_dollar_pnl_adj, 2)

        trade_returns_adjusted = [t['net_pct_adjusted'] / 100 for t in adjusted_trades]
        risk_adjusted = _sharpe_sortino(trade_returns_adjusted)
        max_consec_adjusted = _max_consecutive_losses(trade_returns_adjusted)
    else:
        win_rate = 0
        cumulative_net_pct_adjusted = None
        avg_trade_pct_adjusted = None
        best_trade_pct_adjusted = None
        worst_trade_pct_adjusted = None
        equity_adjusted = []
        win_rate_curve = []
        max_drawdown_pct_adjusted = None
        total_dollar_pnl_adjusted = None
        risk_adjusted = {'sharpe': None, 'sortino': None, 'n': 0}
        max_consec_adjusted = None

    first_start = min(starts) if starts else None

    # Last 24 Hours — pooled across all 10 pairs. Built straight from each
    # pair's own closed_trades/open_position (already computed above for
    # pair_details), tagged with pair/exchange so the combined list reads
    # sensibly. Same settled-only convention as the rest of the page for
    # the dollar breakdown (see _breakdown_totals_usd) — a still-pending
    # forced close counts toward closed_count but not the $ totals.
    from app.pair_anonymizer import slug_for_key, scrub

    last_24h_closed = []
    for d in pair_details:
        for t in d['closed_trades']:
            tagged = dict(t)
            tagged['pair'] = d['pair']
            tagged['slug'] = slug_for_key(d['pair'])
            tagged['exchange'] = d['exchange']
            last_24h_closed.append(tagged)
    last_24h_closed = _within_last_24h(last_24h_closed)

    last_24h_open = []
    for d in pair_details:
        if d.get('open_position'):
            op = dict(d['open_position'])
            op['pair'] = d['pair']
            op['slug'] = slug_for_key(d['pair'])
            op['exchange'] = d['exchange']
            last_24h_open.append(op)

    last_24h = {
        'closed_count':   len(last_24h_closed),
        'open_count':     len(last_24h_open),
        'breakdown':      _breakdown_totals_usd(last_24h_closed, NOTIONAL_USDT_PER_FILL),
        'closed_trades':  last_24h_closed,
        'open_positions': last_24h_open,
    }

    pairs_out = [{
        'pair':              d['pair'],
        'slug':              slug_for_key(d['pair']),
        'exchange':          d['exchange'],
        'suspended':         d['suspended'],
        'days_running':      d['days_running'],
        'trades':            d['complete_rts'] + d['forced_closes'],
        'complete_rts':      d['complete_rts'],
        'forced_closes':     d['forced_closes'],
        'win_rate':          d['win_rate'],
        'realized_pnl_pct':  d['realized_pnl_pct'],
        'adjusted':          d.get('adjusted'),
        'adjusted_note':     d.get('adjusted_note'),
        'best_trade_pct':    d.get('best_trade_pct_adjusted'),
        'worst_trade_pct':   d.get('worst_trade_pct_adjusted'),
        'has_open_position': d['open_position'] is not None,
        'risk_note':         d.get('risk_note'),
        'status':            d.get('status'),
        'status_label':      d.get('status_label'),
        'live_since_utc':    d.get('live_since_utc'),
        'paper_since_note':  d.get('paper_since_note'),
    } for d in pair_details]

    return jsonify(scrub({
        'total_trades':       total_trades,
        'win_rate':           win_rate,
        # Raw figures — kept in the response for potential future reuse, but
        # /performance no longer renders these; it shows the _adjusted
        # fields below exclusively (see comment above adjusted_trades).
        'cumulative_net_pct': cumulative_net_pct,
        'avg_trade_pct':      avg_trade_pct,
        'best_trade_pct':     best_trade_pct,
        'worst_trade_pct':    worst_trade_pct,
        'max_drawdown_pct':   max_drawdown_pct,
        'sharpe':             risk['sharpe'],
        'sortino':            risk['sortino'],
        'risk_sample_n':      risk['n'],
        'max_consecutive_losses': max_consec,
        'total_dollar_pnl':   round(total_dollar_pnl, 2),
        'equity_curve':       equity,
        # Adjusted figures — what /performance actually displays.
        'cumulative_net_pct_adjusted': cumulative_net_pct_adjusted,
        'adjusted_trades_n':  len(adjusted_trades),
        'avg_trade_pct_adjusted':      avg_trade_pct_adjusted,
        'best_trade_pct_adjusted':     best_trade_pct_adjusted,
        'worst_trade_pct_adjusted':    worst_trade_pct_adjusted,
        'max_drawdown_pct_adjusted':   max_drawdown_pct_adjusted,
        'sharpe_adjusted':             risk_adjusted['sharpe'],
        'sortino_adjusted':            risk_adjusted['sortino'],
        'risk_sample_n_adjusted':      risk_adjusted['n'],
        'max_consecutive_losses_adjusted': max_consec_adjusted,
        'total_dollar_pnl_adjusted':   total_dollar_pnl_adjusted,
        'equity_curve_adjusted':       equity_adjusted,
        'win_rate_curve':              win_rate_curve,
        'days_running':       _days_running(first_start),
        'first_trade_date':   first_start[:10] if first_start else None,
        'pairs':              pairs_out,
        'notional_usdt_per_fill': NOTIONAL_USDT_PER_FILL,
        'last_24h':           last_24h,
    }))


@bp.route('/performance/<path:pair>')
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
    from app.pair_anonymizer import resolve_slug, scrub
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
    detail = scrub(detail)

    return render_template('performance_detail.html', pair=detail,
                           equity_json=_json.dumps(detail['equity']),
                           equity_adjusted_json=_json.dumps(detail.get('equity_adjusted') or []),
                           win_rate_curve_json=_json.dumps(detail.get('win_rate_curve') or []))


# ── Pages ─────────────────────────────────────
@bp.route('/')
def home():
    if session.get('user_id'):
        return redirect('/dashboard')
    return render_template('landing.html')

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
def how_it_works():
    return render_template('how_it_works.html')

@bp.route('/legal/terms')
def legal_terms():
    return render_template('legal/terms.html')

@bp.route('/legal/privacy')
def legal_privacy():
    return render_template('legal/privacy.html')

@bp.route('/legal/risk')
def legal_risk():
    return render_template('legal/risk.html')

@bp.route('/pricing')
def pricing_page():
    return render_template('pricing.html', plans=PLANS)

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
def contact_page():
    return render_template('contact.html')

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
# Real ticker names are shown as-is here, not anonymized — this whole
# section sits behind strategy_lab_required (email allowlist), unlike
# /performance below which is public and stays anonymized (see
# app/pair_anonymizer.py, still used there).
@bp.route('/strategy-lab')
@strategy_lab_required
def strategy_lab_page():
    return render_template('strategy_lab.html')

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
    return jsonify(get_live_research_stats())

@bp.route('/api/strategy-lab/live-research-cohort')
@strategy_lab_required
def api_strategy_lab_live_research_cohort():
    """Read-only stats for the 42-instance spread-width forward-test cohort
    (7 pairs x 6 widths, started 2026-08-22) — same source system as
    live-research above, disjoint set of state keys."""
    from app.live_research import get_cohort_stats
    return jsonify(get_cohort_stats())

@bp.route('/api/strategy-lab/live-research-hold-spread-matrix')
@strategy_lab_required
def api_strategy_lab_live_research_hold_spread_matrix():
    """Read-only stats for the 70-instance hold-window x spread-width
    forward-test matrix (7 pairs x 5 hold windows x 2 widths, started
    2026-08-23) — same source system as live-research above, disjoint set
    of state keys from both the live pairs and the spread-width cohort."""
    from app.live_research import get_hold_spread_matrix_stats
    return jsonify(get_hold_spread_matrix_stats())

@bp.route('/api/strategy-lab/live-research-nil-cohort')
@strategy_lab_required
def api_strategy_lab_live_research_nil_cohort():
    """Read-only stats for NILUSDT's own 6-instance spread-width cohort
    (started 2026-08-23) — same source system as live-research above,
    disjoint set of state keys from the original 42-instance cohort (NIL
    is not one of that cohort's 7 pairs)."""
    from app.live_research import get_nil_cohort_stats
    return jsonify(get_nil_cohort_stats())

@bp.route('/api/strategy-lab/live-research-nil-hold-spread-matrix')
@strategy_lab_required
def api_strategy_lab_live_research_nil_hold_spread_matrix():
    """Read-only stats for NILUSDT's own 10-instance hold-window x
    spread-width matrix (started 2026-08-23) — disjoint set of state keys
    from the original 70-instance matrix (NIL is not one of that matrix's
    7 pairs)."""
    from app.live_research import get_nil_hold_spread_matrix_stats
    return jsonify(get_nil_hold_spread_matrix_stats())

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
    import json as _json
    detail = get_live_research_detail(pair)
    if not detail:
        return redirect('/strategy-lab')
    return render_template('live_research_detail.html',
                           pair=detail, equity_json=_json.dumps(detail['equity']),
                           equity_adjusted_json=_json.dumps(detail.get('equity_adjusted') or []),
                           win_rate_curve_json=_json.dumps(detail.get('win_rate_curve') or []))

@bp.route('/api/strategy-lab/live-research/<path:pair>/detail')
@strategy_lab_required
def api_strategy_lab_live_research_detail(pair):
    from app.live_research import get_live_research_detail
    detail = get_live_research_detail(pair)
    if not detail:
        return jsonify({'error': 'Not found'}), 404
    return jsonify(detail)

@bp.route('/api/strategy-lab/live-research-weex')
@strategy_lab_required
def api_strategy_lab_live_research_weex():
    """Read-only stats for NODLUSDT/CAPINFRAUSDT — separate WEEX spot
    market-making research system (different exchange, different fee
    schedule than the MEXC live-research above; see app/live_research_weex.py)."""
    from app.live_research_weex import get_live_research_stats
    return jsonify(get_live_research_stats())

@bp.route('/api/strategy-lab/live-research-weex-cohort')
@strategy_lab_required
def api_strategy_lab_live_research_weex_cohort():
    """Read-only stats for the 12-instance NODLUSDT/CAPINFRAUSDT
    spread-width forward-test cohort (started 2026-08-23) — same WEEX
    source system as live-research-weex above, disjoint set of state
    keys."""
    from app.live_research_weex import get_cohort_stats
    return jsonify(get_cohort_stats())

@bp.route('/api/strategy-lab/live-research-weex-hold-spread-matrix')
@strategy_lab_required
def api_strategy_lab_live_research_weex_hold_spread_matrix():
    """Read-only stats for the 20-instance NODLUSDT/CAPINFRAUSDT
    hold-window x spread-width forward-test matrix (started 2026-08-23) —
    same WEEX source system, disjoint set of state keys from both the live
    pairs and the spread-width cohort."""
    from app.live_research_weex import get_hold_spread_matrix_stats
    return jsonify(get_hold_spread_matrix_stats())

@bp.route('/strategy-lab/live-research-weex/<path:pair>')
@strategy_lab_required
def live_research_weex_detail_page(pair):
    """Detail page for a WEEX live-research pair (NODLUSDT / CAPINFRAUSDT).
    Separate route from live_research_detail_page (MEXC) since the two
    systems' pair symbols aren't guaranteed disjoint long-term and the
    fee/params come from a different source file."""
    from app.live_research_weex import get_live_research_detail
    import json as _json
    detail = get_live_research_detail(pair)
    if not detail:
        return redirect('/strategy-lab')
    return render_template('live_research_detail.html',
                           pair=detail, equity_json=_json.dumps(detail['equity']),
                           equity_adjusted_json=_json.dumps(detail.get('equity_adjusted') or []),
                           win_rate_curve_json=_json.dumps(detail.get('win_rate_curve') or []))

@bp.route('/api/strategy-lab/live-research-weex/<path:pair>/detail')
@strategy_lab_required
def api_strategy_lab_live_research_weex_detail(pair):
    from app.live_research_weex import get_live_research_detail
    detail = get_live_research_detail(pair)
    if not detail:
        return jsonify({'error': 'Not found'}), 404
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
