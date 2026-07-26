"""
Walk-forward sweep engine -- Screen v2.

Usage:
    python research/sweep.py <family_name>

Pre-registration rule:
    Both the gate manifest (research/gates/sweep/<name>.json) and the family
    module (research/families/<strategy>.py) must be committed to git before any
    run.  The engine exits with an error if either file is untracked or has
    uncommitted changes, matching the same rule enforced by harness.py.

Walk-forward protocol:
    1. Load full OHLCV for each symbol.
    2. Build rolling windows: IS = is_months, OOS = oos_months, step = step_months.
       IS windows slide forward by step_months; OOS windows are non-overlapping
       and contiguous -- each OOS period begins exactly where the previous one ends.
    3. For each window:
       a. Enumerate all parameter combos in param_grid (cartesian product).
       b. Run positions(df_is, **combo), shift(1) for lookahead protection, apply
          taker cost, compute IS metrics.
       c. Select the combo with the highest net Sharpe at taker cost, subject to a
          minimum trade count (min_trades_is).  Selection is deterministic: ties
          broken by descending num_trades then ascending lexicographic sort of the
          param dict.
       d. Apply that one combo to the OOS window (unseen data).
    4. Stitch all per-window OOS return series chronologically.
    5. Compute final OOS metrics at taker cost (gate evaluation) and maker cost
       (informational upper bound), reported side by side.
    6. Evaluate gate conditions against taker OOS metrics only.
    7. Print report, append entry to research/KILL_LOG.md.

OOS purity guarantee:
    The IS return series is NEVER used in gate evaluation or in any reported OOS
    metric.  Per-window IS metrics (sharpe, num_trades) appear only in the
    walk-forward window table and are labelled as in-sample.  The gate conditions
    key off oos_metrics_taker exclusively.

Dual cost columns:
    TAKER_COST = 0.00145   (Kraken Futures taker -- gate evaluation)
    MAKER_COST  = 0.0006   (upper-bound maker estimate -- informational only,
                             flagged as optimistic-bound in output)

Strategy interface for walk-forward mode:
    Family modules (research/families/<name>.py) must expose:
        positions(df: pd.DataFrame, **params) -> pd.Series
        PARAM_GRID: dict  (source of truth; embedded in the gate JSON by generate_gates.py)
    where params is a dict of one parameter combo from the gate's param_grid.
    This is a superset of the standard positions(df) interface used by harness.py.
"""

import argparse
import importlib.util
import itertools
import json
import math
import subprocess
import sys
from datetime import date
from pathlib import Path

import pandas as pd

# Ensure research/ is on path so harness and data import cleanly.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from data import fetch_ohlcv, ANNUALIZE  # noqa: E402
from harness import (  # noqa: E402
    _sharpe,
    _max_drawdown,
    _cum_return_pct,
    _win_rate,
    _git_commit_hash,
    _git_status,
    evaluate_gate,
    KILL_LOG,
    REPO_ROOT,
)

RESEARCH_DIR    = Path(__file__).resolve().parent
FAMILIES_DIR    = RESEARCH_DIR / "families"
GATES_SWEEP_DIR = RESEARCH_DIR / "gates" / "sweep"

TAKER_COST = 0.00145
MAKER_COST  = 0.0006

_OPS = {
    ">=": lambda v, t: v >= t,
    "<=": lambda v, t: v <= t,
    ">":  lambda v, t: v > t,
    "<":  lambda v, t: v < t,
}


# ---------------------------------------------------------------------------
# Window generation
# ---------------------------------------------------------------------------

