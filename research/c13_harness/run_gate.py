"""
Run the C-13 dip-entry birth-certificate reconstruction and append results
to KILL_LOG.md. Mirrors research/harness.py's pre-registration discipline:
refuses to run against an uncommitted gate/engine (see _check_committed).

Usage:
    python research/c13_harness/run_gate.py
"""
import subprocess
import sys
from datetime import date
from pathlib import Path

import pandas as pd

RESEARCH_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = RESEARCH_DIR.parent
sys.path.insert(0, str(RESEARCH_DIR))

from data import fetch_ohlcv, ANNUALIZE  # noqa: E402
from harness import _sharpe, _max_drawdown, _cum_return_pct  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from engine import simulate  # noqa: E402

KILL_LOG = RESEARCH_DIR / "KILL_LOG.md"
GATE_PATH = RESEARCH_DIR / "gates" / "c13_dip_entry_v1.json"
ENGINE_PATH = Path(__file__).resolve().parent / "engine.py"

REGIME_YEARS = [2018, 2022]


def _git_status(path: Path) -> str:
    result = subprocess.run(
        ["git", "status", "--porcelain", str(path)],
        cwd=REPO_ROOT, capture_output=True, text=True,
    )
    return result.stdout.strip()


def _git_commit_hash() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, capture_output=True, text=True,
    )
    return result.stdout.strip()


def _check_committed() -> None:
    for path in (GATE_PATH, ENGINE_PATH):
        status = _git_status(path)
        if status:
            print(f"not committed — pre-register before running: {path}", file=sys.stderr)
            sys.exit(1)


def _rounds_df(rounds: list) -> pd.DataFrame:
    if not rounds:
        return pd.DataFrame()
    return pd.DataFrame([r.__dict__ for r in rounds])


def _daily_return_series(df: pd.DataFrame, rounds_df: pd.DataFrame) -> pd.Series:
    """0 on every day except a round's close date, which carries that round's net_pnl."""
    idx = pd.DatetimeIndex(df["time"])
    sr = pd.Series(0.0, index=idx)
    if not rounds_df.empty:
        by_close = rounds_df.groupby("close_date")["net_pnl"].sum()
        for close_date, pnl in by_close.items():
            cd = pd.Timestamp(close_date)
            if cd in sr.index:
                sr.loc[cd] += pnl
    return sr


def _metrics(df: pd.DataFrame, rounds_df: pd.DataFrame, bh_ret: pd.Series) -> dict:
    ann = ANNUALIZE["1d"]
    sr = _daily_return_series(df, rounds_df)

    strat_eq = (1.0 + sr).cumprod()
    bh_eq = (1.0 + bh_ret).cumprod()

    n = len(sr)
    years = n / ann
    s_total = (strat_eq.iloc[-1] - 1.0) * 100.0
    bh_total = (bh_eq.iloc[-1] - 1.0) * 100.0
    s_cagr = (((1.0 + s_total / 100.0) ** (1.0 / years)) - 1.0) * 100.0 if years > 0 else 0.0

    s_sh = _sharpe(sr, ann)
    bh_sh = _sharpe(bh_ret, ann)
    s_dd = _max_drawdown(strat_eq) * 100.0
    bh_dd = _max_drawdown(bh_eq) * 100.0

    half = n // 2
    h1 = _cum_return_pct(sr.iloc[:half])
    h2 = _cum_return_pct(sr.iloc[half:])

    n_trades = len(rounds_df)
    win_rate = (rounds_df["net_pnl"] > 0).mean() if n_trades else 0.0

    return {
        "total_return": s_total, "total_return_h1": h1, "total_return_h2": h2,
        "cagr": s_cagr, "sharpe": s_sh, "max_dd": s_dd,
        "sharpe_minus_buyhold": s_sh - bh_sh,
        "max_dd_vs_buyhold_factor": (s_dd / bh_dd) if bh_dd > 0.0 else 0.0,
        "num_trades": n_trades, "win_rate": win_rate,
        "_bh_total": bh_total, "_bh_sharpe": bh_sh, "_bh_max_dd": bh_dd,
    }


def _regime_slice(rounds_df: pd.DataFrame, year: int) -> dict:
    if rounds_df.empty:
        return {"n": 0, "win_rate": 0.0, "net_pnl_pct": 0.0, "stops": 0, "forces": 0, "profits": 0}
    open_dates = pd.to_datetime(rounds_df["open_date"])
    sub = rounds_df[open_dates.dt.year == year]
    n = len(sub)
    if n == 0:
        return {"n": 0, "win_rate": 0.0, "net_pnl_pct": 0.0, "stops": 0, "forces": 0, "profits": 0}
    return {
        "n": n,
        "win_rate": float((sub["net_pnl"] > 0).mean()),
        "net_pnl_pct": float((sub["net_pnl"] * 100.0).sum()),
        "stops": int((sub["exit_reason"] == "stop").sum()),
        "forces": int((sub["exit_reason"] == "force").sum()),
        "profits": int((sub["exit_reason"] == "profit").sum()),
    }


def _evaluate_gate(metrics: dict) -> tuple:
    conditions = [
        ("total_return_h1", ">", 0),
        ("total_return_h2", ">", 0),
        ("sharpe_minus_buyhold", ">=", 0),
        ("win_rate", ">=", 0.50),
        ("num_trades", ">=", 100),
    ]
    ops = {">=": lambda v, t: v >= t, ">": lambda v, t: v > t}
    results = []
    for metric, op, threshold in conditions:
        actual = metrics[metric]
        passed = ops[op](actual, threshold)
        results.append((metric, op, threshold, passed, actual))
    verdict = "PASS" if all(r[3] for r in results) else "KILL"
    return results, verdict


