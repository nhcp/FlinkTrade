"""
Family 2 — ATR volatility (expansion) filter.

Direction rule (explicit, mechanical, logged per variant):
  Volatility gate: ATR% must be expanding, ATR% > expansion_mult * its own
  rolling mean, checked identically regardless of direction.
  Direction comes from a Donchian-style channel breakout, gated by that
  SAME volatility filter on both sides:
    close breaks above the prior channel_period-bar high -> LONG
    close breaks below the prior channel_period-bar low  -> SHORT
  No trade when the volatility gate fails, on either side.

Exit: ATR stop-loss / take-profit, or a fixed time exit, whichever first.
Single-unit position only — no averaging in, no pyramiding.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _indicators import atr, atr_pct  # noqa: E402

DIRECTION_RULE = (
    "Long only on a channel_period-bar-high breakout while ATR% is expanding "
    "(> expansion_mult x its own rolling mean). Short only on the mirrored "
    "channel_period-bar-low breakdown under the identical volatility gate."
)

PARAM_GRID = {
    "channel_period": [20, 55, 100],
    "atr_period": [14],
    "vol_ma_period": [50, 100],
    "expansion_mult": [1.1, 1.3, 1.5],
    "sl_mult": [1.5, 2.0, 3.0],
    "tp_mult": [2.0, 3.0, 4.0],
    "time_exit_bars": [72, 168],
}


def positions(df: pd.DataFrame, **params) -> pd.Series:
    channel_period = int(params["channel_period"])
    atr_period = int(params["atr_period"])
    vol_ma_period = int(params["vol_ma_period"])
    expansion_mult = float(params["expansion_mult"])
    sl_mult = float(params["sl_mult"])
    tp_mult = float(params["tp_mult"])
    time_exit = int(params["time_exit_bars"])

    a_pct = atr_pct(df, atr_period)
    a_ma = a_pct.rolling(vol_ma_period).mean()
    expanding = (a_pct > expansion_mult * a_ma).values

    roll_high = df["high"].rolling(channel_period).max().shift(1).values
    roll_low = df["low"].rolling(channel_period).min().shift(1).values
    atrv = atr(df, atr_period).values
    closes = df["close"].values
    n = len(df)
    pos = [0] * n

    side = sl = tp = entry_bar = None

    for i in range(n):
        c = closes[i]

        if side is not None:
            if (i - entry_bar) >= time_exit:
                side = sl = tp = entry_bar = None
            elif (side == 1 and (c <= sl or c >= tp)) or (side == -1 and (c >= sl or c <= tp)):
                side = sl = tp = entry_bar = None
            else:
                pos[i] = side
                continue

        hi, lo, a = roll_high[i], roll_low[i], atrv[i]
        if pd.isna(hi) or pd.isna(lo) or pd.isna(a) or a <= 0.0 or not expanding[i]:
            continue

        raw = 0
        if c > hi:
            raw = 1
        elif c < lo:
            raw = -1

        if raw != 0:
            side = raw
            entry_bar = i
            sl = c - side * sl_mult * a
            tp = c + side * tp_mult * a
            pos[i] = side

    return pd.Series(pos, index=df.index, dtype=int)
