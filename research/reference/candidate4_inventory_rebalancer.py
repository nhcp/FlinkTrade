"""
Candidate 4 — Inventory Rebalancer screen (June 2026).

Mechanism: hold a target 50% BTC / 50% cash allocation. Each day, if BTC's
share of total portfolio value has drifted beyond +/-X% from 50%, rebalance
back to 50/50 (sell BTC if overweight, buy BTC if underweight). No price
prediction, no entry signal -- purely mechanical drift-triggered rebalancing.

Step 1: firing-frequency check at drift thresholds 5%/10%/15% on the BTC
price history alone (no trading yet) -- how often would each threshold
actually trigger a rebalance.

Step 2: Fast-Kill screen -- single-window backtest with real round-trip
costs (from CLAUDE.md cost structure: taker 0.29% of notional per rebalance
trade) on whichever threshold has a reasonable firing frequency. Compares
against plain buy-and-hold BTC over the same window.

Read-only: only talks to Kraken's public futures charts API and writes its
own output file. Does not touch state.json, trades.json, or any live config.
"""
import sys
sys.path.insert(0, '.')

import json
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import requests

SYMBOL = 'PI_XBTUSD'
CHARTS_URL = 'https://futures.kraken.com/api/charts/v1/trade'
FETCH_DAYS = 365 * 5  # full available history (~5y)

DRIFT_THRESHOLDS = [0.05, 0.10, 0.15]

# Cost structure per CLAUDE.md: taker round-trip $2.90 at $1,000 notional
# = 0.29% of notional. Each rebalance trade (the leg back to 50/50) is one
# taker fill, so we charge half the round-trip (one-way) on the traded notional.
TAKER_ROUNDTRIP_PCT = 0.0029
TAKER_ONEWAY_PCT = TAKER_ROUNDTRIP_PCT / 2

OUT_PATH = 'data/candidate4_rebalancer_result.json'


def fetch_daily_candles() -> pd.DataFrame:
    now_s = int(time.time())
    start_s = now_s - FETCH_DAYS * 86400
    print(f"Fetching daily {SYMBOL} candles from {datetime.fromtimestamp(start_s, tz=timezone.utc)} to now...")
    r = requests.get(f"{CHARTS_URL}/{SYMBOL}/1d", params={"from": start_s, "to": now_s}, timeout=20)
    r.raise_for_status()
    data = r.json()
    candles = data.get("candles", [])
    if not candles:
        raise RuntimeError("No candles returned.")
    df = pd.DataFrame(candles)
    df["time"] = pd.to_datetime(df["time"], unit="ms", utc=True)
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.sort_values("time").reset_index(drop=True).dropna(subset=["close"])
    print(f"Got {len(df)} daily candles: {df['time'].iloc[0]} -> {df['time'].iloc[-1]}")
    return df[["time", "open", "high", "low", "close", "volume"]]


# ── Step 1: firing frequency, no trading ─────────────────────────────────

def firing_frequency(df: pd.DataFrame, threshold: float) -> dict:
    """Simulate BTC value drifting from a 50/50 start with NO rebalancing,
    and count how often |btc_share - 0.5| would cross the threshold if we
    were checking once per day and resetting to 50/50 each time it fires."""
    btc_units = 0.5 / df["close"].iloc[0]
    cash = 0.5
    triggers = []
    for i in range(len(df)):
        price = df["close"].iloc[i]
        btc_val = btc_units * price
        total = btc_val + cash
        btc_share = btc_val / total
        if abs(btc_share - 0.5) >= threshold:
            triggers.append(i)
            # rebalance back to 50/50 (frequency check only, no costs)
            target_btc_val = 0.5 * total
            btc_units = target_btc_val / price
            cash = total - target_btc_val
    n = len(triggers)
    span_days = (df["time"].iloc[-1] - df["time"].iloc[0]).days
    gaps = np.diff(triggers) if n > 1 else np.array([])
    return {
        "threshold_pct": threshold * 100,
        "n_triggers": n,
        "span_days": span_days,
        "avg_days_between_triggers": float(gaps.mean()) if len(gaps) else None,
        "median_days_between_triggers": float(np.median(gaps)) if len(gaps) else None,
        "triggers_per_year": round(n / (span_days / 365.25), 2) if span_days else None,
    }


