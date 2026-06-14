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
import argparse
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
FETCH_DAYS      = 90       # 90d × 24h × 12 candles/h ≈ 25,920 candles
CHUNK_DAYS      = 7        # Kraken caps ~2000 candles/request ≈ 7 days of 5m
CHARTS_URL      = "https://futures.kraken.com/api/charts/v1/trade"
MIN_SAMPLES     = 200     # refuse to train below this
MIN_ACCURACY    = 0.55    # refuse to save model below this
LABEL_THRESHOLD     = 0.005   # 0.5% — S8 original label (do NOT change)
LABEL_THRESHOLD_P2A = 0.003   # 0.3% — S33/S34 terminal-return label (lower bar, more signals)
LABEL_HORIZON       = 6       # look 6 candles (30 min) ahead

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


# ── P2a additions ─────────────────────────────────────────────────────────────

def create_labels_terminal(df: pd.DataFrame, horizon: int = 6, threshold: float = 0.003) -> pd.DataFrame:
    """Terminal-return label: compare price at t+horizon vs t. Fixes spike bias."""
    df = df.copy()
    df['future_return'] = df['close'].shift(-horizon) / df['close'] - 1
    df['label'] = 'HOLD'
    df.loc[df['future_return'] >= threshold,  'label'] = 'BUY'
    df.loc[df['future_return'] <= -threshold, 'label'] = 'SELL'
    df = df.iloc[:-horizon].reset_index(drop=True)
    dist = df['label'].value_counts().to_dict()
    log.info(f"Terminal-return labels (horizon={horizon}, threshold={threshold*100:.1f}%): {dist}")
    return df


FEATURE_COLS_P2A = [
    'rsi', 'vol_ratio', 'price_chg', 'price_chg_3',
    'ema20_dist', 'ema50_dist', 'ema200_1h_dist',
    'macd_hist_norm', 'return_1h',
    'atr_ratio', 'vol_spike',
    'daily_high_dist', 'daily_low_dist', 'breakout_flag',
    'vwap_dist', 'rsi_divergence',
    'hour', 'session',
]

LABEL_MAP_P2A = {'SELL': 0, 'HOLD': 1, 'BUY': 2}
INV_LABEL_P2A = {v: k for k, v in LABEL_MAP_P2A.items()}


def engineer_features_p2a(df_5m: pd.DataFrame, df_1h: pd.DataFrame | None = None) -> pd.DataFrame:
    """Build 18 P2a features from 5m (and optional 1H) candles."""
    import pandas_ta as ta_lib
    df = df_5m.copy()

    # Base: rsi, vol_ratio, price_chg, price_chg_3 (shared with original)
    df['rsi']        = ta_lib.rsi(df['close'], length=14)
    df['vol_ma']     = df['volume'].rolling(20, min_periods=1).mean()
    df['vol_ratio']  = (df['volume'] / df['vol_ma'].replace(0, np.nan)).fillna(1.0)
    df['price_chg']  = (df['close'] - df['open']) / df['open']
    df['price_chg_3']= df['close'].pct_change(3)

    # Normalised EMA distances (removes raw price level from features)
    ema20  = ta_lib.ema(df['close'], length=20)
    ema50  = ta_lib.ema(df['close'], length=50)
    df['ema20_dist'] = (df['close'] - ema20) / df['close']
    df['ema50_dist'] = (df['close'] - ema50) / df['close']

    # 1H EMA200 distance (macro context)
    if df_1h is not None and len(df_1h) >= 210:
        ema200_1h = ta_lib.ema(df_1h['close'], length=200)
        ema200_last = float(ema200_1h.iloc[-1]) if pd.notna(ema200_1h.iloc[-1]) else None
        if ema200_last:
            df['ema200_1h_dist'] = (df['close'] - ema200_last) / df['close']
        else:
            df['ema200_1h_dist'] = 0.0
    else:
        # Approximate from 5m data (300 candles ≈ 25H)
        ema200_5m = ta_lib.ema(df['close'], length=200)
        df['ema200_1h_dist'] = (df['close'] - ema200_5m) / df['close']

    # Normalised MACD histogram
    macd = ta_lib.macd(df['close'], fast=12, slow=26, signal=9)
    df['macd_hist_norm'] = macd['MACDh_12_26_9'] / (df['close'] + 1e-8)

    # 1H return (12 × 5m candles)
    df['return_1h'] = df['close'].pct_change(12)

    # ATR ratio
    atr = ta_lib.atr(df['high'], df['low'], df['close'], length=14)
    df['atr_ratio'] = atr / (df['close'] + 1e-8)

    # Volume spike flag
    df['vol_spike'] = (df['vol_ratio'] > 2.0).astype(int)

    # Daily high/low distance (using 288 × 5m = 24H)
    df['daily_high']      = df['high'].rolling(288, min_periods=12).max()
    df['daily_low']       = df['low'].rolling(288, min_periods=12).min()
    df['daily_high_dist'] = (df['daily_high'] - df['close']) / (df['close'] + 1e-8)
    df['daily_low_dist']  = (df['close'] - df['daily_low'])  / (df['close'] + 1e-8)
    df['breakout_flag']   = (
        (df['close'] > df['daily_high'].shift(1)) | (df['close'] < df['daily_low'].shift(1))
    ).astype(int)

    # VWAP distance (session VWAP — reset approximation using rolling window)
    typical_price     = (df['high'] + df['low'] + df['close']) / 3
    cum_tp_vol        = (typical_price * df['volume']).rolling(288, min_periods=1).sum()
    cum_vol           = df['volume'].rolling(288, min_periods=1).sum()
    vwap              = cum_tp_vol / (cum_vol + 1e-8)
    df['vwap_dist']   = (df['close'] - vwap) / (df['close'] + 1e-8)

    # RSI divergence (rate of change over 6 bars)
    df['rsi_divergence'] = df['rsi'].diff(6) / 6

    # Time features
    df['hour']    = df['time'].dt.hour
    df['session'] = df['hour'].apply(lambda h: 0 if h < 8 else (1 if h < 16 else 2))

    # Drop temp columns
    df.drop(columns=['vol_ma', 'daily_high', 'daily_low'], inplace=True, errors='ignore')

    return df


