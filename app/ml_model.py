# ─────────────────────────────────────────────────────────────────────────────
#  ml_model.py  —  ML Signal Engine
#
#  Loads the pre-trained XGBoost model (data/ml_model.pkl).
#  Fetches live 5m candles, engineers features, returns prediction.
#
#  Train/retrain with:  python retrain.py
#  Model auto-reloads if the file on disk is newer than what's in memory.
# ─────────────────────────────────────────────────────────────────────────────

import os
import sys
import joblib
import requests as _requests
import pandas as pd
import pandas_ta as ta

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from app.fetcher import get_candles

BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(BASE_DIR, "data", "ml_model.pkl")

# In-memory model cache — reloads automatically if file changes
_bundle      = None
_bundle_mtime = 0.0

LABEL_NAMES = {0: "SELL", 1: "HOLD", 2: "BUY"}


def _fetch_funding_rate(symbol: str = "PI_XBTUSD") -> float:
    """Fetch current perpetual funding rate from Kraken Futures tickers API."""
    try:
        r = _requests.get(
            "https://futures.kraken.com/derivatives/api/v3/tickers",
            timeout=5,
        )
        r.raise_for_status()
        for t in r.json().get("tickers", []):
            if t.get("symbol") == symbol:
                return float(t.get("fundingRate", 0.0))
    except Exception:
        pass
    return 0.0


def _load_bundle():
    """Load (or hot-reload) the model bundle from disk."""
    global _bundle, _bundle_mtime
    if not os.path.exists(MODEL_PATH):
        return None
    mtime = os.path.getmtime(MODEL_PATH)
    if _bundle is None or mtime > _bundle_mtime:
        _bundle       = joblib.load(MODEL_PATH)
        _bundle_mtime = mtime
    return _bundle


def _build_features(df: pd.DataFrame, symbol: str = "PI_XBTUSD") -> pd.DataFrame:
    """Compute all 15 ML feature columns from a 5m OHLCV dataframe."""
    df = df.copy()

    df["rsi"]    = ta.rsi(df["close"], length=14)
    df["ema9"]   = ta.ema(df["close"], length=9)
    df["ema21"]  = ta.ema(df["close"], length=21)
    df["ema50"]  = ta.ema(df["close"], length=50)
    df["ema200"] = ta.ema(df["close"], length=200)   # proxy for 1H EMA 200

    macd = ta.macd(df["close"], fast=12, slow=26, signal=9)
    df["macd"]      = macd["MACD_12_26_9"]
    df["macd_sig"]  = macd["MACDs_12_26_9"]
    df["macd_hist"] = macd["MACDh_12_26_9"]

    df["vol_ma"]    = df["volume"].rolling(20).mean()
    df["vol_ratio"] = df["volume"] / df["vol_ma"]

    df["price_chg"]   = (df["close"] - df["open"]) / df["open"]
    df["price_chg_3"] = df["close"].pct_change(3)

    df["hour"]        = df["time"].dt.hour
    df["day_of_week"] = df["time"].dt.dayofweek

    fr = _fetch_funding_rate(symbol)
    df["current_funding_rate"] = fr
    df["funding_rate_ma"]      = df["current_funding_rate"].rolling(5, min_periods=1).mean()

    return df


def _build_features_p2a(df: pd.DataFrame, symbol: str = "PI_XBTUSD") -> pd.DataFrame:
    """Compute 18 P2a feature columns from a 5m OHLCV dataframe (S34 inference)."""
    df = df.copy()

    df['rsi']         = ta.rsi(df['close'], length=14)
    df['vol_ma']      = df['volume'].rolling(20, min_periods=1).mean()
    df['vol_ratio']   = (df['volume'] / df['vol_ma'].replace(0, float('nan'))).fillna(1.0)
    df['price_chg']   = (df['close'] - df['open']) / df['open']
    df['price_chg_3'] = df['close'].pct_change(3)

    ema20 = ta.ema(df['close'], length=20)
    ema50 = ta.ema(df['close'], length=50)
    df['ema20_dist']    = (df['close'] - ema20) / df['close']
    df['ema50_dist']    = (df['close'] - ema50) / df['close']
    ema200_5m           = ta.ema(df['close'], length=200)
    df['ema200_1h_dist']= (df['close'] - ema200_5m) / df['close']

    macd = ta.macd(df['close'], fast=12, slow=26, signal=9)
    df['macd_hist_norm'] = macd['MACDh_12_26_9'] / (df['close'] + 1e-8)

    df['return_1h'] = df['close'].pct_change(12)

    atr = ta.atr(df['high'], df['low'], df['close'], length=14)
    df['atr_ratio'] = atr / (df['close'] + 1e-8)

    df['vol_spike'] = (df['vol_ratio'] > 2.0).astype(int)

    df['daily_high']      = df['high'].rolling(288, min_periods=12).max()
    df['daily_low']       = df['low'].rolling(288, min_periods=12).min()
    df['daily_high_dist'] = (df['daily_high'] - df['close']) / (df['close'] + 1e-8)
    df['daily_low_dist']  = (df['close'] - df['daily_low'])  / (df['close'] + 1e-8)
    df['breakout_flag']   = (
        (df['close'] > df['daily_high'].shift(1)) | (df['close'] < df['daily_low'].shift(1))
    ).astype(int)

    typical_price  = (df['high'] + df['low'] + df['close']) / 3
    cum_tp_vol     = (typical_price * df['volume']).rolling(288, min_periods=1).sum()
    cum_vol        = df['volume'].rolling(288, min_periods=1).sum()
    vwap           = cum_tp_vol / (cum_vol + 1e-8)
    df['vwap_dist'] = (df['close'] - vwap) / (df['close'] + 1e-8)

    df['rsi_divergence'] = df['rsi'].diff(6) / 6

    df['hour']    = df['time'].dt.hour
    df['session'] = df['hour'].apply(lambda h: 0 if h < 8 else (1 if h < 16 else 2))

    df.drop(columns=['vol_ma', 'daily_high', 'daily_low'], inplace=True, errors='ignore')

    return df


