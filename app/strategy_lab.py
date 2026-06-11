"""
Strategy Lab — 10 independent paper trading strategies.
Each runs on $10,000 starting balance, stored in data/strategy_lab/state.json.
All run every 30s via bot.py. Paper-only — no real orders sent.
"""

import json
import os
import threading
import pandas_ta as ta
import pandas as pd
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAB_DIR  = os.path.join(BASE_DIR, 'data', 'strategy_lab')
LAB_FILE = os.path.join(LAB_DIR, 'state.json')

STARTING_BALANCE = 10_000
RISK_PER_TRADE   = 0.02      # 2% of balance per trade
_state_lock      = threading.Lock()

# Grid trading constants (Strategy 6)
GRID_LEVELS  = 5      # 5 above + 5 below centre price
GRID_STEP    = 0.005  # 0.5% between levels
GRID_TP_PCT  = 0.004  # 0.4% take-profit per position
GRID_SL_PCT  = 0.010  # 1.0% stop-loss per position
GRID_SIZE    = 100.0  # $100 fixed per grid position

STRATEGY_DEFS = [
    {"id": 1,  "name": "Conservative ML+Rules",  "desc": "Both A+B must agree. BTC only.",             "coins": ["PI_XBTUSD"],                         "max_hours": 6,   "max_mins": None},
    {"id": 2,  "name": "Multi-Coin Conservative", "desc": "Both A+B agree across BTC, ETH, SOL.",       "coins": ["PI_XBTUSD", "PI_ETHUSD", "PI_SOLUSD"],"max_hours": 6,   "max_mins": None},
    {"id": 3,  "name": "EMA Trend Following",     "desc": "EMA 9/21 cross on 1H + EMA 200 filter.",    "coins": ["PI_XBTUSD"],                         "max_hours": 12,  "max_mins": None},
    {"id": 4,  "name": "Mean Reversion",          "desc": "RSI <28 BUY, >72 SELL on 5m. ATR SL/TP.",  "coins": ["PI_XBTUSD"],                         "max_hours": 4,   "max_mins": None},
    {"id": 5,  "name": "Momentum Scalping",       "desc": "MACD+vol 2x+RSI 45-55 on 1m. 20min max.",  "coins": ["PI_XBTUSD"],                         "max_hours": None,"max_mins": 20},
    {"id": 6,  "name": "Grid Trading",            "desc": "10 grid levels ±0.5%. $100/position.",      "coins": ["PI_XBTUSD"],                         "max_hours": None,"max_mins": None},
    {"id": 7,  "name": "Momentum Only",           "desc": "MACD+vol 1.3x+RSI 40-60 on 5m. No ML.",    "coins": ["PI_XBTUSD", "PI_ETHUSD", "PI_SOLUSD"],"max_hours": 6,   "max_mins": None},
    {"id": 8,  "name": "ML Only",                 "desc": "Pure ML ≥58% confidence. No rules.",        "coins": ["PI_XBTUSD"],                         "max_hours": 6,   "max_mins": None},
    {"id": 9,  "name": "Sentiment Contrarian",    "desc": "F&G <20 BUY, >80 SELL + MACD confirm.",     "coins": ["PI_XBTUSD", "PI_ETHUSD", "PI_SOLUSD"],"max_hours": 48,  "max_mins": None},
    {"id": 10, "name": "Aggressive Multi-Coin",   "desc": "A or B fires. ML 50%, vol 1.1x, RSI 35-65.","coins": ["PI_XBTUSD", "PI_ETHUSD", "PI_SOLUSD"],"max_hours": 6,   "max_mins": None},
]


# ── State management ──────────────────────────────────────────────────────────

def _load_state() -> dict:
    os.makedirs(LAB_DIR, exist_ok=True)
    if os.path.exists(LAB_FILE):
        try:
            with open(LAB_FILE) as f:
                return json.load(f)
        except Exception:
            pass
    state = {}
    for s in STRATEGY_DEFS:
        sid = str(s['id'])
        state[sid] = {
            "id":        s['id'],
            "name":      s['name'],
            "desc":      s['desc'],
            "coins":     s['coins'],
            "is_active": True,
            "balance":   STARTING_BALANCE,
            "positions": {},
            "trades":    [],
            "grid":      {},
        }
    _save_state_unlocked(state)
    return state


