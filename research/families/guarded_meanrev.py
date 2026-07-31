"""
Guarded Mean Reversion -- 1H (longer-period BB + RSI combo).

Signal: Bollinger Band extreme AND RSI confirmation required simultaneously.
  Long:  close < lower BB(bb_period, bb_std) AND RSI(14) < rsi_entry.
  Short: close > upper BB(bb_period, bb_std) AND RSI(14) > (100 - rsi_entry).

Two independent conditions must both fire before entry; either alone is
insufficient.  This is structurally distinct from the killed rsi_meanrev
experiments:
  rsi_meanrev_1h_v1/v2/v3 (killed): RSI alone triggered entry on 1h bars with
  bb_period-equivalent periods of 14-21 bars.  guarded_meanrev requires the
  price to also be at a Bollinger Band extreme (bb_period 60-120 bars = 2.5-5
  days of 1h data), adding a price-displacement guard that those experiments
  lacked.  The longer bb_period also produces far fewer entry signals.

No BB + RSI combo on 1h bars was tested in any killed experiment.

Fixed time exit: 48 bars (2 days), guarding against entries that fail to
revert within a trading day.

Known deviations: close-bar exits, RSI period fixed at 14.
"""

import pandas as pd

PARAM_GRID = {
    "bb_period":  [60, 80, 120],        # rolling window for BB (1h bars)
    "bb_std":     [1.5, 2.0, 2.5],     # standard deviations for band width
    "rsi_entry":  [30, 35, 40],         # long when RSI < this; short when RSI > (100 - this)
    "sl_mult":    [1.0, 1.5, 2.0],     # × ATR(14)
    "tp_mult":    [2.0, 3.0],           # × ATR(14)
}
# Grid size: 3 × 3 × 3 × 3 × 2 = 162 combos.
# Fixed time exit: _TIME_EXIT = 48 bars.

_TIME_EXIT = 48


def _rsi(close: pd.Series, period: int = 14) -> pd.Series:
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
    bb_period  = int(params["bb_period"])
    bb_std_n   = float(params["bb_std"])
    rsi_entry  = float(params["rsi_entry"])
    sl_mult    = float(params["sl_mult"])
    tp_mult    = float(params["tp_mult"])

    close      = df["close"]
    sma        = close.rolling(bb_period).mean()
    std        = close.rolling(bb_period).std()
    upper      = sma + bb_std_n * std
    lower      = sma - bb_std_n * std
    rsi        = _rsi(close)
    atr        = _atr(df).values

    closes  = close.values
    upper_v = upper.values
    lower_v = lower.values
    rsi_v   = rsi.values
    n       = len(df)
    pos     = [0] * n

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

        uv   = float(upper_v[i])
        lv   = float(lower_v[i])
        rv   = float(rsi_v[i])
        atrv = float(atr[i])

        if any(pd.isna(x) for x in (uv, lv, rv, atrv)) or atrv <= 0.0:
            continue

        raw = 0
        if c < lv and rv < rsi_entry:
            raw = 1
        elif c > uv and rv > (100.0 - rsi_entry):
            raw = -1

        if raw != 0:
            side = raw
            entry_bar = i
            sl = c - side * sl_mult * atrv
            tp = c + side * tp_mult * atrv
            pos[i] = side

    return pd.Series(pos, index=df.index, dtype=int)
