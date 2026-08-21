"""
vrp_regime_gated — trade simulation, windowed metrics, negative controls,
tail-risk stress checks.

Reimplements research/harness.py's three metric primitives (_sharpe,
_max_drawdown, _win_rate) identically rather than importing them --
harness.py itself does `from data import fetch_ohlcv, ANNUALIZE`, and
this family has its own data.py (module name `data`, same as every other
file in this repo named that way); whichever "data" module a Python
process imports first wins the sys.modules cache process-wide, so
importing harness.py after this family's own data.py has already been
imported raises ImportError inside harness.py itself. This is the exact
same collision research/funding_carry/data.py's docstring resolves by
never importing research/harness.py at all and implementing its own copy
of these formulas -- same precedent, same fix, applied here. The three
functions below are byte-for-byte the same formulas as harness.py's
(see that file for the canonical version); this module supplies its own
trade simulator (build_trade_series) regardless, because the payoff here
is a variance-swap-style formula, not "position x price return," so it
could not reuse harness.compute_metrics' _shifted_returns machinery even
absent the collision.
"""

import math

import numpy as np
import pandas as pd

import strategy  # noqa: E402

ANN = 365  # daily bars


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

# ---------------------------------------------------------------------------
# Pre-registered walk-forward split (fixed before any P&L was computed --
# see docs/research-pipeline.md "Volatility risk premium, regime-gated"
# section). Full DVOL history: 2021-03-24 .. 2026-08-21 (confirmed by
# direct Deribit API probe, see data.py). 2-window OOS split, same
# precedent as leveraged_token_rebal_v1 (short usable history relative to
# a 30-day-hold, doubly-regime-filtered trigger that only fires ~28 times
# across the whole window -- see gate JSON for the trigger-rate count).
# ---------------------------------------------------------------------------
DATA_START = "2021-03-24"
DATA_END = "2026-08-21"
IS_START, IS_END = "2021-03-24", "2022-09-23"
OOS1_START, OOS1_END = "2022-09-24", "2024-09-23"
OOS2_START, OOS2_END = "2024-09-24", "2026-08-21"
OOS_START, OOS_END = OOS1_START, OOS2_END


# ---------------------------------------------------------------------------
# Core trade simulation
# ---------------------------------------------------------------------------

def build_trade_series(inputs: pd.DataFrame, cost_vol_points_per_side: float,
                        gap_pctile_entry: float = strategy.GAP_PCTILE_ENTRY,
                        hold_days: int = strategy.HOLD_DAYS,
                        circuit_breaker_mult: float = strategy.CIRCUIT_BREAKER_MULT,
                        eligible: pd.Series = None):
    """
    Walk the full history forward once, opening a new short-variance trade
    whenever `eligible` is True on day t and no trade is currently open
    (decision at t, position live from t+1 -- the same one-bar lookahead
    shift used throughout this repo). Returns (sp, sr, trades):
      sp -- 1.0 while a trade is open, else 0.0 (indexed like `inputs`)
      sr -- per-day normalized return contribution (see strategy.py
            module docstring, mechanism #1, for the variance-swap
            decomposition and vega-normalization)
      trades -- list of dicts, one per closed trade, with entry/exit
            dates, iv_entry, days_held, exit_reason, trade_return_pct
    """
    if eligible is None:
        eligible = strategy.eligible_entry_mask(inputs, gap_pctile_entry)

    idx = inputs.index
    n = len(idx)
    dvol = inputs["dvol"].to_numpy()
    logret = inputs["logret"].to_numpy()
    rv7 = inputs["rv7"].to_numpy()
    elig = eligible.to_numpy()

    sp = np.zeros(n)
    sr = np.zeros(n)
    trades = []

    active_until = -1  # index through which a trade already occupies the position
    t = 0
    while t < n:
        if elig[t] and t > active_until and not np.isnan(dvol[t]):
            iv = dvol[t] / 100.0
            entry_idx = t + 1
            if entry_idx >= n:
                break
            exit_idx = min(entry_idx + hold_days - 1, n - 1)
            exit_reason = "scheduled"
            days_held = 0
            sq_ret_sum = 0.0

            for i in range(entry_idx, exit_idx + 1):
                days_held += 1
                r = logret[i]
                r = 0.0 if np.isnan(r) else r
                sq_ret_sum += r * r
                delta_i = ((iv ** 2) - 365.0 * (r ** 2)) / hold_days
                day_ret = delta_i / (2.0 * iv)
                if i == entry_idx:
                    day_ret -= (cost_vol_points_per_side / 100.0) / (2.0 * iv)
                sp[i] = 1.0
                sr[i] = day_ret

                if not np.isnan(rv7[i]) and rv7[i] / 100.0 > circuit_breaker_mult * iv:
                    exit_reason = "circuit_breaker"
                    exit_idx = i
                    break

            sr[exit_idx] -= (cost_vol_points_per_side / 100.0) / (2.0 * iv)
            trade_return_pct = float(sr[entry_idx:exit_idx + 1].sum() * 100.0)
            trades.append(dict(
                entry_decision_date=idx[t], entry_date=idx[entry_idx], exit_date=idx[exit_idx],
                iv_entry=dvol[t], days_held=exit_idx - entry_idx + 1,
                exit_reason=exit_reason, trade_return_pct=trade_return_pct,
            ))
            active_until = exit_idx
            t = exit_idx + 1
        else:
            t += 1

    return pd.Series(sp, index=idx), pd.Series(sr, index=idx), trades