def _save_state_unlocked(state: dict):
    os.makedirs(LAB_DIR, exist_ok=True)
    tmp = LAB_FILE + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(state, f, indent=2, default=str)
    os.replace(tmp, LAB_FILE)


def _save_state(state: dict):
    _save_state_unlocked(state)


# ── Public API ────────────────────────────────────────────────────────────────

def get_all_stats() -> list:
    with _state_lock:
        state = _load_state()
    result = []
    for s_def in STRATEGY_DEFS:
        sid    = str(s_def['id'])
        s      = state.get(sid, {})
        trades = s.get('trades', [])
        wins   = [t for t in trades if t.get('pnl', 0) > 0]
        n      = len(trades)
        total_pnl = sum(t.get('pnl', 0) for t in trades)
        result.append({
            "id":           s_def['id'],
            "name":         s_def['name'],
            "desc":         s_def['desc'],
            "coins":        s_def['coins'],
            "is_active":    s.get('is_active', True),
            "pause_reason": s.get('pause_reason', None),
            "balance":      round(s.get('balance', STARTING_BALANCE), 2),
            "total_trades": n,
            "wins":         len(wins),
            "losses":       n - len(wins),
            "win_rate":     round(len(wins) / n * 100, 1) if n else 0,
            "total_pnl":    round(total_pnl, 2),
            "best_trade":   round(max((t.get('pnl', 0) for t in trades), default=0), 2),
            "worst_trade":  round(min((t.get('pnl', 0) for t in trades), default=0), 2),
            "open_count":   len(s.get('positions', {})),
        })
    return result


def toggle_strategy(strategy_id: int) -> bool | None:
    with _state_lock:
        state = _load_state()
        sid   = str(strategy_id)
        if sid not in state:
            return None
        state[sid]['is_active'] = not state[sid]['is_active']
        if state[sid]['is_active']:
            state[sid].pop('pause_reason', None)   # clear drawdown flag on manual resume
        _save_state(state)
        return state[sid]['is_active']


def get_strategy_detail(strategy_id: int) -> dict | None:
    with _state_lock:
        state = _load_state()
    sid   = str(strategy_id)
    s     = state.get(sid)
    s_def = next((d for d in STRATEGY_DEFS if d['id'] == strategy_id), None)
    if not s or not s_def:
        return None

    trades     = s.get('trades', [])
    positions  = list(s.get('positions', {}).values())
    wins       = [t for t in trades if t.get('pnl', 0) > 0]
    n          = len(trades)
    total_pnl  = sum(t.get('pnl', 0) for t in trades)

    durations = []
    for t in trades:
        try:
            entry = datetime.fromisoformat(t['entry_time'])
            exit_ = datetime.fromisoformat(t['exit_time'])
            mins = (exit_ - entry).total_seconds() / 60
            durations.append(mins)
            h, m = divmod(int(mins), 60)
            t['duration_label'] = f"{h}h {m}m" if h else f"{m}m"
        except Exception:
            t['duration_label'] = '—'
    avg_dur_mins = round(sum(durations) / len(durations), 1) if durations else 0

    # Equity curve: cumulative balance after each closed trade
    sorted_trades = sorted(trades, key=lambda t: t.get('exit_time', ''))
    equity = [{'x': 'Start', 'y': STARTING_BALANCE}]
    running = STARTING_BALANCE
    for t in sorted_trades:
        running = round(running + t.get('pnl', 0), 2)
        label   = (t.get('exit_time') or '')[:16].replace('T', ' ')
        equity.append({'x': label, 'y': running})

    return {
        'id':              strategy_id,
        'name':            s.get('name', s_def['name']),
        'desc':            s.get('desc', s_def['desc']),
        'coins':           s_def['coins'],
        'is_active':       s.get('is_active', True),
        'balance':         round(s.get('balance', STARTING_BALANCE), 2),
        'total_trades':    n,
        'wins':            len(wins),
        'losses':          n - len(wins),
        'win_rate':        round(len(wins) / n * 100, 1) if n else 0,
        'total_pnl':       round(total_pnl, 2),
        'best_trade':      round(max((t.get('pnl', 0) for t in trades), default=0), 2),
        'worst_trade':     round(min((t.get('pnl', 0) for t in trades), default=0), 2),
        'avg_dur_mins':    avg_dur_mins,
        'equity':          equity,
        'positions':       positions,
        'closed_trades':   list(reversed(sorted_trades)),
    }