def build_windows(
    df: pd.DataFrame,
    is_months: int,
    oos_months: int,
    step_months: int,
) -> list:
    """
    Build a list of walk-forward windows with non-overlapping OOS periods.

    Each window is a dict with keys:
        window_num, is_start, is_end, oos_start, oos_end, is_df, oos_df

    IS slice:  [is_start,  is_end)   -- strict upper bound, excludes is_end bar.
    OOS slice: [oos_start, oos_end)  -- oos_start == is_end for every window.

    The IS slice and OOS slice of a single window are disjoint by construction.
    Consecutive OOS windows are also disjoint: OOS of window n ends at oos_end_n,
    and window n+1 OOS starts at oos_start_{n+1} = is_end_{n+1} >= oos_end_n.

    Generation stops when oos_end would exceed the last bar in df.
    """
    windows = []
    is_start = df.index[0]

    while True:
        is_end  = is_start + pd.DateOffset(months=is_months)
        oos_end = is_end   + pd.DateOffset(months=oos_months)

        if oos_end > df.index[-1]:
            break

        is_df  = df[(df.index >= is_start) & (df.index < is_end)]
        oos_df = df[(df.index >= is_end)   & (df.index < oos_end)]

        if len(is_df) < 2 or len(oos_df) < 2:
            break

        windows.append({
            "window_num": len(windows) + 1,
            "is_start":   is_start,
            "is_end":     is_end,
            "oos_start":  is_end,
            "oos_end":    oos_end,
            "is_df":      is_df,
            "oos_df":     oos_df,
        })

        is_start = is_start + pd.DateOffset(months=step_months)

    return windows


# ---------------------------------------------------------------------------
# Single-bar return decomposition (shared by IS and OOS evaluation)
# ---------------------------------------------------------------------------

def _positions_raw(
    df: pd.DataFrame,
    strategy_mod,
    params: dict,
) -> tuple:
    """
    Apply a parameterised strategy to df and return (sp, rv, switch).

    sp     -- shifted positions (lookahead-protected, same as harness shift(1))
    rv     -- close-to-close bar returns, valid bars only
    switch -- True where position changes (used to charge cost)
    """
    raw_pos = strategy_mod.positions(df, **params).reindex(df.index).fillna(0)
    shifted = raw_pos.shift(1)
    rv = df["close"].pct_change()
    valid = rv.notna() & shifted.notna()
    sp = shifted[valid]
    rv = rv[valid]
    prev = sp.shift(1).fillna(0)
    switch = sp != prev
    return sp, rv, switch


# ---------------------------------------------------------------------------
# IS combo evaluation (taker cost only -- selection metric)
# ---------------------------------------------------------------------------

def _eval_is_combo(
    df_is: pd.DataFrame,
    strategy_mod,
    params: dict,
    ann: int,
) -> dict:
    """
    Evaluate one parameter combo on the IS slice at taker cost.
    Returns a minimal metrics dict used by select_best_combo.
    """
    sp, rv, switch = _positions_raw(df_is, strategy_mod, params)
    if len(rv) < 2:
        return {"sharpe": -999.0, "num_trades": 0}

    sr = sp * rv - TAKER_COST * switch
    strat_eq = (1.0 + sr).cumprod()

    return {
        "sharpe":     _sharpe(sr, ann),
        "num_trades": int(switch.sum()),
        "total_return": float((strat_eq.iloc[-1] - 1.0) * 100.0),
    }


# ---------------------------------------------------------------------------
# Combo selection (deterministic)
# ---------------------------------------------------------------------------

def select_best_combo(
    combos_metrics: list,
    min_trades_is: int,
) -> tuple:
    """
    Select the best combo from IS evaluation results.

    Selection rule (fully deterministic, no random tie-breaking):
      1. Discard combos with num_trades < min_trades_is.
      2. Sort by (-sharpe, -num_trades, sorted(params.items())).
         The params sort ensures a unique winner when sharpe and num_trades tie.
      3. Return (best_params, best_metrics) or (None, None) if none qualify.

    combos_metrics: list of (params_dict, metrics_dict) pairs.
    """
    eligible = [
        (p, m) for p, m in combos_metrics
        if m["num_trades"] >= min_trades_is
    ]
    if not eligible:
        return None, None

    eligible.sort(
        key=lambda x: (
            -x[1]["sharpe"],
            -x[1]["num_trades"],
            sorted(x[0].items()),
        )
    )
    return eligible[0]


# ---------------------------------------------------------------------------
# Stitched OOS metrics (dual cost)
# ---------------------------------------------------------------------------

