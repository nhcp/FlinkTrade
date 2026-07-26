"""
Momentum Breakout -- 1H.

Signal: N-bar Donchian channel breakout.
  Long:  close > rolling_max(close, breakout_period) from previous bars.
  Short: close < rolling_min(close, breakout_period) from previous bars.

Exits: ATR-based SL/TP + time stop (all three in PARAM_GRID).

Structural distinction from killed experiments:
  trend_200sma_v1 (killed): single 200-day SMA on 1d bars; no channel, no ATR
  exits, no intraday resolution.  This strategy uses an intraday Donchian
  breakout on 1h bars with parameterised SL/TP stops -- different signal type,
  timeframe, and exit mechanism.

Known deviations from an ideal live implementation:
  Close-bar SL/TP: the stop is triggered when the close of a bar breaches the
  level, not at intrabar price.  Optimistic on SL (real execution may be worse),
  conservative on TP (may not reach it intrabar).
"""

import pandas as pd

PARAM_GRID = {
    "breakout_period": [10, 15, 20, 30, 40],   # bars of prior high/low
    "sl_mult":         [1.0, 1.5, 2.0, 3.0],   # × ATR(14)
    "tp_mult":         [2.0, 3.0, 4.0, 5.0],   # × ATR(14)
    "time_exit_bars":  [24, 48, 96],            # max bars to hold (1h bars)
}
# Grid size: 5 × 4 × 4 × 3 = 240 combos.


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
    period         = int(params["breakout_period"])
    sl_mult        = float(params["sl_mult"])
    tp_mult        = float(params["tp_mult"])
    time_exit_bars = int(params["time_exit_bars"])

    # Prior N-bar high/low (shift prevents look-ahead into current bar).
    prior_high = df["close"].rolling(period).max().shift(1)
    prior_low  = df["close"].rolling(period).min().shift(1)
    atr        = _atr(df).values
    closes     = df["close"].values
    n          = len(df)
    pos        = [0] * n

    side = 0
    sl = tp = entry_bar = None

    for i in range(n):
        c = closes[i]

        if side != 0:
            if (i - entry_bar) >= time_exit_bars:
                side = 0; sl = tp = entry_bar = None
            elif (side == 1 and (c <= sl or c >= tp)) or \
                 (side == -1 and (c >= sl or c <= tp)):
                side = 0; sl = tp = entry_bar = None
            else:
                pos[i] = side
                continue

        ph = prior_high.iloc[i]
        pl = prior_low.iloc[i]
        atrv = float(atr[i])

        if pd.isna(ph) or pd.isna(pl) or pd.isna(atrv) or atrv <= 0.0:
            continue

        raw = 0
        if c > ph:
            raw = 1
        elif c < pl:
            raw = -1

        if raw != 0:
            side = raw
            entry_bar = i
            sl = c - side * sl_mult * atrv
            tp = c + side * tp_mult * atrv
            pos[i] = side

    return pd.Series(pos, index=df.index, dtype=int)
