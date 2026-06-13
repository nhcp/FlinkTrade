#!/usr/bin/env python3
"""
retrain.py — Fetch Kraken BTC data, engineer features, train XGBoost signal model.

Usage:
    python retrain.py

Cron (every Sunday 01:00 UTC on Hetzner VPS):
    0 1 * * 0  cd /home/ubuntu/crypto-bot && python retrain.py >> logs/retrain.log 2>&1
"""

import os
import sys
import json
import logging
import time as _time
import requests as _requests
from datetime import datetime, timezone, timedelta
from collections import Counter

import numpy as np
import pandas as pd
import joblib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app.fetcher import get_candles
import config

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    stream=sys.stdout,
)
log = logging.getLogger(__name__)

# ── Paths ──────────────────────────────────────────────────────────────────────
BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
DATA_DIR    = os.path.join(BASE_DIR, "data")
LOGS_DIR    = os.path.join(BASE_DIR, "logs")
MODEL_PATH  = os.path.join(DATA_DIR, "ml_model.pkl")
DATA_CACHE  = os.path.join(DATA_DIR, "training_data.pkl")
RETRAIN_LOG = os.path.join(DATA_DIR, "retrain_log.json")

for d in [DATA_DIR, LOGS_DIR]:
    os.makedirs(d, exist_ok=True)

# ── Constants ──────────────────────────────────────────────────────────────────
SYMBOL          = config.KRAKEN_SYMBOL
FETCH_DAYS      = 28       # 28d × 24h × 12 candles/h ≈ 8,064 candles
CHUNK_DAYS      = 7        # Kraken caps ~2000 candles/request ≈ 7 days of 5m
CHARTS_URL      = "https://futures.kraken.com/api/charts/v1/trade"
MIN_SAMPLES     = 200     # refuse to train below this
MIN_ACCURACY    = 0.55    # refuse to save model below this
LABEL_THRESHOLD = 0.005   # 0.5% price move to trigger BUY / SELL label
LABEL_HORIZON   = 6       # look 6 candles (30 min) ahead

# Feature columns — must match app/ml_model.py exactly
FEATURE_COLS = [
    "rsi", "ema9", "ema21", "ema50", "ema200",
    "macd", "macd_sig", "macd_hist",
    "vol_ratio", "price_chg", "price_chg_3",
    "hour", "day_of_week",
    "current_funding_rate", "funding_rate_ma",
]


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
    except Exception as e:
        log.warning(f"Could not fetch funding rate: {e}")
    return 0.0

# Class label encoding (XGBoost requires 0-indexed integers)
LABEL_MAP = {"SELL": 0, "HOLD": 1, "BUY": 2}
INV_LABEL = {0: -1, 1: 0, 2: 1}   # for decoding predictions


# ── Step 1: Data accumulation ──────────────────────────────────────────────────

def fetch_and_accumulate() -> pd.DataFrame:
    """
    Fetch FETCH_DAYS of 5m candles by paginating Kraken's chart API.
    Kraken caps each response at ~2000 candles (~7 days of 5m data),
    so we make FETCH_DAYS/CHUNK_DAYS sequential requests with from/to params.
    """
    now_s   = int(datetime.now(timezone.utc).timestamp())
    start_s = int((datetime.now(timezone.utc) - timedelta(days=FETCH_DAYS)).timestamp())
    chunk_s = CHUNK_DAYS * 24 * 60 * 60   # seconds

    log.info(f"Fetching {FETCH_DAYS} days of {SYMBOL} 5m candles "
             f"in {FETCH_DAYS // CHUNK_DAYS} chunks…")

    all_frames = []
    t = start_s
    while t < now_s - 60:   # stop when within 1 min of now
        t_end = min(t + chunk_s, now_s)
        try:
            r = _requests.get(
                f"{CHARTS_URL}/{SYMBOL}/5m",
                params={"from": t, "to": t_end},
                timeout=15,
            )
            r.raise_for_status()
            candles = r.json().get("candles", [])
            if candles:
                df_c = pd.DataFrame(candles)
                df_c["time"] = pd.to_datetime(df_c["time"], unit="ms")
                for col in ["open", "high", "low", "close", "volume"]:
                    df_c[col] = pd.to_numeric(df_c[col], errors="coerce")
                all_frames.append(df_c[["time", "open", "high", "low", "close", "volume"]])
                log.info(f"  Chunk: {len(candles)} candles  "
                         f"({df_c['time'].iloc[0]} → {df_c['time'].iloc[-1]})")
            else:
                log.warning(f"  Chunk {t}→{t_end}: 0 candles returned")
        except Exception as e:
            log.warning(f"  Chunk request failed: {e}")
        # Overlap by 1 candle on intermediate chunks to avoid inter-chunk NaN gaps.
        # Do NOT back up on the final chunk (t_end == now_s) or the loop runs forever.
        t = t_end - 300 if t_end < now_s else t_end
        _time.sleep(0.3)   # polite rate-limiting

    if not all_frames:
        log.warning("All chunks failed — falling back to cache.")
        if os.path.exists(DATA_CACHE):
            cached = pd.read_pickle(DATA_CACHE)
            log.info(f"  Using {len(cached)} cached candles.")
            return cached
        return pd.DataFrame()

    combined = (
        pd.concat(all_frames, ignore_index=True)
          .drop_duplicates(subset="time")
          .sort_values("time")
          .reset_index(drop=True)
          .dropna(subset=["open", "high", "low", "close", "volume"])
    )
    combined.to_pickle(DATA_CACHE)
    span = (combined["time"].iloc[-1] - combined["time"].iloc[0]) if len(combined) > 1 else timedelta(0)
    log.info(f"  Total: {len(combined)} candles spanning {span.days}d {span.seconds//3600}h")
    return combined


