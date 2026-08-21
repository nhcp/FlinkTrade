"""
vrp_regime_gated — data fetchers.

Two series, cached independently in this family's own data_cache/ (same
per-family-owns-its-data convention as research/funding_carry/data.py):

1. Deribit BTC DVOL — the 30-day, VIX-style, forward-looking implied
   volatility index for BTC options (public endpoint, no auth). This is
   the "IV" leg of the variance risk premium. Deribit's DVOL index only
   has real published history from 2021-03-24 onward (confirmed by direct
   probe this session — daily API checks from 2018 through early 2021
   returned zero rows every time, first non-empty day is 2021-03-24).
   There is no synthetic backfill: this pilot's data window starts there,
   not earlier, unlike this repo's Binance-spot families which reach back
   to 2017.

2. BTCUSDT daily spot close, fetched directly from Binance's public spot
   klines endpoint for the "RV" leg (realized volatility computed from
   spot log returns). This family writes its own minimal fetcher rather
   than importing research/data.py's fetch_ohlcv -- both modules are
   named data.py, and research/funding_carry/data.py (the closest
   precedent for a family with its own data.py) resolves the same
   name collision the same way: each family owns a small, independent
   fetcher rather than sys.path-importing a same-named sibling module.
"""

import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
CACHE_DIR = HERE / "data_cache"

_DVOL_URL = "https://www.deribit.com/api/v2/public/get_volatility_index_data"
_SPOT_KLINES_URL = "https://api.binance.com/api/v3/klines"
DVOL_CACHE = CACHE_DIR / "dvol_btc.parquet"
SPOT_CACHE = CACHE_DIR / "btcusdt_1d.parquet"

# Confirmed by direct probe this session (see module docstring). Fixed here,
# not re-derived at every run, so the pre-registered data_range in the gate
# JSON and this fetcher agree by construction.
DVOL_FIRST_DATE = "2021-03-24"


def fetch_dvol_btc(end_date: str | None = None) -> pd.Series:
    """
    Return BTC DVOL as a daily series (UTC date index, float % vol points),
    from DVOL_FIRST_DATE through end_date (default: latest available).
    Incrementally cached in data_cache/dvol_btc.parquet -- only bars newer
    than the cache's last timestamp are re-fetched.
    """
    CACHE_DIR.mkdir(exist_ok=True)
    existing = _load_cache()
    start_ms = _next_fetch_start(existing)
    end_ms = int(datetime.now(timezone.utc).timestamp() * 1000) if end_date is None else \
        int(pd.Timestamp(end_date, tz="UTC").timestamp() * 1000)

    rows = _fetch_all(start_ms, end_ms)
    if rows:
        new_df = pd.DataFrame(rows, columns=["ts_ms", "close"])
        new_df["date"] = pd.to_datetime(new_df["ts_ms"], unit="ms", utc=True).dt.floor("D")
        new_daily = new_df.groupby("date")["close"].last()
        combined = new_daily if existing is None else \
            pd.concat([existing, new_daily]).groupby(level=0).last().sort_index()
        combined.to_frame("close").to_parquet(DVOL_CACHE)
    else:
        combined = existing
        if combined is None:
            raise RuntimeError("No DVOL data available and no cache present")

    if end_date is not None:
        combined = combined[combined.index <= pd.Timestamp(end_date, tz="UTC")]
    return combined.rename("dvol")


def fetch_btc_spot(start_date: str, end_date: str) -> pd.DataFrame:
    """Daily BTCUSDT spot OHLCV (Binance), incrementally cached, sliced to [start_date, end_date]."""
    CACHE_DIR.mkdir(exist_ok=True)
    existing = _load_spot_cache()
    start_ms = int(pd.Timestamp(start_date, tz="UTC").timestamp() * 1000)
    end_ms = int(pd.Timestamp(end_date, tz="UTC").timestamp() * 1000)
    fetch_from = start_ms if existing is None else max(
        start_ms, int((existing.index.max() + pd.Timedelta(days=1)).timestamp() * 1000))

    rows = _fetch_spot_klines(fetch_from, end_ms)
    if rows:
        new_df = pd.DataFrame(rows, columns=["ts_ms", "open", "high", "low", "close", "volume"])
        new_df["date"] = pd.to_datetime(new_df["ts_ms"], unit="ms", utc=True)
        new_df = new_df.set_index("date")[["open", "high", "low", "close", "volume"]]
        combined = new_df if existing is None else \
            pd.concat([existing, new_df]).groupby(level=0).last().sort_index()
        combined.to_parquet(SPOT_CACHE)
    else:
        combined = existing
        if combined is None:
            raise RuntimeError("No BTCUSDT spot data available and no cache present")

    s = pd.Timestamp(start_date, tz="UTC")
    e = pd.Timestamp(end_date, tz="UTC")
    return combined[(combined.index >= s) & (combined.index <= e)]


def _load_spot_cache() -> pd.DataFrame | None:
    if not SPOT_CACHE.exists():
        return None
    df = pd.read_parquet(SPOT_CACHE)
    df.index = pd.to_datetime(df.index, utc=True)
    return df.sort_index()


def _fetch_spot_klines(start_ms: int, end_ms: int) -> list:
    rows = []
    cur = start_ms
    day_ms = 86_400_000
    while cur < end_ms:
        req = urllib.request.Request(
            f"{_SPOT_KLINES_URL}?symbol=BTCUSDT&interval=1d&startTime={cur}&endTime={end_ms}&limit=1000"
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


# ---------------------------------------------------------------------------
# Internal
# ---------------------------------------------------------------------------

def _load_cache() -> pd.Series | None:
    if not DVOL_CACHE.exists():
        return None
    df = pd.read_parquet(DVOL_CACHE)
    s = df["close"]
    s.index = pd.to_datetime(s.index, utc=True)
    return s.sort_index()


def _next_fetch_start(existing: pd.Series | None) -> int:
    if existing is None or existing.empty:
        return int(pd.Timestamp(DVOL_FIRST_DATE, tz="UTC").timestamp() * 1000)
    last = existing.index.max()
    return int((last + pd.Timedelta(days=1)).timestamp() * 1000)


def _fetch_all(start_ms: int, end_ms: int) -> list:
    rows = []
    cur = start_ms
    while cur < end_ms:
        chunk_end = min(cur + 1000 * 3600 * 1000, end_ms)  # Deribit caps ~1000 points/call
        req = urllib.request.Request(
            f"{_DVOL_URL}?currency=BTC&start_timestamp={cur}&end_timestamp={chunk_end}&resolution=3600"
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            payload = json.loads(resp.read())
        data = payload.get("result", {}).get("data", [])
        if not data:
            cur = chunk_end + 1
            continue
        for row in data:
            rows.append((int(row[0]), float(row[4])))  # (ts_ms, close)
        last_ts = data[-1][0]
        cur = max(last_ts + 1, chunk_end + 1)
        time.sleep(0.15)
    return rows


if __name__ == "__main__":
    dvol = fetch_dvol_btc()
    print(f"BTC DVOL: {len(dvol)} daily rows, {dvol.index.min().date()} .. {dvol.index.max().date()}")
    print(dvol.describe())
