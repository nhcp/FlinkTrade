#!/usr/bin/env python3
"""
convert_state_10k_to_1k.py

Proportionally converts all dollar amounts in data/strategy_lab/state.json
by factor 0.1 (÷10) to change the starting balance from $10,000 to $1,000.

Run from the FlinkTrade root directory:
  python3 convert_state_10k_to_1k.py

Fields converted (÷10):
  - global_drawdown_threshold (top-level)
  - Per strategy: balance, drawdown_threshold
  - Per closed trade: pnl
  - Per open position: quantity, dca_cost (if present)

Fields NOT converted:
  - entry_price, exit_price, stop_loss, take_profit, trailing_stop_price, atr
  - pnl_pct  (percentage — invariant under proportional scaling)
  - All timestamps, strings, booleans, IDs, reasons
  - current_regime (market price/indicator data)
  - volatile_pause_settings
"""

import json
import copy
import shutil
from datetime import datetime
from pathlib import Path

STATE_PATH = Path('data/strategy_lab/state.json')
FACTOR = 0.1


def _d(v, decimals=2):
    """Divide value by 10, rounded to given decimal places. Returns None for None."""
    return None if v is None else round(v * FACTOR, decimals)


def convert(state: dict):
    """Return (new_state, list_of_change_lines). Does not modify the input."""
    s = copy.deepcopy(state)
    log = []

    # ── Top-level threshold ────────────────────────────────────────────────────
    if 'global_drawdown_threshold' in s:
        old = s['global_drawdown_threshold']
        s['global_drawdown_threshold'] = _d(old)
        log.append(f"global_drawdown_threshold:  {old:>10.2f}  →  {s['global_drawdown_threshold']:>8.2f}")

    # ── Per-strategy ──────────────────────────────────────────────────────────
    for key in sorted(s.keys(), key=lambda k: int(k) if k.isdigit() else 999):
        if not key.isdigit():
            continue
        sid = int(key)
        st  = s[key]

        # Balance
        old_bal = st.get('balance', 0)
        st['balance'] = _d(old_bal)
        log.append(f"S{sid:>2} balance:             {old_bal:>12.2f}  →  {st['balance']:>10.2f}")

        # Per-strategy drawdown threshold
        if 'drawdown_threshold' in st:
            old_dt = st['drawdown_threshold']
            st['drawdown_threshold'] = _d(old_dt)
            log.append(f"S{sid:>2} drawdown_threshold:  {old_dt:>12.2f}  →  {st['drawdown_threshold']:>10.2f}")

        # Closed trades — pnl only (pnl_pct is a ratio, unchanged by proportional scaling)
        n_trades = 0
        for t in st.get('trades', []):
            if 'pnl' in t and t['pnl'] is not None:
                t['pnl'] = _d(t['pnl'])
                n_trades += 1
        if n_trades:
            log.append(f"S{sid:>2} trades:              {n_trades} closed-trade pnl values converted")

        # Open positions — quantity (sizing) and dca_cost (dollar cost basis)
        for pk, pos in st.get('positions', {}).items():
            label = pk[:25]
            if 'quantity' in pos and pos['quantity'] is not None:
                old_qty = pos['quantity']
                pos['quantity'] = _d(old_qty, decimals=8)
                log.append(f"S{sid:>2} pos [{label:<25}] qty       {old_qty:.8f}  →  {pos['quantity']:.8f}")
            if 'dca_cost' in pos and pos['dca_cost'] is not None:
                old_dca = pos['dca_cost']
                pos['dca_cost'] = _d(old_dca)
                log.append(f"S{sid:>2} pos [{label:<25}] dca_cost  {old_dca:.2f}  →  {pos['dca_cost']:.2f}")

    return s, log


def verify(new_state: dict) -> list[str]:
    results = []

    def check(label, expected, got, tol=0.02):
        ok = abs(got - expected) <= tol
        results.append(f"  {'OK' if ok else 'FAIL':4s}  {label:<45} expected {expected:>10.2f}  got {got:>10.2f}")

    # S8 balance: $12,696.66 ÷ 10 = $1,269.67
    s8_bal = new_state.get('8', {}).get('balance', -1)
    check("S8 balance", 1269.67, s8_bal)

    # global_drawdown_threshold: $2,000 ÷ 10 = $200
    gdt = new_state.get('global_drawdown_threshold', -1)
    check("global_drawdown_threshold", 200.0, gdt)

    # S8 drawdown_threshold: $2,000 ÷ 10 = $200
    s8_dt = new_state.get('8', {}).get('drawdown_threshold', -1)
    check("S8 drawdown_threshold", 200.0, s8_dt)

    # S18 first DCA position dca_cost: $100 ÷ 10 = $10
    s18_positions = new_state.get('18', {}).get('positions', {})
    if s18_positions:
        first_pos = next(iter(s18_positions.values()))
        dca = first_pos.get('dca_cost', -1)
        if dca != -1:
            check("S18 first pos dca_cost", 10.0, dca)
        else:
            results.append("  SKIP  S18 dca_cost not found in first position")
    else:
        results.append("  SKIP  S18 has no open positions")

    return results


def main():
    if not STATE_PATH.exists():
        print(f"ERROR: {STATE_PATH} not found.")
        print("Run this script from the FlinkTrade root directory (~/FlinkTrade).")
        return

    print(f"Reading {STATE_PATH} ...\n")
    with open(STATE_PATH) as f:
        state = json.load(f)

    new_state, changes = convert(state)

    print("=== CHANGES PREVIEW ===")
    for line in changes:
        print(line)

    print("\n=== VERIFICATION ===")
    for line in verify(new_state):
        print(line)

    print(f"\nTotal items changed: {len(changes)}")

    ans = input("\nWrite to state.json? Type 'yes' to confirm: ").strip().lower()
    if ans != 'yes':
        print("Aborted. No changes written.")
        return

    backup = str(STATE_PATH) + f".backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    shutil.copy(STATE_PATH, backup)
    print(f"Backup saved: {backup}")

    with open(STATE_PATH, 'w') as f:
        json.dump(new_state, f, indent=2, default=str)
    print("Done. state.json updated.")


if __name__ == '__main__':
    main()
