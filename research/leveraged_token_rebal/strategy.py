"""
leveraged_token_rebal — fade-the-forced-flow strategy.

Mechanism under test
---------------------
Binance Leveraged Tokens (BLVT) BTCUP/BTCDOWN target a leverage band
(~1.5x-3x) on BTC. To hold that band roughly constant, the issuer must
trade the underlying (via perp futures) in the SAME direction as that
day's move -- buy more after an up-day, sell after a down-day -- sized
by that day's move, not by any view on what happens next. This is a
forced, non-informational flow: the issuer is not predicting anything,
it is satisfying a NAV constraint. On a day where that flow is unusually
large (a big realized move), the hypothesis is that the token's own
price (which directly embeds the NAV path) gets pushed further than the
"fair" unlevered move would justify, and mean-reverts over the
following bars as the temporary flow-driven impact fades.

DIRECTION_RULE (explicit, mechanical, matches this repo's
dca_bidirectional_screen convention of a stated no-discretion rule):
    - Trigger: |daily return| on day t exceeds its own trailing
      180-day rolling 90th percentile (percentile computed only from
      information available through day t -- no lookahead).
    - Direction: FADE. If day t's return was positive, go short
      starting the next bar. If negative, go long starting the next
      bar. Applied identically and independently to BTCUP and BTCDOWN
      -- no discount for either side.
    - No pyramiding: a new trigger while a position from an earlier
      trigger is still open is ignored. One open position at a time,
      fixed single-unit sizing (see gate for capital treatment).
    - Hold: fixed HOLD_BARS bars, then flat. No profit target, no
      stop -- the rule stays mechanical rather than tuned.

Lookahead / cost convention
----------------------------
This module exposes positions(df) with EXACTLY the contract
research/harness.py's compute_metrics() expects: the returned position
at index t is the decision made using information available through
bar t's close. harness.py performs the required .shift(1) before
multiplying by bar returns and charges cost_per_side on every position
change ("switch") -- both the entry and the exit of a HOLD_BARS-bar
trade are switches, so round-trip cost is already correctly charged
by the existing, unmodified harness. No new cost or lookahead logic is
introduced here.
"""

import numpy as np
import pandas as pd

TRAILING_WINDOW = 180      # trailing days used to compute the "unusual move" threshold
ENTRY_PERCENTILE = 0.90    # top-decile trailing move required to trigger
HOLD_BARS = 3              # fixed holding period, no early exit


def positions(df: pd.DataFrame, entry_percentile: float = ENTRY_PERCENTILE,
              trailing_window: int = TRAILING_WINDOW, hold_bars: int = HOLD_BARS) -> pd.Series:
    ret = df["close"].pct_change()
    abs_ret = ret.abs()
    thresh = abs_ret.rolling(trailing_window, min_periods=trailing_window).quantile(entry_percentile)
    trigger = (abs_ret > thresh).fillna(False).to_numpy()
    direction = (-np.sign(ret.fillna(0.0))).to_numpy()

    n = len(df)
    pos = np.zeros(n)
    active_until = -1   # index through which an open trade already occupies the position

    for t in range(n):
        if trigger[t] and direction[t] != 0.0 and t > active_until:
            end = min(t + hold_bars - 1, n - 1)
            pos[t:end + 1] = direction[t]
            active_until = end

    return pd.Series(pos, index=df.index)
