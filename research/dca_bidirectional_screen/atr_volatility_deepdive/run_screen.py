"""
Run all 180 pre-registered atr_volatility deep-dive variants
(variants.ALL_VARIANTS) through the walk-forward OOS gate (gate.json) and
log every verdict to KILL_LOG.md — no omissions, no stopping early on a
lucky pass.

Reuses, unmodified: the parent screen's engine.py (walk-forward machinery)
and btc_data.py (cached BTCUSDT 1h data).

Usage:
    python research/dca_bidirectional_screen/atr_volatility_deepdive/run_screen.py

Pre-registration rule: gate.json, atr_volatility.py, variants.py,
generate_variants.py and this file must be committed to git before this
runs. Refuses to run otherwise.
"""
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PARENT_DIR = HERE.parent
REPO_ROOT = PARENT_DIR.parent.parent
sys.path.insert(0, str(PARENT_DIR))
sys.path.insert(0, str(HERE))

from btc_data import load_btc_1h  # noqa: E402
import engine  # noqa: E402
import variants as variants_mod  # noqa: E402

GATE_PATH = HERE / "gate.json"
KILL_LOG = HERE / "KILL_LOG.md"
RESULTS_CSV = HERE / "results" / "screen_results.csv"

_TRACKED_PATHS = [
    GATE_PATH,
    HERE / "atr_volatility.py",
    HERE / "variants.py",
    HERE / "generate_variants.py",
    HERE / "run_screen.py",
]


def _git_status(path: Path) -> str:
    result = subprocess.run(
        ["git", "status", "--porcelain", str(path)], cwd=REPO_ROOT, capture_output=True, text=True,
    )
    return result.stdout.strip()


def _git_commit_hash() -> str:
    result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, capture_output=True, text=True)
    return result.stdout.strip()


def _check_committed() -> None:
    dirty = [str(p.relative_to(REPO_ROOT)) for p in _TRACKED_PATHS if _git_status(p)]
    if dirty:
        print("Not committed -- pre-register before running:", file=sys.stderr)
        for p in dirty:
            print(f"  {p}", file=sys.stderr)
        sys.exit(1)


def _format_params(params: dict) -> str:
    return ", ".join(f"{k}={v}" for k, v in sorted(params.items()))


def _kill_log_entry(v, result: dict, checks: list, verdict: str, git_hash: str) -> str:
    m = result["metrics"]
    lines = [
        "",
        f"## {v.name} | {v.block} | {git_hash[:8]}",
        "",
        f"**Verdict: {verdict}**",
        "",
        f"- Direction rule: {v.direction_rule}",
        f"- Params: `{_format_params(v.params)}`",
        f"- OOS windows: {m['oos_windows_count']}, total OOS trades: {m['oos_total_trades']}, "
        f"min trades/window: {m['oos_trades_per_window_min']}",
        f"- OOS Sharpe: {m['oos_sharpe']} (buy&hold: {m['_bh_sharpe']}, delta: {m['oos_sharpe_minus_buyhold']})",
        f"- OOS Sortino: {m['oos_sortino']}",
        f"- OOS win rate: {m['oos_win_rate']} ({m['oos_num_discrete_trades']} discrete trades)",
        f"- OOS max drawdown: {m['oos_max_drawdown_pct']}%",
        f"- OOS total return: {m['oos_total_return_pct']}% (buy&hold: {m['_bh_total_pct']}%)",
        f"- Windows with positive Sharpe: {m['oos_windows_positive_sharpe_frac']*100:.0f}%",
        f"- Worst/avg loss ratio: {m['oos_worst_to_avg_loss_ratio']} "
        f"(worst trade {m['oos_worst_trade_return_pct']}%, avg losing trade {m['oos_avg_losing_trade_return_pct']}%)",
        f"- Max consecutive losing trades: {m['oos_max_consecutive_losing_trades']}",
        "",
        "| Condition | Threshold | Actual | Result |",
        "|---|---|---|---|",
    ]
    for name, passed, actual, threshold in checks:
        lines.append(f"| `{name}` | {threshold} | {actual} | {'PASS' if passed else 'FAIL'} |")
    lines.append("")
    lines.append("Per-window OOS detail:")
    lines.append("")
    lines.append("| Window | OOS period | Trades | Sharpe | Return% |")
    lines.append("|---|---|---|---|---|")
    for pw in result["per_window"]:
        lines.append(
            f"| {pw['window_num']} | {pw['oos_period'][0]} -> {pw['oos_period'][1]} | "
            f"{pw['oos_trades']} | {pw['oos_sharpe']} | {pw['oos_return_pct']} |"
        )
    lines.append("")
    return "\n".join(lines)


def main():
    _check_committed()
    git_hash = _git_commit_hash()

    print("Loading BTCUSDT 1h data ...")
    df = load_btc_1h()
    print(f"  {len(df)} bars, {df.index.min()} -> {df.index.max()}")

    gate = json.loads(GATE_PATH.read_text())
    cost_per_side = gate["data"]["cost_per_side"]

    rows = []
    log_chunks = [
        "",
        "---",
        "",
        f"## Run — {date.today().isoformat()} — commit {git_hash[:8]}",
        "",
        f"180 variants (140 Block A broad-sweep + 40 Block B frequency-isolation), "
        f"gate.json walk-forward config: "
        f"is={gate['walk_forward']['is_months']}m / oos={gate['walk_forward']['oos_months']}m / "
        f"step={gate['walk_forward']['step_months']}m over {df.index.min().date()} -> {df.index.max().date()}.",
        "",
    ]

    n_pass = 0
    n = len(variants_mod.ALL_VARIANTS)
    for i, v in enumerate(variants_mod.ALL_VARIANTS, 1):
        fam_mod = variants_mod.atr_volatility
        print(f"[{i:3d}/{n}] {v.name:8s} ({v.block}) ... ", end="", flush=True)
        try:
            result = engine.run_variant(df, fam_mod, v.params, gate, cost_per_side)
            checks, verdict = engine.evaluate_gate(result, gate)
        except Exception as e:  # noqa: BLE001
            print(f"ERROR: {e}")
            log_chunks.append(f"\n## {v.name} | {v.block} | {git_hash[:8]}\n\n**Verdict: KILL (error)**\n\nError: `{e}`\n")
            rows.append({"name": v.name, "block": v.block, "verdict": "KILL_ERROR", "error": str(e)})
            continue

        m = result["metrics"]
        print(f"{verdict}  sharpe={m['oos_sharpe']:+.2f} dd={m['oos_max_drawdown_pct']:.1f}% "
              f"trades={m['oos_total_trades']}")

        if verdict == "PASS":
            n_pass += 1

        failed = [name for name, passed, _, _ in checks if not passed]
        row = {"name": v.name, "block": v.block, "verdict": verdict, "failed_conditions": ";".join(failed)}
        row.update(m)
        row["params"] = json.dumps(v.params)
        rows.append(row)

        log_chunks.append(_kill_log_entry(v, result, checks, verdict, git_hash))

    RESULTS_CSV.parent.mkdir(parents=True, exist_ok=True)
    out = pd.DataFrame(rows)
    out.to_csv(RESULTS_CSV, index=False)

    with open(KILL_LOG, "a") as fh:
        fh.write("\n".join(log_chunks) + "\n")

    n_total = len(variants_mod.ALL_VARIANTS)
    print(f"\n{n_pass}/{n_total} PASS, {n_total - n_pass}/{n_total} KILL")
    print(f"Results  -> {RESULTS_CSV.relative_to(REPO_ROOT)}")
    print(f"KILL_LOG -> {KILL_LOG.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
