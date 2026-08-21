"""
ts_momentum_weekly — walk-forward gate engine + negative controls.

Reimplements research/harness.py's three metric primitives (_sharpe,
_max_drawdown, _win_rate) identically rather than importing them --
harness.py itself does `from data import fetch_ohlcv, ANNUALIZE`, and
this family has its own data.py (module name `data`, same as every
other file in this repo named that way); whichever "data" module a
Python process imports first wins the sys.modules cache process-wide,
so importing harness.py after this family's own data.py has already
been imported raises ImportError inside harness.py itself. Same
collision, same fix precedent as vrp_regime_gated/engine.py (commits
ab03a98, c48fc41) and research/funding_carry/data.py. The three
functions below are byte-for-byte the same formulas as harness.py's
canonical version. Uses this family's own WEEKLY_ANNUALIZE=52 (data.py)
instead of research/data.py's ANNUALIZE dict, which has no weekly entry.

Pre-registered walk-forward split (fixed at pre-registration time, not
fit to the data -- see docs/research-pipeline.md "Single-asset
time-series momentum, weekly" section for the full rationale). A
2-window split, same structural choice as leveraged_token_rebal_v1 and
vrp_regime_gated_v1, NOT the 18mo/6mo/6mo rolling scheme dual_momentum
used on hourly bars: full history here is only 471 weekly bars (~9.05
years), and pre-registration-time trade-count simulation on the raw
signal (no P&L computed -- see docs/research-pipeline.md) showed that a
6-month rolling OOS window produces as few as 1-13 trend-segment trades
per window, well below any usable power floor. A ~2.5-year OOS window
was the shortest span that gave the shorter-lookback variants a
plausibly adequate trade count while still leaving two independent OOS
windows (both_oos_windows_positive discipline) rather than one.
"""

import math

import numpy as np
import pandas as pd

from data import WEEKLY_ANNUALIZE  # noqa: E402  (this family's own data.py)


def _sharpe(rets: pd.Series, ann: int) -> float:
    if len(rets) < 2:
        return 0.0
    std = rets.std()
    return float((rets.mean() / std) * math.sqrt(ann)) if std > 0.0 else 0.0


def _max_drawdown(equity: pd.Series) -> float:
    peak = equity.cummax()
    return float(((peak - equity) / peak).max())


def _win_rate(sp: pd.Series, sr: pd.Series) -> float:
    in_trade = sp != 0
    if not in_trade.any():
        return 0.0
    prev_sp = sp.shift(1).fillna(0)
    trade_start = in_trade & (sp != prev_sp)
    trade_id = trade_start.cumsum().copy()
    trade_id[~in_trade] = 0

    wins = total = 0
    for tid in trade_id[in_trade].unique():
        net = sr[trade_id == tid].sum()
        total += 1
        if net > 0:
            wins += 1
    return wins / total if total else 0.0


IS_START, IS_END     = "2017-08-21", "2021-08-21"
OOS1_START, OOS1_END = "2021-08-22", "2024-02-21"
OOS2_START, OOS2_END = "2024-02-22", "2026-08-24"
OOS_START, OOS_END   = OOS1_START, OOS2_END   # stitched OOS == OOS1+OOS2, contiguous


# ---------------------------------------------------------------------------
# Core windowed metrics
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
    return sr, sp, rv


def _slice(series: pd.Series, start: str, end: str) -> pd.Series:
    s = pd.Timestamp(start, tz="UTC")
    e = pd.Timestamp(end, tz="UTC")
    return series[(series.index >= s) & (series.index <= e)]


