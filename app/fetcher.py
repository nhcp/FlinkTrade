# ─────────────────────────────────────────────
#  fetcher.py  —  Gets price data
#
#  Candle/price data  →  Kraken Futures API (BTC perpetual, PI_XBTUSD)
#  Market/coin pages  →  CoinGecko public API (display only)
#  Fear & Greed       →  alternative.me
#  News               →  CoinTelegraph / CoinDesk RSS
# ─────────────────────────────────────────────

import requests
import pandas as pd
import threading
import time as _time
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

KRAKEN_BASE        = "https://futures.kraken.com/derivatives/api/v3"
KRAKEN_CHARTS_BASE = "https://futures.kraken.com/api/charts/v1/trade"

# Intervals the chart API supports directly
_KRAKEN_INTERVALS = {"1m", "5m", "15m", "30m", "1h", "4h", "1d"}

# Intervals needing resample: (fetch_interval, pandas_resample_rule)
_RESAMPLE_MAP = {
    "3m": ("1m", "3min"),
    "2h": ("1h", "2h"),
}

# ── Kraken ticker cache ───────────────────────
_ticker_cache = {"data": None, "ts": 0}
_TICKER_TTL   = 10   # seconds — ticker refreshes every 10s


def _get_kraken_tickers():
    """Fetch all Kraken Futures tickers (cached 10 s)."""
    now = _time.time()
    if _ticker_cache["data"] and now - _ticker_cache["ts"] < _TICKER_TTL:
        return _ticker_cache["data"]
    try:
        r = requests.get(f"{KRAKEN_BASE}/tickers", timeout=10)
        r.raise_for_status()
        data = r.json()
        if data.get("result") == "success":
            tickers = {t["symbol"]: t for t in data.get("tickers", [])}
            _ticker_cache["data"] = tickers
            _ticker_cache["ts"]   = now
            return tickers
    except Exception as e:
        print(f"[Fetcher] Kraken tickers error: {e}")
    return _ticker_cache["data"] or {}


def get_candles(symbol=None, interval=None, limit=None):
    """
    Fetch OHLCV candles from Kraken Futures API.
    Returns a pandas DataFrame: time, open, high, low, close, volume
    Retries up to 3 times with 30s delay on failure.
    """
    symbol   = symbol   or config.DEFAULT_COIN
    interval = interval or config.TIMEFRAME
    limit    = limit    or config.CANDLE_LIMIT

    # Handle intervals that need resampling (3m, 2h)
    if interval in _RESAMPLE_MAP:
        fetch_interval, resample_rule = _RESAMPLE_MAP[interval]
        df = get_candles(symbol, fetch_interval, limit * 3)
        if df is None:
            return None
        df = (
            df.set_index("time")
              .resample(resample_rule)
              .agg({"open": "first", "high": "max", "low": "min",
                    "close": "last", "volume": "sum"})
              .dropna()
              .reset_index()
              .tail(limit)
              .reset_index(drop=True)
        )
        return df

    url = f"{KRAKEN_CHARTS_BASE}/{symbol}/{interval}"

    for attempt in range(3):
        try:
            r = requests.get(url, timeout=15)
            r.raise_for_status()
            data = r.json()

            candles = data.get("candles", [])
            if not candles:
                print(f"[Fetcher] Kraken returned 0 candles for {symbol} {interval}")
                return None

            df = pd.DataFrame(candles)

            # Kraken chart API returns time in milliseconds
            df["time"] = pd.to_datetime(df["time"], unit="ms")

            for col in ["open", "high", "low", "close", "volume"]:
                df[col] = pd.to_numeric(df[col], errors="coerce")

            df = (
                df[["time", "open", "high", "low", "close", "volume"]]
                  .dropna()
                  .tail(limit)
                  .reset_index(drop=True)
            )
            return df

        except requests.exceptions.RequestException as e:
            print(f"[Fetcher] Kraken candles attempt {attempt + 1}/3 failed: {e}")
            if attempt < 2:
                _time.sleep(30)

    print(f"[Fetcher] All retries failed for {symbol} {interval}")
    return None


def get_current_price(symbol=None):
    """Get latest mark price from Kraken Futures ticker."""
    symbol  = symbol or config.DEFAULT_COIN
    tickers = _get_kraken_tickers()
    t       = tickers.get(symbol)
    if t:
        return float(t.get("markPrice") or t.get("last") or 0)
    return None


def get_funding_rate(symbol=None):
    """Get current perpetual funding rate from Kraken Futures ticker."""
    symbol  = symbol or config.DEFAULT_COIN
    tickers = _get_kraken_tickers()
    t       = tickers.get(symbol)
    return float(t.get('fundingRate') or 0.0) if t else 0.0


