"""
Time-of-Day Patterns -- 1H.

Signal: Enter at a specific UTC hour when recent momentum confirms direction.
  At every bar where df.index.hour == entry_hour:
    Long  when momentum(momentum_bars) > 0 and currently flat.
    Short when momentum(momentum_bars) < 0 and currently flat.
  Momentum = pct_change(momentum_bars) on the close.

Rationale: crypto markets have recurring intraday liquidity patterns around
major session opens (Asia 00:00 UTC, European overlap 07:00-09:00 UTC,
US opens 13:00-15:00 UTC).  This family tests whether entering with
momentum at specific hours captures session-driven moves.

Structural distinction from killed experiments:
  No killed experiment uses a time-of-day entry filter.  This is the only
  family in the sweep set with a temporal entry gate.

Fixed time exit: 24 bars (1 day) -- prevents a session entry from drifting
into the following session without a decision.

Known deviations: close-bar exits; entry assumed at bar close of entry_hour
bar; no slippage model for the session open gap.
"""

import pandas as pd

PARAM_GRID = {
    "entry_hour":    [0, 2, 7, 9, 13, 15],   # UTC hour to check for entry
    "momentum_bars": [3, 5, 8, 12],           # bars of lookback for direction
    "sl_mult":       [1.0, 1.5, 2.0, 3.0],   # × ATR(14)
    "tp_mult":       [2.0, 3.0, 4.0],        # × ATR(14)
}
# Grid size: 6 × 4 × 4 × 3 = 288 combos.
# Fixed time exit: _TIME_EXIT = 24 bars.

_TIME_EXIT = 24


def _atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    prev = df["close"].shift(1)
    tr = pd.concat(
        [(df["high"] - df["low"]),
         (df["high"] - prev).abs(),
         (df["low"]  - prev).abs()],
        axis=1,
    ).max(axis=1)
    return tr.ewm(alpha=1.0 / period, adjust=False).mean()


def positions(df: pd.DataFrame, **params) -> pd.Series:
    entry_hour    = int(params["entry_hour"])
    mom_bars      = int(params["momentum_bars"])
    sl_mult       = float(params["sl_mult"])
    tp_mult       = float(params["tp_mult"])

    mom  = df["close"].pct_change(mom_bars)
    atr  = _atr(df).values
    hrs  = df.index.hour   # UTC hour per bar

    closes = df["close"].values
    mom_v  = mom.values
    n      = len(df)
    pos    = [0] * n

    side = 0
    sl = tp = entry_bar = None

    for i in range(n):
        c = closes[i]

        if side != 0:
            if (i - entry_bar) >= _TIME_EXIT:
                side = 0; sl = tp = entry_bar = None
            elif (side == 1 and (c <= sl or c >= tp)) or \
                 (side == -1 and (c >= sl or c <= tp)):
                side = 0; sl = tp = entry_bar = None
            else:
                pos[i] = side
                continue

        if hrs[i] != entry_hour:
            continue

        mv   = float(mom_v[i])
        atrv = float(atr[i])

        if pd.isna(mv) or pd.isna(atrv) or atrv <= 0.0:
            continue

        raw = 0
        if mv > 0.0:
            raw = 1
        elif mv < 0.0:
            raw = -1

        if raw != 0:
            side = raw
            entry_bar = i
            sl = c - side * sl_mult * atrv
            tp = c + side * tp_mult * atrv
            pos[i] = side

    return pd.Series(pos, index=df.index, dtype=int)