def _train_and_save_variant(
    df: pd.DataFrame,
    feature_cols: list,
    save_path: str,
    build_fn: str = 'original',
    model_label: str = 'variant',
    label_threshold: float = LABEL_THRESHOLD_P2A,
) -> dict:
    """Train XGBoost on a custom feature set and save with metadata."""
    from sklearn.metrics import accuracy_score, classification_report
    label_map = LABEL_MAP_P2A
    inv_label = INV_LABEL_P2A
    df_clean  = df.dropna(subset=feature_cols + ['label']).copy().reset_index(drop=True)
    log.info(f"[{model_label}] Clean rows: {len(df_clean)}")
    if len(df_clean) < MIN_SAMPLES:
        msg = f"[{model_label}] Only {len(df_clean)} clean samples — need {MIN_SAMPLES}."
        log.warning(msg)
        return {'error': msg}
    X = df_clean[feature_cols].values
    y = df_clean['label'].map(label_map).values
    split_idx = int(len(X) * 0.75)
    X_train, X_test = X[:split_idx], X[split_idx:]
    y_train, y_test = y[:split_idx], y[split_idx:]

    # ── Leakage audit ────────────────────────────────────────────────────────
    times       = df_clean['time']
    train_start = times.iloc[0]
    train_end   = times.iloc[split_idx - 1]
    test_start  = times.iloc[split_idx]
    test_end    = times.iloc[-1]
    overlap     = train_end >= test_start
    log.info(f"[{model_label}] ── Split audit ──────────────────────────────")
    log.info(f"[{model_label}] Train: {split_idx:,} rows  {train_start} → {train_end}")
    log.info(f"[{model_label}] Test:  {len(X)-split_idx:,} rows  {test_start} → {test_end}")
    log.info(f"[{model_label}] Last train candle : {train_end}")
    log.info(f"[{model_label}] First test candle : {test_start}")
    log.info(f"[{model_label}] Overlap            : {'YES *** LEAKAGE ***' if overlap else 'NONE ✓'}")

    train_dist = df_clean['label'].iloc[:split_idx].value_counts().to_dict()
    test_dist  = df_clean['label'].iloc[split_idx:].value_counts().to_dict()
    log.info(f"[{model_label}] Train label dist   : {train_dist}")
    log.info(f"[{model_label}] Test  label dist   : {test_dist}")
    log.info(f"[{model_label}] ─────────────────────────────────────────────")
    # ─────────────────────────────────────────────────────────────────────────

    counts  = Counter(y_train)
    total   = len(y_train)
    weights = np.array([total / (len(counts) * counts[yi]) for yi in y_train])
    try:
        from xgboost import XGBClassifier
        model = XGBClassifier(
            n_estimators=300, max_depth=5, learning_rate=0.05,
            subsample=0.8, colsample_bytree=0.8,
            eval_metric='mlogloss', random_state=42, verbosity=0,
        )
        model_name = 'XGBoost'
    except ImportError:
        from sklearn.ensemble import RandomForestClassifier
        model = RandomForestClassifier(n_estimators=300, max_depth=8, random_state=42, n_jobs=-1)
        model_name = 'RandomForest'
    log.info(f"[{model_label}] Training {model_name} on {len(X_train)} samples…")
    model.fit(X_train, y_train, sample_weight=weights)
    y_pred = model.predict(X_test)
    acc    = float(accuracy_score(y_test, y_pred))
    report = classification_report(
        y_test, y_pred,
        target_names=['SELL', 'HOLD', 'BUY'],
        zero_division=0,
    )
    log.info(f"[{model_label}] Test accuracy: {acc:.4f}")
    log.info(f"[{model_label}] Classification report:\n{report}")
    label_dist = df_clean['label'].value_counts().to_dict()
    bundle = {
        'model':      model,
        'features':   feature_cols,
        'label_map':  label_map,
        'inv_label':  inv_label,
        'model_name': model_name,
        'accuracy':   round(acc, 4),
        'n_samples':  len(X_train),
        'label_dist': {str(k): int(v) for k, v in label_dist.items()},
        'trained_at':      datetime.now(timezone.utc).isoformat(),
        'build_fn':        build_fn,
        'label_threshold': label_threshold,
    }
    joblib.dump(bundle, save_path)
    log.info(f"[{model_label}] Model saved → {save_path}")
    return {'model_name': model_name, 'accuracy': round(acc, 4), 'n_train': len(X_train)}