def get_24h_stats(symbol=None):
    """Get 24 h stats from Kraken Futures ticker."""
    symbol  = symbol or config.DEFAULT_COIN
    tickers = _get_kraken_tickers()
    t       = tickers.get(symbol)
    if not t:
        return None

    last      = float(t.get("last") or t.get("markPrice") or 0)
    open_24h  = float(t.get("open24h") or last)
    change_pct = ((last - open_24h) / open_24h * 100) if open_24h else 0

    return {
        "price":      last,
        "change_pct": round(change_pct, 2),
        "high_24h":   float(t.get("high24h") or last),
        "low_24h":    float(t.get("low24h")  or last),
        "volume_24h": float(t.get("vol24h")  or 0),
    }


def get_multi_coin_prices():
    """
    Returns prices for dashboard display.
    BTC comes from Kraken Futures; ETH/SOL from CoinGecko simple/price.
    """
    results = {}

    # BTC from Kraken
    btc = get_24h_stats(config.DEFAULT_COIN)
    if btc:
        results[config.DEFAULT_COIN] = btc

    # ETH + SOL from CoinGecko (display only)
    try:
        _cg_throttle()
        r = requests.get(
            "https://api.coingecko.com/api/v3/simple/price",
            params={
                "ids": "ethereum,solana",
                "vs_currencies": "usd",
                "include_24hr_change": "true",
                "include_24hr_vol": "true",
                "include_high_24h": "true",
                "include_low_24h": "true",
            },
            timeout=10,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        cg = r.json()
        for cg_id, old_key in [("ethereum", "ETHUSDT"), ("solana", "SOLUSDT")]:
            d = cg.get(cg_id, {})
            if d:
                results[old_key] = {
                    "price":      d.get("usd", 0),
                    "change_pct": round(d.get("usd_24h_change", 0), 2),
                    "high_24h":   d.get("usd_24h_high", 0),
                    "low_24h":    d.get("usd_24h_low", 0),
                    "volume_24h": d.get("usd_24h_vol", 0),
                }
    except Exception as e:
        print(f"[Fetcher] CoinGecko display prices error: {e}")

    return results


def compute_atr(symbol=None, period=None) -> float | None:
    """Return the current ATR(period) value on 5m candles, or None on failure."""
    import pandas_ta as ta
    symbol = symbol or config.DEFAULT_COIN
    period = period or config.ATR_PERIOD
    warmup = period * 3 + 10
    df = get_candles(symbol, "5m", warmup)
    if df is None or len(df) < period + 1:
        return None
    atr_series = ta.atr(df["high"], df["low"], df["close"], length=period)
    val = atr_series.iloc[-1]
    return round(float(val), 4) if pd.notna(val) else None


def get_fear_greed_index():
    """Fetch Crypto Fear & Greed Index (0=extreme fear, 100=extreme greed)."""
    try:
        r    = requests.get("https://api.alternative.me/fng/?limit=1", timeout=5)
        data = r.json()["data"][0]
        return {
            "value":     int(data["value"]),
            "label":     data["value_classification"],
            "timestamp": data["timestamp"],
        }
    except:
        return {"value": 50, "label": "Neutral", "timestamp": ""}


# ── CoinGecko helpers (Markets page, Coin detail) ─────────────────────────────

_market_cache = {"data": None, "ts": 0}
_global_cache = {"data": None, "ts": 0}
_MARKET_TTL   = 120   # 2 min — respect CoinGecko free tier

_coin_detail_cache = {}
_coin_chart_cache  = {}
_COIN_TTL          = 300  # 5 min

# Server-side throttle: max 1 CoinGecko request per 1.5 s
_cg_lock         = threading.Lock()
_cg_last_req     = 0.0
_CG_MIN_INTERVAL = 1.5


def _cg_throttle():
    global _cg_last_req
    with _cg_lock:
        now     = _time.time()
        elapsed = now - _cg_last_req
        if elapsed < _CG_MIN_INTERVAL:
            _time.sleep(_CG_MIN_INTERVAL - elapsed)
        _cg_last_req = _time.time()


def get_top_coins(limit=100):
    """Fetch top N coins by market cap from CoinGecko (cached 2 min)."""
    now = _time.time()
    if _market_cache["data"] and now - _market_cache["ts"] < _MARKET_TTL:
        return _market_cache["data"]
    _cg_throttle()
    try:
        r = requests.get(
            "https://api.coingecko.com/api/v3/coins/markets",
            params={
                "vs_currency": "usd", "order": "market_cap_desc",
                "per_page": limit, "page": 1,
                "sparkline": False, "price_change_percentage": "1h,24h,7d",
            },
            timeout=10, headers={"User-Agent": "Mozilla/5.0"},
        )
        data = r.json()
        _market_cache["data"] = data
        _market_cache["ts"]   = now
        return data
    except Exception as e:
        print(f"[Fetcher] CoinGecko markets error: {e}")
        return _market_cache["data"] or []


def get_global_market():
    """Fetch total market cap, BTC dominance etc from CoinGecko (cached 2 min)."""
    now = _time.time()
    if _global_cache["data"] and now - _global_cache["ts"] < _MARKET_TTL:
        return _global_cache["data"]
    _cg_throttle()
    try:
        r    = requests.get("https://api.coingecko.com/api/v3/global", timeout=8)
        data = r.json().get("data", {})
        result = {
            "total_market_cap":      data.get("total_market_cap", {}).get("usd", 0),
            "market_cap_change_24h": data.get("market_cap_change_percentage_24h_usd", 0),
            "btc_dominance":         round(data.get("market_cap_percentage", {}).get("btc", 0), 1),
            "eth_dominance":         round(data.get("market_cap_percentage", {}).get("eth", 0), 1),
            "active_coins":          data.get("active_cryptocurrencies", 0),
        }
        _global_cache["data"] = result
        _global_cache["ts"]   = now
        return result
    except:
        return _global_cache["data"] or {}


def get_coin_detail(coin_id):
    """Full coin data from CoinGecko (cached 5 min)."""
    now    = _time.time()
    cached = _coin_detail_cache.get(coin_id)
    if cached and now - cached["ts"] < _COIN_TTL:
        return cached["data"]
    _cg_throttle()
    try:
        r = requests.get(
            f"https://api.coingecko.com/api/v3/coins/{coin_id}",
            params={
                "localization": "false", "tickers": "false",
                "market_data": "true", "community_data": "true", "developer_data": "true",
            },
            timeout=15, headers={"User-Agent": "Mozilla/5.0"},
        )
        if r.status_code == 429:
            print(f"[Fetcher] CoinGecko rate limit hit for {coin_id}")
            return cached["data"] if cached else {"_rate_limited": True}
        data = r.json()
        if "status" in data and data["status"].get("error_code") == 429:
            return cached["data"] if cached else {"_rate_limited": True}
        _coin_detail_cache[coin_id] = {"data": data, "ts": now}
        return data
    except Exception as e:
        print(f"[Fetcher] CoinGecko detail error {coin_id}: {e}")
        return cached["data"] if cached else None


def get_coin_chart(coin_id, days=7):
    """Price/volume history from CoinGecko (cached 5 min)."""
    key    = (coin_id, str(days))
    now    = _time.time()
    cached = _coin_chart_cache.get(key)
    if cached and now - cached["ts"] < _COIN_TTL:
        return cached["data"]
    _cg_throttle()
    try:
        r = requests.get(
            f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart",
            params={"vs_currency": "usd", "days": days},
            timeout=15, headers={"User-Agent": "Mozilla/5.0"},
        )
        if r.status_code == 429:
            return cached["data"] if cached else None
        data = r.json()
        if "status" in data and data["status"].get("error_code") == 429:
            return cached["data"] if cached else None
        _coin_chart_cache[key] = {"data": data, "ts": now}
        return data
    except Exception as e:
        print(f"[Fetcher] CoinGecko chart error {coin_id}: {e}")
        return cached["data"] if cached else None


def get_crypto_news(limit=10):
    """Fetch latest crypto news from CoinTelegraph RSS feed."""
    import xml.etree.ElementTree as ET
    import re
    try:
        r    = requests.get("https://cointelegraph.com/rss", timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        root = ET.fromstring(r.content)
        news = []
        for item in root.findall(".//item")[:limit]:
            title   = item.findtext("title", "").strip()
            link    = item.findtext("link",  "").strip()
            pubdate = item.findtext("pubDate", "").strip()
            desc    = re.sub(r"<[^>]+>", "", item.findtext("description", "").strip())[:120]
            if title and link:
                news.append({"title": title, "link": link, "date": pubdate, "summary": desc + "..." if desc else ""})
        return news
    except Exception:
        try:
            r    = requests.get("https://www.coindesk.com/arc/outboundfeeds/rss/", timeout=8, headers={"User-Agent": "Mozilla/5.0"})
            root = ET.fromstring(r.content)
            news = []
            for item in root.findall(".//item")[:limit]:
                title   = item.findtext("title", "").strip()
                link    = item.findtext("link",  "").strip()
                pubdate = item.findtext("pubDate", "").strip()
                if title and link:
                    news.append({"title": title, "link": link, "date": pubdate, "summary": ""})
            return news
        except:
            return []
