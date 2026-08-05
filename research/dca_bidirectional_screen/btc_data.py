"""
BTCUSDT 1h OHLCV for the DCA bidirectional screen.

Reuses the existing cached full-history Binance BTCUSDT 5m data at
data/research/dca/btc_5m.csv (built by research/dca_harness/, no new fetch)
and resamples it to 1h, caching the result locally so repeated runs don't
re-resample 940k 5m rows every time.
"""
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SRC_5M = REPO_ROOT / "data" / "research" / "dca" / "btc_5m.csv"
CACHE_DIR = Path(__file__).resolve().parent / "data_cache"
CACHE_1H = CACHE_DIR / "BTCUSDT_1h.parquet"


def load_btc_1h(force_rebuild: bool = False) -> pd.DataFrame:
    """Return 1h OHLCV DataFrame indexed by UTC datetime, columns open/high/low/close/volume."""
    if CACHE_1H.exists() and not force_rebuild:
        return pd.read_parquet(CACHE_1H)

    raw = pd.read_csv(SRC_5M, parse_dates=["time"])
    raw = raw.sort_values("time").set_index("time")

    h = raw.resample("1h").agg({
        "open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum",
    }).dropna()

    CACHE_DIR.mkdir(exist_ok=True)
    h.to_parquet(CACHE_1H)
    return h


if __name__ == "__main__":
    df = load_btc_1h(force_rebuild=True)
    print(f"{len(df)} 1h bars, {df.index.min()} -> {df.index.max()}")
    print(f"cached -> {CACHE_1H}")
