"""
Walk-forward OOS engine for the DCA bidirectional screen.

Reuses, unmodified, the project's existing walk-forward machinery:
  - research/sweep.py:  build_windows() (rolling IS/OOS window construction),
                         _positions_raw() (position/return/switch decomposition
                         with the standard 1-bar lookahead shift)
  - research/harness.py: _sharpe, _max_drawdown, _cum_return_pct, _win_rate
  - research/data.py:    ANNUALIZE

Deliberately does NOT reuse sweep.py's select_best_combo()/grid-search: these
100 variants are pre-registered with fixed parameters (like
dca_harness/variants.py), not fit on the IS slice. The IS slice of each
window is unused by this program -- it exists only so every OOS window sits
behind a real, held-out time boundary, per gate.json's walk_forward block.

New in this file: Sortino, per-trade return extraction, the tail-risk
diagnostics gate.json gates on (worst/avg loss ratio, max consecutive
losing trades), and the multi-window aggregation/verdict logic -- none of
which existed anywhere else in the repo.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RESEARCH_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RESEARCH_DIR))
from data import ANNUALIZE  # noqa: E402
from harness import _sharpe, _max_drawdown, _cum_return_pct, _win_rate  # noqa: E402
from sweep import build_windows, _positions_raw  # noqa: E402

INTERVAL = "1h"
ANN = ANNUALIZE[INTERVAL]


def _sortino(rets: pd.Series, ann: int) -> float:
    if len(rets) < 2:
        return 0.0
    downside = rets[rets < 0]
    dd_std = downside.std(ddof=0)
    if not np.isfinite(dd_std) or dd_std == 0.0:
        return 0.0
    return float(rets.mean() / dd_std * np.sqrt(ann))


def _trade_returns(sp: pd.Series, sr: pd.Series) -> list:
    """Net return per discrete trade (contiguous non-zero-position segment)."""
    in_trade = sp != 0
    if not in_trade.any():
        return []
    prev_sp = sp.shift(1).fillna(0)
    trade_start = in_trade & (sp != prev_sp)
    trade_id = trade_start.cumsum().copy()
    trade_id[~in_trade] = 0
    return [float(sr[trade_id == tid].sum()) for tid in trade_id[in_trade].unique()]


def _max_consecutive_losses(trade_rets: list) -> int:
    longest = cur = 0
    for r in trade_rets:
        if r < 0:
            cur += 1
            longest = max(longest, cur)
        else:
            cur = 0
    return longest


def run_variant(df: pd.DataFrame, family_mod, params: dict, gate: dict, cost_per_side: float) -> dict:
    """
    Run one fixed-parameter variant through the full walk-forward OOS
    protocol in gate['walk_forward'] and return every metric gate.json's
    conditions check, plus per-window diagnostics for the KILL_LOG entry.
    """
    wf = gate["walk_forward"]
    windows = build_windows(df, wf["is_months"], wf["oos_months"], wf["step_months"])
    if len(windows) < wf["min_oos_windows"]:
        raise ValueError(
            f"Only {len(windows)} walk-forward windows fit the data; "
            f"need >= {wf['min_oos_windows']}."
        )

    sp_list, rv_list, sw_list, bh_list = [], [], [], []
    per_window = []

    for w in windows:
        oos_df = w["oos_df"]
        sp, rv, switch = _positions_raw(oos_df, family_mod, params)
        sp_list.append(sp); rv_list.append(rv); sw_list.append(switch); bh_list.append(rv.copy())

        sr_w = sp * rv - cost_per_side * switch
        n_trades_w = int(switch.sum())
        sharpe_w = _sharpe(sr_w, ANN) if n_trades_w > 0 else 0.0

        per_window.append({
            "window_num": w["window_num"],
            "oos_period": (str(w["oos_start"].date()), str(w["oos_end"].date())),
            "oos_trades": n_trades_w,
            "oos_sharpe": round(sharpe_w, 3),
            "oos_return_pct": round(float(((1.0 + sr_w).prod() - 1.0) * 100.0), 2),
        })

    sp = pd.concat(sp_list); rv = pd.concat(rv_list); switch = pd.concat(sw_list); bh = pd.concat(bh_list)
    sr = sp * rv - cost_per_side * switch

    strat_eq = (1.0 + sr).cumprod()
    bh_eq = (1.0 + bh).cumprod()
    bh_sh = _sharpe(bh, ANN)

    trade_rets = _trade_returns(sp, sr)
    losing = [r for r in trade_rets if r < 0]
    avg_loss = float(np.mean(losing)) if losing else 0.0
    worst = float(min(trade_rets)) if trade_rets else 0.0

    n_windows_pos_sharpe = sum(1 for pw in per_window if pw["oos_sharpe"] > 0)

    metrics = {
        "oos_total_trades": int(switch.sum()),
        "oos_trades_per_window_min": min((pw["oos_trades"] for pw in per_window), default=0),
        "oos_windows_count": len(windows),
        "oos_windows_positive_sharpe_frac": round(n_windows_pos_sharpe / len(windows), 3),
        "oos_sharpe": round(_sharpe(sr, ANN), 3),
        "oos_sortino": round(_sortino(sr, ANN), 3),
        "oos_sharpe_minus_buyhold": round(_sharpe(sr, ANN) - bh_sh, 3),
        "oos_max_drawdown_pct": round(_max_drawdown(strat_eq) * 100.0, 2),
        "oos_win_rate": round(_win_rate(sp, sr), 4),
        "oos_total_return_pct": round(_cum_return_pct(sr), 2),
        "oos_num_discrete_trades": len(trade_rets),
        "oos_avg_losing_trade_return_pct": round(avg_loss * 100.0, 3),
        "oos_worst_trade_return_pct": round(worst * 100.0, 3),
        "oos_worst_to_avg_loss_ratio": round(abs(worst / avg_loss), 2) if avg_loss != 0 else 0.0,
        "oos_max_consecutive_losing_trades": _max_consecutive_losses(trade_rets),
        "_bh_sharpe": round(bh_sh, 3),
        "_bh_total_pct": round(float((bh_eq.iloc[-1] - 1.0) * 100.0), 2),
    }

    return {"metrics": metrics, "per_window": per_window}


def evaluate_gate(result: dict, gate: dict) -> tuple:
    """Returns (cond_results: list[(name, passed, actual, threshold)], verdict: 'PASS'|'KILL')."""
    m = result["metrics"]
    c = gate["conditions"]

    checks = [
        ("min_oos_trades_per_window", m["oos_trades_per_window_min"] >= c["min_oos_trades_per_window"]["value"],
         m["oos_trades_per_window_min"], c["min_oos_trades_per_window"]["value"]),
        ("min_oos_trades_total", m["oos_total_trades"] >= c["min_oos_trades_total"]["value"],
         m["oos_total_trades"], c["min_oos_trades_total"]["value"]),
        ("min_windows_positive_sharpe_frac",
         m["oos_windows_positive_sharpe_frac"] >= c["min_windows_positive_sharpe_frac"]["value"],
         m["oos_windows_positive_sharpe_frac"], c["min_windows_positive_sharpe_frac"]["value"]),
        ("min_oos_sharpe", m["oos_sharpe"] >= c["min_oos_sharpe"]["value"],
         m["oos_sharpe"], c["min_oos_sharpe"]["value"]),
        ("min_oos_sortino", m["oos_sortino"] >= c["min_oos_sortino"]["value"],
         m["oos_sortino"], c["min_oos_sortino"]["value"]),
        ("min_oos_win_rate", m["oos_win_rate"] >= c["min_oos_win_rate"]["value"],
         m["oos_win_rate"], c["min_oos_win_rate"]["value"]),
        ("max_oos_drawdown_pct", m["oos_max_drawdown_pct"] <= c["max_oos_drawdown_pct"]["value"],
         m["oos_max_drawdown_pct"], c["max_oos_drawdown_pct"]["value"]),
        ("max_worst_to_avg_loss_ratio",
         m["oos_worst_to_avg_loss_ratio"] <= c["max_worst_to_avg_loss_ratio"]["value"] if m["oos_worst_to_avg_loss_ratio"] > 0 else True,
         m["oos_worst_to_avg_loss_ratio"], c["max_worst_to_avg_loss_ratio"]["value"]),
        ("max_consecutive_losing_trades",
         m["oos_max_consecutive_losing_trades"] <= c["max_consecutive_losing_trades"]["value"],
         m["oos_max_consecutive_losing_trades"], c["max_consecutive_losing_trades"]["value"]),
    ]
    verdict = "PASS" if all(passed for _, passed, _, _ in checks) else "KILL"
    return checks, verdict
