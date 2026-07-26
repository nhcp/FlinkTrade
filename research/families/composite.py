"""
Composite Signal -- 1H.

Signal: Equal-weighted composite of three normalised indicators.
  1. RSI component:  (RSI(rsi_period) - 50) / 50       → range ≈ [-1, +1]
  2. Momentum comp:  pct_change(mom_period) normalised  → clipped to [-1, +1]
     via rolling z-score, then divided by 3 to keep within ±1.
  3. BB position:    (close - BB_mid) / (BB_width / 2)  → clipped to [-1, +1]
     where BB_width = upper - lower on BB(bb_period, std=2.0).

  composite = (rsi_comp + mom_comp + bb_comp) / 3

  Long:  composite > +threshold.
  Short: composite < -threshold.

All three components must agree enough to push the composite past the
threshold.  This guards against noise in any single indicator.

Structural distinction from killed experiments:
  rsi_meanrev_1h_v1/v2/v3 (killed): RSI alone triggers entry.  composite
  requires RSI, momentum, AND Bollinger Band position to jointly exceed a
  normalised threshold -- no single indicator dominates.  No composite signal
  strategy was tested in any killed experiment.

Fixed time exit: 72 bars (3 days).

Known deviations: equal weights fixed (not optimised); close-bar exits;
RSI/BB use fixed std=2.0 for BB.
"""

import pandas as pd

PARAM_GRID = {
    "rsi_period": [14, 21],              # RSI window
    "mom_period": [12, 24],              # momentum lookback (pct_change)
    "bb_period":  [20, 40],             # Bollinger Band rolling window
    "threshold":  [0.3, 0.4, 0.5, 0.6], # composite entry threshold
    "sl_mult":    [1.0, 1.5, 2.0],      # × ATR(14)
    "tp_mult":    [2.0, 3.0, 4.0],      # × ATR(14)
}
# Grid size: 2 × 2 × 2 × 4 × 3 × 3 = 288 combos.
# Fixed time exit: _TIME_EXIT = 72 bars.

_TIME_EXIT = 72
_BB_STD    = 2.0   # fixed BB width -- only the bb_period is optimised


def _rsi(close: pd.Series, period: int) -> pd.Series:
    delta = close.diff()
    alpha = 1.0 / period
    gain = delta.clip(lower=0).ewm(alpha=alpha, adjust=False).mean()
    loss = (-delta).clip(lower=0).ewm(alpha=alpha, adjust=False).mean()
    rs = gain / loss.replace(0.0, float("nan"))
    return 100.0 - 100.0 / (1.0 + rs)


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
    rsi_period = int(params["rsi_period"])
    mom_period = int(params["mom_period"])
    bb_period  = int(params["bb_period"])
    threshold  = float(params["threshold"])
    sl_mult    = float(params["sl_mult"])
    tp_mult    = float(params["tp_mult"])

    close = df["close"]

    # RSI component: normalised to [-1, +1].
    rsi     = _rsi(close, rsi_period)
    rsi_c   = (rsi - 50.0) / 50.0

    # Momentum component: z-score of returns, clipped and rescaled to [-1, +1].
    mom     = close.pct_change(mom_period)
    mom_mu  = mom.rolling(bb_period * 2).mean()
    mom_std = mom.rolling(bb_period * 2).std().replace(0.0, float("nan"))
    mom_c   = ((mom - mom_mu) / mom_std).clip(-3.0, 3.0) / 3.0

    # BB position component: how far close is from BB midline, clipped [-1, +1].
    bb_mid  = close.rolling(bb_period).mean()
    bb_std  = close.rolling(bb_period).std()
    bb_half = (_BB_STD * bb_std).replace(0.0, float("nan"))
    bb_c    = ((close - bb_mid) / bb_half).clip(-1.0, 1.0)

    composite = (rsi_c + mom_c + bb_c) / 3.0

    raw = pd.Series(0, index=df.index, dtype=int)
    raw[composite > threshold]  =  1
    raw[composite < -threshold] = -1
    # Propagate NaN from any component → flat.
    na_mask = rsi_c.isna() | mom_c.isna() | bb_c.isna()
    raw[na_mask] = 0

    atr    = _atr(df).values
    closes = close.values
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
