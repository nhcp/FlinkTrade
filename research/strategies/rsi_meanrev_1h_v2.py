"""
BTC RSI Mean Reversion — 1H v2 (Strategy Lab S6, with SL/TP/time-stop).

Ported from: app/strategy_lab.py
  Signal:         lines 2452-2476  (_sig_btc_rsi_mean_rev)
  SL/TP config:   lines 87-101     (SL_TP_BY_TYPE['mean_rev_1h'] = (1.5, 3.0))
  SL floor:       line 141         (SL_FLOOR_PCT = 0.0008)
  Open position:  lines 1409-1432  (_open_position — BUY/SELL, SL/TP placement)
  Exit checks:    lines 1739-1748  (regular SL/TP) + lines 1651-1653 (time limit)
  Regime filter:  lines 3059-3065  (Fix 4 — block SELL when EMA9 > EMA21 on 1H)

Live rule (exact):
  Indicators: RSI(14), ADX(14), ATR(14) on 1H; EMA9/EMA21 on 1H close.
  Entry gate:  ADX(14) < 25 (ranging market only).
  BUY  entry: RSI(14) < 30 (oversold). Always allowed.
  SELL entry: RSI(14) > 70 (overbought). Blocked when EMA9 > EMA21 (Fix 4).
  SL:  1.5 × ATR(14) adverse; floor at 0.08% of entry price.
  TP:  3.0 × ATR(14) favourable.
  Exit: first bar close that breaches SL or TP, or after 24 bars (24h time limit).

Indicator smoothing:
  RSI/ADX/ATR — Wilder's EWM: ewm(alpha=1/14, adjust=False), matching pandas_ta.
  EMA9/21 regime — standard EMA: ewm(span=N, adjust=False), matching ta.ema().

Known deviations from live:
1. Close-bar stops (optimistic on stops).
   Live checks SL/TP every ~30 seconds against live price, catching intra-bar
   breaches.  This port exits at the FIRST BAR CLOSE beyond the level, so a
   bar that ticks through SL intra-bar then closes back above it is NOT stopped
   out here but would be live.  Results are slightly optimistic on stops
   (missed intra-bar triggers) and slightly pessimistic on TPs (only captured
   at bar close, not the intra-bar high).

2. Hard stop omitted.
   Live applies a $40 per-position hard stop (HARD_STOP_AMOUNT, line 188).
   At $1,000 notional this equals 4% of notional — it can trigger before the
   1.5×ATR SL when ATR/price > 2.67%.  Omitted here; affects only high-ATR
   bars and is a secondary safety rail in the live system.

3. ATR fallback.
   Live falls back to 1.5%/3.0% of price if ATR is unavailable.  The harness
   has full history, so ATR is always available after bar 14; bars before that
   produce NaN and are skipped (no positions).

4. Regime filter uses BTCUSDT spot EMA9/21.
   Live reads from _regime_cache computed on PI_XBTUSD (Kraken perp).  The
   harness computes EMA9/21 from the same BTCUSDT spot data, which tracks
   Kraken very closely but may diverge marginally at regime transitions.

5. The $40 hard stop and 15% notional hard stop are omitted (see deviation 2).
"""

import pandas as pd

_SL_MULT       = 1.5
_TP_MULT       = 3.0
_TIME_LIMIT    = 24    # bars; 24h on 1H data
_SL_FLOOR_PCT  = 0.0008


# ---------------------------------------------------------------------------
# Indicator helpers — Wilder's smoothing to match pandas_ta
# ---------------------------------------------------------------------------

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
    up_move = high - high.shift(1)
    dn_move = low.shift(1) - low
    plus_dm  = ((up_move > dn_move) & (up_move > 0)).astype(float) * up_move
    minus_dm = ((dn_move > up_move) & (dn_move > 0)).astype(float) * dn_move
    alpha = 1.0 / period
    atr     = tr.ewm(alpha=alpha, adjust=False).mean()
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


# ---------------------------------------------------------------------------
# Strategy interface
# ---------------------------------------------------------------------------

def positions(df: pd.DataFrame) -> pd.Series:
    """
    Return target position for each bar: 1 (long), -1 (short), 0 (flat).

    Simulates the live trade lifecycle: ATR-based SL/TP, 24-bar time limit,
    and the Fix 4 SELL block (EMA9 > EMA21 → no shorts).  All exits are
    evaluated on bar close (see deviation 1 in module docstring).
    """
    rsi   = _rsi(df["close"]).values
    adx   = _adx(df["high"], df["low"], df["close"]).values
    atr   = _atr(df["high"], df["low"], df["close"]).values
    # Standard EMA (span formula) to match ta.ema used in _update_market_regime
    ema9  = df["close"].ewm(span=9,  adjust=False).mean().values
    ema21 = df["close"].ewm(span=21, adjust=False).mean().values
    closes = df["close"].values

    n   = len(df)
    pos = [0] * n

    side       = 0      # 0 = flat, 1 = long, -1 = short
    sl         = None
    tp         = None
    entry_bar  = None

    for i in range(n):
        if side != 0:
            bars_held = i - entry_bar

            if bars_held >= _TIME_LIMIT:
                # 24-hour time stop: exit at this bar's close.
                side = 0; sl = tp = entry_bar = None
                # pos[i] stays 0; fall through to entry check.

            else:
                c = closes[i]
                hit = (
                    (side == 1  and (c <= sl or c >= tp)) or
                    (side == -1 and (c >= sl or c <= tp))
                )
                if hit:
                    side = 0; sl = tp = entry_bar = None
                    # pos[i] stays 0; fall through to entry check.
                else:
                    pos[i] = side
                    continue   # still in position, skip entry check

        # Flat — check for entry signal.
        r    = rsi[i];   a  = adx[i]
        atrv = atr[i];   e9 = ema9[i];  e21 = ema21[i]

        if pd.isna(r) or pd.isna(a) or pd.isna(atrv) or pd.isna(e9) or pd.isna(e21):
            continue

        if a >= 25.0:
            continue   # trending market; mean reversion invalid

        c0       = closes[i]
        sl_dist  = max(_SL_MULT * float(atrv), c0 * _SL_FLOOR_PCT)
        tp_dist  = _TP_MULT * float(atrv)
        bull_reg = float(e9) > float(e21)   # Fix 4 regime flag

        if r < 30.0:
            side = 1; entry_bar = i
            sl = c0 - sl_dist;  tp = c0 + tp_dist
            pos[i] = 1

        elif r > 70.0 and not bull_reg:
            # SELL signal — allowed only when EMA9 <= EMA21 (not in bull regime)
            side = -1; entry_bar = i
            sl = c0 + sl_dist;  tp = c0 - tp_dist
            pos[i] = -1

    return pd.Series(pos, index=df.index, dtype=int)
