"""
Family 4 — Volume / order-flow trigger.

Direction rule (explicit, mechanical, logged per variant):
  Volume spike gate: bar volume > spike_mult * rolling vol_ma_period-bar
  average volume, identical threshold both sides.
  Direction comes from the spike bar's own color:
    spike bar closes green (close > open) -> LONG
    spike bar closes red   (close < open) -> SHORT
  A spike bar that closes flat (close == open) trades neither side.

Exit: ATR stop-loss / take-profit, or a fixed time exit, whichever first.
Single-unit position only — no averaging in, no pyramiding.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _indicators import atr  # noqa: E402

DIRECTION_RULE = (
    "Long only on a volume-spike bar (volume > spike_mult x rolling average) "
    "that closes green. Short only on a volume-spike bar that closes red. "
    "Identical spike threshold both sides."
)

PARAM_GRID = {
    "vol_ma_period": [20, 50, 100],
    "spike_mult": [2.0, 2.5, 3.0],
    "sl_mult": [1.5, 2.0, 3.0],
    "tp_mult": [2.0, 3.0, 4.0],
    "time_exit_bars": [24, 72],
}


def positions(df: pd.DataFrame, **params) -> pd.Series:
    vol_ma_period = int(params["vol_ma_period"])
    spike_mult = float(params["spike_mult"])
    sl_mult = float(params["sl_mult"])
    tp_mult = float(params["tp_mult"])
    time_exit = int(params["time_exit_bars"])

    vol_ma = df["volume"].rolling(vol_ma_period).mean().values
    volume = df["volume"].values
    opens = df["open"].values
    closes = df["close"].values
    atrv = atr(df).values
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

        v, vma, a = volume[i], vol_ma[i], atrv[i]
        if pd.isna(vma) or pd.isna(a) or a <= 0.0 or v <= spike_mult * vma:
            continue

        raw = 0
        if c > opens[i]:
            raw = 1
        elif c < opens[i]:
            raw = -1

        if raw != 0:
            side = raw
            entry_bar = i
            sl = c - side * sl_mult * a
            tp = c + side * tp_mult * a
            pos[i] = side

    return pd.Series(pos, index=df.index, dtype=int)