def retrain_s33():
    """S33: Terminal-return label + original 15 features. Isolates label change."""
    log.info("=" * 60)
    log.info("S33: Label Fix (terminal-return, original 15 features)")
    log.info("=" * 60)
    df = fetch_and_accumulate()
    df = engineer_features(df)
    df = create_labels_terminal(df, horizon=LABEL_HORIZON, threshold=LABEL_THRESHOLD_P2A)
    save_path = os.path.join(DATA_DIR, 'ml_model_s33.pkl')
    metrics = _train_and_save_variant(df, FEATURE_COLS, save_path, build_fn='original', model_label='S33',
                                      label_threshold=LABEL_THRESHOLD_P2A)
    log_run({**metrics, 'variant': 's33'})
    if 'error' in metrics:
        log.error(f"S33 FAILED: {metrics['error']}")
        sys.exit(1)
    log.info(f"S33 complete — accuracy={metrics.get('accuracy')}")


def retrain_s34():
    """S34: Terminal-return label + 18 P2a features. Full P2a improvement."""
    log.info("=" * 60)
    log.info("S34: Full P2a (terminal-return label + 18 new features)")
    log.info("=" * 60)
    df = fetch_and_accumulate()
    try:
        df_1h = get_candles(SYMBOL, '1h', 250)
    except Exception:
        df_1h = None
        log.warning("S34: Could not fetch 1H candles — ema200_1h_dist will use 5m proxy")
    df = engineer_features_p2a(df, df_1h)
    df = create_labels_terminal(df, horizon=LABEL_HORIZON, threshold=LABEL_THRESHOLD_P2A)
    save_path = os.path.join(DATA_DIR, 'ml_model_s34.pkl')
    metrics = _train_and_save_variant(df, FEATURE_COLS_P2A, save_path, build_fn='p2a', model_label='S34',
                                      label_threshold=LABEL_THRESHOLD_P2A)
    log_run({**metrics, 'variant': 's34'})
    if 'error' in metrics:
        log.error(f"S34 FAILED: {metrics['error']}")
        sys.exit(1)
    log.info(f"S34 complete — accuracy={metrics.get('accuracy')}")


# ── Audit: high-confidence signal quality ─────────────────────────────────────

