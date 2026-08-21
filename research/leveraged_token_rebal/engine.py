"""
leveraged_token_rebal — walk-forward gate engine + negative controls.

Reuses research/harness.py's metric primitives (_sharpe, _max_drawdown,
_win_rate) and data.ANNUALIZE unmodified, same convention as
research/dca_bidirectional_screen/engine.py. Adds nothing to harness.py
itself -- this module only adds window-restriction and the two
negative-control simulators, neither of which exist anywhere else in
this repo yet (this pilot is what introduces them).

Windowing note: positions() is always evaluated on the FULL df (so the
180-day trailing-percentile threshold has real lookback at the start of
every window, including OOS1) and only the resulting return series is
sliced to a window afterwards. This is not lookahead -- the trailing
window looks backward from each bar, and slicing after computing
switches/costs on the full series means a switch that happens to fall
on a window's first bar is still detected correctly using the real
prior state. One disclosed approximation: a trade already open when a
window starts is not counted in that window's num_trades/win_rate (its
return is still included in the window's Sharpe/total-return), which
can undercount trades by at most 1 per window -- immaterial against the
~15-25 trades/window this pilot expects.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RESEARCH_DIR = HERE.parent
sys.path.insert(0, str(RESEARCH_DIR))

from harness import _sharpe, _max_drawdown, _win_rate  # noqa: E402
from data import ANNUALIZE  # noqa: E402

# ---------------------------------------------------------------------------
# Pre-registered walk-forward split (fixed at pre-registration time, not
# fit to the data -- see docs/research-pipeline.md "Leveraged-token
# rebalancing pilot" section for the full rationale, including why this is
# a 2-window split rather than the multi-window rolling scheme used by
# dca_bidirectional_screen: BLVT's real traded history is only ~2.75 years
# (2020-05-14 to 2023-02-07, confirmed via direct Binance API check before
# writing this file), too short for a 24/12/12-month rolling scheme to
# yield more than 1-2 OOS windows anyway.
# ---------------------------------------------------------------------------
DATA_START = "2020-05-14"
DATA_END = "2023-02-07"
IS_START, IS_END = "2020-05-14", "2021-05-13"
OOS1_START, OOS1_END = "2021-05-14", "2022-03-31"
OOS2_START, OOS2_END = "2022-04-01", "2023-02-07"
OOS_START, OOS_END = OOS1_START, OOS2_END   # stitched OOS == OOS1+OOS2, contiguous


# ---------------------------------------------------------------------------
# Core windowed metrics (mirrors harness.compute_metrics, window-restricted)
# ---------------------------------------------------------------------------

def _shifted_returns(df: pd.DataFrame, positions_fn, cost_per_side: float):
    raw_pos = positions_fn(df).reindex(df.index).fillna(0)
    shifted = raw_pos.shift(1)
    r = df["close"].pct_change()
    valid = r.notna() & shifted.notna()
    sp = shifted[valid]
    rv = r[valid]
    prev_sp = sp.shift(1).fillna(0)
    switch = sp != prev_sp
    sr = sp * rv - cost_per_side * switch
    return sr, sp


def _slice(series: pd.Series, start: str, end: str) -> pd.Series:
    s = pd.Timestamp(start, tz="UTC")
    e = pd.Timestamp(end, tz="UTC")
    return series[(series.index >= s) & (series.index <= e)]


def windowed_metrics(df: pd.DataFrame, positions_fn, cost_per_side: float,
                      interval: str, start: str, end: str) -> dict:
    sr, sp = _shifted_returns(df, positions_fn, cost_per_side)
    sr_w = _slice(sr, start, end)
    sp_w = _slice(sp, start, end)

    ann = ANNUALIZE[interval]
    n = len(sr_w)
    if n == 0:
        return dict(total_return=0.0, sharpe=0.0, max_dd=0.0, num_trades=0, win_rate=0.0, n_bars=0)

    strat_eq = (1.0 + sr_w).cumprod()
    total_return = float((strat_eq.iloc[-1] - 1.0) * 100.0)
    sharpe = _sharpe(sr_w, ann)
    dd = _max_drawdown(strat_eq) * 100.0
    win_rate = _win_rate(sp_w, sr_w)
    prev_sp_w = sp_w.shift(1).fillna(0)
    num_trades = int(((sp_w != 0) & (sp_w != prev_sp_w)).sum())

    return dict(total_return=total_return, sharpe=sharpe, max_dd=dd,
                num_trades=num_trades, win_rate=win_rate, n_bars=n)


# ---------------------------------------------------------------------------
# Negative control 1 -- shuffled price
# ---------------------------------------------------------------------------

def shuffled_price_control(df: pd.DataFrame, positions_fn, cost_per_side: float,
                            interval: str, start: str, end: str,
                            n_iter: int = 500, seed: int = 20260821) -> np.ndarray:
    """
    Randomly permute the full-history return series (breaking real
    temporal order -- including the correspondence between a big move on
    day t and whatever happens on t+1..t+3 -- while preserving the
    marginal return distribution exactly), rebuild a synthetic price
    series, run the identical rule on it, and return the stitched-OOS
    Sharpe from n_iter independent shuffles.

    Tests: is the edge (if any) coming from the specific temporal
    sequence the mechanism predicts, or would the same rule show
    "edge" on any return series with this distribution's shape
    (e.g. from volatility clustering alone, unrelated to reversion)?
    """
    close0 = float(df["close"].iloc[0])
    rets = df["close"].pct_change().dropna().to_numpy()
    rng = np.random.default_rng(seed)

    sharpes = np.empty(n_iter)
    for i in range(n_iter):
        shuffled = rng.permutation(rets)
        path = close0 * np.cumprod(1.0 + shuffled)
        synth_close = np.insert(path, 0, close0)
        synth_df = pd.DataFrame({"close": synth_close}, index=df.index)
        m = windowed_metrics(synth_df, positions_fn, cost_per_side, interval, start, end)
        sharpes[i] = m["sharpe"]
    return sharpes


# ---------------------------------------------------------------------------
# Negative control 2 -- random entry
# ---------------------------------------------------------------------------

def _random_entry_positions(df: pd.DataFrame, n_trades: int, hold_bars: int,
                             min_start_idx: int, rng: np.random.Generator) -> pd.Series:
    """
    Same trade count, same fixed holding period, same no-pyramiding
    constraint as the real rule -- but entries land on uniformly random
    bars (from min_start_idx onward, matching the real rule's warm-up)
    and direction is a random coin flip instead of "fade the trigger".
    """
    n = len(df)
    pos = np.zeros(n)
    eligible = list(range(min_start_idx, n))
    rng.shuffle(eligible)

    active_until = -1
    placed = 0
    for t in eligible:
        if placed >= n_trades:
            break
        if t <= active_until:
            continue
        end = min(t + hold_bars - 1, n - 1)
        direction = 1.0 if rng.random() < 0.5 else -1.0
        pos[t:end + 1] = direction
        active_until = end
        placed += 1

    return pd.Series(pos, index=df.index)


def random_entry_control(df: pd.DataFrame, cost_per_side: float, interval: str,
                          start: str, end: str, n_trades: int, hold_bars: int,
                          trailing_window: int, n_iter: int = 500,
                          seed: int = 20260821) -> np.ndarray:
    """
    Tests: does the SPECIFIC timing (right after an unusually large move)
    and SPECIFIC direction (fade) add anything beyond what matched-count,
    matched-holding-period exposure to this volatile instrument gets you
    at random times with a random direction?
    """
    rng = np.random.default_rng(seed)
    sharpes = np.empty(n_iter)
    for i in range(n_iter):
        pos_fn = lambda d: _random_entry_positions(d, n_trades, hold_bars, trailing_window, rng)
        m = windowed_metrics(df, pos_fn, cost_per_side, interval, start, end)
        sharpes[i] = m["sharpe"]
    return sharpes


def percentile_rank(real_value: float, control_distribution: np.ndarray) -> float:
    """Fraction of control_distribution strictly below real_value (one-sided test)."""
    return float((control_distribution < real_value).mean())