def reset_strategy(strategy_id: int) -> bool:
    with _state_lock:
        state = _load_state()
        sid   = str(strategy_id)
        if sid not in state:
            return False
        state[sid].update({
            "balance":   STARTING_BALANCE,
            "positions": {},
            "trades":    [],
            "grid":      {},
        })
        _save_state(state)
    return True


# ── Signal functions ──────────────────────────────────────────────────────────

def _sig_conservative(symbol: str, require_both: bool = True) -> dict:
    """Strategies 1+2: existing combined signal. require_both checks both A and B agree."""
    from app.signals import get_combined_signal
    data = get_combined_signal(symbol)
    if not require_both:
        return data
    va = (data.get('version_a') or {}).get('signal', 'HOLD')
    vb = (data.get('version_b') or {}).get('signal', 'HOLD')
    if va == vb and va in ('BUY', 'SELL'):
        return {'signal': va, 'reason': f'Both A+B agree: {va}'}
    return {'signal': 'HOLD', 'reason': f'Versions disagree (A={va}, B={vb})'}


def _sig_ema_trend(symbol: str) -> dict:
    """Strategy 3: EMA 9/21 crossover on 1H with EMA 200 trend filter."""
    from app.fetcher import get_candles
    df = get_candles(symbol, '1h', 250)
    if df is None or len(df) < 230:
        return {'signal': 'HOLD', 'reason': 'Insufficient 1H data'}

    df['ema9']   = ta.ema(df['close'], length=9)
    df['ema21']  = ta.ema(df['close'], length=21)
    df['ema200'] = ta.ema(df['close'], length=200)

    last = df.iloc[-1]
    prev = df.iloc[-2]

    def _f(v):
        return float(v) if pd.notna(v) else None

    price      = _f(last['close'])
    ema9       = _f(last['ema9'])
    ema21      = _f(last['ema21'])
    ema200     = _f(last['ema200'])
    prev_ema9  = _f(prev['ema9'])
    prev_ema21 = _f(prev['ema21'])

    if any(v is None for v in [price, ema9, ema21, ema200, prev_ema9, prev_ema21]):
        return {'signal': 'HOLD', 'reason': 'EMA not ready'}

    bull_cross = (prev_ema9 <= prev_ema21) and (ema9 > ema21)
    bear_cross = (prev_ema9 >= prev_ema21) and (ema9 < ema21)

    if bull_cross and price > ema200:
        return {'signal': 'BUY',  'reason': 'EMA9 crossed above EMA21, price > EMA200'}
    if bear_cross and price < ema200:
        return {'signal': 'SELL', 'reason': 'EMA9 crossed below EMA21, price < EMA200'}
    return {'signal': 'HOLD', 'reason': 'No EMA crossover or trend filter failed'}


def _sig_mean_reversion(symbol: str) -> dict:
    """Strategy 4: RSI < 28 → BUY, RSI > 72 → SELL on 5m chart."""
    from app.fetcher import get_candles
    df = get_candles(symbol, '5m', 50)
    if df is None or len(df) < 20:
        return {'signal': 'HOLD', 'reason': 'Insufficient 5m data'}

    rsi_series = ta.rsi(df['close'], length=14)
    rsi = float(rsi_series.iloc[-1]) if pd.notna(rsi_series.iloc[-1]) else None
    if rsi is None:
        return {'signal': 'HOLD', 'reason': 'RSI not ready'}

    if rsi < 28:
        return {'signal': 'BUY',  'reason': f'RSI oversold ({rsi:.1f})'}
    if rsi > 72:
        return {'signal': 'SELL', 'reason': f'RSI overbought ({rsi:.1f})'}
    return {'signal': 'HOLD', 'reason': f'RSI neutral ({rsi:.1f})'}