def run_audit(model_id: str, conf_threshold: float = 0.58):
    """Load a saved model, run inference on the test set, report high-confidence signal quality."""
    from sklearn.metrics import classification_report

    _paths = {
        's33': os.path.join(DATA_DIR, 'ml_model_s33.pkl'),
        's34': os.path.join(DATA_DIR, 'ml_model_s34.pkl'),
    }
    save_path = _paths.get(model_id)
    if not save_path or not os.path.exists(save_path):
        log.error(f"Model not found: {save_path}. Run --{model_id} first.")
        sys.exit(1)

    bundle      = joblib.load(save_path)
    model       = bundle['model']
    feat_cols   = bundle['features']
    label_map   = bundle.get('label_map', LABEL_MAP_P2A)
    lbl_thresh  = bundle.get('label_threshold', LABEL_THRESHOLD)
    build_fn    = bundle.get('build_fn', 'original')

    log.info(f"\n{'='*60}")
    log.info(f"  High-Confidence Signal Audit  [{model_id.upper()}]  conf>={conf_threshold}")
    log.info(f"{'='*60}")
    log.info(f"  Model   : {bundle.get('model_name')}  trained {bundle.get('trained_at','?')}")
    log.info(f"  Features: {len(feat_cols)}  |  label_threshold={lbl_thresh}")

    # Recreate the same dataset pipeline used during training
    df = fetch_and_accumulate()
    if build_fn == 'p2a':
        try:
            df_1h = get_candles(SYMBOL, '1h', 250)
        except Exception:
            df_1h = None
            log.warning("Could not fetch 1H candles — ema200_1h_dist will use 5m proxy")
        df = engineer_features_p2a(df, df_1h)
    else:
        df = engineer_features(df)
    df = create_labels_terminal(df, horizon=LABEL_HORIZON, threshold=lbl_thresh)

    df_clean  = df.dropna(subset=feat_cols + ['label']).copy().reset_index(drop=True)
    X         = df_clean[feat_cols].values
    y         = df_clean['label'].map(label_map).values
    split_idx = int(len(X) * 0.75)
    X_test    = X[split_idx:]
    y_test    = y[split_idx:]
    total     = len(X_test)

    t0 = df_clean['time'].iloc[split_idx]
    t1 = df_clean['time'].iloc[-1]
    log.info(f"  Test rows: {total:,}  ({t0} → {t1})")

    # Run inference
    proba = model.predict_proba(X_test)   # shape (n, 3)
    conf  = proba.max(axis=1)
    pred  = proba.argmax(axis=1)

    # Confidence distribution
    log.info("\n── Confidence distribution ─────────────────────────────────────")
    for lvl in [0.50, 0.58, 0.65, 0.70]:
        n   = int((conf >= lvl).sum())
        pct = n / total * 100
        log.info(f"  >= {lvl:.2f} : {n:5,} rows  ({pct:.1f}%)")

    # High-confidence subset
    hc_mask = conf >= conf_threshold
    n_hc    = int(hc_mask.sum())
    log.info(f"\nRows where model confidence >= {conf_threshold}: {n_hc:,} ({n_hc/total*100:.1f}%)")

    if n_hc == 0:
        log.warning(f"WARNING: Model never reaches {conf_threshold} confidence on any test row.")
        return

    y_true_hc = y_test[hc_mask]
    y_pred_hc = pred[hc_mask]

    log.info("\nOf those high-confidence predictions:")
    report = classification_report(
        y_true_hc, y_pred_hc,
        labels=[label_map['SELL'], label_map['HOLD'], label_map['BUY']],
        target_names=['SELL', 'HOLD', 'BUY'],
        zero_division=0,
    )
    log.info(f"\n{report}")

    # Per-class signal summary
    log.info("── Per-class signal summary ────────────────────────────────────")
    hc_buy = hc_sell = 0
    for cls_name in ['BUY', 'SELL', 'HOLD']:
        cls_idx   = label_map[cls_name]
        predicted = (y_pred_hc == cls_idx)
        n_pred    = int(predicted.sum())
        n_correct = int((predicted & (y_true_hc == cls_idx)).sum())
        prec      = n_correct / n_pred * 100 if n_pred > 0 else 0.0
        log.info(f"  High-confidence {cls_name:4s} signals: {n_pred:5,} total, "
                 f"{n_correct:5,} correct (precision {prec:.0f}%)")
        if cls_name == 'BUY':  hc_buy  = n_pred
        if cls_name == 'SELL': hc_sell = n_pred

    if hc_buy == 0 and hc_sell == 0:
        log.warning(f"\nWARNING: Model never reaches {conf_threshold} confidence on BUY/SELL "
                    "in test set — strategy will HOLD always")
    log.info('='*60)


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
    parser = argparse.ArgumentParser(description='FlinkTrade ML retraining')
    parser.add_argument('--s33',       action='store_true',      help='Train S33 (terminal-return label, 15 features)')
    parser.add_argument('--s34',       action='store_true',      help='Train S34 (terminal-return label + 18 P2a features)')
    parser.add_argument('--audit',     choices=['s33', 's34'],
                        metavar='{s33,s34}',                     help='Audit high-confidence signal quality (no retrain)')
    parser.add_argument('--threshold', type=float, default=0.58, help='Confidence threshold for --audit (default: 0.58)')
    args = parser.parse_args()
    if args.audit:
        run_audit(args.audit, conf_threshold=args.threshold)
        return
    if args.s33:
        retrain_s33()
        return
    if args.s34:
        retrain_s34()
        return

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
