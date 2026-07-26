"""
Research harness — pre-registered strategy gate runner.

Usage:
    python research/harness.py <gate_name>
    python research/harness.py trend_200sma_v1

Lookahead protection
--------------------
The harness calls strategy.positions(df) then does positions.shift(1) before
multiplying against bar returns.  Position[t], computed from bar t's OHLCV, is
therefore applied to bar t+1's return.  A strategy that sets its signal from
bar t's close cannot benefit from bar t's own move — it trades at the open of
bar t+1 (modelled as bar t's close price, earning the close-to-close return of
bar t+1).  Strategy authors must not access future rows when computing
positions().
"""

import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RESEARCH_DIR = Path(__file__).resolve().parent
GATES_DIR = RESEARCH_DIR / "gates"
STRATEGIES_DIR = RESEARCH_DIR / "strategies"
KILL_LOG = RESEARCH_DIR / "KILL_LOG.md"


# ---------------------------------------------------------------------------
# Git helpers
# ---------------------------------------------------------------------------

def _git_status(path: Path) -> str:
    """Return 'git status --porcelain' output for path (empty = clean/committed)."""
    result = subprocess.run(
        ["git", "status", "--porcelain", str(path)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def _git_commit_hash() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def _check_committed(gate_path: Path, strategy_path: Path) -> None:
    """Exit with error if either file is untracked or has uncommitted changes."""
    gate_status = _git_status(gate_path)
    strat_status = _git_status(strategy_path)
    if gate_status or strat_status:
        print(
            "gate/strategy not committed — pre-register before running.",
            file=sys.stderr,
        )
        sys.exit(1)


# ---------------------------------------------------------------------------
# Loaders
# ---------------------------------------------------------------------------

def _load_gate(gate_name: str) -> tuple:
    """Return (gate_dict, gate_path). Exits on missing file."""
    gate_path = GATES_DIR / f"{gate_name}.json"
    if not gate_path.exists():
        print(f"gate file not found: {gate_path}", file=sys.stderr)
        sys.exit(1)
    with open(gate_path) as fh:
        return json.load(fh), gate_path


def _load_strategy(strategy_name: str) -> tuple:
    """Import strategy module and return (positions_fn, strategy_path)."""
    strategy_path = STRATEGIES_DIR / f"{strategy_name}.py"
    if not strategy_path.exists():
        print(f"strategy file not found: {strategy_path}", file=sys.stderr)
        sys.exit(1)
    spec = importlib.util.spec_from_file_location(strategy_name, strategy_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "positions"):
        print(
            f"strategy {strategy_name}.py must expose a positions(df) function.",
            file=sys.stderr,
        )
        sys.exit(1)
    return mod.positions, strategy_path


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Run a pre-registered strategy gate and append result to KILL_LOG.md."
    )
    parser.add_argument("gate", help="Gate name without .json (e.g. trend_200sma_v1)")
    args = parser.parse_args()

    gate, gate_path = _load_gate(args.gate)

    if gate.get("externally_run"):
        print(
            f"Gate '{args.gate}' is marked externally_run=true — "
            "results must be logged manually, not via this harness.",
            file=sys.stderr,
        )
        sys.exit(1)

    positions_fn, strategy_path = _load_strategy(gate["strategy"])

    _check_committed(gate_path, strategy_path)

    git_hash = _git_commit_hash()
    print(f"Gate      : {args.gate}")
    print(f"Commit    : {git_hash[:8]}")
    print(f"Strategy  : {gate['strategy']}")
    print(f"Symbols   : {', '.join(gate['symbols'])}")
    print(f"Timeframe : {gate['timeframe']}  |  data_range: {gate['data_range']}")
    print()

    # Steps filled in by commits 2 and 3:
    #   commit-2: fetch_ohlcv per symbol from data.py
    #   commit-3: compute_metrics, evaluate_gate, append_kill_log


if __name__ == "__main__":
    main()