def _stitch_metrics(
    sp_list: list,
    rv_list: list,
    switch_list: list,
    bh_list: list,
    ann: int,
    n_oos_months: float,
) -> tuple:
    """
    Concatenate per-window OOS series and compute metrics at both cost columns.

    Returns (taker_metrics_dict, maker_metrics_dict).  Both dicts have the same
    keys as compute_metrics in harness.py plus 'trades_per_month'.
    """
    sp     = pd.concat(sp_list)
    rv     = pd.concat(rv_list)
    switch = pd.concat(switch_list)
    bh     = pd.concat(bh_list)

    bh_eq    = (1.0 + bh).cumprod()
    bh_total = float((bh_eq.iloc[-1] - 1.0) * 100.0)
    bh_sh    = _sharpe(bh, ann)
    bh_dd    = float(_max_drawdown(bh_eq) * 100.0)

    n_trades = int(switch.sum())
    tpm = n_trades / n_oos_months if n_oos_months > 0 else 0.0

    def _m(sr: pd.Series) -> dict:
        eq    = (1.0 + sr).cumprod()
        n     = len(sr)
        years = n / ann
        s_total = float((eq.iloc[-1] - 1.0) * 100.0)
        s_cagr  = (((1.0 + s_total / 100.0) ** (1.0 / years)) - 1.0) * 100.0 if years > 0 else 0.0
        s_sh    = _sharpe(sr, ann)
        s_dd    = float(_max_drawdown(eq) * 100.0)
        half    = n // 2
        return {
            "total_return":             s_total,
            "total_return_h1":          _cum_return_pct(sr.iloc[:half]),
            "total_return_h2":          _cum_return_pct(sr.iloc[half:]),
            "cagr":                     s_cagr,
            "sharpe":                   s_sh,
            "max_dd":                   s_dd,
            "sharpe_minus_buyhold":     s_sh - bh_sh,
            "max_dd_vs_buyhold_factor": (s_dd / bh_dd) if bh_dd > 0.0 else 0.0,
            "num_trades":               n_trades,
            "win_rate":                 _win_rate(sp, sr),
            "trades_per_month":         tpm,
            "_bh_total":                bh_total,
            "_bh_sharpe":               bh_sh,
            "_bh_max_dd":               bh_dd,
        }

    sr_taker = sp * rv - TAKER_COST * switch
    sr_maker  = sp * rv - MAKER_COST  * switch
    return _m(sr_taker), _m(sr_maker)


# ---------------------------------------------------------------------------
# Full sweep for one symbol
# ---------------------------------------------------------------------------

