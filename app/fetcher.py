# ─────────────────────────────────────────────
#  fetcher.py  —  Gets price data from Binance
#
#  OHLCV = Open, High, Low, Close, Volume
#  These are the raw candles the bot reads
# ─────────────────────────────────────────────

import requests
import pandas as pd
from datetime import datetime
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

BINANCE_BASE = "https://api.binance.com/api/v3"

def get_candles(symbol=config.DEFAULT_COIN, interval=config.TIMEFRAME, limit=config.CANDLE_LIMIT):
    """
    Fetch OHLCV candlestick data from Binance public API.
    Returns a pandas DataFrame with columns: time, open, high, low, close, volume
    """
    url = f"{BINANCE_BASE}/klines"
    params = {"symbol": symbol, "interval": interval, "limit": limit}

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        raw = response.json()

        df = pd.DataFrame(raw, columns=[
            "time", "open", "high", "low", "close", "volume",
            "close_time", "quote_volume", "trades",
            "taker_buy_base", "taker_buy_quote", "ignore"
        ])

        # Keep only what we need and convert strings to numbers
        df = df[["time", "open", "high", "low", "close", "volume"]].copy()
        df["time"]   = pd.to_datetime(df["time"], unit="ms")
        df["open"]   = df["open"].astype(float)
        df["high"]   = df["high"].astype(float)
        df["low"]    = df["low"].astype(float)
        df["close"]  = df["close"].astype(float)
        df["volume"] = df["volume"].astype(float)

        return df

    except requests.exceptions.RequestException as e:
        print(f"[Fetcher] Error fetching {symbol}: {e}")
        return None


def get_current_price(symbol=config.DEFAULT_COIN):
    """Get just the latest price for a coin."""
    url = f"{BINANCE_BASE}/ticker/price"
    try:
        response = requests.get(url, params={"symbol": symbol}, timeout=5)
        response.raise_for_status()
        return float(response.json()["price"])
    except:
        return None


def get_24h_stats(symbol=config.DEFAULT_COIN):
    """Get 24h price change, high, low, volume."""
    url = f"{BINANCE_BASE}/ticker/24hr"
    try:
        response = requests.get(url, params={"symbol": symbol}, timeout=5)
        response.raise_for_status()
        data = response.json()
        return {
            "price":        float(data["lastPrice"]),
            "change_pct":   float(data["priceChangePercent"]),
            "high_24h":     float(data["highPrice"]),
            "low_24h":      float(data["lowPrice"]),
            "volume_24h":   float(data["volume"]),
        }
    except:
        return None


def get_fear_greed_index():
    """Fetch the Crypto Fear & Greed Index (0=extreme fear, 100=extreme greed)."""
    try:
        response = requests.get("https://api.alternative.me/fng/?limit=1", timeout=5)
        data = response.json()["data"][0]
        return {
            "value":       int(data["value"]),
            "label":       data["value_classification"],
            "timestamp":   data["timestamp"]
        }
    except:
        return {"value": 50, "label": "Neutral", "timestamp": ""}


def get_multi_coin_prices():
    """Get current prices for all coins in config."""
    results = {}
    for coin in config.COINS:
        stats = get_24h_stats(coin)
        if stats:
            results[coin] = stats
    return results


_market_cache = {'data': None, 'ts': 0}
_global_cache  = {'data': None, 'ts': 0}
_MARKET_TTL    = 120  # seconds — respect CoinGecko free tier rate limits

