"""
Volume-Confirmed Breakout -- 1H.

Signal: Price breaks above/below a rolling N-bar high/low AND volume exceeds
  vol_mult × its rolling average on the same bar.

  Long:  close > rolling_max(close, lookback) AND volume > vol_mult × avg_vol.
  Short: close < rolling_min(close, lookback) AND volume > vol_mult × avg_vol.

Volume is used to filter false breakouts: a price breakout without elevated
volume is ignored.  This is structurally different from momentum_breakout (which
takes every Donchian signal regardless of volume).

Structural distinction from killed experiments:
  No killed experiment incorporates volume as an entry filter.
  momentum_breakout (in this family set, not killed) uses Donchian channels
  without volume; volume_confirm adds the volume spike condition.

Fixed time exit: 48 bars (2 days).
Volume average period fixed at vol_lookback = 2 × lookback.

Known deviations: volume is the raw OHLCV volume field (tick volume for Binance
perps); may differ from spot volume patterns.  Close-bar exits.
"""

import pandas as pd

PARAM_GRID = {
    "lookback": [10, 15, 20, 30],           # bars for rolling price high/low
    "vol_mult": [1.5, 2.0, 2.5, 3.0],      # volume spike threshold (× rolling avg)
    "sl_mult":  [1.0, 1.5, 2.0, 3.0],      # × ATR(14)
    "tp_mult":  [2.0, 3.0, 4.0],           # × ATR(14)
}
# Grid size: 4 × 4 × 4 × 3 = 192 combos.
# Fixed time exit: TIME_EXIT = 48 bars.
# Volume average period: 2 × lookback (computed inside positions).

TIME_EXIT = 48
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
    lookback = int(params["lookback"])
    vol_mult = float(params["vol_mult"])
    sl_mult  = float(params["sl_mult"])
    tp_mult  = float(params["tp_mult"])

    # Prior N-bar high/low (shift prevents look-ahead).
    prior_high = df["close"].rolling(lookback).max().shift(1)
    prior_low  = df["close"].rolling(lookback).min().shift(1)
    # Volume spike: compare current bar volume to its rolling average.
    vol_avg    = df["volume"].rolling(lookback * 2).mean()
    atr        = _atr(df).values

    closes  = df["close"].values
    vol_v   = df["volume"].values
    vol_a   = vol_avg.values
    ph_v    = prior_high.values
    pl_v    = prior_low.values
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

        ph   = float(ph_v[i])
        pl   = float(pl_v[i])
        va   = float(vol_a[i])
        vv   = float(vol_v[i])
        atrv = float(atr[i])

        if any(pd.isna(x) for x in (ph, pl, va, atrv)) or va <= 0.0 or atrv <= 0.0:
            continue

        vol_ok = vv >= vol_mult * va
        raw = 0
        if vol_ok and c > ph:
            raw = 1
        elif vol_ok and c < pl:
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
    lookback = int(params["lookback"])
    vol_mult = float(params["vol_mult"])
    prior_high = df["close"].rolling(lookback).max().shift(1)
    prior_low  = df["close"].rolling(lookback).min().shift(1)
    vol_avg    = df["volume"].rolling(lookback * 2).mean()
    vol_ok     = df["volume"] >= vol_mult * vol_avg
    sig = pd.Series(0, index=df.index, dtype=int)
    sig[vol_ok & (df["close"] > prior_high)]  =  1
    sig[vol_ok & (df["close"] < prior_low)]   = -1
    return sig
