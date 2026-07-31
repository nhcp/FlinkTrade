"""
Multi-Timeframe EMA Alignment -- 1H.

Signal: Three EMA layers must all agree in direction.
  Layer 1 (1h equivalent):  close > EMA(fast_ema)  -- short-term momentum.
  Layer 2 (slow 1h):        EMA(fast_ema) > EMA(slow_ema)  -- medium trend.
  Layer 3 (HTF equivalent): close > EMA(slow_ema × htf_mult)  -- macro trend.

  Long:  all three bullish simultaneously.
  Short: all three bearish simultaneously.

This uses only 1h OHLCV data; the "higher timeframe" is approximated by
multiplying the slow EMA span by htf_mult (e.g. slow_ema=100, htf_mult=6
→ EMA(600) ≈ a 25-day EMA).  The three-layer filter allows entry only when
short, medium, and macro trends are aligned.

Structural distinction from killed experiments:
  trend_200sma_v1 (killed): single 200-day SMA on 1d bars; no multi-layer
  alignment, no intraday resolution.  mtf_alignment uses three EMA layers
  on 1h bars with parameterised spans -- different mechanism and timeframe.
  No multi-EMA alignment strategy was tested in any killed experiment.

Fixed time exit: 96 bars (4 days).

Known deviations: HTF alignment is an EMA approximation, not a true 4h/1d
resample; close-bar exits.
"""

import pandas as pd

PARAM_GRID = {
    "fast_ema": [9, 14, 21],          # short-term EMA span (1h bars)
    "slow_ema": [50, 100],            # medium-term EMA span
    "htf_mult": [4, 6],              # slow_ema × htf_mult = macro-scale EMA span
    "sl_mult":  [1.0, 1.5, 2.0, 3.0],
    "tp_mult":  [2.0, 3.0, 4.0],
}
# Grid size: 3 × 2 × 2 × 4 × 3 = 144 combos.
# Fixed time exit: _TIME_EXIT = 96 bars.

_TIME_EXIT = 96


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
    fast_span = int(params["fast_ema"])
    slow_span = int(params["slow_ema"])
    htf_span  = slow_span * int(params["htf_mult"])
    sl_mult   = float(params["sl_mult"])
    tp_mult   = float(params["tp_mult"])

    close    = df["close"]
    ema_fast = close.ewm(span=fast_span, adjust=False).mean()
    ema_slow = close.ewm(span=slow_span, adjust=False).mean()
    ema_htf  = close.ewm(span=htf_span,  adjust=False).mean()
    atr      = _atr(df).values

    closes   = close.values
    ef       = ema_fast.values
    es       = ema_slow.values
    eh       = ema_htf.values
    n        = len(df)
    pos      = [0] * n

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

        efv  = float(ef[i])
        esv  = float(es[i])
        ehv  = float(eh[i])
        atrv = float(atr[i])

        if any(pd.isna(x) for x in (efv, esv, ehv, atrv)) or atrv <= 0.0:
            continue

        raw = 0
        if c > efv > esv and c > ehv:    # all three bullish
            raw = 1
        elif c < efv < esv and c < ehv:  # all three bearish
            raw = -1

        if raw != 0:
            side = raw
            entry_bar = i
            sl = c - side * sl_mult * atrv
            tp = c + side * tp_mult * atrv
            pos[i] = side

    return pd.Series(pos, index=df.index, dtype=int)
