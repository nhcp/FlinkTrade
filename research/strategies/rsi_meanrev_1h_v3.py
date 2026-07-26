"""
BTC RSI Mean Reversion — 1H v3 (long-only amputation of v2).

Change from v2: short side completely removed.
Diagnosis: in v2 (rsi_meanrev_1h_v2), -88.8% total return on BTCUSDT with
502 switches.  The short entries (RSI>70, ADX<25) systematically lose during
BTC uptrend phases where ADX stays below 25 for extended periods despite price
rising steadily — the ranging-market filter selects exactly the slow bull moves
that punish shorts.  Removing shorts eliminates that structural bleed.

Ported from: app/strategy_lab.py (long-entry side only)
  Signal:         line 2460-2462   (RSI < 30 branch of _sig_btc_rsi_mean_rev)
  SL/TP config:   lines 87-101     (SL_TP_BY_TYPE['mean_rev_1h'] = (1.5, 3.0))
  SL floor:       line 141         (SL_FLOOR_PCT = 0.0008)
  Open position:  lines 1409-1432  (_open_position — BUY, SL/TP placement)
  Exit checks:    lines 1739-1748  (SL/TP) + lines 1651-1653 (time limit)

Live rule (long side only):
  Indicators: RSI(14), ADX(14), ATR(14) on 1H OHLCV.
  Entry gate: ADX(14) < 25 (ranging market only).
  BUY entry:  RSI(14) < 30 (oversold mean-reversion long).
  SL: 1.5 × ATR(14) below entry; floor at 0.08% of entry price.
  TP: 3.0 × ATR(14) above entry.
  Exit: first bar close that breaches SL or TP, or after 24 bars (24h).

Indicator smoothing: RSI/ADX/ATR — Wilder's EWM ewm(alpha=1/14, adjust=False).

Known deviations from live (same as v2):
1. Close-bar stops — optimistic on stops (first bar close beyond level, not
   intra-bar).
2. $40 hard stop omitted.
3. ATR fallback to 1.5%/3.0% not needed — full history always has ATR after
   bar 14; earlier bars produce NaN and are skipped.
4. EMA9/EMA21 regime filter not needed here — SELL side removed entirely.
"""

import pandas as pd

_SL_MULT      = 1.5
_TP_MULT      = 3.0
_TIME_LIMIT   = 24      # bars; 24h time stop
_SL_FLOOR_PCT = 0.0008


def _rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    alpha = 1.0 / period
    avg_gain = delta.clip(lower=0).ewm(alpha=alpha, adjust=False).mean()
    avg_loss = (-delta).clip(lower=0).ewm(alpha=alpha, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0.0, float("nan"))
    return 100.0 - (100.0 / (1.0 + rs))


def _adx(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    prev_close = close.shift(1)
    tr = pd.concat(
        [(high - low), (high - prev_close).abs(), (low - prev_close).abs()],
        axis=1,
    ).max(axis=1)
    up_move  = high - high.shift(1)
    dn_move  = low.shift(1) - low
    plus_dm  = ((up_move > dn_move) & (up_move > 0)).astype(float) * up_move
    minus_dm = ((dn_move > up_move) & (dn_move > 0)).astype(float) * dn_move
    alpha    = 1.0 / period
    atr      = tr.ewm(alpha=alpha, adjust=False).mean()
    plus_di  = 100.0 * plus_dm.ewm(alpha=alpha, adjust=False).mean() / atr
    minus_di = 100.0 * minus_dm.ewm(alpha=alpha, adjust=False).mean() / atr
    di_sum   = plus_di + minus_di
    dx       = (100.0 * (plus_di - minus_di).abs() / di_sum).where(di_sum > 0)
    return dx.ewm(alpha=alpha, adjust=False).mean()


def _atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    prev_close = close.shift(1)
    tr = pd.concat(
        [(high - low), (high - prev_close).abs(), (low - prev_close).abs()],
        axis=1,
    ).max(axis=1)
    return tr.ewm(alpha=1.0 / period, adjust=False).mean()


def positions(df: pd.DataFrame) -> pd.Series:
    """
    Return target position for each bar: 1 (long) or 0 (flat).  No shorts.

    Long entry: ADX(14) < 25 AND RSI(14) < 30.
    Exit: SL (1.5×ATR below entry), TP (3.0×ATR above entry), or 24-bar time stop.
    """
    rsi    = _rsi(df["close"]).values
    adx    = _adx(df["high"], df["low"], df["close"]).values
    atr    = _atr(df["high"], df["low"], df["close"]).values
    closes = df["close"].values

    n   = len(df)
    pos = [0] * n

    side      = 0
    sl        = None
    tp        = None
    entry_bar = None

    for i in range(n):
        if side == 1:
            bars_held = i - entry_bar

            if bars_held >= _TIME_LIMIT:
                side = 0; sl = tp = entry_bar = None
            else:
                c   = closes[i]
                hit = c <= sl or c >= tp
                if hit:
                    side = 0; sl = tp = entry_bar = None
                else:
                    pos[i] = 1
                    continue

        # Flat — check for long entry.
        r    = rsi[i]
        a    = adx[i]
        atrv = atr[i]

        if pd.isna(r) or pd.isna(a) or pd.isna(atrv):
            continue

        if a >= 25.0:
            continue

        if r < 30.0:
            c0       = closes[i]
            sl_dist  = max(_SL_MULT * float(atrv), c0 * _SL_FLOOR_PCT)
            side     = 1
            entry_bar = i
            sl       = c0 - sl_dist
            tp       = c0 + _TP_MULT * float(atrv)
            pos[i]   = 1

    return pd.Series(pos, index=df.index, dtype=int)