def sweep_symbol(
    df: pd.DataFrame,
    strategy_mod,
    family: dict,
) -> dict:
    """
    Run the full walk-forward sweep for one symbol.

    Returns a result dict:
        windows          -- list of per-window reports (see below)
        oos_metrics_taker -- stitched OOS metrics at taker cost (gate evaluation)
        oos_metrics_maker  -- stitched OOS metrics at maker cost (informational)
        total_combos     -- number of combos evaluated per window
        total_windows    -- number of windows
        total_oos_months -- total OOS coverage in months

    Per-window report keys:
        window_num, is_period, oos_period, combos_searched,
        selected_params, is_sharpe (IS-only -- not a gate metric),
        is_trades (IS-only), oos_sharpe_taker, oos_sharpe_maker,
        oos_return_taker, oos_return_maker, oos_trades.
    """
    interval   = family.get("timeframe", "1h")
    is_months  = family.get("is_months",    18)
    oos_months = family.get("oos_months",    6)
    step_months = family.get("step_months",  6)
    min_trades = family.get("min_trades_is", 30)
    grid       = family["param_grid"]
    ann        = ANNUALIZE.get(interval, 8760)

    # Build parameter combos in deterministic order (sorted keys).
    param_names  = sorted(grid.keys())
    param_values = [grid[k] for k in param_names]
    all_combos   = [
        dict(zip(param_names, combo))
        for combo in itertools.product(*param_values)
    ]

    windows = build_windows(df, is_months, oos_months, step_months)
    if not windows:
        raise ValueError(
            f"No complete walk-forward windows fit the data "
            f"({len(df)} bars, is={is_months}m, oos={oos_months}m)."
        )

    window_reports = []
    oos_sp_list, oos_rv_list, oos_sw_list, oos_bh_list = [], [], [], []

    for w in windows:
        is_df  = w["is_df"]
        oos_df = w["oos_df"]

        # Evaluate all combos on IS (taker cost -- selection only).
        combos_metrics = [
            (params, _eval_is_combo(is_df, strategy_mod, params, ann))
            for params in all_combos
        ]

        best_params, best_is = select_best_combo(combos_metrics, min_trades)

        if best_params is None:
            raise ValueError(
                f"Window {w['window_num']}: no combo met min_trades_is={min_trades}. "
                "Reduce min_trades_is or expand the param_grid."
            )

        # Apply selected combo to OOS (unseen data).
        sp, rv, switch = _positions_raw(oos_df, strategy_mod, best_params)
        bh = rv.copy()

        oos_sp_list.append(sp)
        oos_rv_list.append(rv)
        oos_sw_list.append(switch)
        oos_bh_list.append(bh)

        sr_taker_w = sp * rv - TAKER_COST * switch
        sr_maker_w  = sp * rv - MAKER_COST  * switch

        window_reports.append({
            "window_num":      w["window_num"],
            "is_period":       (str(w["is_start"].date()), str(w["is_end"].date())),
            "oos_period":      (str(w["oos_start"].date()), str(w["oos_end"].date())),
            "combos_searched": len(all_combos),
            "selected_params": best_params,
            "is_sharpe":       best_is["sharpe"],     # IS-only -- never a gate metric
            "is_trades":       best_is["num_trades"],  # IS-only
            "oos_sharpe_taker":  _sharpe(sr_taker_w, ann),
            "oos_sharpe_maker":  _sharpe(sr_maker_w,  ann),
            "oos_return_taker":  float(((1.0 + sr_taker_w).prod() - 1.0) * 100.0),
            "oos_return_maker":  float(((1.0 + sr_maker_w).prod()  - 1.0) * 100.0),
            "oos_trades":        int(switch.sum()),
        })

    total_oos_months = len(windows) * oos_months
    taker_m, maker_m = _stitch_metrics(
        oos_sp_list, oos_rv_list, oos_sw_list, oos_bh_list,
        ann, total_oos_months,
    )

    return {
        "windows":            window_reports,
        "oos_metrics_taker":  taker_m,
        "oos_metrics_maker":  maker_m,
        "total_combos":       len(all_combos),
        "total_windows":      len(windows),
        "total_oos_months":   total_oos_months,
    }


# ---------------------------------------------------------------------------
# Loaders
# ---------------------------------------------------------------------------

def _load_family(family_name: str) -> tuple:
    """Return (family_dict, family_path). Exits on missing file."""
    family_path = GATES_SWEEP_DIR / f"{family_name}.json"
    if not family_path.exists():
        print(f"sweep gate not found: {family_path}", file=sys.stderr)
        sys.exit(1)
    with open(family_path) as fh:
        return json.load(fh), family_path


def _load_strategy_wf(strategy_name: str) -> tuple:
    """
    Import walk-forward family module and return (mod, strategy_path).
    Family modules live in research/families/ and must expose positions(df, **params).
    """
    strategy_path = FAMILIES_DIR / f"{strategy_name}.py"
    if not strategy_path.exists():
        print(f"strategy file not found: {strategy_path}", file=sys.stderr)
        sys.exit(1)
    spec = importlib.util.spec_from_file_location(strategy_name, strategy_path)
    mod  = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "positions"):
        print(
            f"strategy {strategy_name}.py must expose positions(df, **params).",
            file=sys.stderr,
        )
        sys.exit(1)
    return mod, strategy_path


def _check_committed_sweep(family_path: Path, strategy_path: Path) -> None:
    """Exit with error if either file is untracked or has uncommitted changes."""
    fam_st   = _git_status(family_path)
    strat_st = _git_status(strategy_path)
    if fam_st or strat_st:
        print(
            "family manifest or strategy not committed -- pre-register before running.",
            file=sys.stderr,
        )
        sys.exit(1)


