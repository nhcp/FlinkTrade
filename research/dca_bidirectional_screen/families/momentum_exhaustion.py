"""
Family 3 — Momentum exhaustion (reversal).

Direction rule (explicit, mechanical, logged per variant):
  SHORT only when RSI > overbought_thresh AND rate-of-change has just
  turned down (roc[i] < roc[i-1], deceleration off the high).
  LONG  only when RSI < oversold_thresh  AND rate-of-change has just
  turned up   (roc[i] > roc[i-1], deceleration off the low).
  oversold_thresh = 100 - overbought_thresh, so both sides use a
  symmetric distance from the 50 midpoint — no asymmetric bar.

Exit: ATR stop-loss / take-profit, RSI reverting to the 50 midline, or a
fixed time exit — whichever first. Single-unit position only.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _indicators import rsi, atr, roc  # noqa: E402

DIRECTION_RULE = (
    "Short only when RSI>overbought_thresh AND ROC just turned down. "
    "Long only when RSI<(100-overbought_thresh) AND ROC just turned up. "
    "Symmetric thresholds around 50 for both sides."
)

PARAM_GRID = {
    "rsi_period": [14, 21],
    "overbought_thresh": [70, 75, 80],
    "roc_period": [5, 10, 14],
    "sl_mult": [1.5, 2.0],
    "tp_mult": [2.0, 3.0],
    "time_exit_bars": [48, 96],
}


def positions(df: pd.DataFrame, **params) -> pd.Series:
    rsi_period = int(params["rsi_period"])
    ob = float(params["overbought_thresh"])
    os_ = 100.0 - ob
    roc_period = int(params["roc_period"])
    sl_mult = float(params["sl_mult"])
    tp_mult = float(params["tp_mult"])
    time_exit = int(params["time_exit_bars"])

    r = rsi(df["close"], rsi_period).values
    m = roc(df["close"], roc_period).values
    atrv = atr(df).values
    closes = df["close"].values
    n = len(df)
    pos = [0] * n

    side = sl = tp = entry_bar = None

    for i in range(1, n):
        c = closes[i]

        if side is not None:
            exit_time = (i - entry_bar) >= time_exit
            exit_stop = (side == 1 and (c <= sl or c >= tp)) or (side == -1 and (c >= sl or c <= tp))
            exit_mid = (side == 1 and r[i] >= 50.0) or (side == -1 and r[i] <= 50.0) if pd.notna(r[i]) else False
            if exit_time or exit_stop or exit_mid:
                side = sl = tp = entry_bar = None
            else:
                pos[i] = side
                continue

        rv, mv, mv_prev, a = r[i], m[i], m[i - 1], atrv[i]
        if pd.isna(rv) or pd.isna(mv) or pd.isna(mv_prev) or pd.isna(a) or a <= 0.0:
            continue

        raw = 0
        if rv > ob and mv < mv_prev:
            raw = -1
        elif rv < os_ and mv > mv_prev:
            raw = 1

        if raw != 0:
            side = raw
            entry_bar = i
            sl = c - side * sl_mult * a
            tp = c + side * tp_mult * a
            pos[i] = side

    return pd.Series(pos, index=df.index, dtype=int)
