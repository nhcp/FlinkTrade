"""
Reconstruct the real, live S5 DCA basket history from
data/strategy_lab/state.db (read-only) — the ground truth validate.py
checks the simulated D5 control against. Never writes to state.db.
"""
import sqlite3
from pathlib import Path
import pandas as pd

DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "strategy_lab" / "state.db"
OUT_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "research" / "dca" / "s5_real_baskets.csv"


def load_real_baskets() -> pd.DataFrame:
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    df = pd.read_sql_query("select * from trades where strategy_id=5 order by exit_time", con)
    con.close()

    df["entry_time"] = pd.to_datetime(df["entry_time"], format="mixed", utc=True)
    df["exit_time"] = pd.to_datetime(df["exit_time"], format="mixed", utc=True)
    df = df.sort_values("exit_time").reset_index(drop=True)

    gap = df["exit_time"].diff().dt.total_seconds().fillna(999)
    df["basket_id"] = (gap > 30).cumsum()

    baskets = df.groupby("basket_id").agg(
        n_lots=("id", "count"),
        first_entry=("entry_time", "min"),
        last_entry=("entry_time", "max"),
        exit_time=("exit_time", "max"),
        exit_reason=("exit_reason", lambda s: s.mode()[0] if not s.mode().empty else None),
        basket_pnl=("pnl", "sum"),
    ).reset_index()

    baskets["duration_h"] = (baskets["exit_time"] - baskets["first_entry"]).dt.total_seconds() / 3600
    # exit_reason is NULL for the first basket only — a pre-instrumentation
    # logging gap (confirmed: basket_pnl > 0 for that row), not a real
    # dca_profit_target/dca_loss_limit ambiguity.
    baskets.loc[baskets["exit_reason"].isna() & (baskets["basket_pnl"] > 0), "exit_reason"] = "dca_profit_target_untagged"
    return baskets


if __name__ == "__main__":
    b = load_real_baskets()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    b.to_csv(OUT_PATH, index=False)
    print(f"{len(b)} real baskets -> {OUT_PATH}")
    print(b["exit_reason"].value_counts(dropna=False))
    print(f"window: {b['first_entry'].min()} -> {b['exit_time'].max()}")