def _sig_momentum_scalp(symbol: str) -> dict:
    """Strategy 5: MACD crossover on 1m + volume 2x avg + RSI 45-55."""
    from app.fetcher import get_candles
    df = get_candles(symbol, '1m', 60)
    if df is None or len(df) < 35:
        return {'signal': 'HOLD', 'reason': 'Insufficient 1m data'}

    df['rsi']      = ta.rsi(df['close'], length=14)
    macd           = ta.macd(df['close'], fast=12, slow=26, signal=9)
    df['macd']     = macd['MACD_12_26_9']
    df['macd_sig'] = macd['MACDs_12_26_9']
    df['vol_ma']   = df['volume'].rolling(20).mean()

    def _f(v):
        return float(v) if pd.notna(v) else None

    last = df.iloc[-1]
    prev = df.iloc[-2]
    rsi      = _f(last['rsi'])
    macd_v   = _f(last['macd'])
    msig     = _f(last['macd_sig'])
    vol_ma   = _f(last['vol_ma'])
    volume   = float(last['volume'])
    p_macd   = _f(prev['macd'])
    p_msig   = _f(prev['macd_sig'])

    if any(v is None for v in [rsi, macd_v, msig, vol_ma, p_macd, p_msig]):
        return {'signal': 'HOLD', 'reason': 'Indicators not ready'}

    vol_spike = vol_ma > 0 and (volume / vol_ma) >= 2.0
    rsi_ok    = 45 <= rsi <= 55

    if not vol_spike or not rsi_ok:
        return {'signal': 'HOLD', 'reason': f'vol_spike={vol_spike} rsi={rsi:.1f}'}

    if (macd_v > msig) and (p_macd <= p_msig):
        return {'signal': 'BUY',  'reason': f'MACD bull cross + vol 2x + RSI {rsi:.1f}'}
    if (macd_v < msig) and (p_macd >= p_msig):
        return {'signal': 'SELL', 'reason': f'MACD bear cross + vol 2x + RSI {rsi:.1f}'}
    return {'signal': 'HOLD', 'reason': 'No MACD crossover'}


def _sig_momentum_only(symbol: str) -> dict:
    """Strategy 7: MACD crossover on 5m + volume 1.3x + RSI 40-60. No ML."""
    from app.fetcher import get_candles
    df = get_candles(symbol, '5m', 60)
    if df is None or len(df) < 35:
        return {'signal': 'HOLD', 'reason': 'Insufficient 5m data'}

    df['rsi']      = ta.rsi(df['close'], length=14)
    macd           = ta.macd(df['close'], fast=12, slow=26, signal=9)
    df['macd']     = macd['MACD_12_26_9']
    df['macd_sig'] = macd['MACDs_12_26_9']
    df['vol_ma']   = df['volume'].rolling(20).mean()

    def _f(v):
        return float(v) if pd.notna(v) else None

    last = df.iloc[-1]
    prev = df.iloc[-2]
    rsi    = _f(last['rsi'])
    macd_v = _f(last['macd'])
    msig   = _f(last['macd_sig'])
    vol_ma = _f(last['vol_ma'])
    volume = float(last['volume'])
    p_macd = _f(prev['macd'])
    p_msig = _f(prev['macd_sig'])

    if any(v is None for v in [rsi, macd_v, msig, vol_ma, p_macd, p_msig]):
        return {'signal': 'HOLD', 'reason': 'Indicators not ready'}

    vol_ratio = volume / vol_ma if vol_ma > 0 else 0
    vol_ok    = vol_ratio >= 1.3
    rsi_ok    = 40 <= rsi <= 60

    if not vol_ok or not rsi_ok:
        return {'signal': 'HOLD', 'reason': f'vol={vol_ratio:.1f}x rsi={rsi:.1f}'}

    if (macd_v > msig) and (p_macd <= p_msig):
        return {'signal': 'BUY',  'reason': f'MACD bull + vol {vol_ratio:.1f}x + RSI {rsi:.1f}'}
    if (macd_v < msig) and (p_macd >= p_msig):
        return {'signal': 'SELL', 'reason': f'MACD bear + vol {vol_ratio:.1f}x + RSI {rsi:.1f}'}
    return {'signal': 'HOLD', 'reason': 'No MACD crossover'}


def _sig_ml_only(symbol: str) -> dict:
    """Strategy 8: ML ≥58% confidence. BTC only (ML not trained on ETH/SOL)."""
    if symbol != 'PI_XBTUSD':
        return {'signal': 'HOLD', 'reason': 'ML not trained for this coin'}
    from app.ml_model import get_signal as _ml
    ml = _ml(symbol)
    if ml.get('error'):
        return {'signal': 'HOLD', 'reason': f"ML error: {ml['error']}"}
    if ml['raw_signal'] == 'HOLD':
        return {'signal': 'HOLD', 'reason': 'ML predicts HOLD'}
    if ml['confidence'] >= 0.58:
        return {'signal': ml['raw_signal'], 'reason': f"ML {ml['confidence']:.0%} conf → {ml['raw_signal']}"}
    return {'signal': 'HOLD', 'reason': f"ML conf {ml['confidence']:.0%} < 58%"}


