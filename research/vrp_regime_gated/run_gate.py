"""
Runs the pre-registered vrp_regime_gated_v1 gate and appends the result to
research/KILL_LOG.md.

Usage: python3 run_gate.py

Pre-registration rule (same discipline as research/harness.py,
research/funding_carry/run_gate.py, research/leveraged_token_rebal/run_gate.py):
gate.json, strategy.py, engine.py, data.py and this file must be committed
to git before running. Refuses otherwise.

STANDING HOLD: research/STATUS.md documents the research program as
suspended for new strategy families pending Fix 10 (ML label-pipeline
rebuild + locked holdout, gated on explicit approval per CLAUDE.md).
Volatility risk premium harvesting is a new strategy family under this
program's own definition (same class as Track 5 funding_carry_dn_v1 and
Track 6 leveraged_token_rebal_v1). This gate was pre-registered under an
explicit, disclosed exception to record the design before any P&L was
computed -- it must NOT be run until Fix 10 clears OR the user explicitly
authorizes running it as a further one-off exception, the same choice
offered and logged for leveraged_token_rebal_v1 (research/STATUS.md,
"Track 6" / "OVERRIDE LOGGED"). Do not remove this notice when running;
carry it into the KILL_LOG entry.

OVERRIDE LOGGED (2026-08-21): the user explicitly authorized running
this specific gate as a one-off exception. See research/STATUS.md
("Track 7" / "OVERRIDE LOGGED") and research/KILL_LOG.md for the full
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
# Deliberately NOT sys.path.insert(0, RESEARCH_DIR): research/ has its own
# data.py, and inserting it at index 0 would shadow this family's local
# data.py (import data below would resolve to the wrong module) -- see
# engine.py's module docstring for the same data/harness collision this
# avoids. HERE is already on sys.path (script's own directory), which is
# all `import data`/`strategy`/`engine` below need.

import data      # noqa: E402
import strategy  # noqa: E402
import engine    # noqa: E402

GATE_PATH = RESEARCH_DIR / "gates" / "vrp_regime_gated_v1.json"
KILL_LOG = RESEARCH_DIR / "KILL_LOG.md"

_TRACKED_PATHS = [GATE_PATH, HERE / "data.py", HERE / "strategy.py",
                  HERE / "engine.py", HERE / "run_gate.py"]


def _check_committed() -> None:
    for p in _TRACKED_PATHS:
        result = subprocess.run(["git", "status", "--porcelain", str(p)],
                                 cwd=REPO_ROOT, capture_output=True, text=True)
        if result.stdout.strip():
            print(f"{p} not committed — pre-register before running.", file=sys.stderr)
            sys.exit(1)


def run(gate: dict) -> dict:
    dvol = data.fetch_dvol_btc(end_date=gate["data_range"]["end"])
    btc = data.fetch_btc_spot(gate["data_range"]["start"], gate["data_range"]["end"])
    inputs = strategy.regime_inputs(dvol, btc["close"])

    cost = gate["cost_model"]["cost_vol_points_per_side"]
    sp, sr, trades = engine.build_trade_series(inputs, cost)

    is_m = engine.windowed_metrics(sp, sr, trades, engine.IS_START, engine.IS_END)
    oos1_m = engine.windowed_metrics(sp, sr, trades, engine.OOS1_START, engine.OOS1_END)
    oos2_m = engine.windowed_metrics(sp, sr, trades, engine.OOS2_START, engine.OOS2_END)
    oos_m = engine.windowed_metrics(sp, sr, trades, engine.OOS_START, engine.OOS_END)

    print(f"  IS   {engine.IS_START}..{engine.IS_END}: {is_m}")
    print(f"  OOS1 {engine.OOS1_START}..{engine.OOS1_END}: {oos1_m}")
    print(f"  OOS2 {engine.OOS2_START}..{engine.OOS2_END}: {oos2_m}")
    print(f"  OOS(stitched) {engine.OOS_START}..{engine.OOS_END}: {oos_m}")

    n_iter = gate["negative_controls"]["n_iterations"]
    shuffled = engine.shuffled_price_control(inputs, cost, engine.OOS_START, engine.OOS_END, n_iter=n_iter)
    random_entry = engine.random_entry_control(
        inputs, cost, engine.OOS_START, engine.OOS_END,
        n_trades_target=oos_m["num_trades"], n_iter=n_iter,
    )
    beats_shuffled = engine.percentile_rank(oos_m["sharpe"], shuffled) >= 0.95
    beats_random = engine.percentile_rank(oos_m["sharpe"], random_entry) >= 0.95

    worst_trade = engine.worst_trade_loss_pct(trades, engine.OOS_START, engine.OOS_END)
    episodes = engine.named_episode_check(trades, cap_pct=gate["conditions"]["max_single_trade_loss_pct"]["value"])

    return dict(
        is_m=is_m, oos1_m=oos1_m, oos2_m=oos2_m, oos_m=oos_m, trades=trades,
        shuffled_p95=float(np.percentile(shuffled, 95)),
        random_entry_p95=float(np.percentile(random_entry, 95)),
        beats_shuffled=beats_shuffled, beats_random=beats_random,
        worst_trade_return_pct=worst_trade, named_episodes=episodes,
    )


def evaluate(gate: dict, r: dict) -> tuple:
    c = gate["conditions"]
    oos1_pos = r["oos1_m"]["total_return"] > 0
    oos2_pos = r["oos2_m"]["total_return"] > 0
    episodes_ok = all(ep["survives"] for ep in r["named_episodes"])

    checks = {
        "min_oos_trades_per_window": (r["oos1_m"]["num_trades"] >= c["min_oos_trades_per_window"]["value"]
                                       and r["oos2_m"]["num_trades"] >= c["min_oos_trades_per_window"]["value"]),
        "min_oos_trades_total": r["oos_m"]["num_trades"] >= c["min_oos_trades_total"]["value"],
        "min_oos_sharpe": r["oos_m"]["sharpe"] >= c["min_oos_sharpe"]["value"],
        "both_oos_windows_positive": oos1_pos and oos2_pos,
        "min_oos_win_rate": r["oos_m"]["win_rate"] >= c["min_oos_win_rate"]["value"],
        "beats_shuffled_price_control": r["beats_shuffled"],
        "beats_random_entry_control": r["beats_random"],
        "max_drawdown_pct": r["oos_m"]["max_dd"] <= c["max_drawdown_pct"]["value"],
        "max_single_trade_loss_pct": r["worst_trade_return_pct"] >= c["max_single_trade_loss_pct"]["value"],
        "named_episode_stress_pass": episodes_ok,
    }

    underpowered = (r["oos1_m"]["num_trades"] < c["min_oos_trades_per_window"]["value"]
                     or r["oos2_m"]["num_trades"] < c["min_oos_trades_per_window"]["value"])
    if underpowered:
        verdict = "INSUFFICIENT_POWER"
    else:
        verdict = "PASS" if all(checks.values()) else "KILL"

    return checks, verdict


def append_kill_log(gate_name: str, git_hash: str, gate: dict, r: dict, checks: dict, verdict: str) -> None:
    today = date.today().isoformat()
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
        f"### VERDICT: {verdict}",
        "",
        f"- **checks:** {checks}",
        f"- **IS:** {r['is_m']}",
        f"- **OOS1:** {r['oos1_m']}",
        f"- **OOS2:** {r['oos2_m']}",
        f"- **OOS(stitched):** {r['oos_m']}",
        f"- **shuffled_price_control p95 Sharpe:** {r['shuffled_p95']:.4f}",
        f"- **random_entry_control p95 Sharpe:** {r['random_entry_p95']:.4f}",
        f"- **worst_single_trade_return_pct:** {r['worst_trade_return_pct']:.2f}",
        f"- **named_episode_stress:** {r['named_episodes']}",
        f"- **n_trades total (full history):** {len(r['trades'])}",
    ]
    with open(KILL_LOG, "a") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"\nAppended to {KILL_LOG.relative_to(REPO_ROOT)}")


def main():
    _check_committed()
    gate = json.loads(GATE_PATH.read_text())
    git_hash = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT,
                               capture_output=True, text=True).stdout.strip()

    print(f"Gate: vrp_regime_gated_v1  commit: {git_hash[:8]}\n")
    print("!! STANDING HOLD: see run_gate.py docstring — confirm explicit authorization before proceeding.\n")

    r = run(gate)
    checks, verdict = evaluate(gate, r)
    print(f"  checks: {checks}")
    print(f"  verdict: {verdict}\n")

    append_kill_log("vrp_regime_gated_v1", git_hash, gate, r, checks, verdict)


if __name__ == "__main__":
    main()
