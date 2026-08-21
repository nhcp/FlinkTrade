"""
Runs the pre-registered ts_momentum_weekly_v1 gate (10 variants: 5
lookback_weeks x 2 signal_types, each scored against BTCUSDT and
ETHUSDT independently) and appends the result to research/KILL_LOG.md.

Usage: python3 run_gate.py

Pre-registration rule (same discipline as research/harness.py,
leveraged_token_rebal/run_gate.py, vrp_regime_gated/run_gate.py):
gate.json, strategy.py, engine.py, data.py, and this file must be
committed to git before running. Refuses otherwise.

STANDING HOLD: research/STATUS.md documents the research program as
suspended for new strategy families pending Fix 10 (ML label-pipeline
rebuild + locked holdout, gated on explicit approval per CLAUDE.md).
Single-asset weekly time-series momentum is judged a new strategy
family under this program's own definition -- the task brief's premise
of an already-tested cross-sectional momentum baseline (commit
2e60ab3, INSUFFICIENT_POWER at 51/60 OOS weeks) was checked directly
and found not to exist anywhere in this repo; the only real prior is
dual_momentum (hourly, dual-horizon, KILLed both symbols), which this
pilot differentiates from explicitly -- see gates/ts_momentum_weekly_v1.json
_readme. This gate was pre-registered under an explicit, disclosed
exception to record the design before any data was inspected -- it
must NOT be run until Fix 10 clears OR the user explicitly authorizes
running it as a further one-off exception. Do not remove this notice
when running; carry it into the KILL_LOG entry.

OVERRIDE LOGGED (2026-08-21): the user explicitly authorized running
this specific gate as a one-off exception, given the choice among
override / pre-register-only / stop. Same rationale class as Track 6/7:
ts_momentum_weekly_v1 is a fixed-rule, mechanically-triggered strategy
(trailing-return-sign or MA-slope signal, no training data, no label of
any kind in its inputs or logic) -- Fix 10's scope (the ML SL/TP-label
pipeline used by S7/S9/S33/S34/S43/S51) does not touch it. This is
**not** a resumption of the general program and does **not** lift the
suspension for any other new strategy family -- it applies only to
ts_momentum_weekly_v1. See research/STATUS.md ("Track 8") and
research/KILL_LOG.md for the full rationale.
"""

import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RESEARCH_DIR = HERE.parent
REPO_ROOT = RESEARCH_DIR.parent
# Deliberately NOT sys.path.insert(0, RESEARCH_DIR): research/ has its own
# data.py, and inserting it at index 0 would shadow this family's local
# data.py (import data below would resolve to the wrong module, missing
# fetch_weekly) -- see engine.py's module docstring for the same
# data/harness collision this avoids. HERE is already on sys.path
# (script's own directory), which is all `import data`/`strategy`/`engine`
# below need.

import data     # noqa: E402  (this family's own data.py -- weekly resample wrapper)
import engine   # noqa: E402
import strategy # noqa: E402

GATE_PATH = RESEARCH_DIR / "gates" / "ts_momentum_weekly_v1.json"
KILL_LOG = RESEARCH_DIR / "KILL_LOG.md"

_TRACKED_PATHS = [GATE_PATH, HERE / "strategy.py", HERE / "engine.py",
                   HERE / "data.py", HERE / "run_gate.py"]


def _check_committed() -> None:
    for p in _TRACKED_PATHS:
        result = subprocess.run(["git", "status", "--porcelain", str(p)],
                                 cwd=REPO_ROOT, capture_output=True, text=True)
        if result.stdout.strip():
            print(f"{p} not committed — pre-register before running.", file=sys.stderr)
            sys.exit(1)


def run_variant(symbol: str, weekly_df, lookback_weeks: int, signal_type: str, cost: float) -> dict:
    pos_fn = strategy.make_positions_fn(lookback_weeks, signal_type)

    oos1_m = engine.windowed_metrics(weekly_df, pos_fn, cost, engine.OOS1_START, engine.OOS1_END)
    oos2_m = engine.windowed_metrics(weekly_df, pos_fn, cost, engine.OOS2_START, engine.OOS2_END)
    oos_m = engine.windowed_metrics(weekly_df, pos_fn, cost, engine.OOS_START, engine.OOS_END)

    return dict(symbol=symbol, oos1_m=oos1_m, oos2_m=oos2_m, oos_m=oos_m)


