"""
Binance data fetcher for the funding-carry pilot.

Pulls three series per symbol, all cached as parquet in data_cache/:
  - funding rate history   (fapi/v1/fundingRate)     -> {SYMBOL}_funding.parquet
  - perp OHLCV, 8h bars    (fapi/v1/klines)           -> {SYMBOL}_perp_8h.parquet
  - spot OHLCV, 8h bars    (api/v3/klines)            -> {SYMBOL}_spot_8h.parquet

Binance is used instead of Kraken Futures (the exchange the live bot
actually trades on) because Kraken's funding-history endpoint only goes
back about a year (~8,900 hourly rows to 2025-07-27 as of this pilot);
Binance's BTCUSDT perpetual funding history goes back to 2019-09-10 (ETH:
2019-11-27), 8h intervals throughout, ~7,556 rows for BTC. Same
data-source substitution the DCA research program made (Binance spot vs
Kraken PI_XBTUSD) and the same caveat applies: this backtest is valid for
methodology and relative magnitude, not for predicting exact Kraken
dollar P&L. See docs/research-pipeline.md, funding-carry pre-registration
section, for the full disclosure.
"""

import json
import time
import urllib.request
from pathlib import Path

import pandas as pd

CACHE_DIR = Path(__file__).resolve().parent / "data_cache"
CACHE_DIR.mkdir(exist_ok=True)

_UA = {"User-Agent": "flinktrade-research/funding-carry"}
_FUNDING_URL = "https://fapi.binance.com/fapi/v1/fundingRate"
_PERP_KLINES_URL = "https://fapi.binance.com/fapi/v1/klines"
_SPOT_KLINES_URL = "https://api.binance.com/api/v3/klines"
_MARK_KLINES_URL = "https://fapi.binance.com/fapi/v1/markPriceKlines"

# earliest possible request start — endpoints return whatever they actually have
_START_MS = 1_546_300_800_000  # 2019-01-01 UTC


def _get(url: str) -> list:
    req = urllib.request.Request(url, headers=_UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def _paginate_funding(symbol: str) -> pd.DataFrame:
    out, cur = [], _START_MS
    while True:
        rows = _get(f"{_FUNDING_URL}?symbol={symbol}&startTime={cur}&limit=1000")
        if not rows:
            break
        out.extend(rows)
        last_t = rows[-1]["fundingTime"]
        if last_t <= cur:
            break
        cur = last_t + 1
        if len(rows) < 1000:
            break
        time.sleep(0.15)
    df = pd.DataFrame(out)
    df["funding_time"] = pd.to_datetime(df["fundingTime"], unit="ms", utc=True)
    df["funding_rate"] = df["fundingRate"].astype(float)
    df = df[["funding_time", "funding_rate"]].drop_duplicates("funding_time").sort_values("funding_time")
    return df.reset_index(drop=True)


def _paginate_klines(url: str, symbol: str, interval: str) -> pd.DataFrame:
    out, cur = [], _START_MS
    while True:
        rows = _get(f"{url}?symbol={symbol}&interval={interval}&startTime={cur}&limit=1000")
        if not rows:
            break
        out.extend(rows)
        last_open = rows[-1][0]
        if last_open <= cur:
            break
        cur = last_open + 1
        if len(rows) < 1000:
            break
        time.sleep(0.15)
    df = pd.DataFrame(out, columns=[
        "open_time", "open", "high", "low", "close", "volume",
        "close_time", "quote_vol", "n_trades", "taker_base", "taker_quote", "ignore",
    ])
    df["open_time"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    for c in ("open", "high", "low", "close"):
        df[c] = df[c].astype(float)
    df = df[["open_time", "open", "high", "low", "close"]].drop_duplicates("open_time").sort_values("open_time")
    return df.reset_index(drop=True)


def fetch_all(symbol: str) -> dict:
    """Fetch (or load cached) funding + perp 8h + spot 8h for symbol. Returns dict of DataFrames."""
    paths = {
        "funding": CACHE_DIR / f"{symbol}_funding.parquet",
        "perp": CACHE_DIR / f"{symbol}_perp_8h.parquet",
        "spot": CACHE_DIR / f"{symbol}_spot_8h.parquet",
        "mark": CACHE_DIR / f"{symbol}_mark_8h.parquet",
    }
    out = {}
    if paths["funding"].exists():
        out["funding"] = pd.read_parquet(paths["funding"])
    else:
        out["funding"] = _paginate_funding(symbol)
        out["funding"].to_parquet(paths["funding"])

    if paths["perp"].exists():
        out["perp"] = pd.read_parquet(paths["perp"])
    else:
        out["perp"] = _paginate_klines(_PERP_KLINES_URL, symbol, "8h")
        out["perp"].to_parquet(paths["perp"])

    if paths["spot"].exists():
        out["spot"] = pd.read_parquet(paths["spot"])
    else:
        out["spot"] = _paginate_klines(_SPOT_KLINES_URL, symbol, "8h")
        out["spot"].to_parquet(paths["spot"])

    if paths["mark"].exists():
        out["mark"] = pd.read_parquet(paths["mark"])
    else:
        out["mark"] = _paginate_klines(_MARK_KLINES_URL, symbol, "8h")
        out["mark"].to_parquet(paths["mark"])

    return out


if __name__ == "__main__":
    for sym in ("BTCUSDT", "ETHUSDT"):
        d = fetch_all(sym)
        print(f"{sym}: funding {len(d['funding'])} rows "
              f"[{d['funding']['funding_time'].min()} .. {d['funding']['funding_time'].max()}], "
              f"perp {len(d['perp'])} rows, spot {len(d['spot'])} rows, "
              f"mark {len(d['mark'])} rows [{d['mark']['open_time'].min()} .. {d['mark']['open_time'].max()}]")
