"""
Statistical Z-Score Reversion -- 1H.

Signal: Rolling z-score of bar-to-bar returns.  Enter counter-trend when the
z-score exceeds a threshold, expecting the extreme move to partially revert.

  z = (r_t - rolling_mean(r, window)) / rolling_std(r, window)

  Long:  z < -z_entry  (extreme negative return → expect upward reversion).
  Short: z > +z_entry  (extreme positive return → expect downward reversion).

Structural distinction from killed experiments:
  rsi_meanrev_1h_v1/v2/v3 (killed): RSI is a ratio of smoothed gains to
  smoothed losses (EWM, bounded 0-100).  The z-score is a standardised raw
  return over a rolling window (unbounded Gaussian assumption).  They respond
  differently to sustained trends vs. single extreme bars: RSI accumulates
  repeated small moves; the z-score reacts sharply to a single outlier bar
  and fades quickly if returns normalise.  No z-score-based strategy was
  tested in any killed experiment.

Fixed time exit: 48 bars (2 days).

Known deviations: close-bar exits; z-score assumes stationarity (returns do
not have constant variance in crypto).
"""

import pandas as pd

PARAM_GRID = {
    "window":  [20, 40, 60, 100],          # rolling window for z-score
    "z_entry": [1.5, 2.0, 2.5, 3.0],      # entry threshold (|z| > z_entry)
    "sl_mult": [1.0, 1.5, 2.0],           # × ATR(14)
    "tp_mult": [2.0, 3.0, 4.0],           # × ATR(14)
}
# Grid size: 4 × 4 × 3 × 3 = 144 combos.
# Fixed time exit: _TIME_EXIT = 48 bars.

_TIME_EXIT = 48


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
    window  = int(params["window"])
    z_entry = float(params["z_entry"])
    sl_mult = float(params["sl_mult"])
    tp_mult = float(params["tp_mult"])

    rets     = df["close"].pct_change()
    roll_mu  = rets.rolling(window).mean()
    roll_std = rets.rolling(window).std()
    z        = (rets - roll_mu) / roll_std.replace(0.0, float("nan"))

    atr    = _atr(df).values
    closes = df["close"].values
    z_v    = z.values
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

        zv   = float(z_v[i])
        atrv = float(atr[i])

        if pd.isna(zv) or pd.isna(atrv) or atrv <= 0.0:
            continue

        raw = 0
        if zv < -z_entry:
            raw = 1    # extreme negative return → expect reversion up
        elif zv > z_entry:
            raw = -1   # extreme positive return → expect reversion down

        if raw != 0:
            side = raw
            entry_bar = i
            sl = c - side * sl_mult * atrv
            tp = c + side * tp_mult * atrv
            pos[i] = side

    return pd.Series(pos, index=df.index, dtype=int)
