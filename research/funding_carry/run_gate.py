"""
Runs the pre-registered funding-carry gate (research/gates/funding_carry_dn_v1.json)
and prints the full report used for the KILL_LOG entry.

Usage: python3 run_gate.py
"""

import json
from pathlib import Path

from engine import run_carry, half_split_pnl, TARGET_NOTIONAL, LEVERAGE
from stress import funding_sign_flip, named_episode_check, worst_adverse_move_scan, margin_survival_check

GATE_PATH = Path(__file__).resolve().parent.parent / "gates" / "funding_carry_dn_v1.json"
SYMBOLS = ("BTCUSDT", "ETHUSDT")
LEVERAGE_SWEEP = (0.05, 0.1, 0.15, 0.2, 0.3, 0.5, 1.0, 2.0, 3.0, 5.0)


def main():
    gate = json.loads(GATE_PATH.read_text())
    print(f"GATE: {gate['strategy']}  leverage={gate['leverage']}x  "
          f"cross_margin={gate['cross_margin']}  notional/leg=${gate['target_notional_per_leg_usd']}\n")

    overall_pass = True
    per_symbol = {}

    for sym in SYMBOLS:
        print(f"{'=' * 78}\n{sym}\n{'=' * 78}")

        # --- primary gated backtest ---
        r = run_carry(sym, leverage=LEVERAGE, cross_margin=False)
        h1, h2 = half_split_pnl(r)
        yield_pass = r.annualized_yield_pct > 15.0
        print(f"\n[Base backtest] {r.years:.2f}y, {len(r.bars)} funding bars")
        print(f"  funding: ${r.total_funding_usd:+.2f}  basis: ${r.total_basis_usd:+.2f}  "
              f"cost: ${r.total_cost_usd:.2f}  rebalances: {r.n_rebalances}")
        print(f"  net PnL: ${r.net_pnl_usd:+.2f}  capital deployed: ${r.capital_deployed_usd:.2f}")
        print(f"  ANNUALIZED YIELD: {r.annualized_yield_pct:+.2f}%  (gate: >15.0%)  -> {'PASS' if yield_pass else 'FAIL'}")
        print(f"  h1 net: ${h1:+.2f}  h2 net: ${h2:+.2f}")
        print(f"  min margin ratio over full history: {r.min_margin_ratio:.4f}  "
              f"liquidated: {r.liquidated}" + (f" at {r.liquidation_time}" if r.liquidated else ""))

        # --- stress (a) funding sign-flip ---
        fs = funding_sign_flip(sym, target_notional=TARGET_NOTIONAL)
        worst_streak_drag = fs["worst_deepest"]["drag_usd"].min() if len(fs["worst_deepest"]) else 0.0
        stress_a_survives = (worst_streak_drag > -r.capital_deployed_usd) and (fs["synthetic_14d_drag_usd"] > -r.capital_deployed_usd)
        print(f"\n[Stress a] pct bars negative funding: {fs['pct_negative']:.1f}%  "
              f"worst real streak drag: ${worst_streak_drag:+.2f}  "
              f"synthetic 14d flip drag: ${fs['synthetic_14d_drag_usd']:+.2f}  -> "
              f"{'SURVIVES' if stress_a_survives else 'FAILS (drains margin)'}")

        # --- stress (b) named episodes, both directions ---
        episodes = named_episode_check(sym, leverage=LEVERAGE)
        stress_b_survives = all(not e.get("would_liquidate", False) for e in episodes if e["available"])
        print(f"\n[Stress b] named-episode 24-48h freeze check (leverage={LEVERAGE}x):")
        for e in episodes:
            if not e["available"]:
                print(f"  {e['episode']}: no data")
                continue
            print(f"  {e['episode']}: up {e['max_up_pct']:+.1f}% / down -{e['max_down_pct']:.1f}%  "
                  f"perp-leg margin ratio after up-move: {e['margin_ratio_after_up']:.3f}  "
                  f"{'LIQUIDATED' if e['would_liquidate'] else 'survives'}")
        print(f"  -> {'SURVIVES' if stress_b_survives else 'FAILS'}")

        # --- stress (c) worst adverse (up) move + full-history sim liquidation ---
        stress_c_survives = not r.liquidated
        print(f"\n[Stress c] full-history-sim liquidation check (the actual binding test): "
              f"{'SURVIVES' if stress_c_survives else 'LIQUIDATED — FAILS'}")
        for h in (24, 48):
            w = worst_adverse_move_scan(sym, h)
            s = margin_survival_check(sym, w["worst_up_pct"], leverage=LEVERAGE)
            print(f"  worst {h}h up-move (isolated-window check): {w['worst_up_pct']:.1f}% "
                  f"({w['window_start']} .. {w['window_end']}) -> "
                  f"{'LIQUIDATED' if s['would_liquidate'] else 'survives'} at {LEVERAGE}x")

        symbol_pass = yield_pass and stress_a_survives and stress_b_survives and stress_c_survives
        overall_pass = overall_pass and symbol_pass
        per_symbol[sym] = dict(yield_pct=r.annualized_yield_pct, yield_pass=yield_pass,
                                stress_a=stress_a_survives, stress_b=stress_b_survives,
                                stress_c=stress_c_survives, symbol_pass=symbol_pass)

        # --- leverage sensitivity (informational, not gating) ---
        print(f"\n[Leverage sensitivity, informational] cross_margin=False:")
        for lev in LEVERAGE_SWEEP:
            rl = run_carry(sym, leverage=lev, cross_margin=False)
            print(f"  lev={lev:>4}x  capital=${rl.capital_deployed_usd:>8,.0f}  "
                  f"yield={rl.annualized_yield_pct:+6.2f}%  liquidated={rl.liquidated}"
                  + (f" @ {rl.liquidation_time.date()}" if rl.liquidated else ""))
        print()

    print(f"\n{'=' * 78}\nGATE SUMMARY\n{'=' * 78}")
    for sym, r in per_symbol.items():
        print(f"{sym}: yield {r['yield_pct']:+.2f}% ({'PASS' if r['yield_pass'] else 'FAIL'})  "
              f"stress_a={'PASS' if r['stress_a'] else 'FAIL'}  "
              f"stress_b={'PASS' if r['stress_b'] else 'FAIL'}  "
              f"stress_c={'PASS' if r['stress_c'] else 'FAIL'}  "
              f"-> {'PASS' if r['symbol_pass'] else 'KILL'}")
    print(f"\nVERDICT: {'PASS' if overall_pass else 'KILL'}")


if __name__ == "__main__":
    main()
