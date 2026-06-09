# ─────────────────────────────────────────────
#  indicators.py  —  Price Action + RSI + Volume
#
#  Strategy:
#   PRIMARY  → Price Action (Support/Resistance breakouts,
#               candlestick patterns, market structure)
#   CONFIRM  → RSI (avoid buying when overbought)
#   CONFIRM  → Volume spike (fake breakouts have low volume)
# ─────────────────────────────────────────────

import pandas as pd
import numpy as np
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config


# ── RSI ──────────────────────────────────────
def calculate_rsi(df, period=config.RSI_PERIOD):
    delta  = df["close"].diff()
    gain   = delta.clip(lower=0)
    loss   = -delta.clip(upper=0)
    avg_gain = gain.ewm(com=period - 1, min_periods=period).mean()
    avg_loss = loss.ewm(com=period - 1, min_periods=period).mean()
    rs  = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    df["rsi"] = rsi
    return df


# ── Volume Spike ─────────────────────────────
def calculate_volume_signal(df):
    df["vol_ma"]    = df["volume"].rolling(config.VOLUME_MA_PERIOD).mean()
    df["vol_spike"] = df["volume"] > (df["vol_ma"] * config.VOLUME_SPIKE_MULT)
    return df


# ── Support & Resistance ──────────────────────
def find_support_resistance(df):
    """
    Find key price levels where price has reversed multiple times.
    These are the most important levels for price action trading.
    """
    highs  = df["high"].rolling(5, center=True).max()
    lows   = df["low"].rolling(5, center=True).min()

    resistance_levels = df["high"][df["high"] == highs].dropna().values
    support_levels    = df["low"][df["low"] == lows].dropna().values

    # Cluster nearby levels (within tolerance) into single zones
    def cluster_levels(levels, tolerance=config.SR_TOLERANCE):
        if len(levels) == 0:
            return []
        levels = sorted(set(levels))
        clusters = [[levels[0]]]
        for level in levels[1:]:
            if (level - clusters[-1][-1]) / clusters[-1][-1] < tolerance:
                clusters[-1].append(level)
            else:
                clusters.append([level])
        return [np.mean(c) for c in clusters]

    support    = cluster_levels(support_levels)
    resistance = cluster_levels(resistance_levels)

    current_price = df["close"].iloc[-1]

    # Nearest S/R to current price
    nearest_support    = max([s for s in support if s < current_price], default=None)
    nearest_resistance = min([r for r in resistance if r > current_price], default=None)

    return {
        "support":            support,
        "resistance":         resistance,
        "nearest_support":    nearest_support,
        "nearest_resistance": nearest_resistance,
    }


# ── Candlestick Patterns ──────────────────────
def detect_candle_patterns(df):
    """
    Detect key reversal patterns:
    - Hammer       → bullish reversal at bottom
    - Shooting Star → bearish reversal at top
    - Bullish Engulfing → strong buy signal
    - Bearish Engulfing → strong sell signal
    - Doji          → indecision, possible reversal
    """
    o = df["open"]
    h = df["high"]
    l = df["low"]
    c = df["close"]

    body     = abs(c - o)
    candle   = h - l
    upper_wick = h - c.where(c > o, o)
    lower_wick = l.where(c > o, o) - l   # wrong direction, fix:
    lower_wick = pd.Series(
        [min(row_o, row_c) - row_l for row_o, row_c, row_l in zip(o, c, l)],
        index=df.index
    )

    patterns = pd.Series("none", index=df.index)

    # Hammer: small body at top, long lower wick (2x body), tiny upper wick
    hammer = (
        (lower_wick > 2 * body) &
        (upper_wick < 0.3 * body) &
        (body > 0)
    )

    # Shooting Star: small body at bottom, long upper wick
    shooting_star = (
        (upper_wick > 2 * body) &
        (lower_wick < 0.3 * body) &
        (body > 0)
    )

    # Bullish Engulfing: green candle fully covers previous red candle
    bullish_engulfing = (
        (c > o) &                          # current is green
        (c.shift(1) < o.shift(1)) &        # previous was red
        (c > o.shift(1)) &                 # current close > prev open
        (o < c.shift(1))                   # current open < prev close
    )

    # Bearish Engulfing: red candle fully covers previous green candle
    bearish_engulfing = (
        (c < o) &
        (c.shift(1) > o.shift(1)) &
        (c < o.shift(1)) &
        (o > c.shift(1))
    )

    # Doji: open ≈ close (body < 10% of candle range)
    doji = (body < 0.1 * candle) & (candle > 0)

    patterns[hammer]            = "hammer"
    patterns[shooting_star]     = "shooting_star"
    patterns[bullish_engulfing] = "bullish_engulfing"
    patterns[bearish_engulfing] = "bearish_engulfing"
    patterns[doji]              = "doji"

    df["pattern"] = patterns
    return df


# ── Market Structure ──────────────────────────
def detect_market_structure(df):
    """
    Uptrend:   Higher Highs (HH) + Higher Lows (HL)  → bias = BUY
    Downtrend: Lower Highs (LH) + Lower Lows (LL)    → bias = SELL
    Sideways:  Mixed                                  → bias = NEUTRAL
    """
    recent = df.tail(30)
    highs  = recent["high"].values
    lows   = recent["low"].values

    hh = sum(highs[i] > highs[i-1] for i in range(1, len(highs)))
    ll = sum(lows[i]  < lows[i-1]  for i in range(1, len(lows)))
    hl = sum(lows[i]  > lows[i-1]  for i in range(1, len(lows)))
    lh = sum(highs[i] < highs[i-1] for i in range(1, len(highs)))

    if hh > lh and hl > ll:
        return "uptrend"
    elif lh > hh and ll > hl:
        return "downtrend"
    else:
        return "sideways"


# ── Breakout Detection ────────────────────────
def detect_breakout(df, sr_levels):
    """
    Breakout = price closes above resistance (BUY) or below support (SELL)
    Confirmed by volume spike.
    """
    current_close = df["close"].iloc[-1]
    prev_close    = df["close"].iloc[-2]
    vol_spike     = df["vol_spike"].iloc[-1]

    resistance = sr_levels["nearest_resistance"]
    support    = sr_levels["nearest_support"]

    bullish_breakout = (
        resistance is not None and
        prev_close < resistance and
        current_close > resistance * (1 + config.SR_TOLERANCE) and
        vol_spike
    )

    bearish_breakout = (
        support is not None and
        prev_close > support and
        current_close < support * (1 - config.SR_TOLERANCE) and
        vol_spike
    )

    return {
        "bullish_breakout": bullish_breakout,
        "bearish_breakout": bearish_breakout,
    }


# ── Run All Indicators ────────────────────────
def run_all(df):
    """Master function — runs everything and returns enriched DataFrame + summary."""
    df = calculate_rsi(df)
    df = calculate_volume_signal(df)
    df = detect_candle_patterns(df)

    sr_levels  = find_support_resistance(df)
    structure  = detect_market_structure(df)
    breakout   = detect_breakout(df, sr_levels)

    latest = {
        "rsi":                df["rsi"].iloc[-1],
        "vol_spike":          bool(df["vol_spike"].iloc[-1]),
        "pattern":            df["pattern"].iloc[-1],
        "market_structure":   structure,
        "bullish_breakout":   breakout["bullish_breakout"],
        "bearish_breakout":   breakout["bearish_breakout"],
        "nearest_support":    sr_levels["nearest_support"],
        "nearest_resistance": sr_levels["nearest_resistance"],
        "current_price":      df["close"].iloc[-1],
    }

    return df, latest
