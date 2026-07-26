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
import math
import subprocess
import sys
from datetime import date
from pathlib import Path

import pandas as pd

# Ensure research/ is on path so `data` imports cleanly regardless of cwd.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from data import fetch_ohlcv, ANNUALIZE  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
RESEARCH_DIR = Path(__file__).resolve().parent
GATES_DIR = RESEARCH_DIR / "gates"
STRATEGIES_DIR = RESEARCH_DIR / "strategies"
KILL_LOG = RESEARCH_DIR / "KILL_LOG.md"

_OPS = {
    ">=": lambda v, t: v >= t,
    "<=": lambda v, t: v <= t,
    ">":  lambda v, t: v > t,
    "<":  lambda v, t: v < t,
}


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
# Metrics
# ---------------------------------------------------------------------------

def compute_metrics(df: pd.DataFrame, positions_fn, cost_per_side: float, interval: str) -> dict:
    """
    Run positions_fn on df, shift by 1 bar (lookahead protection), apply costs,
    and return a dict of all gate metrics plus private '_bh_*' keys for display.
    """
    ann = ANNUALIZE[interval]

    raw_pos = positions_fn(df).reindex(df.index).fillna(0)
    shifted = raw_pos.shift(1)               # key lookahead-prevention step

    r = df["close"].pct_change()

    # Drop the first row: shifted position is NaN and return is NaN.
    valid = r.notna() & shifted.notna()
    sp = shifted[valid]
    rv = r[valid]

    prev_sp = sp.shift(1).fillna(0)
    switch = sp != prev_sp                   # True on every position change

    sr = sp * rv - cost_per_side * switch
    bh = rv.copy()

    strat_eq = (1.0 + sr).cumprod()
    bh_eq = (1.0 + bh).cumprod()

    n = len(sr)
    years = n / ann

    s_total = (strat_eq.iloc[-1] - 1.0) * 100.0
    bh_total = (bh_eq.iloc[-1] - 1.0) * 100.0

    s_cagr = (((1.0 + s_total / 100.0) ** (1.0 / years)) - 1.0) * 100.0 if years > 0 else 0.0

    s_sh = _sharpe(sr, ann)
    bh_sh = _sharpe(bh, ann)

    s_dd = _max_drawdown(strat_eq) * 100.0
    bh_dd = _max_drawdown(bh_eq) * 100.0

    half = n // 2
    h1 = _cum_return_pct(sr.iloc[:half])
    h2 = _cum_return_pct(sr.iloc[half:])

    return {
        "total_return":              s_total,
        "total_return_h1":           h1,
        "total_return_h2":           h2,
        "cagr":                      s_cagr,
        "sharpe":                    s_sh,
        "max_dd":                    s_dd,
        "sharpe_minus_buyhold":      s_sh - bh_sh,
        # bh_dd == 0 means benchmark had no drawdown; factor is undefined, use 0.
        "max_dd_vs_buyhold_factor":  (s_dd / bh_dd) if bh_dd > 0.0 else 0.0,
        "num_trades":                int(switch.sum()),
        "win_rate":                  _win_rate(sp, sr),
        # Private display-only keys.
        "_bh_total":                 bh_total,
        "_bh_sharpe":                bh_sh,
        "_bh_max_dd":                bh_dd,
    }


def _sharpe(rets: pd.Series, ann: int) -> float:
    if len(rets) < 2:
        return 0.0
    std = rets.std()
    return float((rets.mean() / std) * math.sqrt(ann)) if std > 0.0 else 0.0


def _max_drawdown(equity: pd.Series) -> float:
    peak = equity.cummax()
    return float(((peak - equity) / peak).max())


def _cum_return_pct(rets: pd.Series) -> float:
    if rets.empty:
        return 0.0
    return float(((1.0 + rets).prod() - 1.0) * 100.0)