# ── Step 2: Fast-Kill backtest with real costs vs buy-and-hold ──────────

def backtest_rebalancer(df: pd.DataFrame, threshold: float) -> dict:
    start_price = df["close"].iloc[0]
    btc_units = 0.5 / start_price
    cash = 0.5
    equity_curve = []
    trade_pnls = []  # pnl of the round-trip implied by each rebalance event
    n_trades = 0
    total_cost = 0.0

    prev_total = 1.0
    for i in range(len(df)):
        price = df["close"].iloc[i]
        btc_val = btc_units * price
        total = btc_val + cash
        btc_share = btc_val / total

        if abs(btc_share - 0.5) >= threshold:
            target_btc_val = 0.5 * total
            traded_notional = abs(target_btc_val - btc_val)
            cost = traded_notional * TAKER_ONEWAY_PCT
            total -= cost
            total_cost += cost
            target_btc_val = 0.5 * total
            btc_units = target_btc_val / price
            cash = total - target_btc_val
            n_trades += 1
            trade_pnls.append(total - prev_total)
            prev_total = total

        equity_curve.append(total)

    final_total = equity_curve[-1]
    strategy_return = final_total - 1.0

    bh_return = (df["close"].iloc[-1] / start_price) - 1.0

    wins = [p for p in trade_pnls if p > 0]
    losses = [p for p in trade_pnls if p < 0]
    gross_profit = sum(wins)
    gross_loss = abs(sum(losses))
    pf = (gross_profit / gross_loss) if gross_loss > 0 else float('inf') if gross_profit > 0 else None

    return {
        "threshold_pct": threshold * 100,
        "n_rebalance_trades": n_trades,
        "total_cost_pct_of_initial": round(total_cost * 100, 4),
        "strategy_total_return_pct": round(strategy_return * 100, 2),
        "buy_and_hold_return_pct": round(bh_return * 100, 2),
        "beats_buy_and_hold": strategy_return > bh_return,
        "profit_factor": pf,
        "n_trade_events_for_pf": len(trade_pnls),
        "gross_profit": round(gross_profit, 6),
        "gross_loss": round(gross_loss, 6),
    }


def main():
    df = fetch_daily_candles()

    print("\n=== STEP 1: Firing frequency ===")
    step1_results = []
    for t in DRIFT_THRESHOLDS:
        res = firing_frequency(df, t)
        step1_results.append(res)
        print(f"  threshold={t*100:.0f}%: {res['n_triggers']} triggers over {res['span_days']}d "
              f"({res['triggers_per_year']}/yr, median gap {res['median_days_between_triggers']}d)")

    # pick threshold with "reasonable" frequency for step 2: prefer the one
    # closest to ~6-15 triggers/yr (enough events to be meaningful, not so
    # frequent that costs dominate). Fall back to 10% if none qualify.
    candidates = [r for r in step1_results if r['triggers_per_year'] and 4 <= r['triggers_per_year'] <= 20]
    chosen = candidates[0] if candidates else next(r for r in step1_results if r['threshold_pct'] == 10.0)
    chosen_threshold = chosen['threshold_pct'] / 100
    print(f"\nChosen threshold for Step 2: {chosen['threshold_pct']:.0f}%")

    print("\n=== STEP 2: Fast-Kill screen (single window, real costs) ===")
    step2_result = backtest_rebalancer(df, chosen_threshold)
    for k, v in step2_result.items():
        print(f"  {k}: {v}")

    out = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "data_window": {
            "start": df["time"].iloc[0].isoformat(),
            "end": df["time"].iloc[-1].isoformat(),
            "n_candles": len(df),
        },
        "step1_firing_frequency": step1_results,
        "chosen_threshold_pct": chosen['threshold_pct'],
        "step2_fast_kill": step2_result,
    }
    with open(OUT_PATH, 'w') as f:
        json.dump(out, f, indent=2, default=str)
    print(f"\nWrote results to {OUT_PATH}")


if __name__ == '__main__':
    main()
