"""
Generate sweep gate JSON files from family module PARAM_GRIDs.

Usage:
    python research/families/generate_gates.py [--dry-run]

For each family module in research/families/, reads its PARAM_GRID constant
and writes a gate JSON to research/gates/sweep/<family_name>.json.

All gates share a common template:
  symbols:        ["BTCUSDT", "ETHUSDT"]
  timeframe:      1h
  data_range:     full_history
  is_months:      18  / oos_months: 6  / step_months: 6
  min_trades_is:  30
  pass_mode:      all_symbols
  cost_per_side:  0.00145  (taker; gate evaluation column)
  maker_cost:     0.0006   (informational; sweep engine uses this directly)
  conditions:     total_return_h1 > 0
                  total_return_h2 > 0
                  sharpe_minus_buyhold >= 0
  (trades_per_month is reported in the sweep summary, not gated)

Pre-registration rule: commit all generated JSON files before running the
sweep -- the engine exits with an error if either the gate JSON or the family
module is untracked or modified.  Run this script, review the output, then
commit everything in one shot as the pre-registration commit.
"""

import argparse
import importlib.util
import itertools
import json
import sys
from pathlib import Path

RESEARCH_DIR  = Path(__file__).resolve().parent.parent
FAMILIES_DIR  = Path(__file__).resolve().parent
GATES_OUT_DIR = RESEARCH_DIR / "gates" / "sweep"

_FAMILY_NAMES = [
    "momentum_breakout",
    "trend_pullback",
    "volatility_expansion",
    "guarded_meanrev",
    "volume_confirm",
    "time_patterns",
    "mtf_alignment",
    "statistical_zscore",
    "dual_momentum",
    "composite",
]

_TEMPLATE = {
    "symbols":        ["BTCUSDT", "ETHUSDT"],
    "timeframe":      "1h",
    "data_range":     "full_history",
    "is_months":      18,
    "oos_months":     6,
    "step_months":    6,
    "min_trades_is":  30,
    "pass_mode":      "all_symbols",
    "cost_per_side":  0.00145,
    "maker_cost":     0.0006,
    "conditions": [
        {"metric": "total_return_h1",      "operator": ">",  "threshold": 0},
        {"metric": "total_return_h2",      "operator": ">",  "threshold": 0},
        {"metric": "sharpe_minus_buyhold", "operator": ">=", "threshold": 0},
    ],
}


def _load_family_module(name: str):
    path = FAMILIES_DIR / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    mod  = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _n_combos(grid: dict) -> int:
    sizes = [len(v) for v in grid.values()]
    result = 1
    for s in sizes:
        result *= s
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true",
                        help="Print what would be written without writing files.")
    args = parser.parse_args()

    GATES_OUT_DIR.mkdir(parents=True, exist_ok=True)

    total_combos = 0
    rows = []

    for name in _FAMILY_NAMES:
        mod = _load_family_module(name)
        grid = mod.PARAM_GRID
        n = _n_combos(grid)
        total_combos += n
        rows.append((name, n, list(grid.keys())))

        gate = {
            "family":   name,
            "strategy": name,
        }
        gate.update(_TEMPLATE)
        gate["param_grid"] = grid

        out_path = GATES_OUT_DIR / f"{name}.json"
        if not args.dry_run:
            with open(out_path, "w") as fh:
                json.dump(gate, fh, indent=2)
                fh.write("\n")

    print(f"{'Family':<25}  {'Combos':>7}  Params")
    print("-" * 70)
    for name, n, keys in rows:
        print(f"{name:<25}  {n:>7}  {', '.join(keys)}")
    print("-" * 70)
    print(f"{'TOTAL':<25}  {total_combos:>7}")
    print()

    if args.dry_run:
        print("(dry-run -- no files written)")
    else:
        print(f"Wrote {len(_FAMILY_NAMES)} gate JSONs to {GATES_OUT_DIR.relative_to(RESEARCH_DIR.parent)}/")
        print("Next step: review, then commit all family modules + gate JSONs together.")


if __name__ == "__main__":
    main()