# ---------------------------------------------------------------------------
# Report + kill log
# ---------------------------------------------------------------------------

def print_sweep_report(
    family_name: str,
    git_hash: str,
    family: dict,
    results_by_symbol: dict,
    cond_results: dict,
    verdict: str,
) -> None:
    w = 80
    print("=" * w)
    print(
        f"WF Sweep: {family_name}  |  Commit: {git_hash[:8]}  |  {date.today()}"
    )
    print(
        f"IS: {family.get('is_months',18)}m  "
        f"OOS: {family.get('oos_months',6)}m  "
        f"Step: {family.get('step_months',6)}m  "
        f"Taker: {TAKER_COST}  Maker: {MAKER_COST} (optimistic-bound)"
    )
    print("=" * w)

    for symbol, res in results_by_symbol.items():
        print(f"\n-- {symbol}  ({res['total_windows']} windows, "
              f"{res['total_combos']} combos/window, "
              f"{res['total_oos_months']}m OOS coverage)")

        # Per-window table
        print(f"\n  {'W#':>2}  {'IS period':>23}  {'OOS period':>23}  "
              f"{'IS Sh':>6}  {'IS Tr':>5}  "
              f"{'OOS Sh(T)':>9}  {'OOS Sh(M)':>9}  "
              f"{'OOS Ret%(T)':>11}  {'OOS Ret%(M)':>11}  {'Tr':>4}  Selected params")
        print("  " + "-" * 110)
        for wn in res["windows"]:
            is_p  = f"{wn['is_period'][0]} → {wn['is_period'][1]}"
            oos_p = f"{wn['oos_period'][0]} → {wn['oos_period'][1]}"
            print(
                f"  {wn['window_num']:>2}  {is_p:>23}  {oos_p:>23}  "
                f"{wn['is_sharpe']:>+6.2f}  {wn['is_trades']:>5}  "
                f"{wn['oos_sharpe_taker']:>+9.2f}  {wn['oos_sharpe_maker']:>+9.2f}  "
                f"{wn['oos_return_taker']:>+11.1f}  {wn['oos_return_maker']:>+11.1f}  "
                f"{wn['oos_trades']:>4}  {wn['selected_params']}"
            )

        # Stitched OOS metrics -- dual column
        print(f"\n  OOS stitched metrics  "
              f"(taker = gate column, maker = optimistic-bound / informational)\n")
        print(f"  {'Metric':<30}  {'Taker':>12}  {'Maker':>12}")
        print("  " + "-" * 58)
        t = res["oos_metrics_taker"]
        m = res["oos_metrics_maker"]
        rows = [
            ("Total return %",          f"{t['total_return']:>+12.1f}", f"{m['total_return']:>+12.1f}"),
            ("  H1 %",                  f"{t['total_return_h1']:>+12.1f}", f"{m['total_return_h1']:>+12.1f}"),
            ("  H2 %",                  f"{t['total_return_h2']:>+12.1f}", f"{m['total_return_h2']:>+12.1f}"),
            ("CAGR %",                  f"{t['cagr']:>+12.1f}", f"{m['cagr']:>+12.1f}"),
            ("Sharpe",                  f"{t['sharpe']:>+12.2f}", f"{m['sharpe']:>+12.2f}"),
            ("Max DD %",                f"{t['max_dd']:>12.1f}", f"{m['max_dd']:>12.1f}"),
            ("Sharpe - B&H",            f"{t['sharpe_minus_buyhold']:>+12.2f}", f"{m['sharpe_minus_buyhold']:>+12.2f}"),
            ("DD / B&H DD",             f"{t['max_dd_vs_buyhold_factor']:>12.2f}", f"{m['max_dd_vs_buyhold_factor']:>12.2f}"),
            ("Trades",                  f"{t['num_trades']:>12}", f"{'(same)':>12}"),
            ("Win rate",                f"{t['win_rate']:>12.3f}", f"{m['win_rate']:>12.3f}"),
            ("Trades / month",          f"{t['trades_per_month']:>12.2f}", f"{'(same)':>12}"),
            ("B&H total %",             f"{t['_bh_total']:>+12.1f}", ""),
            ("B&H Sharpe",              f"{t['_bh_sharpe']:>+12.2f}", ""),
            ("B&H max DD %",            f"{t['_bh_max_dd']:>12.1f}", ""),
        ]
        for label, tv, mv in rows:
            print(f"  {label:<30}  {tv}  {mv}")

    # Gate conditions (taker column only)
    print()
    sym_list = list(results_by_symbol)
    cond_col_w = 46
    sym_col_w = max(12, *(len(s) for s in sym_list))
    header = f"  {'Condition':<{cond_col_w}}"
    for sym in sym_list:
        header += f"  {sym:<{sym_col_w}}"
    print(header)
    print("  " + "-" * (cond_col_w + (sym_col_w + 2) * len(sym_list)))
    for i, cond in enumerate(family["conditions"]):
        desc = f"{cond['metric']} {cond['operator']} {cond['threshold']}"
        row = f"  {desc:<{cond_col_w}}"
        for sym in sym_list:
            _, passed, actual = cond_results[sym][i]
            cell = "PASS" if passed else f"FAIL({actual:.3f})"
            row += f"  {cell:<{sym_col_w}}"
        print(row)

    print()
    print(f"Pass mode : {family.get('pass_mode', 'any_symbol')}")
    print(f"\nVERDICT   : {verdict}")
    print("=" * w)


