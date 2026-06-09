from flask import Blueprint, jsonify, request, render_template, session, redirect
from functools import wraps
from app.fetcher import get_candles, get_24h_stats, get_fear_greed_index, get_multi_coin_prices, get_crypto_news, get_top_coins, get_global_market, get_coin_detail, get_coin_chart
from app.indicators import run_all
from app.signals import generate_signal
from app.trader import get_portfolio, open_trade, close_trade, close_all_positions, get_trades, reset_paper_account
from app.backtester import run_backtest
from app.auth import create_user, verify_user, verify_email_token, new_verification_token, send_verification_email
import config, os, json, subprocess, signal as sig_module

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
        return f(*args, **kwargs)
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
    data     = request.json
    username = (data.get('username') or '').strip()
    email    = (data.get('email')    or '').strip()
    password = (data.get('password') or '')

    if not all([username, email, password]):
        return jsonify({'ok': False, 'error': 'All fields required'})
    if len(password) < 6:
        return jsonify({'ok': False, 'error': 'Password must be at least 6 characters'})

    result = create_user(username, email, password)
    if result['ok']:
        send_verification_email(result['email'], result['token'])
        return jsonify({'ok': True, 'verify': True, 'email': result['email']})
    return jsonify(result)

@bp.route('/verify-email/<token>')
def verify_email(token):
    result = verify_email_token(token)
    if result == 'expired':
        return render_template('verify_email.html', status='expired')
    if not result:
        return render_template('verify_email.html', status='invalid')
    return render_template('verify_email.html', status='success', username=result.get('username', ''))

@bp.route('/api/auth/resend-verification', methods=['POST'])
def api_resend_verification():
    data  = request.json
    email = (data.get('email') or '').strip().lower()
    if not email:
        return jsonify({'ok': False, 'error': 'Email required'})
    token = new_verification_token(email)
    if token:
        send_verification_email(email, token)
    return jsonify({'ok': True, 'message': 'If that email exists and is unverified, a new link has been sent.'})

@bp.route('/api/auth/login', methods=['POST'])
def api_login():
    data = request.json
    user = verify_user(data.get('email', ''), data.get('password', ''))
    if not user:
        return jsonify({'ok': False, 'error': 'Invalid email or password'})
    if not user.get('email_verified'):
        return jsonify({'ok': False, 'unverified': True,
                        'error': 'Please verify your email before logging in.',
                        'email': user['email']})
    session['user_id']  = user['id']
    session['username'] = user['username']
    session['email']    = user['email']
    return jsonify({'ok': True})

@bp.route('/api/auth/logout', methods=['POST'])
def api_logout():
    session.clear()
    return jsonify({'ok': True})


# ── Pages ─────────────────────────────────────
@bp.route('/')
@login_required
def dashboard():
    return render_template('index.html')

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

@bp.route('/settings')
@login_required
def settings_page():
    return render_template('settings.html')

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
@login_required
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

@bp.route('/api/fear-greed')
@login_required
def api_fear_greed():
    return jsonify(get_fear_greed_index())

@bp.route('/api/stats/<symbol>')
@login_required
def api_stats(symbol):
    return jsonify(get_24h_stats(symbol))

@bp.route('/api/news')
@login_required
def api_news():
    return jsonify(get_crypto_news(limit=8))

@bp.route('/api/markets')
@login_required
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
    return jsonify(get_portfolio(user_id=current_user_id()))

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
        'rsi_oversold':     o.get('rsi_oversold',     config.RSI_OVERSOLD),
        'rsi_overbought':   o.get('rsi_overbought',   config.RSI_OVERBOUGHT),
        'telegram_enabled': o.get('telegram_enabled', config.TELEGRAM_ENABLED),
        'telegram_token':   o.get('telegram_token',   config.TELEGRAM_BOT_TOKEN),
        'telegram_chat_id': o.get('telegram_chat_id', config.TELEGRAM_CHAT_ID),
        'use_testnet':      o.get('use_testnet',      config.USE_TESTNET),
    })

@bp.route('/api/settings', methods=['POST'])
@login_required
def api_save_settings():
    data    = request.json
    uid     = current_user_id()
    allowed = ['timeframe','risk_per_trade','stop_loss_pct','take_profit_pct',
               'rsi_oversold','rsi_overbought','telegram_enabled','telegram_token','telegram_chat_id']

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
