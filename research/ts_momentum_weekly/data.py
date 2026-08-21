"""
ts_momentum_weekly — data fetcher + weekly resample.

Deliberately does NOT `sys.path`-import research/data.py's fetch_ohlcv,
even though the underlying data (Binance spot daily klines) is identical.
Both modules are named data.py; research/harness.py itself does `from
data import fetch_ohlcv, ANNUALIZE`, so importing harness.py (directly or
transitively) after this family's own data.py has already claimed the
module name "data" in sys.modules raises ImportError -- the exact
collision this session's own git history already hit and fixed twice
today for vrp_regime_gated (commits ab03a98, c48fc41). Same fix
precedent as vrp_regime_gated/data.py and research/funding_carry/data.py:
each family with its own data.py owns a small, independent fetcher
rather than sys.path-importing a same-named sibling module. This
module's engine.py correspondingly reimplements harness.py's three
metric primitives locally instead of importing them -- see engine.py.

Daily bars are fetched directly from Binance's public spot klines
endpoint (same source/convention as research/data.py, full history from
2017-01-01), cached independently in this family's own data_cache/, then
resampled to weekly (W-MON) locally. Only "close" is used by strategy.py.
"""

import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
CACHE_DIR = HERE / "data_cache"

_KLINES_URL = "https://api.binance.com/api/v3/klines"
_FULL_HISTORY_MS = 1_483_228_800_000   # 2017-01-01 00:00:00 UTC, same anchor as research/data.py

WEEKLY_ANNUALIZE = 52   # weeks/year, this module's own constant


def fetch_daily(symbol: str) -> pd.DataFrame:
    """Full-history daily OHLCV for `symbol`, incrementally cached."""
    CACHE_DIR.mkdir(exist_ok=True)
    cache_path = CACHE_DIR / f"{symbol}_1d.parquet"
    existing = _load_cache(cache_path)
    fetch_from = _FULL_HISTORY_MS if existing is None else \
        int(existing.index.max().timestamp() * 1000) + 86_400_000
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)

    rows = _fetch_klines(symbol, fetch_from, now_ms)
    if rows:
        new_df = _rows_to_df(rows)
        combined = new_df if existing is None else \
            pd.concat([existing, new_df]).groupby(level=0).last().sort_index()
        combined.to_parquet(cache_path)
    else:
        combined = existing
        if combined is None:
            raise RuntimeError(f"No data available for {symbol}/1d")
    return combined


def fetch_weekly(symbol: str) -> pd.DataFrame:
    daily = fetch_daily(symbol)
    weekly = daily.resample("W-MON").agg({
        "open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum",
    }).dropna()
    return weekly


def _rows_to_df(rows: list) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=["ts_ms", "open", "high", "low", "close", "volume"])
    df["date"] = pd.to_datetime(df["ts_ms"], unit="ms", utc=True)
    return df.set_index("date")[["open", "high", "low", "close", "volume"]]


def _load_cache(cache_path: Path) -> pd.DataFrame | None:
    if not cache_path.exists():
        return None
    df = pd.read_parquet(cache_path)
    df.index = pd.to_datetime(df.index, utc=True)
    return df.sort_index()


def _fetch_klines(symbol: str, start_ms: int, end_ms: int) -> list:
    rows = []
    cur = start_ms
    day_ms = 86_400_000
    while cur < end_ms:
        req = urllib.request.Request(
            f"{_KLINES_URL}?symbol={symbol}&interval=1d&startTime={cur}&endTime={end_ms}&limit=1000"
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            batch = json.loads(resp.read())
        if not batch:
            break
        for k in batch:
            rows.append((int(k[0]), float(k[1]), float(k[2]), float(k[3]), float(k[4]), float(k[5])))
        last_ts = batch[-1][0]
        if last_ts + day_ms <= cur:
            break
        cur = last_ts + day_ms
        time.sleep(0.15)
    return rows


if __name__ == "__main__":
    for sym in ["BTCUSDT", "ETHUSDT"]:
        w = fetch_weekly(sym)
        print(f"{sym}: {len(w)} weekly bars, {w.index.min().date()} .. {w.index.max().date()}")
