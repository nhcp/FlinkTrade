"""
Run every pre-registered variant (variants.ALL_VARIANTS) through the gate
over the full cached Binance BTCUSDT history, at 5m resolution. Writes a
results table used to populate KILL_LOG.md. No parameter here may be
changed after this has been run once and results are visible — see
docs/research-pipeline.md.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from indicators import attach_indicators
from engine import simulate
from variants import ALL_VARIANTS

CACHE_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "research" / "dca" / "btc_5m.csv"
RESULTS_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "research" / "dca" / "screen_results.csv"
FREQ_FLOOR_PER_MONTH = 10.0


def _sharpe(daily_returns: pd.Series) -> float:
    if daily_returns.std(ddof=0) == 0 or daily_returns.empty:
        return float("nan")
    return float(daily_returns.mean() / daily_returns.std(ddof=0) * np.sqrt(365))


def _half_split_metrics(baskets: pd.DataFrame, window_start, window_end):
    mid = window_start + (window_end - window_start) / 2
    h1 = baskets[baskets["exit_time"] < mid]
    h2 = baskets[baskets["exit_time"] >= mid]
    h1_months = (mid - window_start).days / 30.44
    h2_months = (window_end - mid).days / 30.44
    return {
        "h1_net_pnl": h1["net_pnl"].sum() if len(h1) else 0.0,
        "h2_net_pnl": h2["net_pnl"].sum() if len(h2) else 0.0,
        "h1_baskets_per_month": len(h1) / h1_months if h1_months > 0 else 0.0,
        "h2_baskets_per_month": len(h2) / h2_months if h2_months > 0 else 0.0,
    }


def _equity_sharpe(baskets: pd.DataFrame, window_start, window_end):
    if not len(baskets):
        return float("nan")
    days = pd.date_range(window_start, window_end, freq="D")
    daily_pnl = pd.Series(0.0, index=days)
    for _, b in baskets.iterrows():
        d = pd.Timestamp(b["exit_time"]).normalize()
        if d in daily_pnl.index:
            daily_pnl[d] += b["net_pnl"]
    equity = 1000.0 + daily_pnl.cumsum()
    daily_ret = equity.pct_change().dropna()
    return _sharpe(daily_ret)


def _buyhold_sharpe(price_df: pd.DataFrame, window_start, window_end):
    p = price_df[(price_df["time"] >= window_start) & (price_df["time"] <= window_end)]
    daily = p.set_index("time")["close"].resample("D").last().dropna()
    daily_ret = daily.pct_change().dropna()
    return _sharpe(daily_ret)


def main():
    raw = pd.read_csv(CACHE_PATH, parse_dates=["time"])
    raw = raw.sort_values("time").reset_index(drop=True)
    enriched = attach_indicators(raw)
    warm = enriched.dropna(subset=["ema200_1h", "atr14_1h_pct", "rsi_1d"]).reset_index(drop=True)

    window_start = warm["time"].iloc[0]
    window_end = warm["time"].iloc[-1]
    print(f"[screen] full simulate window: {window_start} -> {window_end}, {len(warm)} bars")

    bh_sharpe = _buyhold_sharpe(raw, window_start, window_end)
    print(f"[screen] buy&hold Sharpe over full window: {bh_sharpe:.3f}")

    rows = []
    for i, cfg in enumerate(ALL_VARIANTS):
        print(f"[screen] ({i+1}/{len(ALL_VARIANTS)}) running {cfg.name} ...")
        result = simulate(warm, cfg)
        baskets = pd.DataFrame(result["baskets"])
        if not len(baskets):
            rows.append({"name": cfg.name, "family": cfg.family, "n_baskets": 0, "verdict": "KILL_NO_TRADES"})
            continue

        wins = (baskets["net_pnl"] > 0).mean()
        split = _half_split_metrics(baskets, window_start, window_end)
        strat_sharpe = _equity_sharpe(baskets, window_start, window_end)
        sharpe_minus_bh = strat_sharpe - bh_sharpe if np.isfinite(strat_sharpe) else float("nan")

        freq_ok = (split["h1_baskets_per_month"] >= FREQ_FLOOR_PER_MONTH and
                   split["h2_baskets_per_month"] >= FREQ_FLOOR_PER_MONTH)
        h1_ok = split["h1_net_pnl"] > 0
        h2_ok = split["h2_net_pnl"] > 0
        sharpe_ok = np.isfinite(sharpe_minus_bh) and sharpe_minus_bh >= 0
        wr_ok = wins >= 0.50

        verdict = "PASS" if (freq_ok and h1_ok and h2_ok and sharpe_ok and wr_ok) else "KILL"
        reasons = []
        if not freq_ok:
            reasons.append("frequency_floor")
        if not h1_ok:
            reasons.append("h1<=0")
        if not h2_ok:
            reasons.append("h2<=0")
        if not sharpe_ok:
            reasons.append("sharpe_minus_buyhold<0")
        if not wr_ok:
            reasons.append("wr<0.50")

        rows.append({
            "name": cfg.name, "family": cfg.family, "n_baskets": len(baskets),
            "win_rate": round(wins, 4), "total_net_pnl": round(baskets["net_pnl"].sum(), 2),
            "avg_lots": round(baskets["n_lots"].mean(), 2), "avg_duration_h": round(baskets["duration_h"].mean(), 2),
            "h1_net_pnl": round(split["h1_net_pnl"], 2), "h2_net_pnl": round(split["h2_net_pnl"], 2),
            "h1_baskets_per_month": round(split["h1_baskets_per_month"], 2),
            "h2_baskets_per_month": round(split["h2_baskets_per_month"], 2),
            "sharpe_minus_buyhold": round(sharpe_minus_bh, 3) if np.isfinite(sharpe_minus_bh) else None,
            "verdict": verdict, "kill_reasons": ";".join(reasons),
        })

    out = pd.DataFrame(rows)
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(RESULTS_PATH, index=False)
    print(f"\n[screen] wrote {len(out)} rows -> {RESULTS_PATH}")
    print(out[["name", "family", "n_baskets", "win_rate", "total_net_pnl", "verdict", "kill_reasons"]].to_string())


if __name__ == "__main__":
    main()
