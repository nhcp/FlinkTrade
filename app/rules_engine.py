# ─────────────────────────────────────────────────────────────────────────────
#  rules_engine.py  —  3-Layer Rule-Based Signal Engine
#
#  Layer 1 — Trend Filter (1H chart):
#    LONG:  price > EMA 200 on 1H  AND  MACD line > 0 on 1H
#    SHORT: price < EMA 200 on 1H  AND  MACD line < 0 on 1H
#
#  Layer 2 — Entry Trigger (5m chart):
#    LONG:  MACD line crosses ABOVE signal line  (current or previous candle)
#    SHORT: MACD line crosses BELOW signal line  (current or previous candle)
#
#  Layer 3 — Momentum Confirmation (5m chart):
#    RSI between 40–60  (not overbought, not oversold)
#    Volume >= 1.5x 20-candle rolling average
#
#  All 3 layers must agree — otherwise HOLD.
#
#  Hard filters:
#    Weekend:      Sat 00:00 UTC → Sun 20:00 UTC
#    Off-hours:    before 08:00 UTC or after 22:00 UTC
#    Conflict:     1H trend direction ≠ 5m crossover direction
# ─────────────────────────────────────────────────────────────────────────────

import pandas as pd
import pandas_ta as ta
from datetime import datetime, timezone
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from app.fetcher import get_candles

# ── Fixed indicator settings ──────────────────────────────────────────────────
_RSI_PERIOD   = 14
_MACD_FAST    = 12
_MACD_SLOW    = 26
_MACD_SIGNAL  = 9
_EMA_TREND    = 200   # period on 1H chart
_VOL_MA       = 20    # rolling average period


# ── Indicator helpers ──────────────────────────────────────────────────────────

