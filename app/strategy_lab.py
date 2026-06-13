"""
Strategy Lab — 20 independent paper trading strategies.
Each runs on $10,000 starting balance, stored in data/strategy_lab/state.json.
All run every 30s via bot.py. Paper-only — no real orders sent.
"""

import json
import os
import pickle
import threading
import pandas_ta as ta
import pandas as pd
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAB_DIR  = os.path.join(BASE_DIR, 'data', 'strategy_lab')
LAB_FILE = os.path.join(LAB_DIR, 'state.json')

STARTING_BALANCE = 1_000
RISK_PER_TRADE   = 0.02      # 2% of balance per trade
_state_lock      = threading.Lock()

TAKER_FEE_RATE = 0.00075   # Kraken taker fee per side (0.075%)
SLIPPAGE_RATE  = 0.0005    # estimated market impact / slippage
SPREAD_RATE    = 0.0002    # half-spread estimate

# Per-strategy max notional (USD) — caps ATR-based sizing to control leverage
MAX_NOTIONAL = {
    1:  2000,   # Conservative ML+Rules — 2×
    2:  2000,   # Multi-Coin Conservative — 2×
    3:  3000,   # EMA Trend Following — 3×
    4:  2000,   # Mean Reversion — 2× (can be wrong for long)
    5:  3000,   # Momentum Scalping — 3×
    6:  1000,   # Grid Trading — 1× (multi-position)
    7:  3000,   # Momentum Only — 3×
    8:  3000,   # ML Only — 3×
    9:  2000,   # Sentiment Contrarian — 2×
    10: 3000,   # Aggressive Multi-Coin — 3×
    11: 3000,   # SuperTrend + EMA — 3×
    12: 2000,   # Bollinger Bands + RSI — 2×
    13: 3000,   # VWAP Crossover — 3×
    14: 3000,   # Random Forest ML — 3×
    15: 3000,   # Ensemble ML — 3×
    16: 3000,   # Gradient Boosting ML — 3×
    17: 3000,   # WaveTrend Oscillator — 3×
    18: 1000,   # DCA Bot — 1× (multi-position)
    19: 3000,   # Volatility Breakout — 3×
    20: 2000,   # Stat Arb BTC/ETH — 2× (pair trade)
    # ── ML variants (IDs 21-28) ──────────────────────────────────────────────
    21: 3000,   # ML 62% threshold — 3×
    22: 3000,   # ML 65% threshold — 3×
    23: 3000,   # ML 70% threshold — 3×
    24: 1000,   # ML 58% threshold — 1×
    25: 1000,   # ML 62% threshold — 1×
    26: 1000,   # ML 65% threshold — 1×
    27: 3000,   # ML 58% 1H signals — 3×
    28: 3000,   # ML 58% 4H signals — 3×
}

# Grid constants (Strategy 6)
GRID_LEVELS  = 10
GRID_STEP    = 0.005
GRID_TP_PCT  = 0.004
GRID_SL_PCT  = 0.010
GRID_SIZE    = 25.0

# DCA constants (Strategy 18)
DCA_INTERVAL_HOURS = 4
DCA_FIXED_AMOUNT   = 100.0
DCA_EXIT_PROFIT    = 0.02
DCA_EXIT_LOSS      = 0.03

# Stat Arb constants (Strategy 20)
STAT_ARB_LOOKBACK = 20
STAT_ARB_Z_ENTRY  = 2.0
STAT_ARB_Z_EXIT   = 0.5
STAT_ARB_MAX_HRS  = 12

# RF/GB training flags
_rf_training_started = False
_gb_training_started = False

# Trailing stop (applies to all strategies except S4, S12, S18, S20)
TRAILING_TRIGGER_MULT = 1.5   # activate after profit >= 1.5x ATR
TRAILING_DIST_MULT    = 1.0   # trail SL at 1x ATR behind current price
TRAILING_SKIP_IDS     = {4, 12, 18, 20}

# Market regime — ADX(14) on 1H BTC
REGIME_TRENDING   = {1, 2, 3, 5, 7, 8, 10, 11, 13, 17, 19, 21, 22, 23, 24, 25, 26, 27, 28}
REGIME_RANGING    = {4, 6, 12, 18}
REGIME_TRANSITION = {1, 6, 8, 14, 15, 16, 21, 22, 23, 24, 25, 26, 27, 28}
REGIME_ALWAYS     = {9, 20}   # run regardless of regime

# Correlation filter — skip ETH/SOL trade if BTC correlation exceeds threshold
CORR_THRESHOLD = 0.8

# Volatile market pause — detects if BTC moves >3% in last 15min (3×5m candles)
VOLATILE_MOVE_THRESHOLD      = 0.03   # 3%
VOLATILE_PAUSE_HOURS_DEFAULT = 4      # default pause duration when toggle is ON

# Per-strategy drawdown protection — closes all open positions if unrealised loss exceeds threshold
DRAWDOWN_PROTECTION_THRESHOLD = 200.0   # default $200 (global, applied to all strategies)

# Per-position hard stop — closes a single position if unrealised loss exceeds 2× the intended max loss per trade
HARD_STOP_AMOUNT = 40.0   # $20 intended max (2% risk) × 2 = $40

# Runtime caches — refreshed once per run_tick call
_regime_cache         = {
    'regime':            'unknown',
    'adx':               0.0,
    'adx_4h':            {'PI_XBTUSD': 0.0,  'PI_ETHUSD': 0.0,  'PF_SOLUSD': 0.0},
    'atr_ratio_1h':      {'PI_XBTUSD': 1.0,  'PI_ETHUSD': 1.0,  'PF_SOLUSD': 1.0},
    'ema9_1h':           {'PI_XBTUSD': None, 'PI_ETHUSD': None, 'PF_SOLUSD': None},
    'ema21_1h':          {'PI_XBTUSD': None, 'PI_ETHUSD': None, 'PF_SOLUSD': None},
    'ema9_4h':           {'PI_XBTUSD': None, 'PI_ETHUSD': None, 'PF_SOLUSD': None},
    'ema21_4h':          {'PI_XBTUSD': None, 'PI_ETHUSD': None, 'PF_SOLUSD': None},
    'rsi_1h':            {'PI_XBTUSD': None, 'PI_ETHUSD': None, 'PF_SOLUSD': None},
    'rsi_4h':            {'PI_XBTUSD': None, 'PI_ETHUSD': None, 'PF_SOLUSD': None},
    'macd_hist_15m':     {'PI_XBTUSD': None},
    'bb_upper_1h':       {'PI_XBTUSD': None},
    'bb_lower_1h':       {'PI_XBTUSD': None},
    'price_1h':          {'PI_XBTUSD': None, 'PI_ETHUSD': None, 'PF_SOLUSD': None},
    'supertrend_dir_1h': {'PI_XBTUSD': None},
}
_corr_cache           = {'btc_eth': 0.5, 'btc_sol': 0.5}
_volatile_pause_until = None          # datetime | None

STRATEGY_DEFS = [
    # ── Original 10 ──────────────────────────────────────────────────────────
    {"id": 1,  "name": "Conservative ML+Rules",  "desc": "Both A+B must agree. BTC only.",             "coins": ["PI_XBTUSD"],                              "max_hours": 6,   "max_mins": None},
    {"id": 2,  "name": "Multi-Coin Conservative", "desc": "Both A+B agree across BTC, ETH, SOL.",       "coins": ["PI_XBTUSD", "PI_ETHUSD", "PF_SOLUSD"],   "max_hours": 6,   "max_mins": None},
    {"id": 3,  "name": "EMA Trend Following",     "desc": "EMA 9/21 cross on 1H + EMA 200 filter.",    "coins": ["PI_XBTUSD"],                              "max_hours": 12,  "max_mins": None},
    {"id": 4,  "name": "Mean Reversion",          "desc": "RSI <28 BUY, >72 SELL on 5m. ATR SL/TP.",  "coins": ["PI_XBTUSD"],                              "max_hours": 4,   "max_mins": None},
    {"id": 5,  "name": "Momentum Scalping",       "desc": "MACD+vol 2x+RSI 45-55 on 1m. 20min max.",  "coins": ["PI_XBTUSD"],                              "max_hours": None,"max_mins": 20},
    {"id": 6,  "name": "Grid Trading",            "desc": "20 grid levels ±0.5%. $25/position.",      "coins": ["PI_XBTUSD"],                              "max_hours": None,"max_mins": None},
    {"id": 7,  "name": "Momentum Only",           "desc": "MACD+vol 1.3x+RSI 40-60 on 5m. No ML.",    "coins": ["PI_XBTUSD", "PI_ETHUSD", "PF_SOLUSD"],   "max_hours": 6,   "max_mins": None},
    {"id": 8,  "name": "ML Only",                 "desc": "Pure ML ≥58% confidence. No rules.",        "coins": ["PI_XBTUSD"],                              "max_hours": 6,   "max_mins": None},
    {"id": 9,  "name": "Sentiment Contrarian",    "desc": "F&G <20 BUY, >80 SELL + MACD confirm.",     "coins": ["PI_XBTUSD", "PI_ETHUSD", "PF_SOLUSD"],   "max_hours": 16,  "max_mins": None},
    {"id": 10, "name": "Aggressive Multi-Coin",   "desc": "A or B fires. ML 50%, vol 1.1x, RSI 35-65.","coins": ["PI_XBTUSD", "PI_ETHUSD", "PF_SOLUSD"],   "max_hours": 6,   "max_mins": None},
    # ── New 10 ───────────────────────────────────────────────────────────────
    {"id": 11, "name": "SuperTrend + EMA",        "desc": "SuperTrend(10,3) + EMA21 + vol spike 5m.",  "coins": ["PI_XBTUSD"],                              "max_hours": 6,   "max_mins": None},
    {"id": 12, "name": "Bollinger Bands + RSI",   "desc": "BB lower+RSI<35 / upper+RSI>65. TP=midband.","coins": ["PI_XBTUSD"],                             "max_hours": 6,   "max_mins": None},
    {"id": 13, "name": "VWAP Crossover",          "desc": "VWAP cross + MACD histogram + vol 1.3x.",   "coins": ["PI_XBTUSD"],                              "max_hours": 6,   "max_mins": None},
    {"id": 14, "name": "Random Forest ML",        "desc": "Random Forest ≥60% confidence. BTC only.",  "coins": ["PI_XBTUSD"],                              "max_hours": 6,   "max_mins": None},
    {"id": 15, "name": "Ensemble ML",             "desc": "XGBoost + RF + GB unanimous agreement.",     "coins": ["PI_XBTUSD"],                              "max_hours": 6,   "max_mins": None},
    {"id": 16, "name": "Gradient Boosting ML",    "desc": "GradientBoosting ≥60% confidence. BTC only.","coins": ["PI_XBTUSD"],                             "max_hours": 6,   "max_mins": None},
    {"id": 17, "name": "WaveTrend Oscillator",    "desc": "WT ±60 reversal + MACD. BTC+ETH+SOL.",      "coins": ["PI_XBTUSD", "PI_ETHUSD", "PF_SOLUSD"],   "max_hours": 6,   "max_mins": None},
    {"id": 18, "name": "DCA Bot",                 "desc": "$100 BUY every 4h. Exit at +2% or -1.5%.",  "coins": ["PI_XBTUSD"],                              "max_hours": None,"max_mins": None},
    {"id": 19, "name": "Volatility Breakout",     "desc": "ATR spike 2x avg + 4H high/low break.",     "coins": ["PI_XBTUSD", "PI_ETHUSD", "PF_SOLUSD"],   "max_hours": 3,   "max_mins": None},
    {"id": 20, "name": "Stat Arb BTC/ETH",        "desc": "BTC/ETH ratio ±2σ pairs mean reversion.",   "coins": ["PI_XBTUSD", "PI_ETHUSD"],                 "max_hours": None,"max_mins": None},
    # ── ML Variants ──────────────────────────────────────────────────────────
    {"id": 21, "name": "ML Only 62%",   "desc": "Pure ML ≥62% confidence. No rules.",          "coins": ["PI_XBTUSD"], "max_hours": 6, "max_mins": None},
    {"id": 22, "name": "ML Only 65%",   "desc": "Pure ML ≥65% confidence. No rules.",          "coins": ["PI_XBTUSD"], "max_hours": 6, "max_mins": None},
    {"id": 23, "name": "ML Only 70%",   "desc": "Pure ML ≥70% confidence. No rules.",          "coins": ["PI_XBTUSD"], "max_hours": 6, "max_mins": None},
    {"id": 24, "name": "ML Only 58% 1×","desc": "Pure ML ≥58% confidence. 1× position size.", "coins": ["PI_XBTUSD"], "max_hours": 6, "max_mins": None},
    {"id": 25, "name": "ML Only 62% 1×","desc": "Pure ML ≥62% confidence. 1× position size.", "coins": ["PI_XBTUSD"], "max_hours": 6, "max_mins": None},
    {"id": 26, "name": "ML Only 65% 1×","desc": "Pure ML ≥65% confidence. 1× position size.", "coins": ["PI_XBTUSD"], "max_hours": 6, "max_mins": None},
    {"id": 27, "name": "ML Only 1H",    "desc": "ML ≥58% on 1H candles. Model trained on 5m — approx only.", "coins": ["PI_XBTUSD"], "max_hours": 6, "max_mins": None},
    {"id": 28, "name": "ML Only 4H",    "desc": "ML ≥58% on 4H candles. Model trained on 5m — approx only.", "coins": ["PI_XBTUSD"], "max_hours": 6, "max_mins": None},
]