def _win_rate(sp: pd.Series, sr: pd.Series) -> float:
    in_trade = sp != 0
    if not in_trade.any():
        return 0.0
    prev_sp = sp.shift(1).fillna(0)
    # New trade starts whenever position changes TO a non-zero value.
    trade_start = in_trade & (sp != prev_sp)
    trade_id = trade_start.cumsum().copy()
    trade_id[~in_trade] = 0

    wins = total = 0
    for tid in trade_id[in_trade].unique():
        net = sr[trade_id == tid].sum()
        total += 1
        if net > 0:
            wins += 1
    return wins / total if total else 0.0


# ---------------------------------------------------------------------------
# Gate evaluation
# ---------------------------------------------------------------------------

def evaluate_gate(metrics_by_symbol: dict, gate: dict) -> tuple:
    """
    Returns (cond_results, verdict).

    cond_results: {symbol: [(cond_dict, passed: bool, actual: float), ...]}
    verdict: "PASS" | "KILL"
    """
    conditions = gate["conditions"]
    pass_mode = gate.get("pass_mode", "any_symbol")

    cond_results = {}
    for symbol, metrics in metrics_by_symbol.items():
        results = []
        for cond in conditions:
            actual = metrics.get(cond["metric"])
            passed = _OPS[cond["operator"]](actual, cond["threshold"]) if actual is not None else False
            results.append((cond, passed, actual))
        cond_results[symbol] = results

    all_passed = {
        sym: all(passed for _, passed, _ in res)
        for sym, res in cond_results.items()
    }
    if pass_mode == "any_symbol":
        verdict = "PASS" if any(all_passed.values()) else "KILL"
    else:
        verdict = "PASS" if all(all_passed.values()) else "KILL"

    return cond_results, verdict


# ---------------------------------------------------------------------------
# Report + kill log
# ---------------------------------------------------------------------------

def print_report(
    gate_name: str, git_hash: str, gate: dict,
    metrics_by_symbol: dict, cond_results: dict, verdict: str
) -> None:
    w = 72
    print("=" * w)
    print(f"Gate: {gate_name}  |  Commit: {git_hash[:8]}  |  {date.today()}")
    print("=" * w)

    hdr = (f"{'Symbol':<12} {'Total%':>8} {'CAGR%':>7} {'Sharpe':>7} {'maxDD%':>7} "
           f"{'BH%':>8} {'BH Sh':>6} {'BH DD%':>7} {'Sh-BH':>7} {'DD/BH':>6} "
           f"{'H1%':>7} {'H2%':>7} {'Sw':>4}")
    print(hdr)
    print("-" * len(hdr))
    for sym, m in metrics_by_symbol.items():
        print(
            f"{sym:<12} {m['total_return']:>+8.1f} {m['cagr']:>+7.1f} "
            f"{m['sharpe']:>7.2f} {m['max_dd']:>7.1f} "
            f"{m['_bh_total']:>+8.1f} {m['_bh_sharpe']:>6.2f} {m['_bh_max_dd']:>7.1f} "
            f"{m['sharpe_minus_buyhold']:>+7.2f} {m['max_dd_vs_buyhold_factor']:>6.2f} "
            f"{m['total_return_h1']:>+7.1f} {m['total_return_h2']:>+7.1f} "
            f"{m['num_trades']:>4}"
        )

    print()
    cond_col_w = 46
    sym_col_w = max(12, *(len(s) for s in metrics_by_symbol))
    header = f"  {'Condition':<{cond_col_w}}"
    for sym in metrics_by_symbol:
        header += f"  {sym:<{sym_col_w}}"
    print(header)
    print("  " + "-" * (cond_col_w + (sym_col_w + 2) * len(metrics_by_symbol)))

    for i, cond in enumerate(gate["conditions"]):
        desc = f"{cond['metric']} {cond['operator']} {cond['threshold']}"
        row = f"  {desc:<{cond_col_w}}"
        for sym in metrics_by_symbol:
            _, passed, actual = cond_results[sym][i]
            cell = "PASS" if passed else f"FAIL({actual:.3f})"
            row += f"  {cell:<{sym_col_w}}"
        print(row)

    print()
    print(f"Pass mode : {gate.get('pass_mode', 'any_symbol')}")
    print(f"\nVERDICT   : {verdict}")
    print("=" * w)


