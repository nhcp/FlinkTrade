"""
Trend Pullback -- 1H.

Signal: EMA trend direction combined with an RSI pullback into the trend.
  Uptrend   (close > EMA): long  when RSI(14) < rsi_pullback_lo.
  Downtrend (close < EMA): short when RSI(14) > (100 - rsi_pullback_lo).

RSI is used here as a WITHIN-TREND pullback indicator -- the entry fires
when RSI dips into the 38-50 zone during an established uptrend, expecting
the trend to resume after the pullback.  This is structurally distinct from
the killed rsi_meanrev experiments:
  rsi_meanrev_1h_v1/v2/v3 (all killed): RSI<30 or RSI>70, expecting mean
  reversion against the trend regardless of the prevailing direction.  Those
  signal RSI extremes as reversals; this signals RSI mid-range as continuations.

No EMA-filter + RSI-pullback configuration was tested in any killed experiment.

Fixed time exit: 72 bars (3 days at 1h resolution).

Known deviations from live: close-bar SL/TP, RSI 14-period fixed.
"""

import pandas as pd

PARAM_GRID = {
    "ema_period":      [20, 50, 100],         # trend filter EMA span
    "rsi_pullback_lo": [38, 42, 46, 50],      # long when RSI < this in uptrend
    "sl_mult":         [1.0, 1.5, 2.0, 3.0],  # × ATR(14)
    "tp_mult":         [2.0, 3.0, 4.0, 5.0],  # × ATR(14)
}
# Grid size: 3 × 4 × 4 × 4 = 192 combos.
# Fixed time exit: TIME_EXIT = 72 bars.

TIME_EXIT = 72
_TIME_EXIT = TIME_EXIT  # backward-compat alias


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
    ema_period = int(params["ema_period"])
    rsi_lo     = float(params["rsi_pullback_lo"])
    sl_mult    = float(params["sl_mult"])
    tp_mult    = float(params["tp_mult"])

    ema    = df["close"].ewm(span=ema_period, adjust=False).mean()
    rsi    = _rsi(df["close"])
    atr    = _atr(df).values
    ema_v  = ema.values
    rsi_v  = rsi.values
    closes = df["close"].values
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

        r    = float(rsi_v[i])
        e    = float(ema_v[i])
        atrv = float(atr[i])

        if pd.isna(r) or pd.isna(e) or pd.isna(atrv) or atrv <= 0.0:
            continue

        raw = 0
        if c > e and r < rsi_lo:              # uptrend + pullback
            raw = 1
        elif c < e and r > (100.0 - rsi_lo):  # downtrend + bounce
            raw = -1

        if raw != 0:
            side = raw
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
    ema_period = int(params["ema_period"])
    rsi_lo     = float(params["rsi_pullback_lo"])
    ema = df["close"].ewm(span=ema_period, adjust=False).mean()
    rsi = _rsi(df["close"])
    sig = pd.Series(0, index=df.index, dtype=int)
    sig[(df["close"] > ema) & (rsi < rsi_lo)]                =  1
    sig[(df["close"] < ema) & (rsi > (100.0 - rsi_lo))]     = -1
    return sig
