"""
Runs the pre-registered leveraged_token_rebal_v1 gate and appends the
result to research/KILL_LOG.md.

Usage: python3 run_gate.py

Pre-registration rule (same discipline as research/harness.py,
research/funding_carry/run_gate.py): gate.json, strategy.py, engine.py
and this file must be committed to git before running. Refuses
otherwise.

STANDING HOLD (2026-08-21): research/STATUS.md documents the research
program as suspended for new strategy families pending Fix 10 (ML
label-pipeline rebuild + locked holdout, gated on explicit approval per
CLAUDE.md). Leveraged-token rebalancing is a new strategy family under
this program's own definition. This gate was pre-registered under an
explicit, disclosed exception to record the design before any data was
inspected -- it must NOT be run until Fix 10 clears OR the user
explicitly authorizes running it as a further one-off exception. Do not
remove this notice when running; carry it into the KILL_LOG entry.

OVERRIDE LOGGED (2026-08-21): the user explicitly authorized running
this specific gate as a one-off exception. See research/STATUS.md
("Track 6" / "OVERRIDE LOGGED") and research/KILL_LOG.md for the full
rationale. Not a resumption of the general program; applies only to
this gate. (Note: the paragraph above says this gate "must NOT be run"
without authorization -- that condition has now been met. It is left
unedited above as the honest record of what was pre-registered before
this override.)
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
sys.path.insert(0, str(RESEARCH_DIR))

from data import fetch_ohlcv  # noqa: E402

import engine  # noqa: E402
import strategy  # noqa: E402

GATE_PATH = RESEARCH_DIR / "gates" / "leveraged_token_rebal_v1.json"
KILL_LOG = RESEARCH_DIR / "KILL_LOG.md"

_TRACKED_PATHS = [GATE_PATH, HERE / "strategy.py", HERE / "engine.py", HERE / "run_gate.py"]


def _check_committed() -> None:
    for p in _TRACKED_PATHS:
        result = subprocess.run(["git", "status", "--porcelain", str(p)],
                                 cwd=REPO_ROOT, capture_output=True, text=True)
        if result.stdout.strip():
            print(f"{p} not committed — pre-register before running.", file=sys.stderr)
            sys.exit(1)


def run_symbol(symbol: str, gate: dict) -> dict:
    df = fetch_ohlcv(symbol, gate["timeframe"], {"start": engine.DATA_START, "end": engine.DATA_END})
    cost = gate["cost_model"]["cost_per_side_pct"] / 100.0
    interval = gate["timeframe"]

    is_m = engine.windowed_metrics(df, strategy.positions, cost, interval, engine.IS_START, engine.IS_END)
    oos1_m = engine.windowed_metrics(df, strategy.positions, cost, interval, engine.OOS1_START, engine.OOS1_END)
    oos2_m = engine.windowed_metrics(df, strategy.positions, cost, interval, engine.OOS2_START, engine.OOS2_END)
    oos_m = engine.windowed_metrics(df, strategy.positions, cost, interval, engine.OOS_START, engine.OOS_END)

    print(f"  IS   {engine.IS_START}..{engine.IS_END}: {is_m}")
    print(f"  OOS1 {engine.OOS1_START}..{engine.OOS1_END}: {oos1_m}")
    print(f"  OOS2 {engine.OOS2_START}..{engine.OOS2_END}: {oos2_m}")
    print(f"  OOS(stitched) {engine.OOS_START}..{engine.OOS_END}: {oos_m}")

    n_iter = gate["negative_controls"]["n_iterations"]

    shuffled = engine.shuffled_price_control(
        df, strategy.positions, cost, interval, engine.OOS_START, engine.OOS_END, n_iter=n_iter
    )
    random_entry = engine.random_entry_control(
        df, cost, interval, engine.OOS_START, engine.OOS_END,
        n_trades=oos_m["num_trades"], hold_bars=strategy.HOLD_BARS,
        trailing_window=strategy.TRAILING_WINDOW, n_iter=n_iter,
    )

    beats_shuffled = engine.percentile_rank(oos_m["sharpe"], shuffled) >= 0.95
    beats_random = engine.percentile_rank(oos_m["sharpe"], random_entry) >= 0.95

    return dict(
        symbol=symbol, is_m=is_m, oos1_m=oos1_m, oos2_m=oos2_m, oos_m=oos_m,
        shuffled_p95=float(np.percentile(shuffled, 95)),
        random_entry_p95=float(np.percentile(random_entry, 95)),
        beats_shuffled=beats_shuffled, beats_random=beats_random,
    )


def evaluate(gate: dict, result: dict) -> tuple:
    c = gate["conditions"]
    oos1_pos = result["oos1_m"]["total_return"] > 0
    oos2_pos = result["oos2_m"]["total_return"] > 0
    checks = {
        "min_oos_trades_per_window": (result["oos1_m"]["num_trades"] >= c["min_oos_trades_per_window"]["value"]
                                       and result["oos2_m"]["num_trades"] >= c["min_oos_trades_per_window"]["value"]),
        "min_oos_trades_total": result["oos_m"]["num_trades"] >= c["min_oos_trades_total"]["value"],
        "min_oos_sharpe": result["oos_m"]["sharpe"] >= c["min_oos_sharpe"]["value"],
        "both_oos_windows_positive": oos1_pos and oos2_pos,
        "min_oos_win_rate": result["oos_m"]["win_rate"] >= c["min_oos_win_rate"]["value"],
        "beats_shuffled_price_control": result["beats_shuffled"],
        "beats_random_entry_control": result["beats_random"],
    }

    underpowered = (result["oos1_m"]["num_trades"] < c["min_oos_trades_per_window"]["value"]
                     or result["oos2_m"]["num_trades"] < c["min_oos_trades_per_window"]["value"])
    if underpowered:
        verdict = "INSUFFICIENT_POWER"
    else:
        verdict = "PASS" if all(checks.values()) else "KILL"

    return checks, verdict


def append_kill_log(gate_name: str, git_hash: str, gate: dict, per_symbol: dict, verdicts: dict) -> None:
    today = date.today().isoformat()
    overall = "PASS" if all(v == "PASS" for v in verdicts.values()) else (
        "INSUFFICIENT_POWER" if any(v == "INSUFFICIENT_POWER" for v in verdicts.values()) else "KILL"
    )
    lines = [
        "", "---", "",
        f"## {today} | {gate_name} | {git_hash[:8]}",
        "",
        f"**Gate:** {gate_name}  ",
        f"**Strategy:** {gate['strategy']}  ",
        f"**Symbols:** {', '.join(gate['symbols'])}  ",
        f"**Standing hold:** run under an explicit, disclosed exception to the "
        f"research-program suspension for new strategy families "
        f"(research/STATUS.md, Fix 10 gate) — see run_gate.py docstring.  ",
        "",
        f"### VERDICT: {overall}",
        "",
    ]
    for sym, checks in verdicts.items():
        lines.append(f"- **{sym}: {checks}**")
    with open(KILL_LOG, "a") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"\nAppended to {KILL_LOG.relative_to(REPO_ROOT)}")


def main():
    _check_committed()
    gate = json.loads(GATE_PATH.read_text())
    git_hash = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT,
                               capture_output=True, text=True).stdout.strip()

    print(f"Gate: leveraged_token_rebal_v1  commit: {git_hash[:8]}\n")
    print("!! STANDING HOLD: see run_gate.py docstring — confirm explicit authorization before proceeding.\n")

    per_symbol = {}
    verdicts = {}
    for symbol in gate["symbols"]:
        print(f"=== {symbol} ===")
        r = run_symbol(symbol, gate)
        checks, verdict = evaluate(gate, r)
        per_symbol[symbol] = r
        verdicts[symbol] = verdict
        print(f"  checks: {checks}")
        print(f"  verdict: {verdict}\n")

    append_kill_log("leveraged_token_rebal_v1", git_hash, gate, per_symbol, verdicts)


if __name__ == "__main__":
    main()
