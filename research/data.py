"""
Binance spot OHLCV fetcher with incremental parquet cache.

Cache strategy
--------------
Each (symbol, interval) is stored in data_cache/<symbol>_<interval>.parquet.
On first fetch, data is pulled from start_ms forward.  On subsequent fetches,
only bars newer than the last cached bar are requested (append-only extension).
The caller receives a slice filtered to [start_ms, end_ms].

The most recent bar returned may be incomplete (current open candle); for
historical research this is acceptable — the bar will be final by the next run.
"""

import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

RESEARCH_DIR = Path(__file__).resolve().parent
CACHE_DIR = RESEARCH_DIR / "data_cache"

_BINANCE_URL = "https://api.binance.com/api/v3/klines"
_FULL_HISTORY_MS = 1_483_228_800_000   # 2017-01-01 00:00:00 UTC
_BAR_MS = {"1d": 86_400_000, "1h": 3_600_000, "5m": 300_000}

# Annualisation factors for Sharpe — used by harness.py
ANNUALIZE = {"1d": 365, "1h": 8760, "5m": 105_120}   # 5m: 288 bars/day × 365


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def fetch_ohlcv(symbol: str, interval: str, data_range) -> pd.DataFrame:
    """
    Return OHLCV DataFrame indexed by UTC datetime.

    Columns: open, high, low, close, volume.

    data_range accepts:
        "full_history"                          -> from 2017-01-01
        "Ny"  (e.g. "1y", "2y")               -> last N calendar years
        {"start": "YYYY-MM-DD"}                 -> from date, no end filter
        {"start": "YYYY-MM-DD",
         "end":   "YYYY-MM-DD"}                 -> explicit window
    """
    if interval not in _BAR_MS:
        raise ValueError(f"Unsupported interval {interval!r}. Supported: {sorted(_BAR_MS)}")

    start_ms, end_ms = _parse_data_range(data_range)
    cache_path = CACHE_DIR / f"{symbol}_{interval}.parquet"

    existing = _load_cache(cache_path)
    fetch_from = _next_fetch_start(existing, start_ms, _BAR_MS[interval])

    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    cutoff_ms = end_ms if end_ms else now_ms

    new_bars = _fetch_all(symbol, interval, fetch_from, cutoff_ms, _BAR_MS[interval])

    if new_bars:
        new_df = _rows_to_df(new_bars)
        combined = _merge(existing, new_df)
        _save_cache(combined, cache_path)
    else:
        combined = existing if existing is not None else pd.DataFrame()

    if combined.empty:
        raise RuntimeError(f"No data available for {symbol}/{interval}")

    return _slice(combined, start_ms, end_ms)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _parse_data_range(data_range) -> tuple:
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    if data_range == "full_history":
        return _FULL_HISTORY_MS, None
    if isinstance(data_range, str) and data_range.endswith("y"):
        years = int(data_range[:-1])
        return now_ms - years * 365 * 86_400_000, None
    if isinstance(data_range, dict):
        start = _iso_to_ms(data_range["start"])
        end = _iso_to_ms(data_range["end"]) if "end" in data_range else None
        return start, end
    raise ValueError(f"Unknown data_range format: {data_range!r}")


def _iso_to_ms(date_str: str) -> int:
    dt = datetime.fromisoformat(date_str).replace(tzinfo=timezone.utc)
    return int(dt.timestamp() * 1000)


def _load_cache(cache_path: Path):
    if cache_path.exists():
        return pd.read_parquet(cache_path)
    return None


def _next_fetch_start(existing, requested_start_ms: int, bar_ms: int) -> int:
    if existing is not None and not existing.empty:
        last_ms = int(existing.index[-1].timestamp() * 1000)
        return last_ms + bar_ms
    return requested_start_ms


def _fetch_all(symbol: str, interval: str, start_ms: int, cutoff_ms: int, bar_ms: int) -> list:
    rows = []
    cursor = start_ms
    while cursor < cutoff_ms:
        batch = _fetch_batch(symbol, interval, cursor)
        if not batch:
            break
        rows.extend(batch)
        if len(batch) < 1000:
            break
        cursor = batch[-1][0] + bar_ms
        time.sleep(0.25)
    return rows


def _fetch_batch(symbol: str, interval: str, start_ms: int) -> list:
    url = (
        f"{_BINANCE_URL}?symbol={symbol}&interval={interval}"
        f"&limit=1000&startTime={start_ms}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "flinktrade-research/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


def _rows_to_df(rows: list) -> pd.DataFrame:
    cols = ["open_time", "open", "high", "low", "close", "volume",
            "close_time", "qv", "n", "tbv", "tbqv", "ignore"]
    df = pd.DataFrame(rows, columns=cols)[["open_time", "open", "high", "low", "close", "volume"]]
    for c in ("open", "high", "low", "close", "volume"):
        df[c] = df[c].astype(float)
    df["time"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    return df.set_index("time").drop(columns="open_time")


def _merge(existing, new_df: pd.DataFrame) -> pd.DataFrame:
    if existing is None or existing.empty:
        return new_df
    combined = pd.concat([existing, new_df])
    combined = combined[~combined.index.duplicated(keep="last")]
    return combined.sort_index()


def _save_cache(df: pd.DataFrame, cache_path: Path) -> None:
    CACHE_DIR.mkdir(exist_ok=True)
    df.to_parquet(cache_path)


def _slice(df: pd.DataFrame, start_ms: int, end_ms) -> pd.DataFrame:
    start_dt = pd.Timestamp(start_ms, unit="ms", tz="UTC")
    df = df[df.index >= start_dt]
    if end_ms:
        end_dt = pd.Timestamp(end_ms, unit="ms", tz="UTC")
        df = df[df.index <= end_dt]
    return df