def get_model_info() -> dict:
    """Return metadata about the currently loaded model."""
    bundle = _load_bundle()
    if bundle is None:
        return {"loaded": False, "error": "Model not trained yet — run retrain.py"}
    return {
        "loaded":     True,
        "model_name": bundle.get("model_name", "Unknown"),
        "accuracy":   bundle.get("accuracy"),
        "n_samples":  bundle.get("n_samples"),
        "trained_at": bundle.get("trained_at"),
    }


def get_signal(symbol: str = None) -> dict:
    """
    Run ML prediction on live data.

    Returns:
      signal      "BUY" | "SELL" | "HOLD"
      confidence  float (0.0–1.0) — probability of the predicted class
      raw_signal  prediction before confidence filter
      model_name  str
      features    dict of key feature values (for dashboard display)
      error       None | str
    """
    symbol = symbol or config.DEFAULT_COIN

    result = {
        "signal":     "HOLD",
        "confidence": 0.0,
        "raw_signal": "HOLD",
        "model_name": None,
        "features":   {},
        "error":      None,
    }

    bundle = _load_bundle()
    if bundle is None:
        result["error"] = "Model not trained — run retrain.py"
        return result

    model     = bundle["model"]
    feat_cols = bundle["features"]
    result["model_name"] = bundle.get("model_name", "Unknown")

    # Fetch candles — need 250 so EMA200 (slowest indicator) is fully warmed up
    df = get_candles(symbol, "5m", 250)
    if df is None or len(df) < 50:
        result["error"] = "Failed to fetch live candles"
        return result

    df   = _build_features(df, symbol=symbol)
    last = df.iloc[-1]

    # Verify all features computed (NaN means warmup still running)
    missing = [f for f in feat_cols if pd.isna(last.get(f, float("nan")))]
    if missing:
        result["error"] = f"Indicators warming up: {missing}"
        return result

    X = last[feat_cols].values.reshape(1, -1)

    proba      = model.predict_proba(X)[0]           # [P(SELL), P(HOLD), P(BUY)]
    pred_class = int(model.predict(X)[0])            # 0, 1, or 2
    confidence = float(proba[pred_class])

    raw_signal = LABEL_NAMES[pred_class]
    result["raw_signal"] = raw_signal
    result["confidence"] = round(confidence, 4)

    # Per-class probabilities — used by Version B to check P(direction) >= 55%
    result["probabilities"] = {
        "SELL": round(float(proba[0]), 4),
        "HOLD": round(float(proba[1]), 4),
        "BUY":  round(float(proba[2]), 4),
    }

    # Apply confidence threshold — below threshold → HOLD
    threshold       = config.ML_CONFIDENCE_THRESHOLD
    result["signal"] = raw_signal if confidence >= threshold else "HOLD"

    # Feature snapshot for dashboard
    def _safe(val):
        return round(float(val), 4) if pd.notna(val) else None

    result["features"] = {
        "rsi":       _safe(last["rsi"]),
        "ema9":      _safe(last["ema9"]),
        "ema21":     _safe(last["ema21"]),
        "macd":      _safe(last["macd"]),
        "macd_sig":  _safe(last["macd_sig"]),
        "vol_ratio": _safe(last["vol_ratio"]),
        "price_chg": _safe(last["price_chg"]),
        "hour":      int(last["hour"]),
        "day":       int(last["day_of_week"]),
    }

    return result