def append_sweep_log(
    family_name: str,
    git_hash: str,
    family: dict,
    results_by_symbol: dict,
    cond_results: dict,
    verdict: str,
) -> None:
    today = date.today().isoformat()
    symbols = list(results_by_symbol)

    # Build per-symbol summary table (taker | maker).
    sym_rows = []
    for sym, res in results_by_symbol.items():
        t = res["oos_metrics_taker"]
        m = res["oos_metrics_maker"]
        sym_rows.append(
            f"| {sym} "
            f"| {t['total_return']:+.1f} | {t['cagr']:+.1f} | {t['sharpe']:.2f} | {t['max_dd']:.1f} "
            f"| {m['total_return']:+.1f} | {m['cagr']:+.1f} | {m['sharpe']:.2f} | {m['max_dd']:.1f} "
            f"| {t['_bh_total']:+.1f} | {t['_bh_sharpe']:.2f} | {t['_bh_max_dd']:.1f} "
            f"| {t['sharpe_minus_buyhold']:+.2f} | {t['num_trades']} | {t['trades_per_month']:.2f} |"
        )

    # Per-window table rows.
    win_rows = []
    for sym, res in results_by_symbol.items():
        for wn in res["windows"]:
            is_p  = f"{wn['is_period'][0]}→{wn['is_period'][1]}"
            oos_p = f"{wn['oos_period'][0]}→{wn['oos_period'][1]}"
            win_rows.append(
                f"| {sym} | W{wn['window_num']} | {is_p} | {oos_p} "
                f"| {wn['is_sharpe']:+.2f} | {wn['is_trades']} "
                f"| {wn['oos_sharpe_taker']:+.2f} | {wn['oos_return_taker']:+.1f} "
                f"| {wn['oos_sharpe_maker']:+.2f} | {wn['oos_return_maker']:+.1f} "
                f"| {wn['oos_trades']} | {wn['selected_params']} |"
            )

    # Gate condition rows.
    cond_rows = []
    for i, cond in enumerate(family["conditions"]):
        desc = f"`{cond['metric']} {cond['operator']} {cond['threshold']}`"
        row = f"| {desc} |"
        for sym in symbols:
            _, passed, actual = cond_results[sym][i]
            cell = "PASS" if passed else f"FAIL ({actual:.3f})"
            row += f" {cell} |"
        cond_rows.append(row)

    r0 = results_by_symbol[symbols[0]]
    lines = [
        "",
        "---",
        "",
        f"## {today} | {family_name} | WF-SWEEP | {git_hash[:8]}",
        "",
        f"**Family:** {family_name}  ",
        f"**Strategy:** {family['strategy']}  ",
        (f"**Mode:** walk-forward "
         f"(IS: {family.get('is_months',18)}m, "
         f"OOS: {family.get('oos_months',6)}m, "
         f"step: {family.get('step_months',6)}m)  "),
        f"**Symbols:** {', '.join(family['symbols'])}  ",
        (f"**Cost:** taker {TAKER_COST} (gate) / maker {MAKER_COST} (optimistic-bound)  "),
        (f"**Grid:** {r0['total_combos']} combos, "
         f"min_trades_is: {family.get('min_trades_is', 30)}  "),
        (f"**Windows:** {r0['total_windows']}, "
         f"{r0['total_oos_months']}m total OOS coverage  "),
        "",
        "### Per-window results",
        "",
        ("| Symbol | W# | IS period | OOS period "
         "| IS Sh | IS Tr "
         "| OOS Sh(T) | OOS Ret%(T) "
         "| OOS Sh(M) | OOS Ret%(M) "
         "| OOS Tr | Params |"),
        ("|--------|----|-----------|-----------"
         "|-------|-------"
         "|-----------|------------"
         "|-----------|------------"
         "|--------|--------|"),
    ] + win_rows + [
        "",
        "### OOS stitched metrics (taker = gate | maker = optimistic-bound)",
        "",
        ("| Symbol "
         "| Total%(T) | CAGR%(T) | Sh(T) | DD%(T) "
         "| Total%(M) | CAGR%(M) | Sh(M) | DD%(M) "
         "| BH% | BH Sh | BH DD% "
         "| Sh-BH | Trades | Tr/mo |"),
        ("|--------|"
         "----------|----------|-------|--------|"
         "----------|----------|-------|--------|"
         "-----|-------|--------|"
         "-------|--------|-------|"),
    ] + sym_rows + [
        "",
        "### Gate conditions (taker column — OOS metrics only)",
        "",
        "| Condition |" + "".join(f" {s} |" for s in symbols),
        "|-----------|" + "---------|" * len(symbols),
    ] + cond_rows + [
        "",
        f"### VERDICT: {verdict}",
        "",
    ]

    with open(KILL_LOG, "a") as fh:
        fh.write("\n".join(lines) + "\n")

    print(f"\nAppended to {KILL_LOG.relative_to(REPO_ROOT)}")


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run a pre-registered walk-forward sweep and append to KILL_LOG.md."
    )
    parser.add_argument(
        "family",
        help="Family name without .json (e.g. rsi_meanrev_1h_wf_v1)",
    )
    args = parser.parse_args()

    family, family_path = _load_family(args.family)
    strategy_mod, strategy_path = _load_strategy_wf(family["strategy"])
    _check_committed_sweep(family_path, strategy_path)

    git_hash = _git_commit_hash()
    print(f"WF sweep: {args.family}  commit: {git_hash[:8]}")
    print(
        f"IS: {family.get('is_months',18)}m  "
        f"OOS: {family.get('oos_months',6)}m  "
        f"Step: {family.get('step_months',6)}m  "
        f"Grid: {sum(len(v) for v in family['param_grid'].values())} total values"
    )
    print(f"Fetching data for {len(family['symbols'])} symbol(s) ...")
    print()

    results_by_symbol: dict = {}
    for symbol in family["symbols"]:
        print(f"  {symbol} ...", end=" ", flush=True)
        df = fetch_ohlcv(symbol, family["timeframe"], family["data_range"])
        print(f"{len(df)} bars", end=" ", flush=True)
        results_by_symbol[symbol] = sweep_symbol(df, strategy_mod, family)
        res = results_by_symbol[symbol]
        print(f"→ {res['total_windows']} windows, {res['total_combos']} combos/window")

    print()

    # Gate evaluation: conditions apply to oos_metrics_taker for each symbol.
    oos_taker_by_symbol = {
        sym: res["oos_metrics_taker"]
        for sym, res in results_by_symbol.items()
    }
    cond_results, verdict = evaluate_gate(oos_taker_by_symbol, family)

    print_sweep_report(args.family, git_hash, family, results_by_symbol, cond_results, verdict)
    append_sweep_log(args.family, git_hash, family, results_by_symbol, cond_results, verdict)


if __name__ == "__main__":
    main()