def windowed_metrics(df: pd.DataFrame, positions_fn, cost_per_side: float,
                      start: str, end: str) -> dict:
    sr, sp, rv = _shifted_returns(df, positions_fn, cost_per_side)
    sr_w = _slice(sr, start, end)
    sp_w = _slice(sp, start, end)
    rv_w = _slice(rv, start, end)

    ann = WEEKLY_ANNUALIZE
    n = len(sr_w)
    if n == 0:
        return dict(total_return=0.0, sharpe=0.0, max_dd=0.0, num_trades=0,
                     win_rate=0.0, n_bars=0, bh_sharpe=0.0, bh_total_return=0.0)

    strat_eq = (1.0 + sr_w).cumprod()
    total_return = float((strat_eq.iloc[-1] - 1.0) * 100.0)
    sharpe = _sharpe(sr_w, ann)
    dd = _max_drawdown(strat_eq) * 100.0
    win_rate = _win_rate(sp_w, sr_w)
    prev_sp_w = sp_w.shift(1).fillna(0)
    num_trades = int(((sp_w != 0) & (sp_w != prev_sp_w)).sum())

    bh_eq = (1.0 + rv_w).cumprod()
    bh_sharpe = _sharpe(rv_w, ann)
    bh_total_return = float((bh_eq.iloc[-1] - 1.0) * 100.0)

    return dict(total_return=total_return, sharpe=sharpe, max_dd=dd,
                num_trades=num_trades, win_rate=win_rate, n_bars=n,
                bh_sharpe=bh_sharpe, bh_total_return=bh_total_return)


# ---------------------------------------------------------------------------
# Negative control 1 -- shuffled price
# ---------------------------------------------------------------------------

def shuffled_price_control(df: pd.DataFrame, positions_fn, cost_per_side: float,
                            start: str, end: str,
                            n_iter: int = 500, seed: int = 20260821) -> np.ndarray:
    """
    Randomly permute the full-history weekly return series (breaks real
    temporal order -- including any trend-persistence structure -- while
    preserving the exact marginal weekly-return distribution), rebuild a
    synthetic price path, rerun the identical rule, repeat n_iter times.

    Tests: does the apparent edge (if any) depend on the genuine temporal
    link between a trailing trend and what happens next, or would the
    same rule show "edge" on any weekly return series with this
    distribution's shape?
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
        m = windowed_metrics(synth_df, positions_fn, cost_per_side, start, end)
        sharpes[i] = m["sharpe"]
    return sharpes


# ---------------------------------------------------------------------------
# Negative control 2 -- random entry
# ---------------------------------------------------------------------------

def _random_entry_positions(n: int, n_trades: int, min_start_idx: int,
                             rng: np.random.Generator) -> np.ndarray:
    """
    Same trade count as the real rule's stitched-OOS count -- but each
    trend-segment's direction is a random coin flip and segment
    boundaries land on uniformly random eligible weeks instead of being
    determined by the trailing-return-sign / MA-slope signal. Segment
    lengths are drawn to roughly match the real rule's average holding
    period so total market exposure (time in market) is comparable, not
    just the trade count.
    """
    pos = np.zeros(n)
    if n_trades <= 0:
        return pos
    avg_hold = max(1, n // max(1, n_trades))
    eligible_starts = list(range(min_start_idx, n, max(1, avg_hold)))
    rng.shuffle(eligible_starts)

    placed = 0
    active_until = -1
    for t in eligible_starts:
        if placed >= n_trades:
            break
        if t <= active_until:
            continue
        end = min(t + avg_hold - 1, n - 1)
        direction = 1.0 if rng.random() < 0.5 else -1.0
        pos[t:end + 1] = direction
        active_until = end
        placed += 1
    return pos


def random_entry_control(df: pd.DataFrame, cost_per_side: float,
                          start: str, end: str, n_trades: int,
                          min_start_idx: int, n_iter: int = 500,
                          seed: int = 20260821) -> np.ndarray:
    """
    Tests: does the SPECIFIC trend-following timing and direction add
    anything beyond matched-trade-count, matched-average-holding-period
    exposure to this symbol at random times with a random direction?
    """
    rng = np.random.default_rng(seed)
    n = len(df)
    sharpes = np.empty(n_iter)
    for i in range(n_iter):
        pos_arr = _random_entry_positions(n, n_trades, min_start_idx, rng)
        pos_fn = lambda d, _p=pos_arr: pd.Series(_p, index=d.index)
        m = windowed_metrics(df, pos_fn, cost_per_side, start, end)
        sharpes[i] = m["sharpe"]
    return sharpes


def percentile_rank(real_value: float, control_distribution: np.ndarray) -> float:
    """Fraction of control_distribution strictly below real_value (one-sided test)."""
    return float((control_distribution < real_value).mean())