# ---------------------------------------------------------------------------
# Windowed metrics
# ---------------------------------------------------------------------------

def _slice(series: pd.Series, start: str, end: str) -> pd.Series:
    s = pd.Timestamp(start, tz="UTC")
    e = pd.Timestamp(end, tz="UTC")
    return series[(series.index >= s) & (series.index <= e)]


def windowed_metrics(sp: pd.Series, sr: pd.Series, trades: list, start: str, end: str) -> dict:
    sr_w = _slice(sr, start, end)
    sp_w = _slice(sp, start, end)
    n = len(sr_w)
    if n == 0:
        return dict(total_return=0.0, sharpe=0.0, max_dd=0.0, num_trades=0, win_rate=0.0, n_bars=0)

    strat_eq = (1.0 + sr_w).cumprod()
    total_return = float((strat_eq.iloc[-1] - 1.0) * 100.0)
    sharpe = _sharpe(sr_w, ANN)
    dd = _max_drawdown(strat_eq) * 100.0
    win_rate = _win_rate(sp_w, sr_w)

    s = pd.Timestamp(start, tz="UTC")
    e = pd.Timestamp(end, tz="UTC")
    num_trades = sum(1 for tr in trades if s <= tr["entry_date"] <= e)

    return dict(total_return=total_return, sharpe=sharpe, max_dd=dd,
                num_trades=num_trades, win_rate=win_rate, n_bars=n)


# ---------------------------------------------------------------------------
# Negative control 1 -- shuffled price (breaks realized-vol temporal
# structure while preserving DVOL exactly as quoted; tests whether the
# edge depends on the genuine link between today's priced-in premium and
# what BTC's price path actually goes on to do, vs. any distribution with
# this shape)
# ---------------------------------------------------------------------------

def shuffled_price_control(inputs: pd.DataFrame, cost_vol_points_per_side: float,
                            start: str, end: str, n_iter: int = 500,
                            seed: int = 20260821) -> np.ndarray:
    rets = inputs["logret"].dropna().to_numpy()
    rng = np.random.default_rng(seed)
    sharpes = np.empty(n_iter)
    for i in range(n_iter):
        shuffled = rng.permutation(rets)
        synth_logret = np.full(len(inputs), np.nan)
        synth_logret[-len(shuffled):] = shuffled
        synth = inputs.copy()
        synth["logret"] = synth_logret
        synth["rv30"] = pd.Series(synth_logret, index=inputs.index).rolling(
            strategy.RV_WINDOW_DAYS, min_periods=strategy.RV_WINDOW_DAYS).std() * np.sqrt(365) * 100
        synth["rv7"] = pd.Series(synth_logret, index=inputs.index).rolling(
            strategy.CIRCUIT_BREAKER_RV_WINDOW, min_periods=strategy.CIRCUIT_BREAKER_RV_WINDOW).std() * np.sqrt(365) * 100
        synth["gap"] = synth["dvol"] - synth["rv30"]
        synth["gap_pctile"] = synth["gap"].rolling(
            strategy.GAP_PCTILE_WINDOW_DAYS, min_periods=strategy.GAP_PCTILE_MIN_PERIODS).rank(pct=True)
        eligible = strategy.eligible_entry_mask(synth)
        sp, sr, _ = build_trade_series(synth, cost_vol_points_per_side, eligible=eligible)
        m = windowed_metrics(sp, sr, [], start, end)
        sharpes[i] = m["sharpe"]
    return sharpes