def _add_indicators_5m(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["rsi"] = ta.rsi(df["close"], length=_RSI_PERIOD)

    macd = ta.macd(df["close"], fast=_MACD_FAST, slow=_MACD_SLOW, signal=_MACD_SIGNAL)
    df["macd"]      = macd[f"MACD_{_MACD_FAST}_{_MACD_SLOW}_{_MACD_SIGNAL}"]
    df["macd_sig"]  = macd[f"MACDs_{_MACD_FAST}_{_MACD_SLOW}_{_MACD_SIGNAL}"]
    df["macd_hist"] = macd[f"MACDh_{_MACD_FAST}_{_MACD_SLOW}_{_MACD_SIGNAL}"]

    df["vol_ma"]    = df["volume"].rolling(_VOL_MA).mean()
    df["vol_ratio"] = df["volume"] / df["vol_ma"]
    return df


def _add_indicators_1h(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["ema200"]    = ta.ema(df["close"], length=_EMA_TREND)

    macd = ta.macd(df["close"], fast=_MACD_FAST, slow=_MACD_SLOW, signal=_MACD_SIGNAL)
    df["macd"]      = macd[f"MACD_{_MACD_FAST}_{_MACD_SLOW}_{_MACD_SIGNAL}"]
    df["macd_sig"]  = macd[f"MACDs_{_MACD_FAST}_{_MACD_SLOW}_{_MACD_SIGNAL}"]
    return df


# ── Time filter ────────────────────────────────────────────────────────────────

def _check_trading_allowed():
    """Returns (allowed: bool, block_reason: str | None)."""
    now     = datetime.now(timezone.utc)
    weekday = now.weekday()   # 0=Mon … 5=Sat, 6=Sun
    hour    = now.hour

    if weekday == 5:                       # Saturday — all day
        return False, "weekend"
    if weekday == 6 and hour < 20:         # Sunday before 20:00 UTC
        return False, "weekend"
    if hour < config.TRADING_START_HOUR or hour >= config.TRADING_END_HOUR:
        return False, "outside_hours"      # outside 08:00–22:00 UTC

    return True, None


# ── Main signal function ───────────────────────────────────────────────────────

def get_signal(symbol: str = None) -> dict:
    """
    Run the 3-layer rule-based engine and return a signal dict.

    Return keys:
      signal          "BUY" | "SELL" | "HOLD"
      blocked_reason  None | "weekend" | "outside_hours" | "conflict"
      error           None | <error string>
      layer1_trend    "bullish" | "bearish" | "neutral"
      layer2_cross    True | False
      layer3_rsi_ok   True | False
      layer3_vol_ok   True | False
      rsi             float
      macd_5m         float
      macd_sig_5m     float
      macd_1h         float
      ema200_1h       float
      current_price   float
      vol_ratio       float
    """
    symbol = symbol or config.DEFAULT_COIN

    result = {
        "signal":        "HOLD",
        "blocked_reason": None,
        "error":         None,
        "layer1_trend":  "neutral",
        "layer2_cross":  False,
        "layer3_rsi_ok": False,
        "layer3_vol_ok": False,
        "rsi":           None,
        "macd_5m":       None,
        "macd_sig_5m":   None,
        "macd_1h":       None,
        "ema200_1h":     None,
        "current_price": None,
        "vol_ratio":     None,
    }

    # ── Hard time filters ─────────────────────────────────────────────────────
    allowed, block = _check_trading_allowed()
    if not allowed:
        result["blocked_reason"] = block
        return result

    # ── Fetch candles ─────────────────────────────────────────────────────────
    # 1H — need 210 candles so EMA 200 is fully warmed up
    df_1h = get_candles(symbol, "1h", 210)
    if df_1h is None or len(df_1h) < 210:
        result["error"] = "Insufficient 1H candle data"
        return result

    # 5m — need 100 candles so MACD (slow 26) and RSI (14) are warmed up
    df_5m = get_candles(symbol, "5m", 100)
    if df_5m is None or len(df_5m) < 50:
        result["error"] = "Insufficient 5m candle data"
        return result

    # ── Calculate indicators ──────────────────────────────────────────────────
    df_1h = _add_indicators_1h(df_1h)
    df_5m = _add_indicators_5m(df_5m)

    last_1h  = df_1h.iloc[-1]
    last_5m  = df_5m.iloc[-1]
    prev_5m  = df_5m.iloc[-2]

    def _f(val):
        return float(val) if pd.notna(val) else None

    price       = _f(last_5m["close"])
    ema200_1h   = _f(last_1h["ema200"])
    macd_1h     = _f(last_1h["macd"])
    rsi         = _f(last_5m["rsi"])
    macd_5m     = _f(last_5m["macd"])
    macd_sig_5m = _f(last_5m["macd_sig"])
    vol_ratio   = _f(last_5m["vol_ratio"])

    # Populate raw values for display
    result.update({
        "current_price": price,
        "ema200_1h":     round(ema200_1h, 2) if ema200_1h else None,
        "macd_1h":       round(macd_1h, 2)   if macd_1h   else None,
        "rsi":           round(rsi, 2)        if rsi       else None,
        "macd_5m":       round(macd_5m, 2)   if macd_5m   else None,
        "macd_sig_5m":   round(macd_sig_5m, 2) if macd_sig_5m else None,
        "vol_ratio":     round(vol_ratio, 2)  if vol_ratio else None,
    })

    if any(v is None for v in [ema200_1h, macd_1h, rsi, macd_5m, macd_sig_5m]):
        result["error"] = "Indicators not ready (warming up)"
        return result

    # ── Layer 1: Trend filter (1H) ────────────────────────────────────────────
    bullish_trend = (price > ema200_1h) and (macd_1h > 0)
    bearish_trend = (price < ema200_1h) and (macd_1h < 0)

    if bullish_trend:
        result["layer1_trend"] = "bullish"
    elif bearish_trend:
        result["layer1_trend"] = "bearish"

    # ── Layer 2: MACD crossover on 5m ─────────────────────────────────────────
    prev_macd     = _f(prev_5m["macd"])
    prev_macd_sig = _f(prev_5m["macd_sig"])

    bull_cross = bear_cross = False

    if all(v is not None for v in [prev_macd, prev_macd_sig]):
        # Current candle crossover
        bull_now = (macd_5m > macd_sig_5m) and (prev_macd <= prev_macd_sig)
        bear_now = (macd_5m < macd_sig_5m) and (prev_macd >= prev_macd_sig)

        # Previous candle crossover (one candle ago)
        bull_prev = bear_prev = False
        if len(df_5m) >= 3:
            pp          = df_5m.iloc[-3]
            pp_macd     = _f(pp["macd"])
            pp_macd_sig = _f(pp["macd_sig"])
            if pp_macd is not None and pp_macd_sig is not None:
                bull_prev = (prev_macd > prev_macd_sig) and (pp_macd <= pp_macd_sig)
                bear_prev = (prev_macd < prev_macd_sig) and (pp_macd >= pp_macd_sig)

        bull_cross = bull_now or bull_prev
        bear_cross = bear_now or bear_prev

    result["layer2_cross"] = bull_cross or bear_cross

    # ── Layer 3: Momentum confirmation (5m) ───────────────────────────────────
    rsi_in_range = (40 <= rsi <= 60)
    vol_ok       = (vol_ratio is not None) and (vol_ratio >= config.VOLUME_SPIKE_MULT)

    result["layer3_rsi_ok"] = rsi_in_range
    result["layer3_vol_ok"] = vol_ok

    # ── Decision: ALL layers must agree ───────────────────────────────────────
    if bullish_trend and bull_cross and rsi_in_range and vol_ok:
        result["signal"] = "BUY"
    elif bearish_trend and bear_cross and rsi_in_range and vol_ok:
        result["signal"] = "SELL"

    # ── Conflict flag (trend direction ≠ crossover direction) ─────────────────
    cross_dir = "bullish" if bull_cross else ("bearish" if bear_cross else "none")
    trend_dir = result["layer1_trend"]

    # Conflict: trend is set but crossover disagrees
    if (trend_dir == "bullish" and cross_dir == "bearish") or \
       (trend_dir == "bearish" and cross_dir == "bullish"):
        result["blocked_reason"] = "conflict"

    return result
