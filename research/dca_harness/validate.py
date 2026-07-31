"""
Integration test: run the D5 control (unmodified live rule) through the new
engine over the exact real live window and diff it against the real
28-basket dataset from data/strategy_lab/state.db (real_baskets.py).

This has to run — and its results have to be reported honestly, mismatches
included — before any other variant's result in this program is trusted.
"""
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from indicators import attach_indicators
from engine import simulate
from variants import D5_CONTROL
from real_baskets import load_real_baskets

CACHE_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "research" / "dca" / "btc_5m.csv"
WINDOW_START = pd.Timestamp("2026-06-14T00:00:00Z")
WINDOW_END = pd.Timestamp("2026-07-31T16:00:00Z")


def main():
    raw = pd.read_csv(CACHE_PATH, parse_dates=["time"])
    raw = raw.sort_values("time").reset_index(drop=True)
    print(f"[validate] cached history: {raw['time'].min()} -> {raw['time'].max()}, {len(raw)} rows")

    enriched = attach_indicators(raw)
    window = enriched[(enriched["time"] >= WINDOW_START) & (enriched["time"] <= WINDOW_END)].reset_index(drop=True)
    print(f"[validate] simulation window: {len(window)} 5m bars, {WINDOW_START} -> {WINDOW_END}")

    result = simulate(window, D5_CONTROL)
    sim_baskets = pd.DataFrame(result["baskets"])
    real_baskets = load_real_baskets()

    print("\n=== SIMULATED (D5, engine, 5m) ===")
    print(f"n baskets: {len(sim_baskets)}")
    if len(sim_baskets):
        print(sim_baskets["exit_reason"].value_counts())
        print(f"win rate (profit_target/total): "
              f"{(sim_baskets['exit_reason']=='dca_profit_target').mean():.3f}")
        print(f"total net pnl: {sim_baskets['net_pnl'].sum():.2f}")
        print(f"avg lots: {sim_baskets['n_lots'].mean():.2f}, avg duration_h: {sim_baskets['duration_h'].mean():.2f}")

    print("\n=== REAL (state.db, live) ===")
    print(f"n baskets: {len(real_baskets)}")
    print(real_baskets["exit_reason"].value_counts())
    real_wr = real_baskets["exit_reason"].isin(["dca_profit_target", "dca_profit_target_untagged"]).mean()
    print(f"win rate: {real_wr:.3f}")
    print(f"total pnl (gross, no cost model applied live-side): {real_baskets['basket_pnl'].sum():.2f}")
    print(f"avg lots: {real_baskets['n_lots'].mean():.2f}, avg duration_h: {real_baskets['duration_h'].mean():.2f}")

    print("\n=== DELTA (report honestly, do not paper over) ===")
    print(f"basket count: sim={len(sim_baskets)} real={len(real_baskets)} "
          f"delta={len(sim_baskets)-len(real_baskets)}")
    if len(sim_baskets):
        print(f"win rate: sim={(sim_baskets['exit_reason']=='dca_profit_target').mean():.3f} "
              f"real={real_wr:.3f}")

    sim_baskets.to_csv(Path(__file__).resolve().parent.parent.parent / "data" / "research" / "dca" / "d5_sim_baskets_validation_window.csv", index=False)


if __name__ == "__main__":
    main()