def append_kill_log(
    gate_name: str, git_hash: str, gate: dict,
    metrics_by_symbol: dict, cond_results: dict, verdict: str
) -> None:
    today = date.today().isoformat()
    conditions = gate["conditions"]
    symbols = list(metrics_by_symbol)

    lines = [
        "",
        "---",
        "",
        f"## {today} | {gate_name} | {git_hash[:8]}",
        "",
        f"**Gate:** {gate_name}  ",
        f"**Strategy:** {gate['strategy']}  ",
        f"**Symbols:** {', '.join(gate['symbols'])}  ",
        (f"**Timeframe:** {gate['timeframe']} | "
         f"data_range: {gate['data_range']} | "
         f"cost_per_side: {gate['cost_per_side']}  "),
        f"**Pass mode:** {gate.get('pass_mode', 'any_symbol')}  ",
        "",
        "### Per-symbol metrics",
        "",
        ("| Symbol | Total% | CAGR% | Sharpe | maxDD% | B&H Total% | B&H Sharpe "
         "| B&H maxDD% | Sh−BH | DD/BH | H1% | H2% | Switches |"),
        ("|--------|--------|-------|--------|--------|------------|-----------|"
         "-----------|-------|-------|-----|-----|----------|"),
    ]
    for sym, m in metrics_by_symbol.items():
        lines.append(
            f"| {sym} | {m['total_return']:+.1f} | {m['cagr']:+.1f} | "
            f"{m['sharpe']:.2f} | {m['max_dd']:.1f} | "
            f"{m['_bh_total']:+.1f} | {m['_bh_sharpe']:.2f} | {m['_bh_max_dd']:.1f} | "
            f"{m['sharpe_minus_buyhold']:+.2f} | {m['max_dd_vs_buyhold_factor']:.2f} | "
            f"{m['total_return_h1']:+.1f} | {m['total_return_h2']:+.1f} | "
            f"{m['num_trades']} |"
        )

    sep = "|-----------|" + "---------|" * len(symbols)
    cond_header = "| Condition |" + "".join(f" {s} |" for s in symbols)
    lines += ["", "### Gate conditions", "", cond_header, sep]
    for i, cond in enumerate(conditions):
        desc = f"`{cond['metric']} {cond['operator']} {cond['threshold']}`"
        row = f"| {desc} |"
        for sym in symbols:
            _, passed, actual = cond_results[sym][i]
            cell = "PASS" if passed else f"FAIL ({actual:.3f})"
            row += f" {cell} |"
        lines.append(row)

    lines += ["", f"### VERDICT: {verdict}", ""]

    with open(KILL_LOG, "a") as fh:
        fh.write("\n".join(lines) + "\n")

    print(f"\nAppended to {KILL_LOG.relative_to(REPO_ROOT)}")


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
            "results must be logged manually.",
            file=sys.stderr,
        )
        sys.exit(1)

    positions_fn, strategy_path = _load_strategy(gate["strategy"])
    _check_committed(gate_path, strategy_path)

    git_hash = _git_commit_hash()
    print(f"Gate: {args.gate}  commit: {git_hash[:8]}")
    print(f"Fetching data for {len(gate['symbols'])} symbol(s) ...")
    print()

    metrics_by_symbol = {}
    for symbol in gate["symbols"]:
        print(f"  {symbol} ...", end=" ", flush=True)
        df = fetch_ohlcv(symbol, gate["timeframe"], gate["data_range"])
        metrics_by_symbol[symbol] = compute_metrics(df, positions_fn, gate["cost_per_side"], gate["timeframe"])
        print(f"{len(df)} bars")

    print()
    cond_results, verdict = evaluate_gate(metrics_by_symbol, gate)
    print_report(args.gate, git_hash, gate, metrics_by_symbol, cond_results, verdict)
    append_kill_log(args.gate, git_hash, gate, metrics_by_symbol, cond_results, verdict)


if __name__ == "__main__":
    main()