def _sig_sentiment(symbol: str, fg_value: int, fg_label: str) -> dict:
    """Strategy 9: Fear & Greed extremes (<20 BUY, >80 SELL) + MACD direction confirm."""
    from app.fetcher import get_candles
    df = get_candles(symbol, '5m', 60)
    if df is None or len(df) < 35:
        return {'signal': 'HOLD', 'reason': 'Insufficient data'}

    macd           = ta.macd(df['close'], fast=12, slow=26, signal=9)
    df['macd']     = macd['MACD_12_26_9']
    df['macd_sig'] = macd['MACDs_12_26_9']

    last   = df.iloc[-1]
    macd_v = float(last['macd'])     if pd.notna(last['macd'])     else None
    msig   = float(last['macd_sig']) if pd.notna(last['macd_sig']) else None

    if macd_v is None or msig is None:
        return {'signal': 'HOLD', 'reason': 'MACD not ready'}

    if fg_value < 20 and macd_v > msig:
        return {'signal': 'BUY',  'reason': f'Extreme fear ({fg_value}) + MACD bullish'}
    if fg_value > 80 and macd_v < msig:
        return {'signal': 'SELL', 'reason': f'Extreme greed ({fg_value}) + MACD bearish'}
    return {'signal': 'HOLD', 'reason': f'F&G {fg_value} ({fg_label}) — no extreme'}


def _sig_aggressive(symbol: str) -> dict:
    """Strategy 10: Modified A+B with ML 50%, vol 1.1x, RSI 35-65. Either version fires."""
    from app.rules_engine import get_signal as _rules_fn
    rules = _rules_fn(symbol)

    if rules.get('error') or rules.get('blocked_reason') in ('weekend', 'outside_hours'):
        return {'signal': 'HOLD', 'reason': rules.get('blocked_reason') or rules.get('error')}

    layer1   = rules.get('layer1_trend', 'neutral')
    layer2   = rules.get('layer2_cross', False)
    rsi      = rules.get('rsi') or 50
    vr       = rules.get('vol_ratio') or 0
    conflict = rules.get('blocked_reason') == 'conflict'

    rsi_ok = 35 <= rsi <= 65
    vol_ok = vr >= 1.1

    if conflict or not layer2 or not rsi_ok or not vol_ok:
        return {'signal': 'HOLD', 'reason': f'Rules HOLD (rsi={rsi:.1f} vol={vr:.1f}x conflict={conflict})'}

    direction = 'BUY' if layer1 == 'bullish' else ('SELL' if layer1 == 'bearish' else None)
    if not direction:
        return {'signal': 'HOLD', 'reason': 'No clear trend direction'}

    # Only use ML for BTC
    ml_conf  = 0.0
    ml_dir   = 'HOLD'
    probs    = {}
    if symbol == 'PI_XBTUSD':
        from app.ml_model import get_signal as _ml
        ml_res  = _ml(symbol)
        if not ml_res.get('error'):
            ml_conf = ml_res.get('confidence', 0)
            ml_dir  = ml_res.get('raw_signal', 'HOLD')
            probs   = ml_res.get('probabilities', {})

    # Version A: ML ≥50% + same direction as rules
    if ml_dir == direction and ml_conf >= 0.50:
        return {'signal': direction, 'reason': f'A: ML {ml_conf:.0%} + rules agree'}

    # Version B: rules direction, ML P(direction) ≥50%
    ml_prob = probs.get(direction, 0.0)
    if ml_prob >= 0.50:
        return {'signal': direction, 'reason': f'B: rules + ML P({direction})={ml_prob:.0%}'}

    # No ML available (ETH/SOL) — fire on rules alone
    if symbol != 'PI_XBTUSD':
        return {'signal': direction, 'reason': f'Rules-only (no ML for {symbol})'}

    return {'signal': 'HOLD', 'reason': 'Neither A nor B at modified thresholds'}