# ---------------------------------------------------------------------------
# Negative control 2 -- random entry (same trade count, same 30-day hold,
# same no-pyramiding constraint and circuit breaker, but entries land on
# uniformly random days instead of the regime filter -- this is, by
# construction, close to "harvest unconditionally / naively," so beating
# it is the direct test that the regime filter's specific timing adds
# something beyond just being short vol at random times)
# ---------------------------------------------------------------------------

def random_entry_control(inputs: pd.DataFrame, cost_vol_points_per_side: float,
                          start: str, end: str, n_trades_target: int,
                          hold_days: int = strategy.HOLD_DAYS,
                          min_start_idx: int = strategy.GAP_PCTILE_MIN_PERIODS,
                          n_iter: int = 500, seed: int = 20260821) -> np.ndarray:
    n = len(inputs)
    rng = np.random.default_rng(seed)
    sharpes = np.empty(n_iter)
    for i in range(n_iter):
        eligible = pd.Series(False, index=inputs.index)
        candidates = list(range(min_start_idx, n))
        rng.shuffle(candidates)
        chosen = []
        active_until = -1
        for c in candidates:
            if len(chosen) >= n_trades_target:
                break
            if c <= active_until:
                continue
            chosen.append(c)
            active_until = c + hold_days
        eligible.iloc[chosen] = True
        sp, sr, _ = build_trade_series(inputs, cost_vol_points_per_side,
                                        hold_days=hold_days, eligible=eligible)
        m = windowed_metrics(sp, sr, [], start, end)
        sharpes[i] = m["sharpe"]
    return sharpes


def percentile_rank(real_value: float, control_distribution: np.ndarray) -> float:
    return float((control_distribution < real_value).mean())


# ---------------------------------------------------------------------------
# Tail-risk / stress checks
# ---------------------------------------------------------------------------

NAMED_VOL_EPISODES = {
    "2021-05-19 May 2021 crash":       ("2021-05-17", "2021-05-23"),
    "2022-05 Terra/Luna collapse":     ("2022-05-07", "2022-05-13"),
    "2022-06 Celsius/3AC deleverage":  ("2022-06-11", "2022-06-19"),
    "2022-11 FTX collapse":            ("2022-11-06", "2022-11-11"),
    "2024-08-05 global carry unwind":  ("2024-08-02", "2024-08-06"),
}


def worst_trade_loss_pct(trades: list, start: str, end: str) -> float:
    s = pd.Timestamp(start, tz="UTC")
    e = pd.Timestamp(end, tz="UTC")
    window_trades = [tr for tr in trades if s <= tr["entry_date"] <= e]
    if not window_trades:
        return 0.0
    return min(tr["trade_return_pct"] for tr in window_trades)


def named_episode_check(trades: list, cap_pct: float) -> list:
    """
    For every named historical vol-spike episode, find any trade that was
    OPEN during that window and confirm its eventual loss did not breach
    cap_pct. An episode with no trade open at the time is a pass by
    construction (nothing for the circuit breaker to have needed to do).
    """
    out = []
    for name, (ep_start, ep_end) in NAMED_VOL_EPISODES.items():
        es = pd.Timestamp(ep_start, tz="UTC")
        ee = pd.Timestamp(ep_end, tz="UTC")
        open_trades = [tr for tr in trades if tr["entry_date"] <= ee and tr["exit_date"] >= es]
        if not open_trades:
            out.append(dict(episode=name, trade_open=False, survives=True))
            continue
        worst = min(tr["trade_return_pct"] for tr in open_trades)
        out.append(dict(episode=name, trade_open=True, worst_trade_return_pct=worst,
                         survives=worst >= cap_pct,
                         exit_reasons=[tr["exit_reason"] for tr in open_trades]))
    return out
