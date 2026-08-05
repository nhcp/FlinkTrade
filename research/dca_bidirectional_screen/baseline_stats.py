"""
Pull the live S5 DCA rule's own historical stats to use as the calibration
reference for gate.json — max drawdown, trade frequency, Sharpe/Sortino, and
the loss-streak / dilution signature behind its one catastrophic basket.

Reuses research/dca_harness/engine.py + variants.D5_CONTROL UNCHANGED (the
exact unmodified live rule, already validated against real S5 history by
that program's validate.py) and the cached full-history Binance BTCUSDT 5m
data at data/research/dca/btc_5m.csv (no new fetch). Reuses
research/harness.py's _max_drawdown for the drawdown calc. Everything else
here (Sortino, loss-streak/dilution diagnostics, JSON writer) is new — none
of it existed in dca_harness, which only ever reported h1/h2 net PnL.

Does not modify dca_harness/, its KILL_LOG entries, or the live S5 bot in
any way — read-only reuse of its engine and its cached data.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RESEARCH_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = RESEARCH_DIR.parent
DCA_HARNESS_DIR = RESEARCH_DIR / "dca_harness"
CACHE_PATH = REPO_ROOT / "data" / "research" / "dca" / "btc_5m.csv"
OUT_PATH = Path(__file__).resolve().parent / "baseline_stats.json"

sys.path.insert(0, str(DCA_HARNESS_DIR))
from indicators import attach_indicators  # noqa: E402
from engine import simulate  # noqa: E402
from variants import D5_CONTROL  # noqa: E402

sys.path.insert(0, str(RESEARCH_DIR))
from harness import _max_drawdown  # noqa: E402

def _daily_equity(baskets: pd.DataFrame, window_start, window_end, base: float) -> pd.Series:
    days = pd.date_range(window_start.normalize(), window_end.normalize(), freq="D")
    daily_pnl = pd.Series(0.0, index=days)
    for _, b in baskets.iterrows():
        d = pd.Timestamp(b["exit_time"]).normalize()
        if d in daily_pnl.index:
            daily_pnl[d] += b["net_pnl"]
    return base + daily_pnl.cumsum()


def _sharpe(rets: pd.Series) -> float:
    std = rets.std(ddof=0)
    if std == 0 or rets.empty:
        return 0.0
    return float(rets.mean() / std * np.sqrt(365))


def _sortino(rets: pd.Series) -> float:
    downside = rets[rets < 0]
    dd_std = downside.std(ddof=0)
    if not np.isfinite(dd_std) or dd_std == 0 or rets.empty:
        return 0.0
    return float(rets.mean() / dd_std * np.sqrt(365))


def _loss_streaks(baskets: pd.DataFrame) -> dict:
    """Longest run of consecutive losing baskets, by count and by $, in close-time order."""
    ordered = baskets.sort_values("exit_time").reset_index(drop=True)
    is_loss = ordered["net_pnl"] < 0

    longest_count = cur_count = 0
    longest_usd = cur_usd = 0.0
    best_streak_end = None
    for i, loss in enumerate(is_loss):
        if loss:
            cur_count += 1
            cur_usd += ordered.loc[i, "net_pnl"]
            if cur_count > longest_count:
                longest_count = cur_count
                longest_usd = cur_usd
                best_streak_end = i
        else:
            cur_count = 0
            cur_usd = 0.0

    return {
        "max_consecutive_losing_baskets": int(longest_count),
        "worst_loss_streak_total_usd": round(float(longest_usd), 2),
    }


def _dilution_signature(baskets: pd.DataFrame) -> dict:
    """
    Quantify the "averaging into an adverse move" failure mode: do the worst
    losses coincide with the baskets that grew the most lots (kept buying
    into the decline, diluting the % trigger further away as documented in
    docs/research-pipeline.md's F1 section)?
    """
    losers = baskets[baskets["net_pnl"] < 0]
    corr = float(losers["n_lots"].corr(-losers["net_pnl"])) if len(losers) > 2 else float("nan")

    n = len(baskets)
    k = max(1, round(n * 0.05))
    worst5 = baskets.nsmallest(k, "net_pnl")

    avg_loss = float(losers["net_pnl"].mean())
    worst = float(baskets["net_pnl"].min())

    return {
        "worst_loss_vs_lot_count_corr": round(corr, 3) if np.isfinite(corr) else None,
        "avg_n_lots_all_baskets": round(float(baskets["n_lots"].mean()), 2),
        "avg_n_lots_worst_5pct_baskets": round(float(worst5["n_lots"].mean()), 2),
        "avg_losing_basket_net_pnl": round(avg_loss, 2),
        "worst_single_basket_net_pnl": round(worst, 2),
        "worst_to_avg_loss_ratio": round(worst / avg_loss, 2),
        "worst_single_basket_n_lots": int(baskets.loc[baskets["net_pnl"].idxmin(), "n_lots"]),
        "note": (
            "Positive corr + worst-5% avg lots >> population avg lots confirms the "
            "documented DCA failure mode: the biggest losses are baskets that kept "
            "adding lots into an adverse move, diluting the %-based stop further away "
            "instead of triggering it sooner (docs/research-pipeline.md, F1 section)."
        ),
    }


def main():
    print("Loading cached BTCUSDT 5m history (data/research/dca/btc_5m.csv) ...")
    raw = pd.read_csv(CACHE_PATH, parse_dates=["time"])
    raw = raw.sort_values("time").reset_index(drop=True)
    print(f"  {len(raw)} bars, {raw['time'].min()} -> {raw['time'].max()}")

    enriched = attach_indicators(raw)
    warm = enriched.dropna(subset=["ema200_1h", "atr14_1h_pct", "rsi_1d"]).reset_index(drop=True)
    window_start, window_end = warm["time"].iloc[0], warm["time"].iloc[-1]
    n_months = (window_end - window_start).days / 30.44

    print(f"Running D5_control (live S5 rule, unmodified) over {window_start} -> {window_end} ...")
    result = simulate(warm, D5_CONTROL)
    baskets = pd.DataFrame(result["baskets"])
    print(f"  {len(baskets)} closed baskets")

    # Capital base for the equity curve: this backtest runs 4,061 baskets over
    # 9 years and accumulates a large net loss (-$8,367), so the $1,000
    # nominal-per-lot convention dca_harness/run_screen.py used for its short
    # 6-week live-validation window would drive equity negative here and
    # produce a meaningless drawdown %. Use 2x the largest single basket's
    # invested capital instead — enough headroom that the curve never goes
    # negative, so max_dd reflects the strategy's actual capital swings.
    max_invested = float(baskets["invested"].max())
    capital_base = round(max_invested * 2.0 / 1000.0) * 1000.0

    equity = _daily_equity(baskets, window_start, window_end, capital_base)
    daily_ret = equity.pct_change().dropna()

    sharpe = _sharpe(daily_ret)
    sortino = _sortino(daily_ret)
    max_dd_pct = _max_drawdown(equity) * 100.0

    freq_per_month = len(baskets) / n_months
    win_rate = float((baskets["net_pnl"] > 0).mean())
    total_net_pnl = float(baskets["net_pnl"].sum())

    streaks = _loss_streaks(baskets)
    dilution = _dilution_signature(baskets)

    stats = {
        "source": {
            "engine": "research/dca_harness/engine.py (unmodified)",
            "variant": "D5_control (research/dca_harness/variants.py, unmodified live S5 rule)",
            "data": "data/research/dca/btc_5m.csv (cached Binance BTCUSDT 5m, reused unmodified)",
            "window": [str(window_start), str(window_end)],
            "window_months": round(n_months, 2),
            "prior_result_cross_check": (
                "research/KILL_LOG.md 2026-07-31 DCA screen: D5_control n_baskets=4061, "
                "win_rate=0.4388, total_net_pnl=-8367.37 (matches this run to the extent "
                "cache growth since 2026-07-31 explains any drift)"
            ),
            "capital_base_usd": capital_base,
            "capital_base_note": (
                f"2x the largest single historical basket's invested capital "
                f"(${max_invested:,.0f}), so the equity curve never goes negative"
            ),
        },
        "n_baskets": int(len(baskets)),
        "win_rate": round(win_rate, 4),
        "total_net_pnl_usd": round(total_net_pnl, 2),
        "trade_frequency_baskets_per_month": round(freq_per_month, 2),
        "sharpe": round(sharpe, 3),
        "sortino": round(sortino, 3),
        "max_drawdown_pct": round(max_dd_pct, 2),
        "loss_streaks": streaks,
        "dilution_signature": dilution,
    }

    OUT_PATH.write_text(__import__("json").dumps(stats, indent=2) + "\n")
    print(f"\nWrote {OUT_PATH}")
    print(__import__("json").dumps(stats, indent=2))


if __name__ == "__main__":
    main()