# ── State management ──────────────────────────────────────────────────────────

def _load_state() -> dict:
    os.makedirs(LAB_DIR, exist_ok=True)
    state = {}
    if os.path.exists(LAB_FILE):
        try:
            with open(LAB_FILE) as f:
                state = json.load(f)
        except Exception:
            pass

    # Add any strategies missing from state (migration)
    changed = False
    for s in STRATEGY_DEFS:
        sid = str(s['id'])
        if sid not in state:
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
            changed = True
    # Migrate top-level settings
    if 'volatile_pause_settings' not in state:
        state['volatile_pause_settings'] = {
            'enabled': False,
            'hours':   VOLATILE_PAUSE_HOURS_DEFAULT,
        }
        changed = True
    if 'global_drawdown_threshold' not in state:
        state['global_drawdown_threshold'] = DRAWDOWN_PROTECTION_THRESHOLD
        changed = True
    if changed:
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
    today_str = datetime.now().date().isoformat()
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
            "is_active":              s.get('is_active', True),
            "pause_reason":           s.get('pause_reason', None),
            "drawdown_warning":       s.get('balance', STARTING_BALANCE) < 900,
            "drawdown_protection_active": s.get('drawdown_protection_blocked_until') == today_str,
            "balance":                round(s.get('balance', STARTING_BALANCE), 2),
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
            state[sid].pop('pause_reason', None)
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

    trades    = s.get('trades', [])
    positions = list(s.get('positions', {}).values())
    wins      = [t for t in trades if t.get('pnl', 0) > 0]
    n         = len(trades)
    total_pnl    = sum(t.get('pnl',        0) for t in trades)
    total_gross  = sum(t.get('gross_pnl',  0) for t in trades)
    total_fees   = sum(t.get('fee_cost',   0) for t in trades)
    total_slip   = sum(t.get('slip_cost',  0) for t in trades)
    total_spread = sum(t.get('spread_cost',0) for t in trades)
    total_fund   = sum(t.get('funding_cost',0) for t in trades)
    total_costs  = sum(t.get('total_cost', 0) for t in trades)
    cost_summary = {
        'gross_pnl':    round(total_gross,  2),
        'total_costs':  round(total_costs,  2),
        'fees':         round(total_fees,   2),
        'slippage':     round(total_slip,   2),
        'spread':       round(total_spread, 2),
        'funding':      round(total_fund,   2),
        'net_pnl':      round(total_pnl,    2),
    }

    durations = []
    for t in trades:
        try:
            entry = datetime.fromisoformat(t['entry_time'])
            exit_ = datetime.fromisoformat(t['exit_time'])
            mins  = (exit_ - entry).total_seconds() / 60
            durations.append(mins)
            h, m = divmod(int(mins), 60)
            t['duration_label'] = f"{h}h {m}m" if h else f"{m}m"
        except Exception:
            t['duration_label'] = '—'
    avg_dur_mins = round(sum(durations) / len(durations), 1) if durations else 0

    sorted_trades = sorted(trades, key=lambda t: t.get('exit_time', ''))
    equity  = [{'x': 'Start', 'y': STARTING_BALANCE}]
    running = STARTING_BALANCE
    for t in sorted_trades:
        running = round(running + t.get('pnl', 0), 2)
        label   = (t.get('exit_time') or '')[:16].replace('T', ' ')
        equity.append({'x': label, 'y': running})

    return {
        'id':            strategy_id,
        'name':          s.get('name', s_def['name']),
        'desc':          s.get('desc', s_def['desc']),
        'coins':         s_def['coins'],
        'is_active':     s.get('is_active', True),
        'balance':       round(s.get('balance', STARTING_BALANCE), 2),
        'total_trades':  n,
        'wins':          len(wins),
        'losses':        n - len(wins),
        'win_rate':      round(len(wins) / n * 100, 1) if n else 0,
        'total_pnl':     round(total_pnl, 2),
        'best_trade':    round(max((t.get('pnl', 0) for t in trades), default=0), 2),
        'worst_trade':   round(min((t.get('pnl', 0) for t in trades), default=0), 2),
        'avg_dur_mins':  avg_dur_mins,
        'equity':        equity,
        'positions':     positions,
        'closed_trades': list(reversed(sorted_trades)),
        'cost_summary':  cost_summary,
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
        state[sid].pop('last_dca_time', None)
        state[sid].pop('drawdown_protection_blocked_until', None)
        _save_state(state)
    return True


# ── Signal functions: original 10 ────────────────────────────────────────────

def _sig_conservative(symbol: str, require_both: bool = True) -> dict:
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

    last   = df.iloc[-1]
    prev   = df.iloc[-2]
    rsi    = _f(last['rsi'])
    macd_v = _f(last['macd'])
    msig   = _f(last['macd_sig'])
    vol_ma = _f(last['vol_ma'])
    volume = float(last['volume'])
    p_macd = _f(prev['macd'])
    p_msig = _f(prev['macd_sig'])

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

    last   = df.iloc[-1]
    prev   = df.iloc[-2]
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


def _sig_ml_only(symbol: str, threshold: float = 0.58) -> dict:
    if symbol != 'PI_XBTUSD':
        return {'signal': 'HOLD', 'reason': 'ML not trained for this coin'}
    from app.ml_model import get_signal as _ml
    ml = _ml(symbol)
    if ml.get('error'):
        return {'signal': 'HOLD', 'reason': f"ML error: {ml['error']}"}
    if ml['raw_signal'] == 'HOLD':
        return {'signal': 'HOLD', 'reason': 'ML predicts HOLD'}
    if ml['confidence'] >= threshold:
        return {'signal': ml['raw_signal'], 'reason': f"ML {ml['confidence']:.0%} conf → {ml['raw_signal']}"}
    return {'signal': 'HOLD', 'reason': f"ML conf {ml['confidence']:.0%} < {threshold:.0%}"}


def _sig_ml_on_tf(symbol: str, timeframe: str, n_candles: int, threshold: float) -> dict:
    """Run XGBoost model on a non-default timeframe. Model was trained on 5m — approximate only."""
    if symbol != 'PI_XBTUSD':
        return {'signal': 'HOLD', 'reason': 'ML not trained for this coin'}
    model_path = os.path.join(BASE_DIR, 'data', 'ml_model.pkl')
    if not os.path.exists(model_path):
        return {'signal': 'HOLD', 'reason': 'Model not found'}
    try:
        import joblib
        from app.fetcher  import get_candles
        from app.ml_model import _build_features
        bundle = joblib.load(model_path)
        df = get_candles(symbol, timeframe, n_candles)
        if df is None or len(df) < 50:
            return {'signal': 'HOLD', 'reason': f'Insufficient {timeframe} data'}
        df           = _build_features(df, symbol)
        feature_cols = bundle.get('features', [])
        df_clean     = df.dropna(subset=feature_cols)
        if len(df_clean) == 0:
            return {'signal': 'HOLD', 'reason': 'Features have NaN'}
        row       = df_clean.iloc[-1][feature_cols].values.reshape(1, -1)
        model     = bundle['model']
        label_map = bundle.get('label_map', {'SELL': 0, 'HOLD': 1, 'BUY': 2})
        inv_map   = {v: k for k, v in label_map.items()}
        proba     = model.predict_proba(row)[0]
        best_idx  = int(proba.argmax())
        best_cls  = inv_map.get(best_idx, 'HOLD')
        best_prob = float(proba[best_idx])
        if best_cls == 'HOLD':
            return {'signal': 'HOLD', 'reason': f'ML({timeframe}) predicts HOLD'}
        if best_prob >= threshold:
            return {'signal': best_cls, 'reason': f"ML({timeframe}) {best_prob:.0%} conf → {best_cls}"}
        return {'signal': 'HOLD', 'reason': f"ML({timeframe}) conf {best_prob:.0%} < {threshold:.0%}"}
    except Exception as e:
        return {'signal': 'HOLD', 'reason': f'ML({timeframe}) error: {e}'}


def _sig_sentiment(symbol: str, fg_value: int, fg_label: str) -> dict:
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

    # Price confirmation: 2 of last 3 candles must show reversal direction
    last3       = df.tail(3)
    rising_bars  = (last3['close'] > last3['open']).sum()
    falling_bars = (last3['close'] < last3['open']).sum()

    if fg_value < 20 and macd_v > msig:
        if rising_bars >= 2:
            return {'signal': 'BUY', 'reason': f'Extreme fear ({fg_value}) + MACD bullish + {rising_bars}/3 candles rising'}
        return {'signal': 'HOLD', 'reason': f'Extreme fear ({fg_value}) but only {rising_bars}/3 candles rising — waiting for reversal'}

    if fg_value > 80 and macd_v < msig:
        if falling_bars >= 2:
            return {'signal': 'SELL', 'reason': f'Extreme greed ({fg_value}) + MACD bearish + {falling_bars}/3 candles falling'}
        return {'signal': 'HOLD', 'reason': f'Extreme greed ({fg_value}) but only {falling_bars}/3 candles falling — waiting for reversal'}

    return {'signal': 'HOLD', 'reason': f'F&G {fg_value} ({fg_label}) — no extreme'}


def _sig_aggressive(symbol: str) -> dict:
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

    ml_conf = 0.0
    ml_dir  = 'HOLD'
    probs   = {}
    if symbol == 'PI_XBTUSD':
        from app.ml_model import get_signal as _ml
        ml_res  = _ml(symbol)
        if not ml_res.get('error'):
            ml_conf = ml_res.get('confidence', 0)
            ml_dir  = ml_res.get('raw_signal', 'HOLD')
            probs   = ml_res.get('probabilities', {})

    if ml_dir == direction and ml_conf >= 0.50:
        return {'signal': direction, 'reason': f'A: ML {ml_conf:.0%} + rules agree'}

    ml_prob = probs.get(direction, 0.0)
    if ml_prob >= 0.50:
        return {'signal': direction, 'reason': f'B: rules + ML P({direction})={ml_prob:.0%}'}

    if symbol != 'PI_XBTUSD':
        return {'signal': direction, 'reason': f'Rules-only (no ML for {symbol})'}

    return {'signal': 'HOLD', 'reason': 'Neither A nor B at modified thresholds'}


# ── Signal functions: new strategies 11-19 ───────────────────────────────────

def _sig_supertrend(symbol: str) -> dict:
    """Strategy 11: SuperTrend(10,3) + EMA21 + volume above vol-EMA."""
    from app.fetcher import get_candles
    df = get_candles(symbol, '5m', 100)
    if df is None or len(df) < 50:
        return {'signal': 'HOLD', 'reason': 'Insufficient data'}

    st_df        = ta.supertrend(df['high'], df['low'], df['close'], length=10, multiplier=3.0)
    df['ema21']  = ta.ema(df['close'], length=21)
    df['vol_ema'] = ta.ema(df['volume'].astype(float), length=20)

    st_dir_col = next((c for c in st_df.columns if 'SUPERTd' in c), None)
    if st_dir_col is None:
        return {'signal': 'HOLD', 'reason': 'SuperTrend column not found'}

    df['st_dir'] = st_df[st_dir_col].values

    def _f(v):
        return float(v) if pd.notna(v) else None

    last     = df.iloc[-1]
    prev     = df.iloc[-2]
    price    = _f(last['close'])
    ema21    = _f(last['ema21'])
    vol_ema  = _f(last['vol_ema'])
    volume   = float(last['volume'])
    st_now   = _f(last['st_dir'])
    st_prev  = _f(prev['st_dir'])

    if any(v is None for v in [ema21, vol_ema, st_now, st_prev, price]):
        return {'signal': 'HOLD', 'reason': 'Indicators not ready'}

    vol_ok     = vol_ema > 0 and volume > vol_ema
    bull_cross = st_prev == -1 and st_now == 1
    bear_cross = st_prev == 1  and st_now == -1

    if bull_cross and price > ema21 and vol_ok:
        return {'signal': 'BUY',  'reason': f'SuperTrend bull cross, price > EMA21, vol spike'}
    if bear_cross and price < ema21:
        return {'signal': 'SELL', 'reason': f'SuperTrend bear cross, price < EMA21'}
    return {'signal': 'HOLD', 'reason': 'No SuperTrend crossover'}


def _sig_bb_rsi(symbol: str) -> dict:
    """Strategy 12: BB lower+RSI<35 BUY, BB upper+RSI>65 SELL. TP = middle band."""
    from app.fetcher import get_candles
    df = get_candles(symbol, '5m', 60)
    if df is None or len(df) < 25:
        return {'signal': 'HOLD', 'reason': 'Insufficient data'}

    bb  = ta.bbands(df['close'], length=20, std=2)
    df['rsi'] = ta.rsi(df['close'], length=14)

    bbl_col = next((c for c in bb.columns if 'BBL_' in c), None)
    bbu_col = next((c for c in bb.columns if 'BBU_' in c), None)
    bbm_col = next((c for c in bb.columns if 'BBM_' in c), None)
    if not all([bbl_col, bbu_col, bbm_col]):
        return {'signal': 'HOLD', 'reason': 'BB columns not found'}

    def _f(v):
        return float(v) if pd.notna(v) else None

    last  = df.iloc[-1]
    price = _f(last['close'])
    rsi   = _f(last['rsi'])
    bbl   = _f(bb[bbl_col].iloc[-1])
    bbu   = _f(bb[bbu_col].iloc[-1])
    bbm   = _f(bb[bbm_col].iloc[-1])

    if any(v is None for v in [price, rsi, bbl, bbu, bbm]):
        return {'signal': 'HOLD', 'reason': 'BB/RSI not ready'}

    if price <= bbl and rsi < 35:
        return {'signal': 'BUY',  'reason': f'BB lower touch ({price:.2f}<={bbl:.2f}), RSI {rsi:.1f}', 'tp_price': bbm}
    if price >= bbu and rsi > 65:
        return {'signal': 'SELL', 'reason': f'BB upper touch ({price:.2f}>={bbu:.2f}), RSI {rsi:.1f}', 'tp_price': bbm}
    return {'signal': 'HOLD', 'reason': f'BB neutral, RSI={rsi:.1f}'}


def _sig_vwap(symbol: str) -> dict:
    """Strategy 13: VWAP crossover + MACD histogram positive + vol 1.3x."""
    from app.fetcher import get_candles
    df = get_candles(symbol, '5m', 300)
    if df is None or len(df) < 30:
        return {'signal': 'HOLD', 'reason': 'Insufficient data'}

    # VWAP from all fetched candles (approximates daily since we fetch ~25h)
    df['typical'] = (df['high'] + df['low'] + df['close']) / 3
    df['tp_vol']  = df['typical'] * df['volume']
    df['vwap']    = df['tp_vol'].cumsum() / df['volume'].cumsum()

    macd          = ta.macd(df['close'], fast=12, slow=26, signal=9)
    df['macd_h']  = macd['MACDh_12_26_9']
    df['vol_ma']  = df['volume'].rolling(20).mean()

    def _f(v):
        return float(v) if pd.notna(v) else None

    last       = df.iloc[-1]
    prev       = df.iloc[-2]
    price      = _f(last['close'])
    prev_price = _f(prev['close'])
    vwap       = _f(last['vwap'])
    prev_vwap  = _f(prev['vwap'])
    macd_h     = _f(last['macd_h'])
    vol_ma     = _f(last['vol_ma'])
    volume     = float(last['volume'])

    if any(v is None for v in [price, prev_price, vwap, prev_vwap, macd_h, vol_ma]):
        return {'signal': 'HOLD', 'reason': 'VWAP not ready'}

    vol_ok     = vol_ma > 0 and (volume / vol_ma) >= 1.3
    bull_cross = prev_price < prev_vwap and price > vwap
    bear_cross = prev_price > prev_vwap and price < vwap

    if bull_cross and macd_h > 0 and vol_ok:
        return {'signal': 'BUY',  'reason': f'Price crossed above VWAP, MACD+, vol {volume/vol_ma:.1f}x'}
    if bear_cross and macd_h < 0:
        return {'signal': 'SELL', 'reason': f'Price crossed below VWAP, MACD-'}
    return {'signal': 'HOLD', 'reason': 'No VWAP crossover'}


def _wavetrend(df: pd.DataFrame, ch_len: int = 9, avg_len: int = 12):
    """Calculate WaveTrend oscillator. Returns (wt1, wt2) series."""
    hlc3 = (df['high'] + df['low'] + df['close']) / 3
    ema1 = hlc3.ewm(span=ch_len, adjust=False).mean()
    d    = (hlc3 - ema1).abs().ewm(span=ch_len, adjust=False).mean()
    ci   = (hlc3 - ema1) / (0.015 * d.replace(0, 1e-10))
    wt1  = ci.ewm(span=avg_len, adjust=False).mean()
    wt2  = wt1.rolling(4).mean()
    return wt1, wt2


def _sig_wavetrend(symbol: str) -> dict:
    """Strategy 17: WaveTrend ±60 reversal crossover + MACD confirm."""
    from app.fetcher import get_candles
    df = get_candles(symbol, '5m', 100)
    if df is None or len(df) < 50:
        return {'signal': 'HOLD', 'reason': 'Insufficient data'}

    wt1, _       = _wavetrend(df)
    macd         = ta.macd(df['close'], fast=12, slow=26, signal=9)
    macd_h_series = macd['MACDh_12_26_9']

    def _f(s, i=-1):
        v = s.iloc[i]
        return float(v) if pd.notna(v) else None

    last_wt1  = _f(wt1)
    prev_wt1  = _f(wt1, -2)
    macd_h    = _f(macd_h_series)

    if any(v is None for v in [last_wt1, prev_wt1, macd_h]):
        return {'signal': 'HOLD', 'reason': 'WaveTrend not ready'}

    bull_cross = prev_wt1 <= -60 and last_wt1 > -60
    bear_cross = prev_wt1 >= 60  and last_wt1 < 60

    if bull_cross and macd_h > 0:
        return {'signal': 'BUY',  'reason': f'WaveTrend oversold reversal ({last_wt1:.1f}), MACD+'}
    if bear_cross and macd_h < 0:
        return {'signal': 'SELL', 'reason': f'WaveTrend overbought reversal ({last_wt1:.1f}), MACD-'}
    return {'signal': 'HOLD', 'reason': f'WT={last_wt1:.1f}, no ±60 crossover'}


def _sig_volatility_breakout(symbol: str) -> dict:
    """Strategy 19: 1H ATR expanding + ATR spike 2x avg + 4H high/low breakout."""
    # ── 1H ATR expansion pre-filter (uses cached ratio, no extra fetch) ──────
    atr_ratio = _get_1h_atr_ratio(symbol)
    if atr_ratio <= 1.0:
        return {'signal': 'HOLD', 'reason': f'Volatility Breakout BLOCKED — 1H ATR contracting (ratio={atr_ratio:.2f}), likely false breakout'}

    from app.fetcher import get_candles
    df5m = get_candles(symbol, '5m', 100)
    df4h = get_candles(symbol, '4h', 5)
    if df5m is None or len(df5m) < 35 or df4h is None or len(df4h) < 2:
        return {'signal': 'HOLD', 'reason': 'Insufficient data'}

    atr_s   = ta.atr(df5m['high'], df5m['low'], df5m['close'], length=14)
    atr_avg = atr_s.rolling(20).mean()

    def _f(v):
        return float(v) if pd.notna(v) else None

    atr_cur = _f(atr_s.iloc[-1])
    atr_ma  = _f(atr_avg.iloc[-1])
    if atr_cur is None or atr_ma is None or atr_ma <= 0:
        return {'signal': 'HOLD', 'reason': 'ATR not ready'}

    if atr_cur < 2.0 * atr_ma:
        return {'signal': 'HOLD', 'reason': f'No vol spike (ATR {atr_cur:.4f} vs avg {atr_ma:.4f})'}

    prev_4h_high = float(df4h.iloc[-2]['high'])
    prev_4h_low  = float(df4h.iloc[-2]['low'])
    price        = float(df5m.iloc[-1]['close'])
    ratio        = atr_cur / atr_ma

    if price > prev_4h_high:
        return {'signal': 'BUY',  'reason': f'Vol spike {ratio:.1f}x ATR + 4H breakout above {prev_4h_high:.2f}'}
    if price < prev_4h_low:
        return {'signal': 'SELL', 'reason': f'Vol spike {ratio:.1f}x ATR + 4H breakdown below {prev_4h_low:.2f}'}
    return {'signal': 'HOLD', 'reason': f'Vol spike but price in 4H range'}


# ── Extra ML model helpers (strategies 14, 15, 16) ───────────────────────────

RF_MODEL_PATH = os.path.join(BASE_DIR, 'data', 'rf_model.pkl')
GB_MODEL_PATH = os.path.join(BASE_DIR, 'data', 'gb_model.pkl')


def _get_ml_prediction(model_path: str, symbol: str) -> dict:
    """Load pkl model, build features for current candle, return prediction."""
    if not os.path.exists(model_path):
        return {'signal': 'HOLD', 'reason': 'Model not trained yet — training in background'}
    try:
        with open(model_path, 'rb') as f:
            bundle = pickle.load(f)

        from app.ml_model import _build_features
        from app.fetcher  import get_candles
        df = get_candles(symbol, '5m', 300)
        if df is None or len(df) < 100:
            return {'signal': 'HOLD', 'reason': 'Insufficient candle data'}

        df           = _build_features(df, symbol)
        feature_cols = bundle.get('features', [])
        df_clean     = df.dropna(subset=feature_cols)
        if len(df_clean) == 0:
            return {'signal': 'HOLD', 'reason': 'Features have NaN'}

        row    = df_clean.iloc[-1][feature_cols].values.reshape(1, -1)
        model  = bundle['model']
        proba  = model.predict_proba(row)[0]
        classes = list(model.classes_)

        prob_dict   = {c: round(float(p), 4) for c, p in zip(classes, proba)}
        best_class  = classes[int(proba.argmax())]
        best_prob   = float(proba.max())

        return {
            'signal':        best_class if best_class in ('BUY', 'SELL') else 'HOLD',
            'confidence':    best_prob,
            'probabilities': prob_dict,
        }
    except Exception as e:
        return {'signal': 'HOLD', 'reason': f'Model error: {e}'}


def _train_rf_model_bg():
    global _rf_training_started
    try:
        import sys as _sys
        _sys.path.insert(0, BASE_DIR)
        from retrain import fetch_and_accumulate, engineer_features, create_labels, FEATURE_COLS as FC
        from sklearn.ensemble import RandomForestClassifier

        print('[StratLab] Training Random Forest model (background)...')
        df = fetch_and_accumulate()
        df = engineer_features(df)
        df = create_labels(df)
        df = df.dropna(subset=FC + ['label'])
        df = df[df['label'] != 'HOLD']

        X = df[FC].values
        y = df['label'].values
        model = RandomForestClassifier(n_estimators=200, max_depth=8, random_state=42, n_jobs=-1)
        model.fit(X, y)

        os.makedirs(os.path.join(BASE_DIR, 'data'), exist_ok=True)
        with open(RF_MODEL_PATH, 'wb') as f:
            pickle.dump({'model': model, 'features': FC}, f)
        print(f'[StratLab] RF model trained on {len(df)} samples, classes={list(model.classes_)}')
    except Exception as e:
        print(f'[StratLab] RF training failed: {e}')


def _train_gb_model_bg():
    global _gb_training_started
    try:
        import sys as _sys
        _sys.path.insert(0, BASE_DIR)
        from retrain import fetch_and_accumulate, engineer_features, create_labels, FEATURE_COLS as FC
        from sklearn.ensemble import GradientBoostingClassifier

        print('[StratLab] Training Gradient Boosting model (background)...')
        df = fetch_and_accumulate()
        df = engineer_features(df)
        df = create_labels(df)
        df = df.dropna(subset=FC + ['label'])
        df = df[df['label'] != 'HOLD']

        X = df[FC].values
        y = df['label'].values
        model = GradientBoostingClassifier(n_estimators=100, max_depth=4, random_state=42)
        model.fit(X, y)

        os.makedirs(os.path.join(BASE_DIR, 'data'), exist_ok=True)
        with open(GB_MODEL_PATH, 'wb') as f:
            pickle.dump({'model': model, 'features': FC}, f)
        print(f'[StratLab] GB model trained on {len(df)} samples, classes={list(model.classes_)}')
    except Exception as e:
        print(f'[StratLab] GB training failed: {e}')


def _ensure_rf_model():
    global _rf_training_started
    if not os.path.exists(RF_MODEL_PATH) and not _rf_training_started:
        _rf_training_started = True
        threading.Thread(target=_train_rf_model_bg, daemon=True).start()


def _ensure_gb_model():
    global _gb_training_started
    if not os.path.exists(GB_MODEL_PATH) and not _gb_training_started:
        _gb_training_started = True
        threading.Thread(target=_train_gb_model_bg, daemon=True).start()


def _sig_rf_ml(symbol: str) -> dict:
    """Strategy 14: Random Forest ≥60% confidence."""
    _ensure_rf_model()
    result = _get_ml_prediction(RF_MODEL_PATH, symbol)
    if result.get('confidence', 0) >= 0.60 and result['signal'] in ('BUY', 'SELL'):
        return {'signal': result['signal'], 'reason': f"RF {result['confidence']:.0%} conf → {result['signal']}"}
    return {'signal': 'HOLD', 'reason': result.get('reason') or f"RF conf {result.get('confidence', 0):.0%} < 60%"}


def _sig_ensemble_ml(symbol: str) -> dict:
    """Strategy 15: XGBoost + RF + GB unanimous + average confidence ≥62%."""
    _ensure_rf_model()
    _ensure_gb_model()
    from app.ml_model import get_signal as _xgb_sig
    xgb    = _xgb_sig(symbol)
    rf     = _get_ml_prediction(RF_MODEL_PATH, symbol)
    gb     = _get_ml_prediction(GB_MODEL_PATH, symbol)
    xgb_s  = xgb.get('raw_signal', 'HOLD')
    rf_s   = rf.get('signal', 'HOLD')
    gb_s   = gb.get('signal', 'HOLD')
    if xgb_s == rf_s == gb_s and xgb_s in ('BUY', 'SELL'):
        xgb_conf = xgb.get('confidence', 0.0)
        rf_conf  = rf.get('confidence', 0.0)
        gb_conf  = gb.get('confidence', 0.0)
        avg_conf = (xgb_conf + rf_conf + gb_conf) / 3
        if avg_conf >= 0.62:
            return {'signal': xgb_s, 'reason': f'XGB+RF+GB unanimous: {xgb_s} avg_conf={avg_conf:.0%}'}
        return {'signal': 'HOLD', 'reason': f'Unanimous {xgb_s} but avg_conf={avg_conf:.0%} < 62%'}
    return {'signal': 'HOLD', 'reason': f'No consensus (XGB={xgb_s}, RF={rf_s}, GB={gb_s})'}


def _sig_gb_ml(symbol: str) -> dict:
    """Strategy 16: Gradient Boosting ≥60% confidence."""
    _ensure_gb_model()
    result = _get_ml_prediction(GB_MODEL_PATH, symbol)
    if result.get('confidence', 0) >= 0.60 and result['signal'] in ('BUY', 'SELL'):
        return {'signal': result['signal'], 'reason': f"GB {result['confidence']:.0%} conf → {result['signal']}"}
    return {'signal': 'HOLD', 'reason': result.get('reason') or f"GB conf {result.get('confidence', 0):.0%} < 60%"}


# ── DCA Bot tick (Strategy 18) ────────────────────────────────────────────────

def _run_dca_tick(s_state: dict, symbol: str, current_price: float):
    """Buy $100 every 4h regardless of signal. Sell all when total P&L hits ±target."""
    # Check if it's time for a DCA buy
    last_dca = s_state.get('last_dca_time')
    should_buy = last_dca is None
    if last_dca:
        try:
            elapsed_h = (datetime.now() - datetime.fromisoformat(last_dca)).total_seconds() / 3600
            should_buy = elapsed_h >= DCA_INTERVAL_HOURS
        except Exception:
            should_buy = True

    if should_buy:
        # ── Daily RSI buy-size modifier ──────────────────────────────────────
        buy_mult   = 1.0
        rsi_reason = 'normal'
        try:
            from app.fetcher import get_candles as _gc
            df1d = _gc(symbol, '1d', 20)
            if df1d is not None and len(df1d) >= 15:
                rsi_d = float(ta.rsi(df1d['close'], length=14).iloc[-1])
                if not pd.isna(rsi_d):
                    if rsi_d < 35:
                        buy_mult   = 1.5
                        rsi_reason = f'1D RSI={rsi_d:.1f} dip'
                    elif rsi_d > 65:
                        buy_mult   = 0.5
                        rsi_reason = f'1D RSI={rsi_d:.1f} high'
                    else:
                        rsi_reason = f'1D RSI={rsi_d:.1f} neutral'
        except Exception:
            pass
        buy_mult   = max(0.25, min(2.0, buy_mult))
        buy_amount = round(DCA_FIXED_AMOUNT * buy_mult, 2)
        qty        = round(buy_amount / current_price, 8)
        print(f'[DCA] Buy: ${buy_amount:.0f} ({buy_mult:.2f}x — {rsi_reason}) @ ${current_price:,.2f}')
        pos_key = f'DCA_{int(datetime.now().timestamp())}'
        s_state['positions'][pos_key] = {
            'id':          pos_key,
            'symbol':      symbol,
            'side':        'BUY',
            'entry_price': current_price,
            'quantity':    qty,
            'stop_loss':   None,
            'take_profit': None,
            'entry_time':  datetime.now().isoformat(),
            'reason':      f'DCA ${buy_amount:.0f} ({buy_mult:.2f}x — {rsi_reason}) @ ${current_price:,.2f}',
            'strategy_id': 18,
            'dca_cost':    buy_amount,
        }
        s_state['last_dca_time'] = datetime.now().isoformat()

    # Check exit: total unrealized P&L vs total invested
    positions = s_state.get('positions', {})
    if not positions:
        return

    total_invested  = sum(p.get('dca_cost', p['entry_price'] * p['quantity']) for p in positions.values())
    total_unrealized = sum(
        (current_price - p['entry_price']) * p['quantity']
        for p in positions.values()
        if p.get('side') == 'BUY'
    )

    if total_invested <= 0:
        return

    pnl_pct = total_unrealized / total_invested

    if pnl_pct >= DCA_EXIT_PROFIT or pnl_pct <= -DCA_EXIT_LOSS:
        reason = 'dca_profit_target' if pnl_pct >= DCA_EXIT_PROFIT else 'dca_loss_limit'
        for pk in list(positions.keys()):
            _close_position(s_state, pk, current_price, reason)
        s_state.pop('last_dca_time', None)  # reset cycle after exit


# ── Stat Arb tick (Strategy 20) ──────────────────────────────────────────────

def _run_stat_arb_tick(s_state: dict):
    """BTC/ETH ratio z-score pairs trade. Entry at ±2σ, exit at ±0.5σ."""
    from app.fetcher import get_current_price, get_candles
    import numpy as np

    btc_price = get_current_price('PI_XBTUSD')
    eth_price = get_current_price('PI_ETHUSD')
    if not btc_price or not eth_price:
        return

    # Check max hold time on open legs
    for leg_key, coin_price in [('BTC_LEG', btc_price), ('ETH_LEG', eth_price)]:
        pos = s_state['positions'].get(leg_key)
        if pos:
            try:
                hours = (datetime.now() - datetime.fromisoformat(pos['entry_time'])).total_seconds() / 3600
                if hours >= STAT_ARB_MAX_HRS:
                    _close_position(s_state, 'BTC_LEG', btc_price, 'max_duration')
                    if 'ETH_LEG' in s_state['positions']:
                        _close_position(s_state, 'ETH_LEG', eth_price, 'max_duration')
                    return
            except Exception:
                pass

    # Check individual stop losses
    for leg_key, coin_price in [('BTC_LEG', btc_price), ('ETH_LEG', eth_price)]:
        pos = s_state['positions'].get(leg_key)
        if pos and pos.get('stop_loss'):
            sl = pos['stop_loss']
            hit = (pos['side'] == 'BUY' and coin_price <= sl) or \
                  (pos['side'] == 'SELL' and coin_price >= sl)
            if hit:
                _close_position(s_state, 'BTC_LEG', btc_price, 'stop_loss')
                if 'ETH_LEG' in s_state['positions']:
                    _close_position(s_state, 'ETH_LEG', eth_price, 'leg_sl_exit')
                return

    # Historical ratio for z-score
    btc_df = get_candles('PI_XBTUSD', '5m', STAT_ARB_LOOKBACK + 5)
    eth_df = get_candles('PI_ETHUSD', '5m', STAT_ARB_LOOKBACK + 5)
    if btc_df is None or eth_df is None:
        return

    n = min(len(btc_df), len(eth_df), STAT_ARB_LOOKBACK)
    ratio_hist  = btc_df['close'].iloc[-n:].values / eth_df['close'].iloc[-n:].values
    ratio_mean  = float(ratio_hist.mean())
    ratio_std   = float(ratio_hist.std())
    if ratio_std < 1e-8:
        return

    ratio   = btc_price / eth_price
    z_score = (ratio - ratio_mean) / ratio_std

    has_btc = 'BTC_LEG' in s_state['positions']
    has_eth = 'ETH_LEG' in s_state['positions']

    # Exit: ratio reverted toward mean
    if has_btc and has_eth:
        if abs(z_score) <= STAT_ARB_Z_EXIT:
            _close_position(s_state, 'BTC_LEG', btc_price, 'stat_arb_revert')
            _close_position(s_state, 'ETH_LEG', eth_price, 'stat_arb_revert')
        return

    if has_btc or has_eth:
        return  # partial legs open — wait

    # ── Correlation gate — require BTC/ETH correlation ≥ 0.7 ────────────────
    btceth_corr = _corr_cache.get('btc_eth', 0.5)
    if btceth_corr < 0.7:
        if abs(z_score) >= STAT_ARB_Z_ENTRY:
            print(f'[StatArb] PAUSED — BTC/ETH correlation={btceth_corr:.2f}, pair relationship weak (z={z_score:.2f})')
        return

    # Entry
    risk_amt = s_state['balance'] * RISK_PER_TRADE
    sl_pct   = 0.015

    if z_score >= STAT_ARB_Z_ENTRY:
        # Ratio too high → SHORT BTC, LONG ETH
        btc_qty = round(risk_amt / (btc_price * sl_pct), 6)
        eth_qty = round(risk_amt / (eth_price * sl_pct), 6)
        s_state['positions']['BTC_LEG'] = {
            'id': 'SA_BTC', 'symbol': 'PI_XBTUSD', 'side': 'SELL',
            'entry_price': btc_price, 'quantity': btc_qty,
            'stop_loss': round(btc_price * (1 + sl_pct), 4), 'take_profit': None,
            'entry_time': datetime.now().isoformat(),
            'reason': f'StatArb z={z_score:.2f} → SHORT BTC', 'strategy_id': 20,
        }
        s_state['positions']['ETH_LEG'] = {
            'id': 'SA_ETH', 'symbol': 'PI_ETHUSD', 'side': 'BUY',
            'entry_price': eth_price, 'quantity': eth_qty,
            'stop_loss': round(eth_price * (1 - sl_pct), 4), 'take_profit': None,
            'entry_time': datetime.now().isoformat(),
            'reason': f'StatArb z={z_score:.2f} → LONG ETH', 'strategy_id': 20,
        }

    elif z_score <= -STAT_ARB_Z_ENTRY:
        # Ratio too low → LONG BTC, SHORT ETH
        btc_qty = round(risk_amt / (btc_price * sl_pct), 6)
        eth_qty = round(risk_amt / (eth_price * sl_pct), 6)
        s_state['positions']['BTC_LEG'] = {
            'id': 'SA_BTC', 'symbol': 'PI_XBTUSD', 'side': 'BUY',
            'entry_price': btc_price, 'quantity': btc_qty,
            'stop_loss': round(btc_price * (1 - sl_pct), 4), 'take_profit': None,
            'entry_time': datetime.now().isoformat(),
            'reason': f'StatArb z={z_score:.2f} → LONG BTC', 'strategy_id': 20,
        }
        s_state['positions']['ETH_LEG'] = {
            'id': 'SA_ETH', 'symbol': 'PI_ETHUSD', 'side': 'SELL',
            'entry_price': eth_price, 'quantity': eth_qty,
            'stop_loss': round(eth_price * (1 + sl_pct), 4), 'take_profit': None,
            'entry_time': datetime.now().isoformat(),
            'reason': f'StatArb z={z_score:.2f} → SHORT ETH', 'strategy_id': 20,
        }


# ── Position management ───────────────────────────────────────────────────────

def _open_position(s_state: dict, pos_key: str, symbol: str, side: str,
                   price: float, atr: float | None, reason: str, strategy_id: int,
                   fixed_tp: float | None = None, size_mult: float = 1.0):
    balance  = s_state['balance']
    risk_amt = balance * RISK_PER_TRADE * size_mult

    if atr and atr > 0:
        if strategy_id == 4:              # Mean Reversion: 1.5x SL, 3x TP (wider room for oversold snap-back; smaller qty limits gap losses)
            sl_dist, tp_dist = atr * 1.5, atr * 3.0
        elif strategy_id == 5:            # Scalping: 0.5x/1x
            sl_dist, tp_dist = atr * 0.5, atr * 1.0
        elif strategy_id in (12, 17):     # BB+RSI, WaveTrend: 1.5x SL
            sl_dist, tp_dist = atr * 1.5, atr * 3.0
        elif strategy_id == 13:           # VWAP: 1x SL
            sl_dist, tp_dist = atr * 1.0, atr * 3.0
        elif strategy_id == 19:           # Vol Breakout: 1.5x SL (volatile entry)
            sl_dist, tp_dist = atr * 1.5, atr * 3.0
        else:
            sl_dist, tp_dist = atr * 2.0, atr * 4.0
    else:
        sl_dist = price * 0.015
        tp_dist = price * 0.030

    sl_dist  = max(sl_dist, price * 0.001)
    qty      = round(risk_amt / sl_dist, 6)

    # Cap notional to per-strategy maximum to prevent excessive leverage
    notional    = qty * price
    max_notional = MAX_NOTIONAL.get(strategy_id, 2000)
    if notional > max_notional:
        qty = round(max_notional / price, 6)
        print(f"[S{strategy_id}] Position capped: would be ${notional:.0f}, capped to ${max_notional}")

    if side == 'BUY':
        sl = round(price - sl_dist, 4)
        tp = round(fixed_tp, 4) if fixed_tp else round(price + tp_dist, 4)
    else:
        sl = round(price + sl_dist, 4)
        tp = round(fixed_tp, 4) if fixed_tp else round(price - tp_dist, 4)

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

    # Gross P&L (no costs)
    if pos['side'] == 'BUY':
        gross_pnl = (price - pos['entry_price']) * pos['quantity']
    else:
        gross_pnl = (pos['entry_price'] - price) * pos['quantity']

    # Trading costs — both legs: entry + exit
    notional    = pos['entry_price'] * pos['quantity']
    fee_cost    = notional * TAKER_FEE_RATE * 2
    slip_cost   = notional * SLIPPAGE_RATE  * 2
    spread_cost = notional * SPREAD_RATE    * 2

    # Funding cost — wall-clock elapsed time since entry
    entry_dt = None
    try:
        entry_dt = datetime.fromisoformat(pos.get('entry_time', ''))
    except (ValueError, TypeError):
        pass
    funding_cost = 0.0
    if entry_dt is not None:
        from app.fetcher import get_funding_rate
        funding_rate   = get_funding_rate(pos.get('symbol'))
        elapsed_hours  = (datetime.now(timezone.utc) - entry_dt.replace(tzinfo=timezone.utc)).total_seconds() / 3600
        funding_periods = elapsed_hours / 4   # Kraken funds every 4 hours
        funding_cost    = abs(funding_rate) * funding_periods * notional

    total_cost = fee_cost + slip_cost + spread_cost + funding_cost
    net_pnl    = gross_pnl - total_cost

    exit_time = datetime.now().isoformat()
    closed = {
        **pos,
        'exit_price':  price,
        'exit_time':   exit_time,
        'gross_pnl':   round(gross_pnl,   4),
        'fee_cost':    round(fee_cost,     4),
        'slip_cost':   round(slip_cost,    4),
        'spread_cost': round(spread_cost,  4),
        'funding_cost':round(funding_cost, 4),
        'total_cost':  round(total_cost,   4),
        'pnl':         round(net_pnl,      2),
        'close_reason': reason,
    }
    s_state['trades'].append(closed)
    s_state['balance'] = round(s_state['balance'] + net_pnl, 2)
    del s_state['positions'][pos_key]

    try:
        from app.notifications import push as _push
        coin  = pos['symbol'].replace('PI_', '').replace('PF_', '').replace('USD', '/USD')
        sid   = pos.get('strategy_id', 0)
        sname = next((d['name'] for d in STRATEGY_DEFS if d['id'] == sid), f'Strategy {sid}')
        if net_pnl >= 0:
            _push(title=f"+${net_pnl:.2f} — {coin} closed", body=sname, type_='trade_win',  link=f'/strategy-lab/{sid}')
        else:
            _push(title=f"-${abs(net_pnl):.2f} — {coin} closed", body=sname, type_='trade_loss', link=f'/strategy-lab/{sid}')
        from app.telegram import alert_strategy_trade_closed
        alert_strategy_trade_closed(closed, sname, s_state['balance'])
    except Exception:
        pass


def _check_sl_tp_hold(s_state: dict, symbol: str, price: float,
                      max_hours: int | None, max_mins: int | None):
    to_close  = []
    to_update = {}

    for pos_key, pos in list(s_state['positions'].items()):
        if pos.get('symbol') != symbol:
            continue

        # ── Time limit ───────────────────────────────────────────────────────
        try:
            elapsed = (datetime.now() - datetime.fromisoformat(pos['entry_time'])).total_seconds()
            if max_mins  and elapsed / 60   >= max_mins:
                to_close.append((pos_key, 'max_duration'))
                continue
            if max_hours and elapsed / 3600 >= max_hours:
                to_close.append((pos_key, 'max_duration'))
                continue
        except Exception:
            pass

        # ── 15% per-position hard stop (skip Grid S6 and DCA S18) ────────────
        strat_id = pos.get('strategy_id', 0)
        if strat_id not in {6, 18}:
            if pos['side'] == 'BUY':
                unrealised = (price - pos['entry_price']) * pos['quantity']
            else:
                unrealised = (pos['entry_price'] - price) * pos['quantity']
            if unrealised < -HARD_STOP_AMOUNT:
                sname = next((d['name'] for d in STRATEGY_DEFS if d['id'] == strat_id), f'Strategy {strat_id}')
                print(f'[{sname}] HARD STOP — position loss ${unrealised:.2f} exceeded ${HARD_STOP_AMOUNT:.0f} limit. Position closed.')
                to_close.append((pos_key, 'hard_stop'))
                continue

        # ── Trailing stop update ─────────────────────────────────────────────
        strat_id = pos.get('strategy_id', 0)
        if strat_id not in TRAILING_SKIP_IDS:
            atr_val = pos.get('atr') or (price * 0.005)
            trigger = atr_val * TRAILING_TRIGGER_MULT
            dist    = atr_val * TRAILING_DIST_MULT
            changed = False

            if pos['side'] == 'BUY':
                profit = price - pos['entry_price']
                if profit >= trigger:
                    new_trail = round(price - dist, 4)
                    if not pos.get('trailing_stop_activated'):
                        pos['trailing_stop_activated'] = True
                        pos['trailing_stop_price']     = new_trail
                        changed = True
                    elif new_trail > pos.get('trailing_stop_price', 0):
                        pos['trailing_stop_price'] = new_trail
                        changed = True
            else:
                profit = pos['entry_price'] - price
                if profit >= trigger:
                    new_trail = round(price + dist, 4)
                    if not pos.get('trailing_stop_activated'):
                        pos['trailing_stop_activated'] = True
                        pos['trailing_stop_price']     = new_trail
                        changed = True
                    elif new_trail < pos.get('trailing_stop_price', float('inf')):
                        pos['trailing_stop_price'] = new_trail
                        changed = True

            if changed:
                to_update[pos_key] = pos

        # ── Check trailing stop hit ──────────────────────────────────────────
        if pos.get('trailing_stop_activated'):
            ts = pos['trailing_stop_price']
            if pos['side'] == 'BUY'  and price <= ts:
                to_close.append((pos_key, 'trailing_stop'))
                continue
            if pos['side'] == 'SELL' and price >= ts:
                to_close.append((pos_key, 'trailing_stop'))
                continue

        # ── Regular SL / TP ──────────────────────────────────────────────────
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

    closing_keys = {pk for pk, _ in to_close}
    for pos_key, updated_pos in to_update.items():
        if pos_key not in closing_keys:
            s_state['positions'][pos_key] = updated_pos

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

    try:
        if (datetime.now() - datetime.fromisoformat(grid['last_reset'])).total_seconds() > 86400:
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
        try:
            level = float(pos_key.split('_')[1])
            if level in crossed:
                crossed.remove(level)
        except Exception:
            pass

    # ── 4H regime gate — pause new entries when BTC trending ────────────────
    btc_adx_4h    = _regime_cache.get('adx_4h', {}).get('PI_XBTUSD', 0.0)
    was_paused    = grid.get('regime_paused', False)
    is_paused_now = btc_adx_4h > 25.0
    if is_paused_now != was_paused:
        if is_paused_now:
            print(f'[Grid] PAUSED — 4H ADX={btc_adx_4h:.1f} trending. Existing positions continue.')
        else:
            print(f'[Grid] RESUMED — 4H ADX={btc_adx_4h:.1f} no longer trending.')
        grid['regime_paused'] = is_paused_now
    if is_paused_now:
        grid['prev_price'] = current_price
        s_state['grid']    = grid
        return

    levels = grid.get('levels', [])
    for level in levels:
        if level in crossed:
            continue
        if len(s_state['positions']) >= GRID_LEVELS * 2:
            break

        pk_long  = f"GRID_{level:.2f}_LONG"
        pk_short = f"GRID_{level:.2f}_SHORT"

        if level < center:
            if prev_price > level >= current_price and pk_long not in s_state['positions']:
                qty = round(GRID_SIZE / current_price, 6)
                s_state['positions'][pk_long] = {
                    'id': f"G{int(datetime.now().timestamp())}", 'symbol': symbol,
                    'side': 'BUY', 'entry_price': current_price, 'quantity': qty,
                    'take_profit': round(level * (1 + GRID_TP_PCT), 2),
                    'stop_loss':   round(level * (1 - GRID_SL_PCT), 2),
                    'entry_time':  datetime.now().isoformat(),
                    'reason': f'Grid LONG @ {level}', 'strategy_id': 6,
                }
                crossed.append(level)
        else:
            if prev_price < level <= current_price and pk_short not in s_state['positions']:
                qty = round(GRID_SIZE / current_price, 6)
                s_state['positions'][pk_short] = {
                    'id': f"G{int(datetime.now().timestamp())}", 'symbol': symbol,
                    'side': 'SELL', 'entry_price': current_price, 'quantity': qty,
                    'take_profit': round(level * (1 - GRID_TP_PCT), 2),
                    'stop_loss':   round(level * (1 + GRID_SL_PCT), 2),
                    'entry_time':  datetime.now().isoformat(),
                    'reason': f'Grid SHORT @ {level}', 'strategy_id': 6,
                }
                crossed.append(level)

    grid['prev_price'] = current_price
    grid['crossed']    = crossed
    s_state['grid']    = grid


# ── Signal dispatcher ─────────────────────────────────────────────────────────

def _get_signal(strategy_id: int, symbol: str, fg_value: int = 50, fg_label: str = 'Neutral') -> dict:
    try:
        if strategy_id in (1, 2):   return _sig_conservative(symbol, require_both=True)
        if strategy_id == 3:        return _sig_ema_trend(symbol)
        if strategy_id == 4:        return _sig_mean_reversion(symbol)
        if strategy_id == 5:        return _sig_momentum_scalp(symbol)
        if strategy_id == 7:        return _sig_momentum_only(symbol)
        if strategy_id == 8:        return _sig_ml_only(symbol)
        if strategy_id == 9:        return _sig_sentiment(symbol, fg_value, fg_label)
        if strategy_id == 10:       return _sig_aggressive(symbol)
        if strategy_id == 11:       return _sig_supertrend(symbol)
        if strategy_id == 12:       return _sig_bb_rsi(symbol)
        if strategy_id == 13:       return _sig_vwap(symbol)
        if strategy_id == 14:       return _sig_rf_ml(symbol)
        if strategy_id == 15:       return _sig_ensemble_ml(symbol)
        if strategy_id == 16:       return _sig_gb_ml(symbol)
        if strategy_id == 17:       return _sig_wavetrend(symbol)
        if strategy_id == 19:       return _sig_volatility_breakout(symbol)
        # ── ML variants ───────────────────────────────────────────────────────
        if strategy_id == 21:       return _sig_ml_only(symbol, threshold=0.62)
        if strategy_id == 22:       return _sig_ml_only(symbol, threshold=0.65)
        if strategy_id == 23:       return _sig_ml_only(symbol, threshold=0.70)
        if strategy_id == 24:       return _sig_ml_only(symbol, threshold=0.58)
        if strategy_id == 25:       return _sig_ml_only(symbol, threshold=0.62)
        if strategy_id == 26:       return _sig_ml_only(symbol, threshold=0.65)
        if strategy_id == 27:       return _sig_ml_on_tf(symbol, '1h',  250, 0.58)
        if strategy_id == 28:       return _sig_ml_on_tf(symbol, '4h',  250, 0.58)
    except Exception as e:
        return {'signal': 'HOLD', 'reason': f'Error: {e}'}
    return {'signal': 'HOLD', 'reason': 'Unknown strategy'}


# ── Main tick ─────────────────────────────────────────────────────────────────

_REGIME_COINS = ('PI_XBTUSD', 'PI_ETHUSD', 'PF_SOLUSD')


def _update_market_regime():
    """Calculate ADX(14) on 1H BTC for global regime; also compute per-coin 4H ADX,
    1H ATR ratio, EMA9/21 on 1H and 4H, RSI on 1H and 4H, 15m MACD histogram,
    1H BB bands, and 1H SuperTrend direction for HTF filter gates."""
    global _regime_cache
    try:
        from app.fetcher import get_candles

        # ── Global regime: ADX(14) on 1H BTC ────────────────────────────────
        df_btc_1h = get_candles('PI_XBTUSD', '1h', 50)
        if df_btc_1h is None or len(df_btc_1h) < 20:
            return
        adx_df  = ta.adx(df_btc_1h['high'], df_btc_1h['low'], df_btc_1h['close'], length=14)
        adx_col = next((c for c in adx_df.columns if c.startswith('ADX_')), None)
        if adx_col is None:
            return
        adx_1h_btc = float(adx_df[adx_col].iloc[-1])
        if pd.isna(adx_1h_btc):
            return
        regime = 'trending' if adx_1h_btc > 25 else ('ranging' if adx_1h_btc < 20 else 'transition')

        # ── Per-coin maps (carry forward existing values on error) ───────────
        adx_4h_map   = dict(_regime_cache.get('adx_4h',           {}))
        atr_ratio_map = dict(_regime_cache.get('atr_ratio_1h',    {}))
        ema9_1h_map  = dict(_regime_cache.get('ema9_1h',           {}))
        ema21_1h_map = dict(_regime_cache.get('ema21_1h',          {}))
        ema9_4h_map  = dict(_regime_cache.get('ema9_4h',           {}))
        ema21_4h_map = dict(_regime_cache.get('ema21_4h',          {}))
        rsi_1h_map   = dict(_regime_cache.get('rsi_1h',            {}))
        rsi_4h_map   = dict(_regime_cache.get('rsi_4h',            {}))
        price_1h_map = dict(_regime_cache.get('price_1h',          {}))
        macd_h_15m   = dict(_regime_cache.get('macd_hist_15m',     {}))
        bb_upper_map = dict(_regime_cache.get('bb_upper_1h',       {}))
        bb_lower_map = dict(_regime_cache.get('bb_lower_1h',       {}))
        st_dir_map   = dict(_regime_cache.get('supertrend_dir_1h', {}))

        for sym in _REGIME_COINS:
            # 4H data: ADX + EMA9/21 + RSI
            try:
                df4h = get_candles(sym, '4h', 40)
                if df4h is not None and len(df4h) >= 22:
                    a4h_df  = ta.adx(df4h['high'], df4h['low'], df4h['close'], length=14)
                    a4h_col = next((c for c in a4h_df.columns if c.startswith('ADX_')), None)
                    if a4h_col:
                        v = float(a4h_df[a4h_col].iloc[-1])
                        if not pd.isna(v):
                            adx_4h_map[sym] = round(v, 2)
                        else:
                            print(f'[StratLab] 4H ADX NaN for {sym} — keeping previous {adx_4h_map.get(sym, 0.0)}')
                    else:
                        print(f'[StratLab] 4H ADX column missing for {sym}')
                    e9  = ta.ema(df4h['close'], length=9)
                    e21 = ta.ema(df4h['close'], length=21)
                    v9 = float(e9.iloc[-1]); v21 = float(e21.iloc[-1])
                    if not pd.isna(v9):  ema9_4h_map[sym]  = round(v9,  4)
                    if not pd.isna(v21): ema21_4h_map[sym] = round(v21, 4)
                    rv4 = float(ta.rsi(df4h['close'], length=14).iloc[-1])
                    if not pd.isna(rv4): rsi_4h_map[sym] = round(rv4, 2)
                else:
                    print(f'[StratLab] 4H candles unavailable for {sym} (got {len(df4h) if df4h is not None else 0} rows)')
                    if sym == 'PI_XBTUSD' and adx_4h_map.get(sym, 0.0) == 0.0:
                        adx_4h_map[sym] = round(adx_1h_btc, 2)
            except Exception as e:
                print(f'[StratLab] 4H data error for {sym}: {e}')
                if sym == 'PI_XBTUSD' and adx_4h_map.get(sym, 0.0) == 0.0:
                    adx_4h_map[sym] = round(adx_1h_btc, 2)

            # 1H data: ATR ratio + EMA9/21 + RSI + price + BTC-only: BB + SuperTrend
            try:
                df1h = df_btc_1h if sym == 'PI_XBTUSD' else get_candles(sym, '1h', 40)
                if df1h is not None and len(df1h) >= 25:
                    atr_s  = ta.atr(df1h['high'], df1h['low'], df1h['close'], length=14)
                    atr_ma = atr_s.rolling(20).mean()
                    cur = float(atr_s.iloc[-1]); avg = float(atr_ma.iloc[-1])
                    if not pd.isna(cur) and not pd.isna(avg) and avg > 0:
                        atr_ratio_map[sym] = round(cur / avg, 3)
                    e9  = ta.ema(df1h['close'], length=9)
                    e21 = ta.ema(df1h['close'], length=21)
                    v9 = float(e9.iloc[-1]); v21 = float(e21.iloc[-1])
                    if not pd.isna(v9):  ema9_1h_map[sym]  = round(v9,  4)
                    if not pd.isna(v21): ema21_1h_map[sym] = round(v21, 4)
                    rv1 = float(ta.rsi(df1h['close'], length=14).iloc[-1])
                    if not pd.isna(rv1): rsi_1h_map[sym] = round(rv1, 2)
                    price_1h_map[sym] = round(float(df1h['close'].iloc[-1]), 4)
                    if sym == 'PI_XBTUSD':
                        bb = ta.bbands(df1h['close'], length=20, std=2)
                        bbu_col = next((c for c in bb.columns if 'BBU_' in c), None)
                        bbl_col = next((c for c in bb.columns if 'BBL_' in c), None)
                        if bbu_col and bbl_col:
                            bbu = float(bb[bbu_col].iloc[-1]); bbl = float(bb[bbl_col].iloc[-1])
                            if not pd.isna(bbu): bb_upper_map[sym] = round(bbu, 4)
                            if not pd.isna(bbl): bb_lower_map[sym] = round(bbl, 4)
                        st_df = ta.supertrend(df1h['high'], df1h['low'], df1h['close'], length=10, multiplier=3.0)
                        st_dir_col = next((c for c in st_df.columns if 'SUPERTd' in c), None)
                        if st_dir_col:
                            d = float(st_df[st_dir_col].iloc[-1])
                            if not pd.isna(d): st_dir_map[sym] = int(d)
            except Exception as e:
                print(f'[StratLab] 1H data error for {sym}: {e}')

        # 15m MACD histogram — BTC only (S5 momentum scalp filter)
        try:
            df15m = get_candles('PI_XBTUSD', '15m', 50)
            if df15m is not None and len(df15m) >= 35:
                macd_15m = ta.macd(df15m['close'], fast=12, slow=26, signal=9)
                mh = float(macd_15m['MACDh_12_26_9'].iloc[-1])
                if not pd.isna(mh): macd_h_15m['PI_XBTUSD'] = round(mh, 6)
        except Exception as e:
            print(f'[StratLab] 15m MACD error: {e}')

        _regime_cache = {
            'regime':            regime,
            'adx':               round(adx_1h_btc, 2),
            'adx_4h':            adx_4h_map,
            'atr_ratio_1h':      atr_ratio_map,
            'ema9_1h':           ema9_1h_map,
            'ema21_1h':          ema21_1h_map,
            'ema9_4h':           ema9_4h_map,
            'ema21_4h':          ema21_4h_map,
            'rsi_1h':            rsi_1h_map,
            'rsi_4h':            rsi_4h_map,
            'macd_hist_15m':     macd_h_15m,
            'bb_upper_1h':       bb_upper_map,
            'bb_lower_1h':       bb_lower_map,
            'price_1h':          price_1h_map,
            'supertrend_dir_1h': st_dir_map,
        }
    except Exception as e:
        print(f'[StratLab] Regime update error: {e}')


def _is_trending_4h(symbol: str) -> bool:
    """True when 4H ADX(14) > 25 for the given symbol."""
    return _regime_cache.get('adx_4h', {}).get(symbol, 0.0) > 25.0


def _get_1h_atr_ratio(symbol: str) -> float:
    """Current 1H ATR divided by its 20-period rolling mean. Returns 1.0 if unavailable."""
    return _regime_cache.get('atr_ratio_1h', {}).get(symbol, 1.0)


# ── HTF filter helpers — all default to True (allow) when data is unavailable ─

def _is_1h_bullish(symbol: str) -> bool:
    e9  = _regime_cache.get('ema9_1h',  {}).get(symbol)
    e21 = _regime_cache.get('ema21_1h', {}).get(symbol)
    if e9 is None or e21 is None: return True
    return e9 > e21

def _is_1h_bearish(symbol: str) -> bool:
    e9  = _regime_cache.get('ema9_1h',  {}).get(symbol)
    e21 = _regime_cache.get('ema21_1h', {}).get(symbol)
    if e9 is None or e21 is None: return True
    return e9 < e21

def _is_4h_bullish(symbol: str) -> bool:
    e9  = _regime_cache.get('ema9_4h',  {}).get(symbol)
    e21 = _regime_cache.get('ema21_4h', {}).get(symbol)
    if e9 is None or e21 is None: return True
    return e9 > e21

def _is_4h_bearish(symbol: str) -> bool:
    e9  = _regime_cache.get('ema9_4h',  {}).get(symbol)
    e21 = _regime_cache.get('ema21_4h', {}).get(symbol)
    if e9 is None or e21 is None: return True
    return e9 < e21

def _is_1h_rsi_below(symbol: str, level: float) -> bool:
    rsi = _regime_cache.get('rsi_1h', {}).get(symbol)
    if rsi is None: return True
    return rsi < level

def _is_1h_rsi_above(symbol: str, level: float) -> bool:
    rsi = _regime_cache.get('rsi_1h', {}).get(symbol)
    if rsi is None: return True
    return rsi > level

def _is_4h_rsi_above(symbol: str, level: float) -> bool:
    rsi = _regime_cache.get('rsi_4h', {}).get(symbol)
    if rsi is None: return True
    return rsi > level

def _is_4h_rsi_below(symbol: str, level: float) -> bool:
    rsi = _regime_cache.get('rsi_4h', {}).get(symbol)
    if rsi is None: return True
    return rsi < level

def _is_15m_macd_bullish(symbol: str) -> bool:
    mh = _regime_cache.get('macd_hist_15m', {}).get(symbol)
    if mh is None: return True
    return mh > 0

def _is_1h_bb_not_extended(symbol: str, direction: str) -> bool:
    """Long allowed when 1H close < upper BB. Short allowed when 1H close > lower BB."""
    price = _regime_cache.get('price_1h', {}).get(symbol)
    if direction == 'long':
        bb_u = _regime_cache.get('bb_upper_1h', {}).get(symbol)
        if price is None or bb_u is None: return True
        return price < bb_u
    bb_l = _regime_cache.get('bb_lower_1h', {}).get(symbol)
    if price is None or bb_l is None: return True
    return price > bb_l

def _is_1h_supertrend_bullish(symbol: str) -> bool:
    d = _regime_cache.get('supertrend_dir_1h', {}).get(symbol)
    if d is None: return True
    return d == 1

def _get_1h_supertrend_dir(symbol: str):
    """Returns 1 (bullish), -1 (bearish), or None (unavailable)."""
    return _regime_cache.get('supertrend_dir_1h', {}).get(symbol)


def _check_htf_filter(strategy_id: int, symbol: str, direction: str) -> tuple:
    """Returns (blocked: bool, reason: str). Applies to strategies 2,3,4,5,7,9,11,12,13,17."""
    if strategy_id == 2:
        if direction == 'BUY'  and not _is_1h_bullish(symbol):
            return True, f'signal=BUY but 1H bearish (EMA9<EMA21)'
        if direction == 'SELL' and not _is_1h_bearish(symbol):
            return True, f'signal=SELL but 1H bullish (EMA9>EMA21)'
    elif strategy_id == 3:
        if direction == 'BUY'  and not _is_4h_bullish(symbol):
            return True, f'signal=BUY but 4H bearish (EMA9<EMA21)'
        if direction == 'SELL' and not _is_4h_bearish(symbol):
            return True, f'signal=SELL but 4H bullish (EMA9>EMA21)'
    elif strategy_id == 4:
        if direction == 'BUY'  and not _is_1h_rsi_below(symbol, 50):
            return True, f'signal=BUY but 1H RSI >= 50'
        if direction == 'SELL' and not _is_1h_rsi_above(symbol, 50):
            return True, f'signal=SELL but 1H RSI <= 50'
    elif strategy_id == 5:
        if direction == 'BUY'  and not _is_15m_macd_bullish(symbol):
            return True, f'signal=BUY but 15m MACD histogram <= 0'
        if direction == 'SELL' and _is_15m_macd_bullish(symbol):
            return True, f'signal=SELL but 15m MACD histogram > 0'
    elif strategy_id == 7:
        if direction == 'BUY'  and not _is_1h_bullish(symbol):
            return True, f'signal=BUY but 1H bearish (EMA9<EMA21)'
        if direction == 'SELL' and not _is_1h_bearish(symbol):
            return True, f'signal=SELL but 1H bullish (EMA9>EMA21)'
    elif strategy_id == 9:
        if direction == 'BUY'  and not _is_4h_rsi_above(symbol, 35):
            return True, f'signal=BUY but 4H RSI <= 35 (extreme crash territory)'
        if direction == 'SELL' and not _is_4h_rsi_below(symbol, 65):
            return True, f'signal=SELL but 4H RSI >= 65 (extreme rally territory)'
    elif strategy_id == 11:
        if direction == 'BUY'  and not _is_1h_supertrend_bullish(symbol):
            return True, f'signal=BUY but 1H SuperTrend bearish'
        if direction == 'SELL' and _get_1h_supertrend_dir(symbol) != -1:
            return True, f'signal=SELL but 1H SuperTrend not confirmed bearish (dir={_get_1h_supertrend_dir(symbol)})'
    elif strategy_id == 12:
        if direction == 'BUY'  and not _is_1h_bb_not_extended(symbol, 'long'):
            return True, f'signal=BUY but 1H price already at upper BB'
        if direction == 'SELL' and not _is_1h_bb_not_extended(symbol, 'short'):
            return True, f'signal=SELL but 1H price already at lower BB'
    elif strategy_id == 13:
        if direction == 'BUY'  and not _is_1h_bullish(symbol):
            return True, f'signal=BUY but 1H bearish (EMA9<EMA21)'
        if direction == 'SELL' and not _is_1h_bearish(symbol):
            return True, f'signal=SELL but 1H bullish (EMA9>EMA21)'
    elif strategy_id == 17:
        if direction == 'BUY'  and not _is_1h_bullish(symbol):
            return True, f'signal=BUY but 1H bearish (EMA9<EMA21)'
        if direction == 'SELL' and not _is_1h_bearish(symbol):
            return True, f'signal=SELL but 1H bullish (EMA9>EMA21)'
    return False, ''


def _update_correlations():
    """Calculate 24h BTC/ETH and BTC/SOL price correlations; update _corr_cache."""
    global _corr_cache
    try:
        import numpy as np
        from app.fetcher import get_candles
        n   = 288  # 5m candles = 24h
        btc = get_candles('PI_XBTUSD', '5m', n)
        eth = get_candles('PI_ETHUSD', '5m', n)
        sol = get_candles('PF_SOLUSD', '5m', n)
        if btc is None or eth is None or sol is None:
            return
        length = min(len(btc), len(eth), len(sol))
        if length < 50:
            return
        bc = btc['close'].iloc[-length:].values
        ec = eth['close'].iloc[-length:].values
        sc = sol['close'].iloc[-length:].values
        _corr_cache = {
            'btc_eth': round(float(np.corrcoef(bc, ec)[0, 1]), 4),
            'btc_sol': round(float(np.corrcoef(bc, sc)[0, 1]), 4),
        }
    except Exception as e:
        print(f'[StratLab] Correlation update error: {e}')


def get_regime() -> dict:
    """Return current market regime from state.json (written by bot process)."""
    try:
        state = _load_state()
        return state.get('current_regime', {'regime': 'unknown', 'adx': 0.0})
    except Exception:
        return {'regime': 'unknown', 'adx': 0.0}


def _get_strategy_unrealised_pnl(s_state: dict) -> float:
    """Sum unrealised P&L for all open positions of a strategy at current prices."""
    from app.fetcher import get_current_price
    total = 0.0
    for pos in s_state.get('positions', {}).values():
        price = get_current_price(pos['symbol'])
        if not price:
            continue
        if pos['side'] == 'BUY':
            total += (price - pos['entry_price']) * pos['quantity']
        else:
            total += (pos['entry_price'] - price) * pos['quantity']
    return round(total, 2)


def toggle_volatile_pause() -> dict:
    """Toggle the volatile market pause on/off. Returns updated settings dict."""
    with _state_lock:
        state    = _load_state()
        settings = state.get('volatile_pause_settings', {'enabled': False, 'hours': VOLATILE_PAUSE_HOURS_DEFAULT})
        settings['enabled'] = not settings['enabled']
        state['volatile_pause_settings'] = settings
        _save_state(state)
    return settings


def set_volatile_pause_hours(hours: float) -> dict:
    """Set the volatile market pause duration in hours. Returns updated settings dict."""
    with _state_lock:
        state    = _load_state()
        settings = state.get('volatile_pause_settings', {'enabled': False, 'hours': VOLATILE_PAUSE_HOURS_DEFAULT})
        settings['hours'] = max(0.25, float(hours))
        state['volatile_pause_settings'] = settings
        _save_state(state)
    return settings


def set_global_drawdown_threshold(threshold: float) -> dict:
    """Set the global drawdown protection threshold applied to all 20 strategies."""
    with _state_lock:
        state = _load_state()
        state['global_drawdown_threshold'] = max(100.0, float(threshold))
        _save_state(state)
    return {'global_drawdown_threshold': state['global_drawdown_threshold']}


def _check_volatile_market(vp_settings: dict):
    """Detect BTC >3% move in 15min. Always logs. Pauses entries only when toggle is ON."""
    global _volatile_pause_until
    from datetime import timedelta
    if _volatile_pause_until and datetime.now() < _volatile_pause_until:
        return  # already inside a pause window
    try:
        from app.fetcher import get_candles
        df = get_candles('PI_XBTUSD', '5m', 5)
        if df is None or len(df) < 3:
            return
        last3      = df.tail(3)
        first_open = float(last3.iloc[0]['open'])
        last_close = float(last3.iloc[-1]['close'])
        if first_open <= 0:
            return
        move_pct = abs(last_close - first_open) / first_open
        if move_pct < VOLATILE_MOVE_THRESHOLD:
            return
        enabled = vp_settings.get('enabled', False)
        hours   = float(vp_settings.get('hours', VOLATILE_PAUSE_HOURS_DEFAULT))
        if enabled:
            _volatile_pause_until = datetime.now() + timedelta(hours=hours)
            resume_str = _volatile_pause_until.strftime('%H:%M:%S')
            print(f'[StratLab] VOLATILE MARKET DETECTED — BTC moved {move_pct:.1%} in 15min. Pause ACTIVE — entries halted for {hours:.0f}h. Resumes at {resume_str} UTC.')
        else:
            print(f'[StratLab] VOLATILE MARKET DETECTED — BTC moved {move_pct:.1%} in 15min. Pause INACTIVE — toggle off.')
    except Exception as e:
        print(f'[StratLab] Volatile market check error: {e}')


def _is_volatile_paused() -> bool:
    if _volatile_pause_until is None:
        return False
    return datetime.now() < _volatile_pause_until



def get_lab_risk_status() -> dict:
    """Return per-strategy drawdown protection status and volatile-pause settings."""
    with _state_lock:
        state = _load_state()
    today_str = datetime.now().date().isoformat()
    vp        = state.get('volatile_pause_settings', {'enabled': False, 'hours': VOLATILE_PAUSE_HOURS_DEFAULT})
    paused    = _is_volatile_paused()

    global_threshold = float(state.get('global_drawdown_threshold', DRAWDOWN_PROTECTION_THRESHOLD))

    strategies = []
    for s_def in STRATEGY_DEFS:
        sid = str(s_def['id'])
        s   = state.get(sid, {})
        strategies.append({
            'id':                         s_def['id'],
            'drawdown_protection_active': s.get('drawdown_protection_blocked_until') == today_str,
            'unrealised_pnl':             _get_strategy_unrealised_pnl(s) if s.get('positions') else 0.0,
        })

    return {
        'global_drawdown_threshold':  global_threshold,
        'volatile_pause_enabled':     vp.get('enabled', False),
        'volatile_pause_hours':       vp.get('hours', VOLATILE_PAUSE_HOURS_DEFAULT),
        'volatile_pause_active':      paused,
        'volatile_pause_resuming_at': _volatile_pause_until.isoformat() if paused else None,
        'strategies':                 strategies,
    }


def _tick_strategy(state: dict, sid: str, s_def: dict, fg_v: int, fg_lbl: str):
    from app.fetcher import get_current_price, compute_atr
    s           = state[sid]
    strategy_id = s_def['id']
    today_str   = datetime.now().date().isoformat()

    # ── Drawdown protection: auto-reset at UTC midnight ───────────────────────
    blocked_until = s.get('drawdown_protection_blocked_until', '')
    if blocked_until and blocked_until < today_str:
        s.pop('drawdown_protection_blocked_until', None)
        blocked_until = ''

    # ── Drawdown protection: check unrealised loss across all open positions ──
    drawdown_blocked = (blocked_until == today_str)
    if not drawdown_blocked and s.get('positions'):
        threshold  = float(state.get('global_drawdown_threshold', DRAWDOWN_PROTECTION_THRESHOLD))
        unrealised = _get_strategy_unrealised_pnl(s)
        if unrealised < -threshold:
            sname = s_def['name']
            print(f'[{sname}] DRAWDOWN PROTECTION triggered — unrealised loss ${unrealised:.2f} exceeds ${threshold:.0f} limit. All positions closed. No new entries until midnight.')
            for pos_key in list(s.get('positions', {}).keys()):
                pos   = s['positions'].get(pos_key)
                price = get_current_price(pos['symbol']) if pos else None
                if price:
                    _close_position(s, pos_key, price, 'drawdown_protection')
            s['drawdown_protection_blocked_until'] = today_str
            drawdown_blocked = True
            state[sid] = s

    # Strategy 20: Stat Arb — custom multi-coin tick, no coin loop
    if strategy_id == 20:
        if not drawdown_blocked:
            try:
                _run_stat_arb_tick(s)
            except Exception as e:
                print(f'[StratLab] StatArb error: {e}')
        state[sid] = s
        return

    for symbol in s_def['coins']:
        try:
            current_price = get_current_price(symbol)
            if not current_price:
                continue

            # Strategy 6: Grid
            if strategy_id == 6:
                if not drawdown_blocked:
                    _run_grid_tick(s, symbol, current_price)
                continue

            # Strategy 18: DCA Bot
            if strategy_id == 18:
                if not drawdown_blocked:
                    _run_dca_tick(s, symbol, current_price)
                continue

            max_hours = s_def['max_hours']
            max_mins  = s_def['max_mins']

            _check_sl_tp_hold(s, symbol, current_price, max_hours, max_mins)

            current_atr = compute_atr(symbol)

            # Strategy 9: close on F&G normalise
            if strategy_id == 9 and symbol in s.get('positions', {}):
                if 40 <= fg_v <= 60:
                    _close_position(s, symbol, current_price, 'fg_normalized')
                    continue

            if symbol in s.get('positions', {}):
                continue

            # ── Market regime filter ─────────────────────────────────────────
            if strategy_id not in REGIME_ALWAYS:
                regime = _regime_cache.get('regime', 'unknown')
                if regime == 'trending'   and strategy_id not in REGIME_TRENDING:
                    continue
                if regime == 'ranging'    and strategy_id not in REGIME_RANGING:
                    continue
                if regime == 'transition' and strategy_id not in REGIME_TRANSITION:
                    continue

            # ── Correlation filter (ETH/SOL only) ───────────────────────────
            if symbol in ('PI_ETHUSD', 'PF_SOLUSD'):
                btc_pos = s.get('positions', {}).get('PI_XBTUSD')
                if btc_pos:
                    corr_key = 'btc_eth' if symbol == 'PI_ETHUSD' else 'btc_sol'
                    corr     = _corr_cache.get(corr_key, 0.5)
                    if corr >= CORR_THRESHOLD:
                        continue

            # ── Drawdown protection — block new entries ──────────────────────
            if drawdown_blocked:
                continue

            # ── Volatile market pause ────────────────────────────────────────
            if _is_volatile_paused():
                continue

            atr = current_atr
            sig = _get_signal(strategy_id, symbol, fg_v, fg_lbl)

            if sig.get('signal') in ('BUY', 'SELL'):
                htf_block, htf_msg = _check_htf_filter(strategy_id, symbol, sig['signal'])
                if htf_block:
                    print(f'[S{strategy_id}/{symbol}] Signal BLOCKED by HTF filter — {htf_msg}')
                else:
                    # ── S10: reduce size 50% when 1H volatility is extreme ──────
                    size_mult = 1.0
                    if strategy_id == 10:
                        atr_ratio = _get_1h_atr_ratio(symbol)
                        if atr_ratio > 2.0:
                            size_mult = 0.5
                            print(f'[Aggressive/{symbol}] Size reduced 50% — 1H ATR ratio={atr_ratio:.2f}')
                    _open_position(s, symbol, symbol, sig['signal'], current_price,
                                   atr, sig.get('reason', ''), strategy_id,
                                   fixed_tp=sig.get('tp_price'), size_mult=size_mult)

            state[sid] = s

        except Exception as e:
            print(f'[StratLab] S{sid}/{symbol} error: {e}')


def run_tick():
    """Called from bot.py every 30s. Runs all 20 active strategies."""
    from app.fetcher import get_fear_greed_index

    # Refresh global caches once per tick (not per strategy)
    _update_market_regime()
    _update_correlations()

    with _state_lock:
        state = _load_state()

    # Persist current regime so UI can read it
    state['current_regime'] = _regime_cache.copy()

    # Volatile market detection — reads toggle setting from state
    vp_settings = state.get('volatile_pause_settings', {'enabled': False, 'hours': VOLATILE_PAUSE_HOURS_DEFAULT})
    _check_volatile_market(vp_settings)

    try:
        fg     = get_fear_greed_index()
        fg_v   = fg.get('value', 50)
        fg_lbl = fg.get('label', 'Neutral')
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
            print(f'[StratLab] S{sid} error: {e}')

    with _state_lock:
        _save_state(state)
