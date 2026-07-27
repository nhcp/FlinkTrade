"""
Dual-Horizon Momentum -- 1H.

Signal: Both a short-horizon and a long-horizon return must agree in direction.
  short_mom = pct_change(short_period)   -- short-term momentum.
  long_mom  = pct_change(long_period)    -- medium-term momentum.

  Long:  short_mom > 0 AND long_mom > 0  (both horizons bullish).
  Short: short_mom < 0 AND long_mom < 0  (both horizons bearish).
  Flat:  horizons disagree.

Requiring dual-horizon alignment filters single-bar noise while confirming
the move is sustained.  Entry only when both time scales agree.

Structural distinction from killed experiments:
  No dual-momentum strategy was tested in any killed experiment.
  trend_200sma_v1 (killed) uses a long-horizon SMA for trend direction, not
  a momentum alignment scheme.  mtf_alignment (in this family set) uses EMA
  cross-overs; dual_momentum uses raw pct_change momentum -- different
  signal construction with no smoothing or crossover logic.

Fixed time exit: 72 bars (3 days).

Known deviations: pct_change(N) uses the close N bars back with no smoothing;
close-bar exits.
"""

import pandas as pd

PARAM_GRID = {
    "short_period": [3, 6, 12],             # bars for short-horizon momentum
    "long_period":  [24, 48, 72, 96],       # bars for long-horizon momentum
    "sl_mult":      [1.0, 1.5, 2.0, 3.0],  # × ATR(14)
    "tp_mult":      [2.0, 3.0, 4.0, 5.0],  # × ATR(14)
}
# Grid size: 3 × 4 × 4 × 4 = 192 combos.
# Fixed time exit: TIME_EXIT = 72 bars.

TIME_EXIT = 72
_TIME_EXIT = TIME_EXIT  # backward-compat alias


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
    short_p = int(params["short_period"])
    long_p  = int(params["long_period"])
    sl_mult = float(params["sl_mult"])
    tp_mult = float(params["tp_mult"])

    short_mom = df["close"].pct_change(short_p)
    long_mom  = df["close"].pct_change(long_p)

    # Vectorised raw signal (applied via state machine for SL/TP).
    raw = pd.Series(0, index=df.index, dtype=int)
    long_cond  = (short_mom > 0) & (long_mom > 0)
    short_cond = (short_mom < 0) & (long_mom < 0)
    raw[long_cond]  =  1
    raw[short_cond] = -1

    atr    = _atr(df).values
    closes = df["close"].values
    raw_v  = raw.values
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

        rv   = int(raw_v[i])
        atrv = float(atr[i])

        if rv == 0 or pd.isna(atrv) or atrv <= 0.0:
            continue

        side = rv
        entry_bar = i
        sl = c - side * sl_mult * atrv
        tp = c + side * tp_mult * atrv
        pos[i] = side

    return pd.Series(pos, index=df.index, dtype=int)


def signals(df: pd.DataFrame, **params) -> pd.Series:
    """
    Raw entry signal at each bar, independent of trade state.
    Used by the maker-fill simulation in sweep.py.
    Returns +1 (long), -1 (short), 0 (no signal).
    """
    short_p = int(params["short_period"])
    long_p  = int(params["long_period"])
    short_mom = df["close"].pct_change(short_p)
    long_mom  = df["close"].pct_change(long_p)
    sig = pd.Series(0, index=df.index, dtype=int)
    sig[(short_mom > 0) & (long_mom > 0)]  =  1
    sig[(short_mom < 0) & (long_mom < 0)]  = -1
    return sig
