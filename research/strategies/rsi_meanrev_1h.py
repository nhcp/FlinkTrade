"""
BTC RSI Mean Reversion — 1H (Strategy Lab S6).

Ported from: app/strategy_lab.py lines 2452-2476 (_sig_btc_rsi_mean_rev)

Live rule (exact):
  - Compute RSI(14) and ADX(14) on 1H closes/OHLCV.
  - Gate:   ADX < 25 (ranging market only; HOLD if trending).
  - Entry:  BUY  when RSI < 30  (oversold mean-reversion long).
            SELL when RSI > 70  (overbought mean-reversion short).
  - Otherwise: HOLD (position = 0).

Both RSI and ADX use Wilder's smoothing: ewm(alpha=1/14, adjust=False),
matching pandas_ta's rsi() and adx() functions used in the live code.

Deviations from the live implementation:
1. Exit rule differs.  Live positions exit via SL/TP (set at open, not
   signal-based).  The harness has no trade manager, so this port holds
   the position for every bar the entry condition is still true and exits
   the moment it becomes false.  Live trades may close mid-condition when
   SL/TP is hit; harness trades close later (or earlier on strong moves).
2. Indicator initialisation.  Live fetches only 30 bars per tick so the
   EWM warm-up runs over a short window.  The harness feeds full history,
   giving a fully warmed indicator throughout.  Values will converge
   within ~50 bars but may differ slightly at the very start of live
   trading when the bot had just started.
3. No dependency on app.fetcher / pandas_ta — RSI and ADX are implemented
   inline using pandas ewm to stay within stdlib+pandas only.
"""

import pandas as pd


# ---------------------------------------------------------------------------
# Indicator helpers — Wilder's smoothing to match pandas_ta
# ---------------------------------------------------------------------------

def _rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gains = delta.clip(lower=0)
    losses = (-delta).clip(lower=0)
    alpha = 1.0 / period
    avg_gain = gains.ewm(alpha=alpha, adjust=False).mean()
    avg_loss = losses.ewm(alpha=alpha, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0.0, float("nan"))
    return 100.0 - (100.0 / (1.0 + rs))


def _adx(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    prev_close = close.shift(1)
    prev_high = high.shift(1)
    prev_low = low.shift(1)

    tr = pd.concat(
        [(high - low), (high - prev_close).abs(), (low - prev_close).abs()],
        axis=1,
    ).max(axis=1)

    up_move = high - prev_high
    dn_move = prev_low - low

    plus_dm = ((up_move > dn_move) & (up_move > 0)).astype(float) * up_move
    minus_dm = ((dn_move > up_move) & (dn_move > 0)).astype(float) * dn_move

    alpha = 1.0 / period
    atr = tr.ewm(alpha=alpha, adjust=False).mean()
    plus_di = 100.0 * plus_dm.ewm(alpha=alpha, adjust=False).mean() / atr
    minus_di = 100.0 * minus_dm.ewm(alpha=alpha, adjust=False).mean() / atr

    di_sum = plus_di + minus_di
    dx = (100.0 * (plus_di - minus_di).abs() / di_sum).where(di_sum > 0)
    return dx.ewm(alpha=alpha, adjust=False).mean()


# ---------------------------------------------------------------------------
# Strategy interface
# ---------------------------------------------------------------------------

def positions(df: pd.DataFrame) -> pd.Series:
    """
    Return target position for each bar: 1 (long), -1 (short), 0 (flat).

    Signal fires only when ADX(14) < 25 (ranging regime).
    Long  when RSI(14) < 30  (oversold reversion).
    Short when RSI(14) > 70  (overbought reversion).
    """
    rsi = _rsi(df["close"])
    adx = _adx(df["high"], df["low"], df["close"])

    ranging = adx < 25.0
    pos = pd.Series(0, index=df.index, dtype=int)
    pos[ranging & (rsi < 30.0)] = 1
    pos[ranging & (rsi > 70.0)] = -1
    return pos
