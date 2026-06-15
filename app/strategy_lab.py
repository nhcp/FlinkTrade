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
from datetime import datetime, timezone, timedelta
import joblib

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAB_DIR  = os.path.join(BASE_DIR, 'data', 'strategy_lab')
LAB_FILE = os.path.join(LAB_DIR, 'state.json')

STARTING_BALANCE = 1_000
RISK_PER_TRADE   = 0.02      # 2% of balance per trade
_state_lock      = threading.Lock()

TAKER_FEE_RATE = 0.00075   # Kraken taker fee per side (0.075%)
SLIPPAGE_RATE  = 0.0005    # estimated market impact / slippage
SPREAD_RATE    = 0.0002    # half-spread estimate

MAKER_FEE_RATE  = 0.0002   # Kraken maker fee per side (0.02%)
MAKER_WAIT_MINS = 10       # max wait for maker fill (2 x 5m candles)

# Per-strategy max notional (USD) — caps ATR-based sizing to control leverage
MAX_NOTIONAL = {
    1:  1000,   # Conservative ML+Rules — 1×
    2:  1000,   # Multi-Coin Conservative — 1×
    3:  1000,   # EMA Trend Following — 1×
    4:  2000,   # Mean Reversion — 2× (needs wider SL)
    5:  1000,   # Momentum Scalping — 1×
    6:  1000,   # Grid Trading — 1× (multi-position)
    7:  1000,   # Momentum Only — 1×
    8:  1000,   # ML Only — 1×
    9:  1000,   # Sentiment Contrarian — 1×
    10: 1000,   # Aggressive Multi-Coin — 1×
    11: 1000,   # SuperTrend + EMA — 1×
    12: 1000,   # Bollinger Bands + RSI — 1×
    13: 1000,   # VWAP Crossover — 1×
    14: 1000,   # Random Forest ML — 1×
    15: 1000,   # Ensemble ML — 1×
    16: 1000,   # Gradient Boosting ML — 1×
    17: 1000,   # WaveTrend Oscillator — 1×
    18: 1000,   # DCA Bot — 1× (multi-position)
    19: 1000,   # Volatility Breakout — 1×
    20: 2000,   # Stat Arb BTC/ETH — 2× (pair trade)
    # ── ML variants (IDs 21-28) ──────────────────────────────────────────────
    21: 1000,   # ML 62% threshold — 1×
    22: 1000,   # ML 65% threshold — 1×
    23: 1000,   # ML 70% threshold — 1×
    24: 1000,   # ML 58% threshold — 1×
    25: 1000,   # ML 62% threshold — 1×
    26: 1000,   # ML 65% threshold — 1×
    27: 3000,   # ML 58% 1H signals — 3× (paused)
    28: 1000,   # ML 58% 4H signals — 1×
    # CC: Claude recommendations (S29-S34)
    29: 1000, 30: 1000, 31: 1000, 32: 1000, 33: 1000, 34: 1000,
    # GPT: ChatGPT recommendations (S35-S48)
    35: 1000, 36: 1000, 37: 1000, 38: 1000, 39: 1000, 40: 1000,
    41: 1000, 42: 1000, 43: 1000, 44: 1000, 45: 1000, 46: 1000,
    47: 1000, 48: 1000,
    # GEM: Gemini recommendations (S49-S53)
    49: 1000, 50: 1000, 51: 1000, 52: 1000, 53: 1000,
    # OP: Opus synthesis (S54-S58)
    54: 1000, 55: 1000, 56: 1000, 57: 1000, 58: 1000,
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

# Trailing stop — kept only for 1H/4H signal strategies; removed from all 5m (Fix 1)
TRAILING_TRIGGER_MULT = 1.5
TRAILING_DIST_MULT    = 1.0
TRAILING_KEEP_IDS     = {3, 36, 57}   # 1H signal strategies; everything else: off

# Fix 1: type-based SL/TP multipliers
STRATEGY_TYPE = {
    1:  'ml',        2:  'ml',        3:  'trend_htf',  4:  'mean_rev',
    5:  'trend',     7:  'trend',     8:  'ml',          10: 'ml',
    11: 'trend',     12: 'mean_rev',  13: 'trend',       14: 'ml',
    15: 'ml',        16: 'ml',        17: 'trend',        19: 'breakout',
    21: 'ml',        22: 'ml',        23: 'ml',           24: 'ml',
    25: 'ml',        26: 'ml',        27: 'ml_htf',       28: 'ml_htf',
    29: 'trend',     30: 'ml',        31: 'ml',           32: 'ml',
    33: 'ml',        34: 'ml',        35: 'trend',        36: 'trend_htf',
    37: 'mean_rev',  38: 'breakout',  39: 'breakout',     40: 'ml',
    41: 'funding',   42: 'funding',   43: 'ml',           44: 'ml',
    45: 'ml',        46: 'ml',        47: 'ml',           48: 'ml',
    49: 'trend',     50: 'ml',        51: 'ml_htf',       52: 'funding',
    53: 'ml',        54: 'ml',        55: 'trend',        56: 'ml',
    57: 'trend_htf', 58: 'breakout',
    # Excluded strategies — preserve 2.0/4.0 default
    6: 'grid', 9: 'funding_excl', 18: 'dca', 20: 'stat_arb',
}

SL_TP_BY_TYPE = {
    'ml':           (1.2, 2.4),
    'trend':        (1.5, 4.5),
    'trend_htf':    (2.0, 4.0),   # 1H/4H signal — SL/TP unchanged
    'mean_rev':     (1.0, 1.5),
    'breakout':     (1.5, 3.0),
    'funding':      (2.0, 4.0),   # funding type — SL/TP unchanged
    'funding_excl': (2.0, 4.0),   # S9 excluded
    'ml_htf':       (2.0, 4.0),   # S27/S28/S51 excluded/paused — unchanged
    'grid':         (2.0, 4.0),
    'dca':          (2.0, 4.0),
    'stat_arb':     (2.0, 4.0),
}

# Fix 7: ML strategies get 6-candle (30min) time stop
ML_STRATEGY_IDS = {
    1, 2, 8, 10, 14, 15, 16,
    21, 22, 23, 24, 25, 26, 27, 28,
    30, 31, 32, 33, 34, 40, 43,
    44, 45, 46, 47, 48, 50, 51,
    53, 54, 56,
}
TIME_STOP_CANDLES = 6   # 6 × 5m = 30 minutes

# Fix 4 + 5: strategies excluded from macro regime filter and ATR filter
_EXCLUDED_IDS = {6, 9, 18, 20, 27, 28}

# Fix 2: strategies receiving new maker limit-order entry
# (excludes: S5 taker by choice, S30/S40 existing maker, and _EXCLUDED_IDS)
_MAKER_NEW_IDS = {
    1, 2, 3, 4, 7, 8, 10, 11, 12, 13, 14, 15, 16, 17, 19,
    21, 22, 23, 24, 25, 26,
    29, 31, 32, 33, 34,
    35, 36, 37, 38, 39,
    41, 42, 43,
    44, 45, 46, 47, 48,
    49, 50, 51, 52, 53,
    54, 55, 56, 57, 58,
}

ATR_MIN_ENTRY = 150.0   # Fix 5: skip entry when 5m ATR < $150

# Market regime — ADX(14) on 1H BTC
REGIME_TRENDING   = {
    1, 2, 3, 5, 7, 8, 10, 11, 13, 17, 19, 21, 22, 23, 24, 25, 26, 27, 28,
    29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45,
    46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58,
}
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
    # ── CC: Claude recommendations ────────────────────────────────────────────
    {"id": 29, "name": "CC: Rules Baseline",    "desc": "Pure EMA+RSI+MACD rules, zero ML. Benchmark: does ML beat rules?",            "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 30, "name": "CC: Maker Orders",      "desc": "S8 XGBoost >=58%, limit order simulation. Maker fee ~$1.20 vs taker $8.70.", "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 31, "name": "CC: ADX Regime Filter", "desc": "S8 signal only when 1H ADX > 25 trending market. Zero retraining.",         "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 32, "name": "CC: Session Filter",    "desc": "S8 signal only 12:00-17:00 UTC EU/US overlap highest BTC volume.",          "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 33, "name": "CC: Label Fix",         "desc": "XGBoost terminal-return label original 15 features. Isolates label.",       "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 34, "name": "CC: Full P2a",          "desc": "Terminal-return label + 19 new P2a features. Full P2a improvement.",        "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    # ── GPT: ChatGPT recommendations ─────────────────────────────────────────
    {"id": 35, "name": "GPT: Rules Baseline",      "desc": "Pure EMA+RSI+MACD rules. No ML. ChatGPT benchmark.",                        "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 36, "name": "GPT: Pure Trend",          "desc": "EMA9/21 crossover only on 1H. No RSI/MACD filter.",                        "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 37, "name": "GPT: Mean Reversion",      "desc": "RSI < 25 / > 75 only. Ranging market ADX < 20 only.",                     "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 38, "name": "GPT: Pure Breakout",       "desc": "Daily high/low break + volume spike confirmation.",                         "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 39, "name": "GPT: Vol Squeeze",         "desc": "BB width compression below 20th pct then breakout.",                       "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 40, "name": "GPT: Maker ML",            "desc": "S8 signal with limit orders. ChatGPT maker fee test.",                     "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 41, "name": "GPT: Funding Contrarian",  "desc": "Funding rate Z-score +/-1.5 rolling 30-day mean reversion.",              "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 42, "name": "GPT: Funding Momentum",    "desc": "Funding zscore + MACD momentum must agree.",                               "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 43, "name": "GPT: LightGBM",            "desc": "LightGBM same features as S8. Algorithm comparison.",                      "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 44, "name": "GPT: Trend Regime ML",     "desc": "S8 only when ADX > 25 AND trend regime strong.",                          "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 45, "name": "GPT: Range Regime ML",     "desc": "S8 only when ADX < 20 ranging market.",                                   "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 46, "name": "GPT: Long Only ML",        "desc": "S8 BUY signals only. Tests BTC upward bias.",                             "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 47, "name": "GPT: Short Only ML",       "desc": "S8 SELL signals only. Tests short asymmetry.",                            "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 48, "name": "GPT: High Confidence ML",  "desc": "S8 at 70% threshold. Top 10% confidence only.",                          "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    # ── GEM: Gemini recommendations ───────────────────────────────────────────
    {"id": 49, "name": "GEM: Rules Baseline",      "desc": "Pure EMA+RSI+MACD rules. No ML. Gemini benchmark.",                       "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 50, "name": "GEM: Macro Sniper",        "desc": "5m ML filtered by 1H EMA200 macro context. Multi-scale.",                 "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 51, "name": "GEM: 1H Retrained",        "desc": "1H model trained from scratch on 1H candles. Proper 1H test.",           "coins": ["PI_XBTUSD"], "max_hours": 24, "max_mins": None},
    {"id": 52, "name": "GEM: Funding Z-Score",     "desc": "Funding rate Z-score +/-1.5 mean reversion. Rolling 30-day.",            "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 53, "name": "GEM: Tail Risk Guardian",  "desc": "S8 with position size reduced when vol Z-score > 2.5.",                  "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    # ── OP: Opus synthesis ────────────────────────────────────────────────────
    {"id": 54, "name": "OP: Confidence 65%",       "desc": "S8 at 65% threshold. Simple filter before any model changes.",           "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 55, "name": "OP: VWAP Volume",          "desc": "VWAP crossover + volume > 1.5x average. No ML.",                        "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 56, "name": "OP: MTF Confirmation",     "desc": "5m ML BUY must agree with 1H bullish trend.",                           "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
    {"id": 57, "name": "OP: Momentum Continuation","desc": "Enter after 1H move > 1%. Pure momentum. Exit after 6 candles.",        "coins": ["PI_XBTUSD"], "max_hours": 2,  "max_mins": None},
    {"id": 58, "name": "OP: Vol Compression",      "desc": "BB width < 20th pct + vol expanding + 1H trend. Compression breakout.", "coins": ["PI_XBTUSD"], "max_hours": 6,  "max_mins": None},
]


# ── State management ──────────────────────────────────────────────────────────

def _load_state() -> dict:
    from app.state_db import load_state as _db_load
    state = _db_load()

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
        elif 'id' not in state[sid]:
            # Ensure existing strategy states have 'id' so _open_position_maker
            # can pass correct strategy_id (avoids ML time-stop silently breaking)
            state[sid]['id'] = s['id']
            changed = True

    # Backfill gross_pnl / cost fields for trades created before cost tracking
    # was added (pre-June-13). Runs once; sets flag so it never re-runs.
    # _cost_migration_done_v2: distinguishes from the old run that used
    # 'gross_pnl' in _t (key-presence check) which silently skipped NULL-valued
    # SQLite columns. v2 uses _t.get('gross_pnl') is not None instead.
    if not state.get('_cost_migration_done_v2'):
        for _s in STRATEGY_DEFS:
            _sid = str(_s['id'])
            if _sid not in state:
                continue
            for _t in state[_sid].get('trades', []):
                if _t.get('gross_pnl') is not None:
                    continue
                ep  = _t.get('entry_price')
                xp  = _t.get('exit_price')
                qty = _t.get('quantity')
                if not (ep and xp and qty):
                    continue
                side = _t.get('side', 'BUY')
                gross = ((xp - ep) if side == 'BUY' else (ep - xp)) * qty
                notional   = ep * qty
                fee_cost   = notional * (_t.get('open_fee_rate')      or TAKER_FEE_RATE) * 2
                slip_cost  = notional * (_t.get('open_slippage_rate') or SLIPPAGE_RATE)  * 2
                sprd_cost  = notional * (_t.get('open_spread_rate')   or SPREAD_RATE)    * 2
                fund_cost  = _t.get('funding_cost') or 0.0
                total_cost = fee_cost + slip_cost + sprd_cost + fund_cost
                _t['gross_pnl']            = round(gross,      4)
                _t['fee_cost']             = round(fee_cost,   4)
                _t['slip_cost']            = round(slip_cost,  4)
                _t['spread_cost']          = round(sprd_cost,  4)
                _t['funding_cost']         = _t.get('funding_cost') or 0.0
                _t['funding_received_usd'] = _t.get('funding_received_usd') or 0.0
                _t['total_cost']           = round(total_cost, 4)
                if _t.get('exit_reason') is None:
                    _t['exit_reason'] = _t.get('close_reason') or 'unknown'
        state['_cost_migration_done']    = True
        state['_cost_migration_done_v2'] = True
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
    # Fix: auto-pause strategies that are not production-ready
    _PAUSE_IDS = {'33', '34', '43', '51'}
    for _pid in _PAUSE_IDS:
        if _pid in state and state[_pid].get('is_active', True):
            if not state[_pid].get('pause_reason'):
                state[_pid]['is_active']   = False
                state[_pid]['pause_reason'] = (
                    'auto-paused: model not production-ready'
                    if _pid in ('33', '34') else
                    'auto-paused: LightGBM not trained'
                    if _pid == '43' else
                    'auto-paused: 1H model not trained'
                )
                changed = True
    if changed:
        _save_state_unlocked(state)
    return state


def _save_state_unlocked(state: dict):
    from app.state_db import save_state as _db_save
    _db_save(state)


def _save_state(state: dict):
    _save_state_unlocked(state)


# ── Public API ────────────────────────────────────────────────────────────────

def _compute_enhanced_metrics(trades: list) -> dict:
    """Statistical and directional breakdown for a strategy's trade list."""
    n = len(trades)
    if n == 0:
        return {}
    wins   = [t for t in trades if (t.get('pnl') or 0) > 0]
    losses = [t for t in trades if (t.get('pnl') or 0) < 0]
    p_value = None
    if n >= 10:
        try:
            from scipy.stats import binomtest
            result  = binomtest(len(wins), n, 0.5, alternative='greater')
            p_value = round(result.pvalue, 4)
        except Exception:
            pass
    gross_win  = sum((t.get('pnl') or 0) for t in wins)
    gross_loss = abs(sum((t.get('pnl') or 0) for t in losses))
    profit_factor = round(gross_win / gross_loss, 3) if gross_loss > 0 else None
    long_trades  = [t for t in trades if t.get('side') in ('BUY', 'LONG')]
    short_trades = [t for t in trades if t.get('side') in ('SELL', 'SHORT')]
    long_wr  = round(sum(1 for t in long_trades  if (t.get('pnl') or 0) > 0) / len(long_trades),  3) if long_trades  else None
    short_wr = round(sum(1 for t in short_trades if (t.get('pnl') or 0) > 0) / len(short_trades), 3) if short_trades else None
    def _dur(t):
        try:
            return (datetime.fromisoformat(t['exit_time']) - datetime.fromisoformat(t['entry_time'])).total_seconds() / 60
        except Exception:
            return None
    durations = [d for d in [_dur(t) for t in trades] if d is not None]
    hold_dist = {
        '0-15m':  sum(1 for d in durations if d <= 15),
        '15-60m': sum(1 for d in durations if 15 < d <= 60),
        '1-4h':   sum(1 for d in durations if 60 < d <= 240),
        '4h+':    sum(1 for d in durations if d > 240),
    }
    return {
        'p_value':       p_value,
        'p_significant': (p_value is not None and p_value < 0.05),
        'profit_factor': profit_factor,
        'long_wr':       long_wr,
        'short_wr':      short_wr,
        'pct_long':      round(len(long_trades) / n, 3) if n else None,
        'pct_short':     round(len(short_trades) / n, 3) if n else None,
        'hold_dist':     hold_dist,
    }


def get_all_stats() -> list:
    with _state_lock:
        state = _load_state()
    today_str = datetime.now().date().isoformat()
    result = []
    for s_def in STRATEGY_DEFS:
        sid    = str(s_def['id'])
        s      = state.get(sid, {})
        trades = s.get('trades', [])
        wins   = [t for t in trades if (t.get('pnl') or 0) > 0]
        n      = len(trades)
        total_pnl = sum((t.get('pnl') or 0) for t in trades)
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
            "best_trade":   round(max(((t.get('pnl') or 0) for t in trades), default=0), 2),
            "worst_trade":  round(min(((t.get('pnl') or 0) for t in trades), default=0), 2),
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
    wins      = [t for t in trades if (t.get('pnl') or 0) > 0]
    n         = len(trades)
    total_pnl    = sum((t.get('pnl')         or 0) for t in trades)
    total_gross  = sum((t.get('gross_pnl')   or 0) for t in trades)
    total_fees   = sum((t.get('fee_cost')    or 0) for t in trades)
    total_slip   = sum((t.get('slip_cost')   or 0) for t in trades)
    total_spread = sum((t.get('spread_cost') or 0) for t in trades)
    total_fund   = sum((t.get('funding_cost') or 0) for t in trades)
    total_costs  = sum((t.get('total_cost')  or 0) for t in trades)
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
        running = round(running + (t.get('pnl') or 0), 2)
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
        'best_trade':    round(max(((t.get('pnl') or 0) for t in trades), default=0), 2),
        'worst_trade':   round(min(((t.get('pnl') or 0) for t in trades), default=0), 2),
        'avg_dur_mins':  avg_dur_mins,
        'equity':        equity,
        'positions':     positions,
        'closed_trades':    list(reversed(sorted_trades)),
        'cost_summary':     cost_summary,
        'enhanced_metrics': _compute_enhanced_metrics(trades),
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
                   fixed_tp: float | None = None, size_mult: float = 1.0,
                   fee_rate_override: float | None = None,
                   slippage_rate_override: float | None = None,
                   spread_rate_override: float | None = None,
                   max_notional_override: float | None = None):
    effective_fee    = fee_rate_override      if fee_rate_override      is not None else TAKER_FEE_RATE
    effective_slip   = slippage_rate_override if slippage_rate_override is not None else SLIPPAGE_RATE
    effective_spread = spread_rate_override   if spread_rate_override   is not None else SPREAD_RATE

    # Fix 1: type-based SL/TP multipliers
    stype = STRATEGY_TYPE.get(strategy_id, 'ml')
    sl_mult, tp_mult = SL_TP_BY_TYPE.get(stype, (2.0, 4.0))

    if atr and atr > 0:
        sl_dist = atr * sl_mult
        tp_dist = atr * tp_mult
    else:
        sl_dist  = price * 0.015
        tp_dist  = price * 0.030
        sl_mult  = tp_mult = None

    sl_dist = max(sl_dist, 50.0)   # Fix 3: floor $50 (was $0.50)

    # Fix 3: direct sizing from MAX_NOTIONAL — risk_amt/sl_dist formula removed
    max_notional = max_notional_override if max_notional_override is not None else MAX_NOTIONAL.get(strategy_id, 1000)
    qty = round(max_notional / price, 6)

    if side == 'BUY':
        sl = round(price - sl_dist, 4)
        tp = round(fixed_tp, 4) if fixed_tp else round(price + tp_dist, 4)
    else:
        sl = round(price + sl_dist, 4)
        tp = round(fixed_tp, 4) if fixed_tp else round(price - tp_dist, 4)

    # Fix 9: capture funding rate at entry for correct direction calculation at exit
    _funding_rate_entry = 0.0
    try:
        from app.fetcher import get_funding_rate as _gfr
        _funding_rate_entry = _gfr(symbol) or 0.0
    except Exception:
        pass

    trade = {
        'id':                    len(s_state['trades']) + 1,
        'symbol':                symbol,
        'side':                  side,
        'entry_price':           price,
        'quantity':              qty,
        'stop_loss':             sl,
        'take_profit':           tp,
        'entry_time':            datetime.now().isoformat(),
        'reason':                reason,
        'strategy_id':           strategy_id,
        'atr':                   round(atr, 4) if atr else None,
        'open_fee_rate':         effective_fee,
        'open_slippage_rate':    effective_slip,
        'open_spread_rate':      effective_spread,
        # Fix 6: enhanced entry logging
        'atr_at_entry':          round(atr, 4) if atr else None,
        'sl_multiplier':         sl_mult,
        'tp_multiplier':         tp_mult,
        'maker_entry':           effective_fee == MAKER_FEE_RATE,
        'regime_at_entry':       _regime_cache.get('regime', 'unknown'),
        'ema9_1h_at_entry':      _regime_cache.get('ema9_1h',  {}).get(symbol),
        'ema21_1h_at_entry':     _regime_cache.get('ema21_1h', {}).get(symbol),
        # Fix 9: stored for direction-correct funding at exit
        'funding_rate_at_entry': _funding_rate_entry,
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

    # Trading costs — both legs: entry + exit (use per-position rates if set)
    notional    = pos['entry_price'] * pos['quantity']
    fee_cost    = notional * pos.get('open_fee_rate',      TAKER_FEE_RATE) * 2
    slip_cost   = notional * pos.get('open_slippage_rate', SLIPPAGE_RATE)  * 2
    spread_cost = notional * pos.get('open_spread_rate',   SPREAD_RATE)    * 2

    # Funding cost — wall-clock elapsed time since entry
    entry_dt = None
    try:
        entry_dt = datetime.fromisoformat(pos.get('entry_time', ''))
    except (ValueError, TypeError):
        pass
    funding_cost = 0.0
    if entry_dt is not None:
        # Fix 9: use rate stored at entry; fall back to current rate for old positions
        funding_rate = pos.get('funding_rate_at_entry')
        if funding_rate is None:
            from app.fetcher import get_funding_rate
            funding_rate = get_funding_rate(pos.get('symbol')) or 0.0
        elapsed_hours   = (datetime.now(timezone.utc) - entry_dt.replace(tzinfo=timezone.utc)).total_seconds() / 3600
        funding_periods = elapsed_hours / 4
        # Fix 9: correct sign — LONG pays when rate>0; SHORT receives when rate>0
        if pos['side'] == 'BUY':
            funding_cost = funding_rate * funding_periods * notional
        else:
            funding_cost = -funding_rate * funding_periods * notional
        # funding_cost positive = we paid; negative = we received income

    total_cost = fee_cost + slip_cost + spread_cost + funding_cost
    net_pnl    = gross_pnl - total_cost

    exit_time = datetime.now().isoformat()
    closed = {
        **pos,
        'exit_price':           price,
        'exit_time':            exit_time,
        'exit_reason':          reason,
        'gross_pnl':            round(gross_pnl,   4),
        'fee_cost':             round(fee_cost,     4),
        'slip_cost':            round(slip_cost,    4),
        'spread_cost':          round(spread_cost,  4),
        'funding_cost':         round(funding_cost, 4),
        'funding_received_usd': round(max(0.0, -funding_cost), 4),
        'total_cost':           round(total_cost,   4),
        'pnl':                  round(net_pnl,      2),
        'close_reason':         reason,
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


def _open_position_maker(s, symbol, direction, price, notional, atr):
    """Open a position using maker fee rates (S30/S40 limit order fills)."""
    strategy_id = s.get('id')
    _open_position(
        s, symbol, symbol, direction, price, atr,
        f'Maker fill @ {price:.2f}',
        strategy_id,
        fee_rate_override=MAKER_FEE_RATE,
        slippage_rate_override=0.0,
        spread_rate_override=0.0,
    )


def _check_and_fill_maker_order(s, symbol, current_price, current_atr):
    """Check if a pending limit order has been filled. Returns True if filled."""
    import random
    pending = s.get('pending_maker_order', {}).get(symbol)
    if not pending:
        return False
    now        = datetime.now(timezone.utc)
    expires_at = datetime.fromisoformat(pending['expires_at'])
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if now > expires_at:
        s.get('pending_maker_order', {}).pop(symbol, None)
        print(f"[Maker] {symbol} limit order expired unfilled")
        return False
    direction   = pending['direction']
    limit_price = pending['limit_price']
    notional    = pending['notional']
    filled = (
        (direction == 'BUY'  and current_price <= limit_price - 0.50) or
        (direction == 'SELL' and current_price >= limit_price + 0.50)
    )
    if filled:
        if random.random() <= 0.65:
            s.get('pending_maker_order', {}).pop(symbol, None)
            _open_position_maker(s, symbol, direction, limit_price, notional, current_atr)
            print(f"[Maker] FILLED {direction} {symbol} at {limit_price:.2f}")
            return True
        else:
            s.get('pending_maker_order', {}).pop(symbol, None)
            print(f"[Maker] {symbol} queue skipped (adverse selection simulation)")
    return False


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
            # Fix 7: ML time stop — close after 6 candles (30 minutes)
            _ts_id = pos.get('strategy_id', 0)
            if _ts_id in ML_STRATEGY_IDS and elapsed / 300 >= TIME_STOP_CANDLES:
                to_close.append((pos_key, 'time_stop'))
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
        if strat_id in TRAILING_KEEP_IDS:
            atr_val = pos.get('atr') or (price * 0.005)
            trigger = atr_val * TRAILING_TRIGGER_MULT
            dist    = atr_val * TRAILING_DIST_MULT
            changed = False

            # Guard: only activate trailing if held 15min AND gross P&L > round-trip costs
            try:
                hold_seconds = (datetime.now() - datetime.fromisoformat(pos['entry_time'])).total_seconds()
            except Exception:
                hold_seconds = 9999
            notional_ts   = pos['entry_price'] * pos['quantity']
            total_cost_ts = notional_ts * (TAKER_FEE_RATE + SLIPPAGE_RATE + SPREAD_RATE) * 2
            if pos['side'] == 'BUY':
                gross_estimate = (price - pos['entry_price']) * pos['quantity']
            else:
                gross_estimate = (pos['entry_price'] - price) * pos['quantity']
            _trailing_allowed = hold_seconds >= 900 and gross_estimate > total_cost_ts

            if _trailing_allowed:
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
        if strat_id in TRAILING_KEEP_IDS and pos.get('trailing_stop_activated'):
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


# ═══════════════════════════════════════════════════════════════════════════════
# CC: Claude/Anthropic signal functions (S29-S34)
# ═══════════════════════════════════════════════════════════════════════════════

def _sig_rules_baseline(symbol: str) -> dict:
    """S29/S35/S49: Pure EMA+RSI+MACD rules. No ML. Uses regime cache for 1H EMA."""
    if symbol != 'PI_XBTUSD':
        return {'signal': 'HOLD', 'reason': 'BTC only'}
    ema9_1h  = _regime_cache.get('ema9_1h',  {}).get(symbol)
    ema21_1h = _regime_cache.get('ema21_1h', {}).get(symbol)
    if ema9_1h is None or ema21_1h is None:
        return {'signal': 'HOLD', 'reason': '1H EMA not ready in regime cache'}
    from app.fetcher import get_candles
    df = get_candles(symbol, '5m', 60)
    if df is None or len(df) < 35:
        return {'signal': 'HOLD', 'reason': 'Insufficient 5m data'}
    df = df.copy()
    df['rsi']    = ta.rsi(df['close'], length=14)
    macd_df      = ta.macd(df['close'], fast=12, slow=26, signal=9)
    df['macd_h'] = macd_df['MACDh_12_26_9']
    last   = df.iloc[-1]
    rsi    = float(last['rsi'])    if pd.notna(last['rsi'])    else None
    macd_h = float(last['macd_h']) if pd.notna(last['macd_h']) else None
    if rsi is None or macd_h is None:
        return {'signal': 'HOLD', 'reason': 'Indicators not ready'}
    bull = ema9_1h > ema21_1h
    bear = ema9_1h < ema21_1h
    if bull and rsi < 35 and macd_h > 0:
        return {'signal': 'BUY',  'reason': f'1H bull + RSI {rsi:.1f} oversold + MACD up'}
    if bear and rsi > 65 and macd_h < 0:
        return {'signal': 'SELL', 'reason': f'1H bear + RSI {rsi:.1f} overbought + MACD down'}
    return {'signal': 'HOLD', 'reason': f'No alignment rsi={rsi:.1f} bull={bull}'}


def _sig_ml_adx_filter(symbol: str, threshold: float = 0.58) -> dict:
    """S31: S8 gated by ADX > 25 from regime cache. Zero extra API calls."""
    adx = _regime_cache.get('adx', 0.0)
    if adx <= 25:
        return {'signal': 'HOLD', 'reason': f'ADX {adx:.1f} not trending'}
    sig = _sig_ml_only(symbol, threshold=threshold)
    if sig['signal'] != 'HOLD':
        sig['reason'] = f'ADX {adx:.1f} trending + ' + sig.get('reason', '')
    return sig


def _sig_ml_session_filter(symbol: str, threshold: float = 0.58) -> dict:
    """S32: S8 only 12:00-17:00 UTC (EU/US session overlap)."""
    hour = datetime.now(timezone.utc).hour
    if not (12 <= hour < 17):
        return {'signal': 'HOLD', 'reason': f'hour {hour} outside 12-17 UTC'}
    sig = _sig_ml_only(symbol, threshold=threshold)
    if sig['signal'] != 'HOLD':
        sig['reason'] = f'session UTC {hour} + ' + sig.get('reason', '')
    return sig


def _sig_ml_custom(symbol: str, model_filename: str, threshold: float = 0.58) -> dict:
    """S33/S34: Load custom model bundle and run inference."""
    if symbol != 'PI_XBTUSD':
        return {'signal': 'HOLD', 'reason': 'BTC only'}
    model_path = os.path.join(BASE_DIR, 'data', model_filename)
    if not os.path.exists(model_path):
        slug = model_filename.replace('ml_model_', '').replace('.pkl', '')
        return {'signal': 'HOLD', 'reason': f'Model not found: {model_filename} — run retrain.py --{slug}'}
    try:
        bundle    = joblib.load(model_path)
        model     = bundle['model']
        feat_cols = bundle['features']
        build_fn  = bundle.get('build_fn', 'original')
        from app.fetcher import get_candles
        df = get_candles(symbol, '5m', 300)
        if df is None or len(df) < 50:
            return {'signal': 'HOLD', 'reason': 'Failed to fetch candles'}
        if build_fn == 'p2a':
            from app.ml_model import _build_features_p2a
            df = _build_features_p2a(df, symbol)
        else:
            from app.ml_model import _build_features
            df = _build_features(df, symbol)
        last    = df.iloc[-1]
        missing = [f for f in feat_cols if pd.isna(last.get(f, float('nan')))]
        if missing:
            return {'signal': 'HOLD', 'reason': f'Features warming up: {missing[:3]}'}
        X          = last[feat_cols].values.reshape(1, -1)
        proba      = model.predict_proba(X)[0]
        pred_cls   = int(model.predict(X)[0])
        label_map  = bundle.get('label_map', {'SELL': 0, 'HOLD': 1, 'BUY': 2})
        inv_map    = {v: k for k, v in label_map.items()}
        raw_signal = inv_map.get(pred_cls, 'HOLD')
        confidence = float(proba[pred_cls])
        if raw_signal == 'HOLD':
            return {'signal': 'HOLD', 'reason': 'Model predicts HOLD'}
        if confidence >= threshold:
            return {'signal': raw_signal, 'reason': f'{model_filename}: {confidence:.0%} conf'}
        return {'signal': 'HOLD', 'reason': f'conf {confidence:.0%} < threshold'}
    except Exception as e:
        return {'signal': 'HOLD', 'reason': f'Error: {e}'}


# ═══════════════════════════════════════════════════════════════════════════════
# GPT: ChatGPT signal functions (S35-S48)
# ═══════════════════════════════════════════════════════════════════════════════

def _sig_gpt_pure_trend(symbol: str) -> dict:
    """S36: EMA9/21 crossover only on 1H. No other filters."""
    from app.fetcher import get_candles
    df = get_candles(symbol, '1h', 30)
    if df is None or len(df) < 25:
        return {'signal': 'HOLD', 'confidence': 0.0}
    closes = df['close'].reset_index(drop=True)
    ema9   = closes.ewm(span=9,  adjust=False).mean()
    ema21  = closes.ewm(span=21, adjust=False).mean()
    if ema9.iloc[-2] <= ema21.iloc[-2] and ema9.iloc[-1] > ema21.iloc[-1]:
        return {'signal': 'BUY',  'confidence': 0.70, 'reason': 'EMA9 crossed above EMA21 on 1H'}
    elif ema9.iloc[-2] >= ema21.iloc[-2] and ema9.iloc[-1] < ema21.iloc[-1]:
        return {'signal': 'SELL', 'confidence': 0.70, 'reason': 'EMA9 crossed below EMA21 on 1H'}
    return {'signal': 'HOLD', 'confidence': 0.0}


def _sig_gpt_mean_reversion(symbol: str) -> dict:
    """S37: RSI extremes only in ranging market (ADX < 20)."""
    adx = _regime_cache.get('adx', 0.0)
    if adx > 20:
        return {'signal': 'HOLD', 'reason': f'ADX {adx:.1f} trending — mean reversion blocked'}
    from app.fetcher import get_candles
    df = get_candles(symbol, '5m', 30)
    if df is None or len(df) < 20:
        return {'signal': 'HOLD', 'confidence': 0.0}
    rsi = float(ta.rsi(df['close'], length=14).iloc[-1])
    if pd.isna(rsi):
        return {'signal': 'HOLD', 'confidence': 0.0}
    if rsi < 25:
        return {'signal': 'BUY',  'confidence': 0.72, 'reason': f'RSI {rsi:.1f} severely oversold'}
    elif rsi > 75:
        return {'signal': 'SELL', 'confidence': 0.72, 'reason': f'RSI {rsi:.1f} severely overbought'}
    return {'signal': 'HOLD', 'confidence': 0.0}


def _sig_gpt_pure_breakout(symbol: str) -> dict:
    """S38: Daily high/low breakout with volume confirmation."""
    from app.fetcher import get_candles
    df = get_candles(symbol, '5m', 400)
    if df is None or len(df) < 300:
        return {'signal': 'HOLD', 'confidence': 0.0}
    current_close = float(df['close'].iloc[-1])
    vol_ma        = df['volume'].rolling(20).mean().iloc[-1]
    vol_spike     = float(df['volume'].iloc[-1]) > float(vol_ma) * 2.0
    prev_day      = df.iloc[-288:-1]
    daily_high    = float(prev_day['high'].max())
    daily_low     = float(prev_day['low'].min())
    if current_close > daily_high and vol_spike:
        return {'signal': 'BUY',  'confidence': 0.73, 'reason': f'Break above daily high {daily_high:.0f}'}
    elif current_close < daily_low and vol_spike:
        return {'signal': 'SELL', 'confidence': 0.73, 'reason': f'Break below daily low {daily_low:.0f}'}
    return {'signal': 'HOLD', 'confidence': 0.0}


def _sig_gpt_vol_squeeze(symbol: str) -> dict:
    """S39: BB width compression then breakout."""
    from app.fetcher import get_candles
    df = get_candles(symbol, '5m', 4320)
    if df is None or len(df) < 100:
        return {'signal': 'HOLD', 'confidence': 0.0}
    closes        = df['close'].reset_index(drop=True)
    rolling_std   = closes.rolling(20).std()
    rolling_mean  = closes.rolling(20).mean()
    bb_width      = (4 * rolling_std) / (rolling_mean + 1e-8)
    current_width = float(bb_width.iloc[-1])
    percentile    = float((bb_width <= current_width).mean() * 100)
    if percentile > 20:
        return {'signal': 'HOLD', 'confidence': 0.0, 'reason': f'BB width {percentile:.0f}th pct not compressed'}
    ema9_1h  = _regime_cache.get('ema9_1h',  {}).get(symbol)
    ema21_1h = _regime_cache.get('ema21_1h', {}).get(symbol)
    if ema9_1h and ema21_1h:
        if ema9_1h > ema21_1h:
            return {'signal': 'BUY',  'confidence': 0.68, 'reason': f'BB squeeze {percentile:.0f}th pct + 1H bull'}
        elif ema9_1h < ema21_1h:
            return {'signal': 'SELL', 'confidence': 0.68, 'reason': f'BB squeeze {percentile:.0f}th pct + 1H bear'}
    return {'signal': 'HOLD', 'confidence': 0.0}


def _sig_cc_maker_ml(symbol: str) -> dict:
    """S30/S40 signal fallback — maker order logic is in _tick_strategy."""
    result = _sig_ml_only(symbol, threshold=0.58)
    if result['signal'] != 'HOLD':
        result['order_type'] = 'limit'
    return result


def _sig_gpt_funding_contrarian(symbol: str) -> dict:
    """S41: Funding rate Z-score ±1.5 mean reversion."""
    try:
        csv_path = os.path.join(BASE_DIR, 'data', 'oi_funding_history.csv')
        if not os.path.exists(csv_path):
            return {'signal': 'HOLD', 'reason': 'Funding CSV not found'}
        df = pd.read_csv(csv_path).tail(8640)
        if len(df) < 100:
            return {'signal': 'HOLD', 'reason': 'Insufficient funding history'}
        rate_col = next((c for c in ['funding_rate', 'fundingRate', 'funding'] if c in df.columns), None)
        if rate_col is None:
            return {'signal': 'HOLD', 'reason': 'Funding rate column not found in CSV'}
        rates  = df[rate_col].astype(float)
        mean   = rates.mean()
        std    = rates.std()
        if std < 1e-10:
            return {'signal': 'HOLD', 'reason': 'Funding rate variance too low'}
        zscore = float((rates.iloc[-1] - mean) / std)
        if zscore < -1.5:
            return {'signal': 'BUY',  'confidence': 0.70, 'reason': f'funding_zscore={zscore:.2f} shorts crowded'}
        elif zscore > 1.5:
            return {'signal': 'SELL', 'confidence': 0.70, 'reason': f'funding_zscore={zscore:.2f} longs crowded'}
        return {'signal': 'HOLD', 'confidence': 0.0}
    except Exception as e:
        return {'signal': 'HOLD', 'reason': f'Funding data error: {e}'}


def _sig_gpt_funding_momentum(symbol: str) -> dict:
    """S42: Funding zscore + MACD momentum must agree."""
    try:
        csv_path = os.path.join(BASE_DIR, 'data', 'oi_funding_history.csv')
        if not os.path.exists(csv_path):
            return {'signal': 'HOLD', 'reason': 'Funding CSV not found'}
        df = pd.read_csv(csv_path).tail(8640)
        if len(df) < 100:
            return {'signal': 'HOLD', 'reason': 'Insufficient funding history'}
        rate_col = next((c for c in ['funding_rate', 'fundingRate', 'funding'] if c in df.columns), None)
        if rate_col is None:
            return {'signal': 'HOLD', 'reason': 'Funding rate column not found'}
        rates  = df[rate_col].astype(float)
        zscore = float((rates.iloc[-1] - rates.mean()) / (rates.std() + 1e-10))
        from app.fetcher import get_candles
        df5m = get_candles(symbol, '5m', 40)
        if df5m is None or len(df5m) < 30:
            return {'signal': 'HOLD', 'confidence': 0.0}
        macd_df = ta.macd(df5m['close'], fast=12, slow=26, signal=9)
        macd_h  = float(macd_df['MACDh_12_26_9'].iloc[-1])
        if pd.isna(macd_h):
            return {'signal': 'HOLD', 'confidence': 0.0}
        if zscore < -1.0 and macd_h > 0:
            return {'signal': 'BUY',  'confidence': 0.71, 'reason': f'funding_z={zscore:.2f} + MACD up'}
        elif zscore > 1.0 and macd_h < 0:
            return {'signal': 'SELL', 'confidence': 0.71, 'reason': f'funding_z={zscore:.2f} + MACD down'}
        return {'signal': 'HOLD', 'confidence': 0.0}
    except Exception as e:
        return {'signal': 'HOLD', 'reason': f'Error: {e}'}


def _sig_gpt_lightgbm(symbol: str) -> dict:
    """S43: LightGBM with same features as S8."""
    model_path = os.path.join(BASE_DIR, 'data', 'lgbm_model.pkl')
    if not os.path.exists(model_path):
        return {'signal': 'HOLD', 'reason': 'LightGBM model not trained yet — run scripts/retrain_lgbm.py'}
    try:
        bundle    = joblib.load(model_path)
        model     = bundle['model']
        feat_cols = bundle['features']
        from app.fetcher import get_candles
        from app.ml_model import _build_features
        df = get_candles(symbol, '5m', 300)
        if df is None or len(df) < 50:
            return {'signal': 'HOLD', 'reason': 'Failed to fetch candles'}
        df      = _build_features(df, symbol)
        last    = df.iloc[-1]
        missing = [f for f in feat_cols if pd.isna(last.get(f, float('nan')))]
        if missing:
            return {'signal': 'HOLD', 'reason': f'Features warming up: {missing[:3]}'}
        X          = last[feat_cols].values.reshape(1, -1)
        proba      = model.predict_proba(X)[0]
        pred_cls   = int(model.predict(X)[0])
        label_map  = bundle.get('label_map', {'SELL': 0, 'HOLD': 1, 'BUY': 2})
        inv_map    = {v: k for k, v in label_map.items()}
        raw_signal = inv_map.get(pred_cls, 'HOLD')
        confidence = float(proba[pred_cls])
        if confidence < 0.58:
            return {'signal': 'HOLD', 'confidence': confidence}
        return {'signal': raw_signal, 'confidence': confidence}
    except Exception as e:
        return {'signal': 'HOLD', 'reason': f'LightGBM error: {e}'}


def _sig_gpt_trend_regime_ml(symbol: str) -> dict:
    """S44: S8 only when ADX > 25 AND trend regime strong."""
    adx = _regime_cache.get('adx', 0.0)
    if adx < 25:
        return {'signal': 'HOLD', 'reason': f'ADX {adx:.1f} not trending'}
    from app.fetcher import get_candles
    df = get_candles(symbol, '5m', 60)
    if df is None or len(df) < 30:
        return {'signal': 'HOLD', 'confidence': 0.0}
    closes      = df['close'].reset_index(drop=True)
    ema20       = float(closes.ewm(span=20, adjust=False).mean().iloc[-1])
    ema50       = float(closes.ewm(span=50, adjust=False).mean().iloc[-1])
    trend_regime = abs(ema20 - ema50) / (float(closes.iloc[-1]) + 1e-8)
    if trend_regime < 0.002:
        return {'signal': 'HOLD', 'reason': 'Trend regime not strong enough'}
    return _sig_ml_only(symbol, threshold=0.58)


def _sig_gpt_range_regime_ml(symbol: str) -> dict:
    """S45: S8 only when ADX < 20 (ranging market)."""
    adx = _regime_cache.get('adx', 0.0)
    if adx > 20:
        return {'signal': 'HOLD', 'reason': f'ADX {adx:.1f} trending — range ML blocked'}
    return _sig_ml_only(symbol, threshold=0.58)


def _sig_gpt_long_only_ml(symbol: str) -> dict:
    """S46: S8 BUY signals only. Never SELL."""
    result = _sig_ml_only(symbol, threshold=0.58)
    if result['signal'] == 'SELL':
        return {'signal': 'HOLD', 'confidence': 0.0, 'reason': 'Long only — SELL blocked'}
    return result


def _sig_gpt_short_only_ml(symbol: str) -> dict:
    """S47: S8 SELL signals only. Never BUY."""
    result = _sig_ml_only(symbol, threshold=0.58)
    if result['signal'] == 'BUY':
        return {'signal': 'HOLD', 'confidence': 0.0, 'reason': 'Short only — BUY blocked'}
    return result


def _sig_gpt_high_confidence_ml(symbol: str) -> dict:
    """S48: S8 at 70% threshold. Top 10% confidence predictions only."""
    return _sig_ml_only(symbol, threshold=0.70)


# ═══════════════════════════════════════════════════════════════════════════════
# GEM: Gemini signal functions (S49-S53)
# ═══════════════════════════════════════════════════════════════════════════════

def _sig_gem_macro_sniper(symbol: str) -> dict:
    """S50: 5m ML filtered by 1H EMA200 macro context."""
    from app.fetcher import get_candles
    df1h = get_candles(symbol, '1h', 210)
    if df1h is None or len(df1h) < 200:
        return {'signal': 'HOLD', 'confidence': 0.0}
    closes_1h   = df1h['close'].reset_index(drop=True)
    ema200_1h   = float(closes_1h.ewm(span=200, adjust=False).mean().iloc[-1])
    ema200_dist = (float(closes_1h.iloc[-1]) - ema200_1h) / (ema200_1h + 1e-8)
    base = _sig_ml_only(symbol, threshold=0.58)
    if base['signal'] == 'HOLD':
        return base
    if base['signal'] == 'BUY'  and ema200_dist < -0.02:
        return {'signal': 'HOLD', 'confidence': 0.0, 'reason': f'BUY blocked: {ema200_dist*100:.1f}% below 1H EMA200'}
    if base['signal'] == 'SELL' and ema200_dist > 0.02:
        return {'signal': 'HOLD', 'confidence': 0.0, 'reason': f'SELL blocked: {ema200_dist*100:.1f}% above 1H EMA200'}
    return base


def _sig_gem_1h_model(symbol: str) -> dict:
    """S51: 1H model trained from scratch on 1H candles."""
    model_path = os.path.join(BASE_DIR, 'data', 'ml_model_1h.pkl')
    if not os.path.exists(model_path):
        return {'signal': 'HOLD', 'reason': '1H model not trained yet — run scripts/retrain_1h.py'}
    try:
        bundle    = joblib.load(model_path)
        model     = bundle['model']
        feat_cols = bundle['features']
        from app.fetcher import get_candles
        df = get_candles(symbol, '1h', 250)
        if df is None or len(df) < 220:
            return {'signal': 'HOLD', 'confidence': 0.0}
        closes  = df['close'].reset_index(drop=True)
        highs   = df['high'].reset_index(drop=True)
        lows    = df['low'].reset_index(drop=True)
        volumes = df['volume'].reset_index(drop=True)
        times   = df['time']
        ema20_dist_1h  = (closes - closes.ewm(span=20).mean()) / closes
        ema50_dist_1h  = (closes - closes.ewm(span=50).mean()) / closes
        ema200_1h_dist = (closes - closes.ewm(span=200).mean()) / closes
        session        = times.dt.hour.apply(lambda h: 0 if h < 8 else (1 if h < 16 else 2))
        rsi_1h            = ta.rsi(closes, length=14)
        macd_1h           = ta.macd(closes)
        macd_hist_norm_1h = macd_1h['MACDh_12_26_9'] / (closes + 1e-8)
        atr_1h            = ta.atr(highs, lows, closes, length=14)
        atr_ratio_1h      = atr_1h / (closes + 1e-8)
        vol_ma_1h         = volumes.rolling(20).mean()
        vol_ratio_1h      = volumes / (vol_ma_1h + 1e-8)
        return_4h         = closes.pct_change(4)
        def _f(s): return float(s.iloc[-1]) if pd.notna(s.iloc[-1]) else 0.0
        features = [
            float(ema20_dist_1h.iloc[-1]),
            float(ema50_dist_1h.iloc[-1]),
            float(ema200_1h_dist.iloc[-1]),
            float(session.iloc[-1]),
            _f(rsi_1h) if pd.notna(rsi_1h.iloc[-1]) else 50.0,
            _f(macd_hist_norm_1h),
            _f(atr_ratio_1h),
            _f(vol_ratio_1h) if pd.notna(vol_ratio_1h.iloc[-1]) else 1.0,
            _f(return_4h),
        ]
        proba      = model.predict_proba([features])[0]
        confidence = float(max(proba))
        pred_cls   = int(model.predict([features])[0])
        if confidence < 0.55:
            return {'signal': 'HOLD', 'confidence': confidence}
        label_map = bundle.get('label_map', {0: 'SELL', 1: 'HOLD', 2: 'BUY'})
        return {'signal': label_map.get(pred_cls, 'HOLD'), 'confidence': confidence}
    except Exception as e:
        return {'signal': 'HOLD', 'reason': f'1H model error: {e}'}


def _sig_gem_funding_zscore(symbol: str) -> dict:
    """S52: Funding rate Z-score ±1.5 mean reversion. Rolling 30-day."""
    try:
        csv_path = os.path.join(BASE_DIR, 'data', 'oi_funding_history.csv')
        if not os.path.exists(csv_path):
            return {'signal': 'HOLD', 'reason': 'Funding CSV not found'}
        df = pd.read_csv(csv_path).tail(8640)
        if len(df) < 100:
            return {'signal': 'HOLD', 'reason': 'Insufficient funding data'}
        rate_col = next((c for c in ['funding_rate', 'fundingRate', 'funding'] if c in df.columns), None)
        if rate_col is None:
            return {'signal': 'HOLD', 'reason': 'Funding rate column not found'}
        rates  = df[rate_col].astype(float)
        zscore = float((rates.iloc[-1] - rates.mean()) / (rates.std() + 1e-10))
        if zscore < -1.5:
            return {'signal': 'BUY',  'confidence': 0.70, 'reason': f'funding_zscore={zscore:.2f}'}
        elif zscore > 1.5:
            return {'signal': 'SELL', 'confidence': 0.70, 'reason': f'funding_zscore={zscore:.2f}'}
        return {'signal': 'HOLD', 'confidence': 0.0}
    except Exception as e:
        return {'signal': 'HOLD', 'reason': f'Funding error: {e}'}


def _sig_gem_tail_risk_guardian(symbol: str) -> dict:
    """S53: S8 with position size reduced when volatility Z-score > 2.5."""
    from app.fetcher import get_candles
    df = get_candles(symbol, '5m', 110)
    vol_zscore = 1.0
    if df is not None and len(df) >= 110:
        returns    = df['close'].pct_change()
        vol_20     = float(returns.rolling(20).std().iloc[-1])
        vol_100    = float(returns.rolling(100).std().iloc[-1])
        vol_zscore = vol_20 / (vol_100 + 1e-8)
    base = _sig_ml_only(symbol, threshold=0.58)
    if vol_zscore > 2.5 and base['signal'] != 'HOLD':
        base['max_notional_override'] = 1000
        base['reason'] = f'vol_zscore={vol_zscore:.2f} high — size reduced to 1x'
    return base


# ═══════════════════════════════════════════════════════════════════════════════
# OP: Opus synthesis signal functions (S54-S58)
# ═══════════════════════════════════════════════════════════════════════════════

def _sig_op_confidence_sweep(symbol: str) -> dict:
    """S54: S8 at 65% threshold. Simple selective filter."""
    return _sig_ml_only(symbol, threshold=0.65)


def _sig_op_vwap_volume(symbol: str) -> dict:
    """S55: VWAP crossover + volume > 1.5x average. No ML."""
    from app.fetcher import get_candles
    df = get_candles(symbol, '5m', 300)
    if df is None or len(df) < 50:
        return {'signal': 'HOLD', 'confidence': 0.0}
    df = df.copy()
    typical_price     = (df['high'] + df['low'] + df['close']) / 3
    cumulative_tp_vol = (typical_price * df['volume']).cumsum()
    cumulative_vol    = df['volume'].cumsum()
    vwap              = cumulative_tp_vol / (cumulative_vol + 1e-8)
    current_close  = float(df['close'].iloc[-1])
    prev_close     = float(df['close'].iloc[-2])
    vwap_current   = float(vwap.iloc[-1])
    vwap_prev      = float(vwap.iloc[-2])
    vol_ma         = df['volume'].rolling(20).mean().iloc[-1]
    vol_ratio      = float(df['volume'].iloc[-1]) / (float(vol_ma) + 1e-8)
    crossed_above  = prev_close <= vwap_prev and current_close > vwap_current
    crossed_below  = prev_close >= vwap_prev and current_close < vwap_current
    if crossed_above and vol_ratio > 1.5:
        return {'signal': 'BUY',  'confidence': 0.72, 'reason': f'VWAP cross up vol_ratio={vol_ratio:.2f}'}
    elif crossed_below and vol_ratio > 1.5:
        return {'signal': 'SELL', 'confidence': 0.72, 'reason': f'VWAP cross down vol_ratio={vol_ratio:.2f}'}
    return {'signal': 'HOLD', 'confidence': 0.0}


def _sig_op_mtf_confirmation(symbol: str) -> dict:
    """S56: 5m ML signal must agree with 1H trend direction."""
    base = _sig_ml_only(symbol, threshold=0.58)
    if base['signal'] == 'HOLD':
        return base
    ema9_1h  = _regime_cache.get('ema9_1h',  {}).get(symbol)
    ema21_1h = _regime_cache.get('ema21_1h', {}).get(symbol)
    if ema9_1h is None or ema21_1h is None:
        return {'signal': 'HOLD', 'confidence': 0.0, 'reason': '1H trend not ready'}
    bull_1h = ema9_1h > ema21_1h
    bear_1h = ema9_1h < ema21_1h
    if base['signal'] == 'BUY'  and not bull_1h:
        return {'signal': 'HOLD', 'confidence': 0.0, 'reason': '5m BUY conflicts with 1H bearish'}
    if base['signal'] == 'SELL' and not bear_1h:
        return {'signal': 'HOLD', 'confidence': 0.0, 'reason': '5m SELL conflicts with 1H bullish'}
    return base


def _sig_op_momentum_continuation(symbol: str) -> dict:
    """S57: Enter after BTC moves 1% in last 1H. Pure momentum."""
    from app.fetcher import get_candles
    df1h = get_candles(symbol, '1h', 5)
    if df1h is None or len(df1h) < 3:
        return {'signal': 'HOLD', 'confidence': 0.0}
    close_now  = float(df1h['close'].iloc[-1])
    close_prev = float(df1h['close'].iloc[-2])
    return_1h  = (close_now - close_prev) / (close_prev + 1e-8)
    if return_1h > 0.01:
        return {'signal': 'BUY',  'confidence': 0.68, 'reason': f'1H return={return_1h*100:.1f}% momentum'}
    elif return_1h < -0.01:
        return {'signal': 'SELL', 'confidence': 0.68, 'reason': f'1H return={return_1h*100:.1f}% momentum'}
    return {'signal': 'HOLD', 'confidence': 0.0}


def _sig_op_vol_compression(symbol: str) -> dict:
    """S58: BB width < 20th pct + volume expanding + 1H trend."""
    from app.fetcher import get_candles
    df = get_candles(symbol, '5m', 4320)
    if df is None or len(df) < 100:
        return {'signal': 'HOLD', 'confidence': 0.0}
    closes        = df['close'].reset_index(drop=True)
    volumes       = df['volume'].reset_index(drop=True)
    rolling_std   = closes.rolling(20).std()
    rolling_mean  = closes.rolling(20).mean()
    bb_width      = (4 * rolling_std) / (rolling_mean + 1e-8)
    current_width = float(bb_width.iloc[-1])
    percentile    = float((bb_width <= current_width).mean() * 100)
    if percentile > 20:
        return {'signal': 'HOLD', 'confidence': 0.0, 'reason': f'BB width {percentile:.0f}th pct not compressed'}
    vol_ma        = volumes.rolling(20).mean().iloc[-1]
    vol_expanding = float(volumes.iloc[-1]) > float(vol_ma) * 1.3
    if not vol_expanding:
        return {'signal': 'HOLD', 'confidence': 0.0, 'reason': 'Volume not expanding'}
    ema9_1h  = _regime_cache.get('ema9_1h',  {}).get(symbol)
    ema21_1h = _regime_cache.get('ema21_1h', {}).get(symbol)
    if ema9_1h and ema21_1h:
        if ema9_1h > ema21_1h:
            return {'signal': 'BUY',  'confidence': 0.70, 'reason': f'BB squeeze {percentile:.0f}th pct + vol expanding + 1H bull'}
        elif ema9_1h < ema21_1h:
            return {'signal': 'SELL', 'confidence': 0.70, 'reason': f'BB squeeze {percentile:.0f}th pct + vol expanding + 1H bear'}
    return {'signal': 'HOLD', 'confidence': 0.0}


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
        # ═══ CC: Claude recommendations ═══
        if strategy_id == 29:  return _sig_rules_baseline(symbol)
        # S30 handled in _tick_strategy (maker orders)
        if strategy_id == 30:  return _sig_cc_maker_ml(symbol)
        if strategy_id == 31:  return _sig_ml_adx_filter(symbol)
        if strategy_id == 32:  return _sig_ml_session_filter(symbol)
        if strategy_id == 33:  return _sig_ml_custom(symbol, 'ml_model_s33.pkl', threshold=0.70)
        if strategy_id == 34:
            _r34 = _sig_ml_custom(symbol, 'ml_model_s34.pkl', threshold=0.65)
            if _r34.get('signal') == 'SELL':
                return {'signal': 'HOLD', 'confidence': 0.0,
                        'reason': 'S34 SELL suppressed — precision 9% below random baseline'}
            return _r34
        # ═══ GPT: ChatGPT recommendations ═══
        if strategy_id == 35:  return _sig_rules_baseline(symbol)
        if strategy_id == 36:  return _sig_gpt_pure_trend(symbol)
        if strategy_id == 37:  return _sig_gpt_mean_reversion(symbol)
        if strategy_id == 38:  return _sig_gpt_pure_breakout(symbol)
        if strategy_id == 39:  return _sig_gpt_vol_squeeze(symbol)
        # S40 handled in _tick_strategy (maker orders)
        if strategy_id == 40:  return _sig_cc_maker_ml(symbol)
        if strategy_id == 41:  return _sig_gpt_funding_contrarian(symbol)
        if strategy_id == 42:  return _sig_gpt_funding_momentum(symbol)
        if strategy_id == 43:  return _sig_gpt_lightgbm(symbol)
        if strategy_id == 44:  return _sig_gpt_trend_regime_ml(symbol)
        if strategy_id == 45:  return _sig_gpt_range_regime_ml(symbol)
        if strategy_id == 46:  return _sig_gpt_long_only_ml(symbol)
        if strategy_id == 47:  return _sig_gpt_short_only_ml(symbol)
        if strategy_id == 48:  return _sig_gpt_high_confidence_ml(symbol)
        # ═══ GEM: Gemini recommendations ═══
        if strategy_id == 49:  return _sig_rules_baseline(symbol)
        if strategy_id == 50:  return _sig_gem_macro_sniper(symbol)
        if strategy_id == 51:  return _sig_gem_1h_model(symbol)
        if strategy_id == 52:  return _sig_gem_funding_zscore(symbol)
        if strategy_id == 53:  return _sig_gem_tail_risk_guardian(symbol)
        # ═══ OP: Opus synthesis ═══
        if strategy_id == 54:  return _sig_op_confidence_sweep(symbol)
        if strategy_id == 55:  return _sig_op_vwap_volume(symbol)
        if strategy_id == 56:  return _sig_op_mtf_confirmation(symbol)
        if strategy_id == 57:  return _sig_op_momentum_continuation(symbol)
        if strategy_id == 58:  return _sig_op_vol_compression(symbol)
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
        df_btc_1h  = None
        regime     = _regime_cache.get('regime', 'unknown')
        adx_1h_btc = _regime_cache.get('adx', 0.0)
        try:
            df_btc_1h = get_candles('PI_XBTUSD', '1h', 50)
            if df_btc_1h is not None and len(df_btc_1h) >= 20:
                adx_df  = ta.adx(df_btc_1h['high'], df_btc_1h['low'], df_btc_1h['close'], length=14)
                adx_col = next((c for c in adx_df.columns if c.startswith('ADX_')), None)
                if adx_col:
                    v = float(adx_df[adx_col].iloc[-1])
                    if not pd.isna(v):
                        adx_1h_btc = v
                        regime = 'trending' if v > 25 else ('ranging' if v < 20 else 'transition')
        except Exception as e:
            print(f'[StratLab] 1H BTC candle/ADX error: {e}')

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

            # S30 CC: Maker Orders / S40 GPT: Maker ML
            if strategy_id in (30, 40):
                if not drawdown_blocked:
                    _check_sl_tp_hold(s, symbol, current_price, s_def['max_hours'], s_def['max_mins'])
                    if symbol not in s.get('positions', {}):
                        current_atr_mk = compute_atr(symbol)
                        filled = _check_and_fill_maker_order(s, symbol, current_price, current_atr_mk)
                        if not filled:
                            pending = s.get('pending_maker_order', {})
                            if symbol not in pending:
                                ml_sig = _sig_ml_only(symbol, threshold=0.58)
                                if ml_sig['signal'] in ('BUY', 'SELL'):
                                    direction = ml_sig['signal']
                                    notional  = min(s['balance'] * 3, MAX_NOTIONAL[strategy_id])
                                    spread    = current_price * SPREAD_RATE
                                    limit_px  = (current_price - spread if direction == 'BUY'
                                                 else current_price + spread)
                                    expires   = datetime.now(timezone.utc) + timedelta(minutes=MAKER_WAIT_MINS)
                                    if 'pending_maker_order' not in s:
                                        s['pending_maker_order'] = {}
                                    s['pending_maker_order'][symbol] = {
                                        'direction':   direction,
                                        'limit_price': round(limit_px, 2),
                                        'notional':    notional,
                                        'expires_at':  expires.isoformat(),
                                    }
                                    print(f"[Maker S{strategy_id}] Pending {direction} limit={limit_px:.2f}")
                continue

            # Fix 2: check pending maker fills before SL/TP check
            current_atr = compute_atr(symbol)
            if strategy_id in _MAKER_NEW_IDS and not drawdown_blocked:
                _check_and_fill_maker_order(s, symbol, current_price, current_atr)

            max_hours = s_def['max_hours']
            max_mins  = s_def['max_mins']

            _check_sl_tp_hold(s, symbol, current_price, max_hours, max_mins)

            # Strategy 9: close on F&G normalise
            if strategy_id == 9 and symbol in s.get('positions', {}):
                if 40 <= fg_v <= 60:
                    _close_position(s, symbol, current_price, 'fg_normalized')
                    continue

            if symbol in s.get('positions', {}):
                continue

            # Fix 2: skip signal if maker order already pending for this symbol
            if strategy_id in _MAKER_NEW_IDS and symbol in s.get('pending_maker_order', {}):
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

            # Fix 5: ATR entry filter — skip when market is too quiet
            if strategy_id not in _EXCLUDED_IDS and current_atr and current_atr < ATR_MIN_ENTRY:
                continue

            atr = current_atr
            sig = _get_signal(strategy_id, symbol, fg_v, fg_lbl)

            # Fix 4: macro regime filter — block SELL when 1H EMA9 > EMA21
            if strategy_id not in _EXCLUDED_IDS and sig.get('signal') == 'SELL':
                _ema9  = _regime_cache.get('ema9_1h',  {}).get(symbol)
                _ema21 = _regime_cache.get('ema21_1h', {}).get(symbol)
                if _ema9 is not None and _ema21 is not None and _ema9 > _ema21:
                    print(f'[S{strategy_id}/{symbol}] SELL blocked — macro regime EMA9({_ema9:.0f})>EMA21({_ema21:.0f})')
                    sig = {'signal': 'HOLD', 'reason': 'macro_regime_block'}

            if sig.get('signal') in ('BUY', 'SELL'):
                htf_block, htf_msg = _check_htf_filter(strategy_id, symbol, sig['signal'])
                if htf_block:
                    print(f'[S{strategy_id}/{symbol}] Signal BLOCKED by HTF filter — {htf_msg}')
                else:
                    direction = sig['signal']
                    if strategy_id in _MAKER_NEW_IDS:
                        # Fix 2: place limit order at bid/ask (maker fee)
                        spread   = current_price * SPREAD_RATE
                        limit_px = round(current_price - spread if direction == 'BUY'
                                         else current_price + spread, 2)
                        expires  = datetime.now(timezone.utc) + timedelta(minutes=MAKER_WAIT_MINS)
                        if 'pending_maker_order' not in s:
                            s['pending_maker_order'] = {}
                        s['pending_maker_order'][symbol] = {
                            'direction':   direction,
                            'limit_price': limit_px,
                            'notional':    MAX_NOTIONAL.get(strategy_id, 1000),
                            'expires_at':  expires.isoformat(),
                        }
                        print(f'[Maker S{strategy_id}] Pending {direction} {symbol} limit={limit_px:.2f}')
                    else:
                        # S5 (and any non-maker strategy): taker/market entry
                        _open_position(s, symbol, symbol, direction, current_price,
                                       atr, sig.get('reason', ''), strategy_id,
                                       fixed_tp=sig.get('tp_price'),
                                       max_notional_override=sig.get('max_notional_override'))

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