def _get_signal(strategy_id: int, symbol: str, fg_value: int = 50, fg_label: str = 'Neutral') -> dict:
    try:
        if strategy_id in (1, 2):
            return _sig_conservative(symbol, require_both=True)
        if strategy_id == 3:
            return _sig_ema_trend(symbol)
        if strategy_id == 4:
            return _sig_mean_reversion(symbol)
        if strategy_id == 5:
            return _sig_momentum_scalp(symbol)
        if strategy_id == 7:
            return _sig_momentum_only(symbol)
        if strategy_id == 8:
            return _sig_ml_only(symbol)
        if strategy_id == 9:
            return _sig_sentiment(symbol, fg_value, fg_label)
        if strategy_id == 10:
            return _sig_aggressive(symbol)
    except Exception as e:
        return {'signal': 'HOLD', 'reason': f'Error: {e}'}
    return {'signal': 'HOLD', 'reason': 'Unknown strategy'}


# ── Position management ───────────────────────────────────────────────────────

def _open_position(s_state: dict, pos_key: str, symbol: str, side: str,
                   price: float, atr: float | None, reason: str, strategy_id: int):
    balance  = s_state['balance']
    risk_amt = balance * RISK_PER_TRADE

    if atr and atr > 0:
        if strategy_id == 4:        # Mean Reversion: SL 1×ATR, TP 0.5×ATR
            sl_dist = atr * 1.0
            tp_dist = atr * 0.5
        elif strategy_id == 5:      # Scalping: SL 0.5×ATR, TP 1×ATR
            sl_dist = atr * 0.5
            tp_dist = atr * 1.0
        else:
            sl_dist = atr * 2.0
            tp_dist = atr * 4.0
    else:
        sl_dist = price * 0.015
        tp_dist = price * 0.030

    sl_dist = max(sl_dist, price * 0.001)
    qty     = round(risk_amt / sl_dist, 6)

    if side == 'BUY':
        sl = round(price - sl_dist, 4)
        tp = round(price + tp_dist, 4)
    else:
        sl = round(price + sl_dist, 4)
        tp = round(price - tp_dist, 4)

    trade = {
        'id':          len(s_state['trades']) + 1,
        'symbol':      symbol,
        'side':        side,
        'entry_price': price,
        'quantity':    qty,
        'stop_loss':   sl,
        'take_profit': tp,
        'entry_time':  datetime.now().isoformat(),
        'reason':      reason,
        'strategy_id': strategy_id,
        'atr':         round(atr, 4) if atr else None,
    }
    s_state['positions'][pos_key] = trade
    try:
        from app.notifications import push as _push
        coin  = symbol.replace('PI_', '').replace('PF_', '').replace('USD', '/USD')
        sname = next((d['name'] for d in STRATEGY_DEFS if d['id'] == strategy_id), f'Strategy {strategy_id}')
        _push(
            title=f"{'Long' if side == 'BUY' else 'Short'} opened: {coin}",
            body=f"{sname} @ ${price:,.2f}",
            type_='trade_open',
            link=f'/strategy-lab/{strategy_id}'
        )
        from app.telegram import alert_strategy_trade_opened
        alert_strategy_trade_opened(trade, sname)
    except Exception:
        pass


def _close_position(s_state: dict, pos_key: str, price: float, reason: str):
    pos = s_state['positions'].get(pos_key)
    if not pos:
        return
    if pos['side'] == 'BUY':
        pnl = (price - pos['entry_price']) * pos['quantity']
    else:
        pnl = (pos['entry_price'] - price) * pos['quantity']
    closed = {**pos, 'exit_price': price, 'exit_time': datetime.now().isoformat(),
              'pnl': round(pnl, 2), 'close_reason': reason}
    s_state['trades'].append(closed)
    s_state['balance'] = round(s_state['balance'] + pnl, 2)
    del s_state['positions'][pos_key]

    # Auto-pause strategy when drawdown breaches $9,000
    if s_state['balance'] < 9000 and s_state.get('is_active', True):
        s_state['is_active']    = False
        s_state['pause_reason'] = 'paused_drawdown'
        try:
            from app.notifications import push as _push
            sid   = pos.get('strategy_id', 0)
            sname = next((d['name'] for d in STRATEGY_DEFS if d['id'] == sid), f'Strategy {sid}')
            _push(
                title=f"{sname} auto-paused",
                body=f"Balance hit ${s_state['balance']:,.2f} — drawdown limit reached",
                type_='info',
                link=f'/strategy-lab/{sid}',
            )
        except Exception:
            pass

    try:
        from app.notifications import push as _push
        coin  = pos['symbol'].replace('PI_', '').replace('PF_', '').replace('USD', '/USD')
        sid   = pos.get('strategy_id', 0)
        sname = next((d['name'] for d in STRATEGY_DEFS if d['id'] == sid), f'Strategy {sid}')
        if pnl >= 0:
            _push(title=f"+${pnl:.2f} — {coin} closed", body=sname, type_='trade_win',  link=f'/strategy-lab/{sid}')
        else:
            _push(title=f"-${abs(pnl):.2f} — {coin} closed", body=sname, type_='trade_loss', link=f'/strategy-lab/{sid}')
        from app.telegram import alert_strategy_trade_closed
        alert_strategy_trade_closed(closed, sname, s_state['balance'])
    except Exception:
        pass


