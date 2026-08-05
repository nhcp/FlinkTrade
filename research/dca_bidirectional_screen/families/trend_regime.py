"""
Family 1 — Trend / regime filter.

Direction rule (explicit, mechanical, logged per variant):
  Regime = uptrend when close > EMA(regime_period), downtrend when close < EMA(regime_period).
  Entry only on a fast/slow EMA cross THAT AGREES with the regime:
    uptrend   + fast EMA crosses above slow EMA  -> LONG
    downtrend + fast EMA crosses below slow EMA  -> SHORT
  A cross that disagrees with the regime (e.g. bullish cross during a
  downtrend) is not traded. Long and short use the identical regime+cross
  test, mirrored — no asymmetric confidence bar between sides.

Exit: ATR stop-loss / take-profit, or a fixed time exit, whichever first.
Single-unit position only — no averaging in, no pyramiding.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _indicators import ema, atr  # noqa: E402

DIRECTION_RULE = (
    "Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. "
    "Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. "
    "Identical test mirrored for both sides."
)

PARAM_GRID = {
    "regime_period": [100, 150, 200],
    "fast_period": [9, 12, 20],
    "slow_period": [21, 26, 50],
    "sl_mult": [1.5, 2.0, 3.0],
    "tp_mult": [3.0, 4.0, 5.0],
    "time_exit_bars": [72, 168],
}


def positions(df: pd.DataFrame, **params) -> pd.Series:
    regime_period = int(params["regime_period"])
    fast_period = int(params["fast_period"])
    slow_period = int(params["slow_period"])
    sl_mult = float(params["sl_mult"])
    tp_mult = float(params["tp_mult"])
    time_exit = int(params["time_exit_bars"])

    regime = ema(df["close"], regime_period).values
    fast = ema(df["close"], fast_period).values
    slow = ema(df["close"], slow_period).values
    atrv = atr(df).values
    closes = df["close"].values
    n = len(df)
    pos = [0] * n

    side = sl = tp = entry_bar = None
    prev_fast_above = None

    for i in range(n):
        c = closes[i]
        f, s, r, a = fast[i], slow[i], regime[i], atrv[i]

        if side is not None:
            if (i - entry_bar) >= time_exit:
                side = sl = tp = entry_bar = None
            elif (side == 1 and (c <= sl or c >= tp)) or (side == -1 and (c >= sl or c <= tp)):
                side = sl = tp = entry_bar = None
            else:
                pos[i] = side
                if pd.notna(f) and pd.notna(s):
                    prev_fast_above = f > s
                continue

        if pd.isna(f) or pd.isna(s) or pd.isna(r) or pd.isna(a) or a <= 0.0:
            continue

        fast_above = f > s
        if prev_fast_above is None:
            prev_fast_above = fast_above
            continue

        crossed_up = fast_above and not prev_fast_above
        crossed_dn = (not fast_above) and prev_fast_above
        prev_fast_above = fast_above

        raw = 0
        if crossed_up and c > r:
            raw = 1
        elif crossed_dn and c < r:
            raw = -1

        if raw != 0:
            side = raw
            entry_bar = i
            sl = c - side * sl_mult * a
            tp = c + side * tp_mult * a
            pos[i] = side

    return pd.Series(pos, index=df.index, dtype=int)
