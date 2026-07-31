"""
Fetch & cache 5m BTCUSDT OHLCV history from Binance's public klines endpoint
(no API key required). Paginates forward from Binance's BTCUSDT listing date
and writes incrementally so it's safe to re-run/resume.

Cache: data/research/dca/btc_5m.parquet (data/ is gitignored — this is a
local research cache, not committed).

Research/paper use only — this script makes no trading calls and never
touches app/, data/strategy_lab/, or any live service.
"""
import time
import requests
import pandas as pd
from pathlib import Path

SYMBOL = "BTCUSDT"
INTERVAL = "5m"
BINANCE_URL = "https://api.binance.com/api/v3/klines"
CACHE_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "research" / "dca" / "btc_5m.csv"
LISTING_START_MS = 1502942400000  # 2017-08-17T04:00:00Z, BTCUSDT spot listing
LIMIT = 1000
COLUMNS = ["open_time", "open", "high", "low", "close", "volume", "close_time",
           "quote_volume", "n_trades", "taker_buy_base", "taker_buy_quote", "ignore"]


def _fetch_page(start_ms, limit=LIMIT):
    params = {"symbol": SYMBOL, "interval": INTERVAL, "startTime": start_ms, "limit": limit}
    for attempt in range(5):
        try:
            r = requests.get(BINANCE_URL, params=params, timeout=20)
            if r.status_code == 429 or r.status_code == 418:
                wait = 5 * (attempt + 1)
                print(f"[fetch] rate limited (HTTP {r.status_code}), sleeping {wait}s")
                time.sleep(wait)
                continue
            r.raise_for_status()
            return r.json()
        except requests.exceptions.RequestException as e:
            print(f"[fetch] attempt {attempt + 1}/5 failed: {e}")
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch page starting at {start_ms} after 5 attempts")


def fetch_all(resume=True):
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)

    start_ms = LISTING_START_MS
    existing = None
    if resume and CACHE_PATH.exists():
        existing = pd.read_csv(CACHE_PATH)
        if len(existing):
            start_ms = int(existing["open_time"].max()) + 1
            print(f"[fetch] resuming from cached max open_time -> {pd.to_datetime(start_ms, unit='ms')}")

    now_ms = int(time.time() * 1000)
    chunks = [] if existing is None else [existing]
    n_new_rows = 0
    pages = 0

    while start_ms < now_ms:
        raw = _fetch_page(start_ms)
        if not raw:
            break
        df = pd.DataFrame(raw, columns=COLUMNS)
        chunks.append(df)
        n_new_rows += len(df)
        pages += 1
        last_open = int(df["open_time"].iloc[-1])
        start_ms = last_open + 1

        if pages % 25 == 0:
            print(f"[fetch] {pages} pages, {n_new_rows} new rows, "
                  f"up to {pd.to_datetime(last_open, unit='ms')}")
            # periodic checkpoint so a long run is resumable if interrupted
            _write(chunks)

        if len(raw) < LIMIT:
            # caught up to "now" for this interval
            break

        time.sleep(0.15)  # stay well under Binance's public rate limit

    _write(chunks)
    print(f"[fetch] done. {pages} pages fetched, {n_new_rows} new rows. Cache: {CACHE_PATH}")


def _write(chunks):
    full = pd.concat(chunks, ignore_index=True)
    for col in ["open", "high", "low", "close", "volume"]:
        full[col] = pd.to_numeric(full[col], errors="coerce")
    full["open_time"] = pd.to_numeric(full["open_time"], errors="coerce").astype("int64")
    full = full.drop_duplicates(subset="open_time").sort_values("open_time").reset_index(drop=True)
    full["time"] = pd.to_datetime(full["open_time"], unit="ms", utc=True)
    out = full[["time", "open_time", "open", "high", "low", "close", "volume", "n_trades"]]
    out.to_csv(CACHE_PATH, index=False)


if __name__ == "__main__":
    fetch_all()
