"""
atr_volatility deep-dive — extended breakout family.

Same signal and direction rule as
research/dca_bidirectional_screen/families/atr_volatility.py (the parent
screen's family module, untouched by this file):

  Volatility gate: ATR% > expansion_mult * its own rolling mean, identical
  threshold both sides.
  Direction: close breaks above the prior channel_period-bar high -> LONG.
             close breaks below the prior channel_period-bar low  -> SHORT.
  No trade when the volatility gate fails, on either side.

What's new here, over the parent module:
  1. Wider ranges on every existing parameter (atr_period, channel_period,
     expansion_mult, vol_ma_period, sl_mult, tp_mult, time_exit_bars) --
     the parent screen only tested channel_period in {20,55,100} and
     atr_period was fixed at 14; the parent screen's own top performers
     (ATV15/17/19, KILL_LOG.md) all landed at channel_period=100, its
     largest tested value, suggesting the grid was cut off before the
     signal-quality/frequency tradeoff had a chance to peak.
  2. cooldown_bars: a new, purely mechanical throttle -- after any trade
     closes, block new entries for cooldown_bars bars. This does NOT
     change what counts as a breakout; it only changes how often the
     strategy is allowed to act on one. Held fixed at other parameter
     values, varying only cooldown_bars isolates transaction-cost bleed
     (fewer round-trips = less cost drag) from any change in signal
     quality (which cooldown_bars cannot affect, by construction).

Single-unit position only — no averaging in, no pyramiding.
"""
import sys
from pathlib import Path

import pandas as pd

PARENT_FAMILIES_DIR = Path(__file__).resolve().parent.parent / "families"
sys.path.insert(0, str(PARENT_FAMILIES_DIR))
from _indicators import atr, atr_pct  # noqa: E402

DIRECTION_RULE = (
    "Long only on a channel_period-bar-high breakout while ATR% is expanding "
    "(> expansion_mult x its own rolling mean). Short only on the mirrored "
    "channel_period-bar-low breakdown under the identical volatility gate. "
    "Unchanged from the parent atr_volatility family -- only parameter ranges "
    "and the new cooldown_bars entry throttle are new."
)

PARAM_GRID = {
    "atr_period": [7, 14, 21, 28],
    "channel_period": [20, 34, 55, 89, 144, 200, 300],
    "vol_ma_period": [50, 100, 150],
    "expansion_mult": [1.0, 1.1, 1.3, 1.5, 1.8, 2.2],
    "sl_mult": [1.5, 2.0, 2.5, 3.0],
    "tp_mult": [2.0, 3.0, 4.0, 5.0, 6.0],
    "time_exit_bars": [72, 168, 336, 720],
    "cooldown_bars": [0, 72, 168, 336, 720],
}


def positions(df: pd.DataFrame, **params) -> pd.Series:
    channel_period = int(params["channel_period"])
    atr_period = int(params["atr_period"])
    vol_ma_period = int(params["vol_ma_period"])
    expansion_mult = float(params["expansion_mult"])
    sl_mult = float(params["sl_mult"])
    tp_mult = float(params["tp_mult"])
    time_exit = int(params["time_exit_bars"])
    cooldown_bars = int(params.get("cooldown_bars", 0))

    a_pct = atr_pct(df, atr_period)
    a_ma = a_pct.rolling(vol_ma_period).mean()
    expanding = (a_pct > expansion_mult * a_ma).values

    roll_high = df["high"].rolling(channel_period).max().shift(1).values
    roll_low = df["low"].rolling(channel_period).min().shift(1).values
    atrv = atr(df, atr_period).values
    closes = df["close"].values
    n = len(df)
    pos = [0] * n

    side = sl = tp = entry_bar = None
    cooldown_until = -1

    for i in range(n):
        c = closes[i]

        if side is not None:
            if (i - entry_bar) >= time_exit:
                side = sl = tp = entry_bar = None
                cooldown_until = i + cooldown_bars
            elif (side == 1 and (c <= sl or c >= tp)) or (side == -1 and (c >= sl or c <= tp)):
                side = sl = tp = entry_bar = None
                cooldown_until = i + cooldown_bars
            else:
                pos[i] = side
                continue

        if i < cooldown_until:
            continue

        hi, lo, a = roll_high[i], roll_low[i], atrv[i]
        if pd.isna(hi) or pd.isna(lo) or pd.isna(a) or a <= 0.0 or not expanding[i]:
            continue

        raw = 0
        if c > hi:
            raw = 1
        elif c < lo:
            raw = -1

        if raw != 0:
            side = raw
            entry_bar = i
            sl = c - side * sl_mult * a
            tp = c + side * tp_mult * a
            pos[i] = side

    return pd.Series(pos, index=df.index, dtype=int)