def _check_sl_tp_hold(s_state: dict, symbol: str, price: float,
                      max_hours: int | None, max_mins: int | None):
    to_close = []
    for pos_key, pos in s_state['positions'].items():
        if pos.get('symbol') != symbol:
            continue
        try:
            entry_time = datetime.fromisoformat(pos['entry_time'])
            elapsed    = (datetime.now() - entry_time).total_seconds()
            if max_mins and elapsed / 60 >= max_mins:
                to_close.append((pos_key, 'max_duration'))
                continue
            if max_hours and elapsed / 3600 >= max_hours:
                to_close.append((pos_key, 'max_duration'))
                continue
        except Exception:
            pass
        sl = pos.get('stop_loss')
        tp = pos.get('take_profit')
        if pos['side'] == 'BUY':
            if sl and price <= sl:
                to_close.append((pos_key, 'stop_loss'))
            elif tp and price >= tp:
                to_close.append((pos_key, 'take_profit'))
        else:
            if sl and price >= sl:
                to_close.append((pos_key, 'stop_loss'))
            elif tp and price <= tp:
                to_close.append((pos_key, 'take_profit'))
    for pos_key, reason in to_close:
        _close_position(s_state, pos_key, price, reason)


# ── Grid Trading (Strategy 6) ─────────────────────────────────────────────────

def _init_grid(center_price: float) -> dict:
    levels = []
    for i in range(1, GRID_LEVELS + 1):
        levels.append(round(center_price * (1 + i * GRID_STEP), 2))
        levels.append(round(center_price * (1 - i * GRID_STEP), 2))
    return {
        'center_price': center_price,
        'last_reset':   datetime.now().isoformat(),
        'prev_price':   center_price,
        'levels':       sorted(levels),
        'crossed':      [],
    }