def run_negative_controls(weekly_df, lookback_weeks: int, signal_type: str, cost: float,
                           oos_num_trades: int, n_iter: int) -> dict:
    pos_fn = strategy.make_positions_fn(lookback_weeks, signal_type)
    warmup = lookback_weeks * 2 if signal_type == "ma_slope" else lookback_weeks

    shuffled = engine.shuffled_price_control(
        weekly_df, pos_fn, cost, engine.OOS_START, engine.OOS_END, n_iter=n_iter
    )
    random_entry = engine.random_entry_control(
        weekly_df, cost, engine.OOS_START, engine.OOS_END,
        n_trades=oos_num_trades, min_start_idx=warmup, n_iter=n_iter,
    )
    return dict(shuffled=shuffled, random_entry=random_entry)


def evaluate(gate: dict, oos1_m: dict, oos2_m: dict, oos_m: dict,
             beats_shuffled: bool, beats_random: bool) -> tuple:
    c = gate["conditions"]
    oos1_pos = oos1_m["total_return"] > 0
    oos2_pos = oos2_m["total_return"] > 0
    sharpe_minus_bh = oos_m["sharpe"] - oos_m["bh_sharpe"]

    checks = {
        "min_oos_trades_per_window": (oos1_m["num_trades"] >= c["min_oos_trades_per_window"]["value"]
                                       and oos2_m["num_trades"] >= c["min_oos_trades_per_window"]["value"]),
        "min_oos_trades_total": oos_m["num_trades"] >= c["min_oos_trades_total"]["value"],
        "min_oos_sharpe": oos_m["sharpe"] >= c["min_oos_sharpe"]["value"],
        "sharpe_minus_buyhold": sharpe_minus_bh >= c["sharpe_minus_buyhold"]["value"],
        "both_oos_windows_positive": oos1_pos and oos2_pos,
        "min_oos_win_rate": oos_m["win_rate"] >= c["min_oos_win_rate"]["value"],
        "beats_shuffled_price_control": beats_shuffled,
        "beats_random_entry_control": beats_random,
    }

    underpowered = (oos1_m["num_trades"] < c["min_oos_trades_per_window"]["value"]
                     or oos2_m["num_trades"] < c["min_oos_trades_per_window"]["value"])
    if underpowered:
        verdict = "INSUFFICIENT_POWER"
    else:
        verdict = "PASS" if all(checks.values()) else "KILL"

    return checks, verdict, sharpe_minus_bh


def append_kill_log(gate_name: str, git_hash: str, gate: dict, all_results: list) -> None:
    today = date.today().isoformat()
    n_pass = sum(1 for r in all_results if r["overall_verdict"] == "PASS")
    n_kill = sum(1 for r in all_results if r["overall_verdict"] == "KILL")
    n_ip = sum(1 for r in all_results if r["overall_verdict"] == "INSUFFICIENT_POWER")

    lines = [
        "", "---", "",
        f"## {today} | {gate_name} | {git_hash[:8]}",
        "",
        f"**Gate:** {gate_name}  ",
        f"**Strategy:** {gate['strategy']}  ",
        f"**Symbols:** {', '.join(gate['symbols'])}  ",
        f"**Variants:** {len(all_results)} (5 lookback_weeks x 2 signal_types)  ",
        f"**Standing hold:** run under an explicit, disclosed exception to the "
        f"research-program suspension for new strategy families "
        f"(research/STATUS.md, Fix 10 gate) — see run_gate.py docstring.  ",
        f"**Task-brief premise check:** no commit 2e60ab3 and no cross-sectional "
        f"momentum test of any kind found anywhere in this repo (checked directly "
        f"at pre-registration time) — see gates/ts_momentum_weekly_v1.json _readme.  ",
        "",
        f"### Screen summary: {n_pass}/{len(all_results)} PASS, {n_kill}/{len(all_results)} KILL, "
        f"{n_ip}/{len(all_results)} INSUFFICIENT_POWER",
        "",
        "| Lookback | Signal | Symbol | OOS1 Tr | OOS2 Tr | OOS Sharpe | BH Sharpe | Sh-BH | Win% | vs Shuf | vs Rand | Verdict |",
        "|----------|--------|--------|---------|---------|-----------|-----------|-------|------|---------|---------|---------|",
    ]
    for r in all_results:
        for sym_r in r["per_symbol"]:
            lines.append(
                f"| {r['lookback_weeks']}w | {r['signal_type']} | {sym_r['symbol']} | "
                f"{sym_r['oos1_m']['num_trades']} | {sym_r['oos2_m']['num_trades']} | "
                f"{sym_r['oos_m']['sharpe']:+.2f} | {sym_r['oos_m']['bh_sharpe']:+.2f} | "
                f"{sym_r['sharpe_minus_bh']:+.2f} | {sym_r['oos_m']['win_rate']*100:.1f} | "
                f"{'Y' if sym_r['beats_shuffled'] else 'N'} | {'Y' if sym_r['beats_random'] else 'N'} | "
                f"{sym_r['verdict']} |"
            )
    lines += ["", f"### VERDICT: {n_pass}/{len(all_results)} PASS ({n_kill} KILL, {n_ip} INSUFFICIENT_POWER)", ""]

    with open(KILL_LOG, "a") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"\nAppended to {KILL_LOG.relative_to(REPO_ROOT)}")