def main():
    _check_committed()
    git_hash = _git_commit_hash()

    print("Fetching BTCUSDT 1d full history ...")
    df = fetch_ohlcv("BTCUSDT", "1d", "full_history").reset_index()
    df = df.rename(columns={df.columns[0]: "time"})
    print(f"  {len(df)} daily bars, {df['time'].min()} -> {df['time'].max()}")

    bh_ret = df["close"].pct_change().fillna(0.0)
    bh_ret.index = pd.DatetimeIndex(df["time"])

    results_by_mode = {}
    for stop_mode in ("close", "low"):
        rounds = simulate(df, stop_mode=stop_mode)
        rounds_df = _rounds_df(rounds)
        metrics = _metrics(df, rounds_df, bh_ret)
        regimes = {y: _regime_slice(rounds_df, y) for y in REGIME_YEARS}
        results_by_mode[stop_mode] = {"rounds_df": rounds_df, "metrics": metrics, "regimes": regimes}
        print(f"\n=== stop_mode={stop_mode} ===")
        print(f"  rounds: {metrics['num_trades']}  win_rate: {metrics['win_rate']:.3f}  "
              f"total_return: {metrics['total_return']:+.1f}%  sharpe: {metrics['sharpe']:.2f}  "
              f"sharpe_minus_bh: {metrics['sharpe_minus_buyhold']:+.2f}")
        print(f"  h1: {metrics['total_return_h1']:+.1f}%  h2: {metrics['total_return_h2']:+.1f}%  "
              f"maxDD: {metrics['max_dd']:.1f}%  BH total: {metrics['_bh_total']:+.1f}%")
        for y in REGIME_YEARS:
            r = regimes[y]
            print(f"  {y}: n={r['n']} win_rate={r['win_rate']:.3f} net_pnl={r['net_pnl_pct']:+.2f}% "
                  f"(profit={r['profits']} stop={r['stops']} force={r['forces']})")

    gate_metrics = results_by_mode["low"]["metrics"]
    cond_results, verdict = _evaluate_gate(gate_metrics)

    print("\n=== GATE (binds on stop_mode=low) ===")
    for metric, op, threshold, passed, actual in cond_results:
        status = "PASS" if passed else f"FAIL({actual:.3f})"
        print(f"  {metric} {op} {threshold}: {status}")
    print(f"\nVERDICT: {verdict}")

    _append_kill_log(git_hash, results_by_mode, cond_results, verdict, df)
    print(f"\nAppended to {KILL_LOG.relative_to(REPO_ROOT)}")


def _append_kill_log(git_hash, results_by_mode, cond_results, verdict, df):
    today = date.today().isoformat()
    lines = [
        "",
        "---",
        "",
        f"## {today} | c13_dip_entry_v1 | {git_hash[:8]}",
        "",
        "**Gate:** c13_dip_entry_v1  ",
        "**Strategy:** c13_dip_entry (reconstructed birth-certificate backtest, see "
        "docs/research-pipeline.md 'C-13 dip-entry' section for full pre-registration)  ",
        "**Symbols:** BTCUSDT  ",
        f"**Timeframe:** 1d | data_range: full_history ({df['time'].min().date()} -> "
        f"{df['time'].max().date()}, {len(df)} bars) | cost: 0.25%/unit round-trip  ",
        "**Gate column:** low (live-realistic stop resolution; `close` column reported "
        "as an informational/optimistic bound only)  ",
        "",
        "### Per-column metrics",
        "",
        "| Column | Rounds | Win% | Total% | H1% | H2% | Sharpe | Sh-BH | maxDD% | BH% |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for mode in ("close", "low"):
        m = results_by_mode[mode]["metrics"]
        lines.append(
            f"| {mode} | {m['num_trades']} | {m['win_rate']*100:.1f} | {m['total_return']:+.2f} | "
            f"{m['total_return_h1']:+.2f} | {m['total_return_h2']:+.2f} | {m['sharpe']:.2f} | "
            f"{m['sharpe_minus_buyhold']:+.2f} | {m['max_dd']:.1f} | {m['_bh_total']:+.1f} |"
        )

    lines += ["", "### Regime breakdown (descriptive, not gating)", "",
              "| Column | Year | Rounds | Win% | Net% | Profit | Stop | Force |",
              "|---|---|---|---|---|---|---|---|"]
    for mode in ("close", "low"):
        for y in REGIME_YEARS:
            r = results_by_mode[mode]["regimes"][y]
            lines.append(
                f"| {mode} | {y} | {r['n']} | {r['win_rate']*100:.1f} | {r['net_pnl_pct']:+.2f} | "
                f"{r['profits']} | {r['stops']} | {r['forces']} |"
            )

    lines += ["", "### Gate conditions (evaluated on `low`)", "",
              "| Condition | Result |", "|---|---|"]
    for metric, op, threshold, passed, actual in cond_results:
        cell = "PASS" if passed else f"FAIL ({actual:.3f})"
        lines.append(f"| `{metric} {op} {threshold}` | {cell} |")

    lines += ["", f"### VERDICT: {verdict}", ""]

    with open(KILL_LOG, "a") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