def _run_grid_tick(s_state: dict, symbol: str, current_price: float):
    grid = s_state.get('grid') or {}

    if not grid.get('center_price'):
        grid = _init_grid(current_price)
        s_state['grid'] = grid

    # Reset every 24 hours
    try:
        if (datetime.now() - datetime.fromisoformat(grid['last_reset'])).total_seconds() > 86400:
            # Close all grid positions at current price
            for pk in list(s_state['positions'].keys()):
                _close_position(s_state, pk, current_price, 'grid_reset')
            grid = _init_grid(current_price)
            s_state['grid'] = grid
            return
    except Exception:
        pass

    center     = grid['center_price']
    prev_price = grid.get('prev_price', current_price)
    crossed    = grid.get('crossed', [])

    # Close existing grid positions that hit TP or SL
    to_close = []
    for pos_key, pos in s_state['positions'].items():
        tp = pos.get('take_profit')
        sl = pos.get('stop_loss')
        if pos['side'] == 'BUY':
            if tp and current_price >= tp:
                to_close.append((pos_key, 'take_profit'))
            elif sl and current_price <= sl:
                to_close.append((pos_key, 'stop_loss'))
        else:
            if tp and current_price <= tp:
                to_close.append((pos_key, 'take_profit'))
            elif sl and current_price >= sl:
                to_close.append((pos_key, 'stop_loss'))

    for pos_key, reason in to_close:
        _close_position(s_state, pos_key, current_price, reason)
        # Un-cross the level so we can re-enter
        try:
            level = float(pos_key.split('_')[1])
            if level in crossed:
                crossed.remove(level)
        except Exception:
            pass

    # Check for new grid entries (price must cross a level this tick)
    levels = grid.get('levels', [])
    for level in levels:
        if level in crossed:
            continue
        if len(s_state['positions']) >= GRID_LEVELS * 2:
            break

        pk_long  = f"GRID_{level:.2f}_LONG"
        pk_short = f"GRID_{level:.2f}_SHORT"

        if level < center:
            # Price dropping to lower grid level → LONG
            if prev_price > level >= current_price and pk_long not in s_state['positions']:
                tp  = round(level * (1 + GRID_TP_PCT), 2)
                sl  = round(level * (1 - GRID_SL_PCT), 2)
                qty = round(GRID_SIZE / current_price, 6)
                s_state['positions'][pk_long] = {
                    'id':          f"G{int(datetime.now().timestamp())}",
                    'symbol':      symbol,
                    'side':        'BUY',
                    'entry_price': current_price,
                    'quantity':    qty,
                    'take_profit': tp,
                    'stop_loss':   sl,
                    'entry_time':  datetime.now().isoformat(),
                    'reason':      f'Grid LONG @ {level}',
                    'strategy_id': 6,
                }
                crossed.append(level)
        else:
            # Price rising to upper grid level → SHORT
            if prev_price < level <= current_price and pk_short not in s_state['positions']:
                tp  = round(level * (1 - GRID_TP_PCT), 2)
                sl  = round(level * (1 + GRID_SL_PCT), 2)
                qty = round(GRID_SIZE / current_price, 6)
                s_state['positions'][pk_short] = {
                    'id':          f"G{int(datetime.now().timestamp())}",
                    'symbol':      symbol,
                    'side':        'SELL',
                    'entry_price': current_price,
                    'quantity':    qty,
                    'take_profit': tp,
                    'stop_loss':   sl,
                    'entry_time':  datetime.now().isoformat(),
                    'reason':      f'Grid SHORT @ {level}',
                    'strategy_id': 6,
                }
                crossed.append(level)

    grid['prev_price'] = current_price
    grid['crossed']    = crossed
    s_state['grid']    = grid


# ── Main tick ─────────────────────────────────────────────────────────────────

def run_tick():
    """Called from bot.py every 30s. Runs all active strategies."""
    from app.fetcher import get_current_price, compute_atr, get_fear_greed_index

    with _state_lock:
        state = _load_state()

    # Fetch Fear & Greed once per tick (shared across strategies 9)
    try:
        fg    = get_fear_greed_index()
        fg_v  = fg.get('value', 50)
        fg_lbl= fg.get('label', 'Neutral')
    except Exception:
        fg_v, fg_lbl = 50, 'Neutral'

    for s_def in STRATEGY_DEFS:
        sid = str(s_def['id'])
        s   = state.get(sid)
        if not s or not s.get('is_active', True):
            continue
        try:
            _tick_strategy(state, sid, s_def, fg_v, fg_lbl)
        except Exception as e:
            print(f"[StratLab] S{sid} error: {e}")

    with _state_lock:
        _save_state(state)


def _tick_strategy(state: dict, sid: str, s_def: dict, fg_v: int, fg_lbl: str):
    from app.fetcher import get_current_price, compute_atr
    s = state[sid]

    for symbol in s_def['coins']:
        try:
            current_price = get_current_price(symbol)
            if not current_price:
                continue

            if s_def['id'] == 6:
                _run_grid_tick(s, symbol, current_price)
                continue

            max_hours = s_def['max_hours']
            max_mins  = s_def['max_mins']

            _check_sl_tp_hold(s, symbol, current_price, max_hours, max_mins)

            # Strategy 9: close position if F&G normalizes
            if s_def['id'] == 9 and symbol in s.get('positions', {}):
                if 40 <= fg_v <= 60:
                    _close_position(s, symbol, current_price, 'fg_normalized')
                    continue

            # Skip if already in this coin
            if symbol in s.get('positions', {}):
                continue

            atr = compute_atr(symbol)
            sig = _get_signal(s_def['id'], symbol, fg_v, fg_lbl)

            if sig.get('signal') in ('BUY', 'SELL'):
                _open_position(s, symbol, symbol, sig['signal'], current_price,
                               atr, sig.get('reason', ''), s_def['id'])

            state[sid] = s

        except Exception as e:
            print(f"[StratLab] S{sid}/{symbol} error: {e}")