def main():
    _check_committed()
    gate = json.loads(GATE_PATH.read_text())
    git_hash = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT,
                               capture_output=True, text=True).stdout.strip()

    print(f"Gate: ts_momentum_weekly_v1  commit: {git_hash[:8]}\n")
    print("!! STANDING HOLD: see run_gate.py docstring — confirm explicit authorization before proceeding.\n")

    cost = gate["cost_model"]["cost_per_side"]
    n_iter = gate["negative_controls"]["n_iterations"]

    weekly_dfs = {sym: data.fetch_weekly(sym) for sym in gate["symbols"]}

    all_results = []
    for lookback_weeks in strategy.LOOKBACKS_WEEKS:
        for signal_type in strategy.SIGNAL_TYPES:
            print(f"=== lookback={lookback_weeks}w signal={signal_type} ===")
            per_symbol = []
            symbol_verdicts = []
            for symbol in gate["symbols"]:
                wdf = weekly_dfs[symbol]
                r = run_variant(symbol, wdf, lookback_weeks, signal_type, cost)
                ctrl = run_negative_controls(wdf, lookback_weeks, signal_type, cost,
                                              r["oos_m"]["num_trades"], n_iter)
                beats_shuffled = engine.percentile_rank(r["oos_m"]["sharpe"], ctrl["shuffled"]) >= 0.95
                beats_random = engine.percentile_rank(r["oos_m"]["sharpe"], ctrl["random_entry"]) >= 0.95

                checks, verdict, sharpe_minus_bh = evaluate(
                    gate, r["oos1_m"], r["oos2_m"], r["oos_m"], beats_shuffled, beats_random
                )
                r.update(checks=checks, verdict=verdict, sharpe_minus_bh=sharpe_minus_bh,
                         beats_shuffled=beats_shuffled, beats_random=beats_random)
                per_symbol.append(r)
                symbol_verdicts.append(verdict)
                print(f"  {symbol}: OOS1 tr={r['oos1_m']['num_trades']} OOS2 tr={r['oos2_m']['num_trades']} "
                      f"Sharpe={r['oos_m']['sharpe']:+.2f} BH={r['oos_m']['bh_sharpe']:+.2f} "
                      f"verdict={verdict}")

            if any(v == "INSUFFICIENT_POWER" for v in symbol_verdicts):
                overall_verdict = "INSUFFICIENT_POWER"
            elif all(v == "PASS" for v in symbol_verdicts):
                overall_verdict = "PASS"
            else:
                overall_verdict = "KILL"

            all_results.append(dict(lookback_weeks=lookback_weeks, signal_type=signal_type,
                                     per_symbol=per_symbol, overall_verdict=overall_verdict))
            print(f"  -> variant verdict: {overall_verdict}\n")

    append_kill_log("ts_momentum_weekly_v1", git_hash, gate, all_results)


if __name__ == "__main__":
    main()