# ── Step 2: Feature engineering ────────────────────────────────────────────────

def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add all 15 feature columns in-place."""
    import pandas_ta as ta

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

    df["vol_ma"]    = df["volume"].rolling(20, min_periods=1).mean()
    # Guard against zero-volume windows (0/0 = NaN); fill with 1.0 (neutral)
    df["vol_ratio"] = (df["volume"] / df["vol_ma"].replace(0, np.nan)).fillna(1.0)

    df["price_chg"]   = (df["close"] - df["open"]) / df["open"]
    df["price_chg_3"] = df["close"].pct_change(3)

    df["hour"]        = df["time"].dt.hour
    df["day_of_week"] = df["time"].dt.dayofweek

    fr = _fetch_funding_rate(SYMBOL)
    log.info(f"  Funding rate ({SYMBOL}): {fr:.6f}")
    df["current_funding_rate"] = fr
    df["funding_rate_ma"]      = df["current_funding_rate"].rolling(5, min_periods=1).mean()

    return df


# ── Step 3: Label creation ──────────────────────────────────────────────────────

def create_labels(df: pd.DataFrame) -> pd.DataFrame:
    """
    Forward-looking label per candle:
      BUY  — first significant move in next 6 candles is UP   >= 0.5%
      SELL — first significant move in next 6 candles is DOWN >= 0.5%
      HOLD — no significant move either way

    Uses 'first move wins' to avoid conflicting signals.
    The last LABEL_HORIZON rows are dropped (no future data).
    """
    closes = df["close"].values
    labels = []

    for i in range(len(closes)):
        label = "HOLD"
        current = closes[i]
        for j in range(1, LABEL_HORIZON + 1):
            if i + j >= len(closes):
                break
            pct = (closes[i + j] - current) / current
            if pct >= LABEL_THRESHOLD:
                label = "BUY"
                break
            elif pct <= -LABEL_THRESHOLD:
                label = "SELL"
                break
        labels.append(label)

    df = df.copy()
    df["label"] = labels
    # Drop the last LABEL_HORIZON rows — their labels have no future data
    return df.iloc[:-LABEL_HORIZON].reset_index(drop=True)


# ── Step 4: Train model ────────────────────────────────────────────────────────

def train_and_save(df: pd.DataFrame) -> dict:
    """
    Train XGBoost (fallback: RandomForest).
    Evaluate on held-out last-2-weeks test set.
    Save only if accuracy > MIN_ACCURACY.
    Returns a metrics dict.
    """
    from sklearn.metrics import accuracy_score, classification_report

    # Drop rows with any NaN in features or label
    df_clean = df.dropna(subset=FEATURE_COLS + ["label"]).copy()
    log.info(f"Clean rows after dropna: {len(df_clean)} / {len(df)}")

    if len(df_clean) < MIN_SAMPLES:
        msg = f"Only {len(df_clean)} clean samples — need {MIN_SAMPLES}. Skipping."
        log.warning(msg)
        return {"error": msg}

    X = df_clean[FEATURE_COLS].values
    y = df_clean["label"].map(LABEL_MAP).values

    # Temporal split — train on first 75%, test on last 25%
    # Eliminates leakage of future data into training
    split_idx = int(len(X) * 0.75)
    X_train = X[:split_idx]
    X_test  = X[split_idx:]
    y_train = y[:split_idx]
    y_test  = y[split_idx:]
    log.info(f"[retrain] Temporal split 75/25")
    log.info(f"[retrain] Train: {len(X_train)} samples")
    log.info(f"[retrain] Test:  {len(X_test)} samples")

    # Class weights — compensate for HOLD imbalance
    counts = Counter(y_train)
    total  = len(y_train)
    weights = np.array([total / (len(counts) * counts[yi]) for yi in y_train])

    # Build model (XGBoost preferred, RandomForest as fallback)
    try:
        from xgboost import XGBClassifier
        model = XGBClassifier(
            n_estimators=300,
            max_depth=5,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            eval_metric="mlogloss",
            random_state=42,
            verbosity=0,
        )
        model_name = "XGBoost"
    except ImportError:
        from sklearn.ensemble import RandomForestClassifier
        model = RandomForestClassifier(
            n_estimators=300, max_depth=8, random_state=42, n_jobs=-1
        )
        model_name = "RandomForest"

    log.info(f"Training {model_name} on {len(X_train)} samples…")
    model.fit(X_train, y_train, sample_weight=weights)

    importances = dict(zip(FEATURE_COLS, model.feature_importances_))
    sorted_imp  = sorted(importances.items(), key=lambda x: x[1], reverse=True)
    log.info("[retrain] Feature importances:")
    for feat, imp in sorted_imp:
        log.info(f"  {feat}: {imp:.4f}")

    # Evaluate
    y_pred = model.predict(X_test)
    acc    = float(accuracy_score(y_test, y_pred))
    report = classification_report(
        y_test, y_pred,
        target_names=["SELL", "HOLD", "BUY"],
        zero_division=0,
    )
    label_dist = df_clean["label"].value_counts().to_dict()

    log.info(f"Test accuracy: {acc:.4f}")
    log.info(f"Label distribution: {label_dist}")
    log.info(f"\n{report}")

    if acc < MIN_ACCURACY:
        msg = f"Accuracy {acc:.4f} below threshold {MIN_ACCURACY} — model NOT saved."
        log.warning(msg)
        return {"error": msg, "accuracy": acc}

    # Bundle model with its metadata and save
    bundle = {
        "model":      model,
        "features":   FEATURE_COLS,
        "label_map":  LABEL_MAP,
        "inv_label":  INV_LABEL,
        "model_name": model_name,
        "accuracy":   round(acc, 4),
        "n_samples":  len(X_train),
        "label_dist": {str(k): int(v) for k, v in label_dist.items()},
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    joblib.dump(bundle, MODEL_PATH)
    log.info(f"Model saved → {MODEL_PATH}")

    return {
        "model_name":          model_name,
        "accuracy":            round(acc, 4),
        "split_type":          "temporal_75_25",
        "n_train_samples":     len(X_train),
        "n_test_samples":      len(X_test),
        "n_samples":           len(X_train),
        "trained_at":          bundle["trained_at"],
        "feature_importances": [[f, round(float(i), 4)] for f, i in sorted_imp],
    }


# ── Step 5: Persist log entry ──────────────────────────────────────────────────

def log_run(metrics: dict):
    entry = {"timestamp": datetime.now(timezone.utc).isoformat(), **metrics}
    try:
        history = []
        if os.path.exists(RETRAIN_LOG):
            with open(RETRAIN_LOG) as f:
                history = json.load(f)
        history.append(entry)
        with open(RETRAIN_LOG, "w") as f:
            json.dump(history[-100:], f, indent=2)   # keep last 100 runs
    except Exception as e:
        log.warning(f"Could not write retrain log: {e}")


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    log.info("=" * 60)
    log.info("FlinkTrade ML Retraining")
    log.info("=" * 60)

    df      = fetch_and_accumulate()
    df      = engineer_features(df)
    df      = create_labels(df)

    dist = df["label"].value_counts().to_dict()
    log.info(f"Label distribution after labeling: {dist}")

    metrics = train_and_save(df)
    log_run(metrics)

    if "error" in metrics:
        log.error(f"Retraining FAILED: {metrics['error']}")
        sys.exit(1)

    log.info("=" * 60)
    log.info(f"SUCCESS  accuracy={metrics['accuracy']}  "
             f"samples={metrics['n_samples']}  "
             f"model={metrics['model_name']}")
    log.info("=" * 60)


if __name__ == "__main__":
    main()
