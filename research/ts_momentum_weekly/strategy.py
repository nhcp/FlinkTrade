"""
ts_momentum_weekly — single-asset (time-series) momentum, weekly bars.

Mechanism under test
---------------------
Classic per-asset trend persistence (Moskowitz/Ooi/Pedersen-style
time-series momentum), NOT cross-sectional ranking against other assets.
Each symbol is evaluated entirely on its own trailing history; there is
no comparison, ranking, or relative-strength calculation against any
other symbol anywhere in this module. BTCUSDT and ETHUSDT are each
walked forward independently (same "all_symbols, independently scored"
convention as dual_momentum and leveraged_token_rebal_v1).

Structural distinction from dual_momentum (this repo's only prior
single-asset momentum test, KILLed 2026-07-26 / maker-retest KILLed
2026-07-27, see KILL_LOG.md):
  - Timeframe: weekly bars here vs. hourly there. Different noise/cost
    regime entirely -- weekly rebalancing means far fewer round trips
    over the same calendar span, so retail transaction costs (the
    dominant KILL driver for this program's Track 1) are structurally
    less binding here.
  - Signal: a SINGLE lookback window's trailing return sign (or MA
    slope), used alone. dual_momentum required TWO horizons (a short
    AND a long lookback) to simultaneously agree -- a materially
    different, stricter signal-combination rule, not a re-parameterization
    of the same rule.
  - No dual-horizon confirmation logic of any kind exists in this module.

Two signal constructions, both classic single-asset TSMOM formulations
from the academic literature, tested as separate variants (not blended):

  ret_sign: sign of the trailing N-week simple return.
      signal_t = sign( close_t / close_{t-N} - 1 )

  ma_slope: sign of the change in an N-week moving average over the
      same N-week span (a smoothed version of the same trend-persistence
      idea, less sensitive to a single noisy week at the lookback
      boundary).
      ma_t = mean(close_{t-N+1 .. t})
      signal_t = sign( ma_t - ma_{t-N} )

Position: signal_t determines the position HELD FROM week t to week
t+1 (the standard one-bar-forward convention used identically by
harness.py / leveraged_token_rebal/engine.py -- positions() returns the
decision made using information available through bar t's close; the
caller applies .shift(1) before multiplying by that bar's return, so no
lookahead is introduced here or by the caller). Always in the market
(long or short) once past the lookback warm-up period -- no flat state,
no SL/TP, no time-based exit. This is the standard, minimal TSMOM
construction: continuously rebalanced at the same frequency as the
signal itself, exactly as in the original literature. No optimizable
free parameter beyond the pre-registered grid (lookback_weeks,
signal_type) -- no stop-loss multiplier, no take-profit multiplier, no
volatility target, to keep this test as close as possible to the
textbook rule rather than a tuned variant of it.
"""

import numpy as np
import pandas as pd

LOOKBACKS_WEEKS = [4, 8, 12, 26, 52]     # ~1mo, ~2mo, ~1 quarter, ~6mo, ~12mo (classic TSMOM anchor)
SIGNAL_TYPES = ["ret_sign", "ma_slope"]


def _ret_sign(close: pd.Series, lookback_weeks: int) -> pd.Series:
    return np.sign(close.pct_change(lookback_weeks))


def _ma_slope(close: pd.Series, lookback_weeks: int) -> pd.Series:
    ma = close.rolling(lookback_weeks).mean()
    return np.sign(ma - ma.shift(lookback_weeks))


def signal(df: pd.DataFrame, lookback_weeks: int, signal_type: str) -> pd.Series:
    close = df["close"]
    if signal_type == "ret_sign":
        sig = _ret_sign(close, lookback_weeks)
    elif signal_type == "ma_slope":
        sig = _ma_slope(close, lookback_weeks)
    else:
        raise ValueError(f"Unknown signal_type {signal_type!r}. Must be one of {SIGNAL_TYPES}.")
    return sig.fillna(0.0)


def make_positions_fn(lookback_weeks: int, signal_type: str):
    """Returns a positions(df) callable bound to one pre-registered grid cell."""
    def positions(df: pd.DataFrame) -> pd.Series:
        return signal(df, lookback_weeks, signal_type)
    return positions
