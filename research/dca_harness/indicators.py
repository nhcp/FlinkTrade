"""
Point-in-time-correct indicator pipeline: resample cached 5m BTCUSDT to 1H/1D,
compute EMAs/RSI/ATR/vol/distance-from-high, then attach each indicator's
value to the 5m grid using merge_asof(direction='backward') keyed off the
higher-timeframe candle's CLOSE time — never the still-forming candle. This
mirrors the codebase's own convention (docs/roadmap.md: "last 14 *closed*
candles", the still-forming current-hour candle is dropped).
"""
import numpy as np
import pandas as pd


def _ema(s, span):
    return s.ewm(span=span, adjust=False).mean()


def _true_range(df):
    prev_close = df["close"].shift()
    return pd.concat([
        df["high"] - df["low"],
        (df["high"] - prev_close).abs(),
        (df["low"] - prev_close).abs(),
    ], axis=1).max(axis=1)


def build_1h(df5m: pd.DataFrame) -> pd.DataFrame:
    h = (df5m.set_index("time")
              .resample("1h")
              .agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"})
              .dropna())
    h["ema9"] = _ema(h["close"], 9)
    h["ema12"] = _ema(h["close"], 12)
    h["ema20"] = _ema(h["close"], 20)
    h["ema21"] = _ema(h["close"], 21)
    h["ema26"] = _ema(h["close"], 26)
    h["ema50"] = _ema(h["close"], 50)
    h["ema200"] = _ema(h["close"], 200)
    h["tr"] = _true_range(h)
    h["atr14"] = h["tr"].rolling(14).mean()
    h["atr14_pct"] = h["atr14"] / h["close"] * 100
    h["ret_1h"] = h["close"].pct_change()
    h["rv_24h_pct"] = h["ret_1h"].rolling(24).std() * 100
    h["high_7d"] = h["high"].rolling(24 * 7, min_periods=24).max()
    h["dist_7d_high_pct"] = (h["close"] - h["high_7d"]) / h["high_7d"] * 100
    h = h.reset_index()
    h["valid_from"] = h["time"] + pd.Timedelta(hours=1)  # value usable only once this candle has closed
    return h


def build_1d(df5m: pd.DataFrame) -> pd.DataFrame:
    d = (df5m.set_index("time")
              .resample("1D")
              .agg({"close": "last"})
              .dropna())
    delta = d["close"].diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss
    d["rsi14"] = 100 - (100 / (1 + rs))
    d = d.reset_index()
    d["valid_from"] = d["time"] + pd.Timedelta(days=1)
    return d


def attach_indicators(df5m: pd.DataFrame) -> pd.DataFrame:
    df5m = df5m.sort_values("time").reset_index(drop=True)
    h = build_1h(df5m).sort_values("valid_from")
    d = build_1d(df5m).sort_values("valid_from")

    out = pd.merge_asof(
        df5m, h[["valid_from", "ema9", "ema12", "ema20", "ema21", "ema26", "ema50", "ema200",
                 "atr14_pct", "rv_24h_pct", "dist_7d_high_pct"]],
        left_on="time", right_on="valid_from", direction="backward",
    ).drop(columns=["valid_from"])
    out = pd.merge_asof(
        out, d[["valid_from", "rsi14"]],
        left_on="time", right_on="valid_from", direction="backward",
    ).drop(columns=["valid_from"])

    out = out.rename(columns={
        "ema9": "ema9_1h", "ema12": "ema12_1h", "ema20": "ema20_1h", "ema21": "ema21_1h",
        "ema26": "ema26_1h", "ema50": "ema50_1h", "ema200": "ema200_1h",
        "atr14_pct": "atr14_1h_pct", "rsi14": "rsi_1d",
    })
    return out