def get_top_coins(limit=100):
    """Fetch top N coins by market cap from CoinGecko (cached 2 min)."""
    import time
    now = time.time()
    if _market_cache['data'] and now - _market_cache['ts'] < _MARKET_TTL:
        return _market_cache['data']
    _cg_throttle()
    try:
        r = requests.get(
            "https://api.coingecko.com/api/v3/coins/markets",
            params={
                "vs_currency": "usd",
                "order": "market_cap_desc",
                "per_page": limit,
                "page": 1,
                "sparkline": False,
                "price_change_percentage": "1h,24h,7d",
            },
            timeout=10,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        data = r.json()
        _market_cache['data'] = data
        _market_cache['ts']   = now
        return data
    except Exception as e:
        print(f"[Fetcher] CoinGecko markets error: {e}")
        return _market_cache['data'] or []

def get_global_market():
    """Fetch total market cap, BTC dominance etc from CoinGecko (cached 2 min)."""
    import time
    now = time.time()
    if _global_cache['data'] and now - _global_cache['ts'] < _MARKET_TTL:
        return _global_cache['data']
    _cg_throttle()
    try:
        r    = requests.get("https://api.coingecko.com/api/v3/global", timeout=8)
        data = r.json().get('data', {})
        result = {
            'total_market_cap':    data.get('total_market_cap', {}).get('usd', 0),
            'market_cap_change_24h': data.get('market_cap_change_percentage_24h_usd', 0),
            'btc_dominance':       round(data.get('market_cap_percentage', {}).get('btc', 0), 1),
            'eth_dominance':       round(data.get('market_cap_percentage', {}).get('eth', 0), 1),
            'active_coins':        data.get('active_cryptocurrencies', 0),
        }
        _global_cache['data'] = result
        _global_cache['ts']   = now
        return result
    except:
        return _global_cache['data'] or {}

_coin_detail_cache = {}
_coin_chart_cache  = {}
_COIN_TTL          = 300  # 5 min

# Server-side throttle — never send more than 1 CoinGecko request per 1.5s
import threading, time as _time
_cg_lock        = threading.Lock()
_cg_last_req    = 0.0
_CG_MIN_INTERVAL = 1.5

def _cg_throttle():
    global _cg_last_req
    with _cg_lock:
        now     = _time.time()
        elapsed = now - _cg_last_req
        if elapsed < _CG_MIN_INTERVAL:
            _time.sleep(_CG_MIN_INTERVAL - elapsed)
        _cg_last_req = _time.time()

def get_coin_detail(coin_id):
    """Full coin data from CoinGecko (cached 5 min)."""
    import time
    now    = time.time()
    cached = _coin_detail_cache.get(coin_id)
    if cached and now - cached['ts'] < _COIN_TTL:
        return cached['data']
    _cg_throttle()
    try:
        r = requests.get(
            f"https://api.coingecko.com/api/v3/coins/{coin_id}",
            params={"localization": "false", "tickers": "false",
                    "market_data": "true", "community_data": "true", "developer_data": "true"},
            timeout=15,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if r.status_code == 429:
            print(f"[Fetcher] CoinGecko rate limit hit for {coin_id}")
            return cached['data'] if cached else {'_rate_limited': True}
        data = r.json()
        if 'status' in data and data['status'].get('error_code') == 429:
            return cached['data'] if cached else {'_rate_limited': True}
        _coin_detail_cache[coin_id] = {'data': data, 'ts': now}
        return data
    except Exception as e:
        print(f"[Fetcher] CoinGecko detail error {coin_id}: {e}")
        return cached['data'] if cached else None

def get_coin_chart(coin_id, days=7):
    """Price/volume history from CoinGecko (cached 5 min)."""
    import time
    key    = (coin_id, str(days))
    now    = time.time()
    cached = _coin_chart_cache.get(key)
    if cached and now - cached['ts'] < _COIN_TTL:
        return cached['data']
    _cg_throttle()
    try:
        r = requests.get(
            f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart",
            params={"vs_currency": "usd", "days": days},
            timeout=15,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if r.status_code == 429:
            return cached['data'] if cached else None
        data = r.json()
        if 'status' in data and data['status'].get('error_code') == 429:
            return cached['data'] if cached else None
        _coin_chart_cache[key] = {'data': data, 'ts': now}
        return data
    except Exception as e:
        print(f"[Fetcher] CoinGecko chart error {coin_id}: {e}")
        return cached['data'] if cached else None

def get_crypto_news(limit=10):
    """Fetch latest crypto news from CoinTelegraph RSS feed."""
    import xml.etree.ElementTree as ET
    try:
        response = requests.get("https://cointelegraph.com/rss", timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        root = ET.fromstring(response.content)
        items = root.findall(".//item")[:limit]
        news = []
        for item in items:
            title   = item.findtext("title", "").strip()
            link    = item.findtext("link", "").strip()
            pubdate = item.findtext("pubDate", "").strip()
            desc    = item.findtext("description", "").strip()
            # Strip HTML tags from description
            import re
            desc = re.sub(r"<[^>]+>", "", desc)[:120] + "..." if desc else ""
            if title and link:
                news.append({"title": title, "link": link, "date": pubdate, "summary": desc})
        return news
    except Exception as e:
        # Fallback to CoinDesk RSS
        try:
            response = requests.get("https://www.coindesk.com/arc/outboundfeeds/rss/", timeout=8, headers={"User-Agent": "Mozilla/5.0"})
            root = ET.fromstring(response.content)
            items = root.findall(".//item")[:limit]
            news = []
            for item in items:
                title   = item.findtext("title", "").strip()
                link    = item.findtext("link", "").strip()
                pubdate = item.findtext("pubDate", "").strip()
                if title and link:
                    news.append({"title": title, "link": link, "date": pubdate, "summary": ""})
            return news
        except:
            return []
