#!/usr/bin/env python3
"""
retrain_1h.py — Train a model on 1H candles from scratch.
Used by S51 GEM: 1H Retrained for proper 1H timeframe test.

Features: ema20_dist_1h, ema50_dist_1h, ema200_1h_dist, session,
          rsi_1h, macd_hist_norm_1h, atr_ratio_1h, vol_ratio_1h, return_4h (9 features)
Label:    terminal-return on 1H (horizon=6 candles = 6H)

Usage:
    venv/bin/python scripts/retrain_1h.py

Cron (every Sunday 00:00 UTC):
    0 0 * * 0  cd /home/deploy/FlinkTrade && venv/bin/python scripts/retrain_1h.py >> logs/retrain_1h.log 2>&1
"""

import os
import sys
import logging
from datetime import datetime, timezone
from collections import Counter

import numpy as np
import pandas as pd
import joblib
import pandas_ta as ta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s  %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    stream=sys.stdout,
)
log = logging.getLogger(__name__)

BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR   = os.path.join(BASE_DIR, 'data')
MODEL_PATH = os.path.join(DATA_DIR, 'ml_model_1h.pkl')

SYMBOL        = 'PI_XBTUSD'
FETCH_LIMIT   = 2160    # 90 days × 24H = 2160 candles
LABEL_HORIZON = 6       # 6 × 1H = 6H forward
LABEL_THRESH  = 0.005   # 0.5%
MIN_SAMPLES   = 200
MIN_ACCURACY  = 0.45    # 1H harder to predict — lower bar

FEATURE_COLS = [
    'ema20_dist_1h', 'ema50_dist_1h', 'ema200_1h_dist', 'session',
    'rsi_1h', 'macd_hist_norm_1h', 'atr_ratio_1h', 'vol_ratio_1h', 'return_4h',
]
LABEL_MAP    = {'SELL': 0, 'HOLD': 1, 'BUY': 2}
INV_LABEL    = {v: k for k, v in LABEL_MAP.items()}


def fetch_1h_candles(symbol: str, limit: int) -> pd.DataFrame:
    from app.fetcher import get_candles
    df = get_candles(symbol, '1h', limit)
    if df is None or len(df) < 200:
        log.error(f"Failed to fetch 1H candles (got {len(df) if df is not None else 0})")
        sys.exit(1)
    log.info(f"Fetched {len(df)} 1H candles for {symbol}")
    return df


def engineer_1h_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    closes  = df['close']
    highs   = df['high']
    lows    = df['low']
    volumes = df['volume']

    df['ema20_dist_1h']  = (closes - ta.ema(closes, length=20))  / closes
    df['ema50_dist_1h']  = (closes - ta.ema(closes, length=50))  / closes
    df['ema200_1h_dist'] = (closes - ta.ema(closes, length=200)) / closes
    df['session']        = df['time'].dt.hour.apply(lambda h: 0 if h < 8 else (1 if h < 16 else 2))

    df['rsi_1h']            = ta.rsi(closes, length=14)
    macd                    = ta.macd(closes)
    df['macd_hist_norm_1h'] = macd['MACDh_12_26_9'] / (closes + 1e-8)
    df['atr_ratio_1h']      = ta.atr(highs, lows, closes, length=14) / (closes + 1e-8)
    vol_ma                  = volumes.rolling(20).mean()
    df['vol_ratio_1h']      = volumes / (vol_ma + 1e-8)
    df['return_4h']         = closes.pct_change(4)
    return df


def create_labels_1h(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df['future_return'] = df['close'].shift(-LABEL_HORIZON) / df['close'] - 1
    df['label'] = 'HOLD'
    df.loc[df['future_return'] >= LABEL_THRESH,  'label'] = 'BUY'
    df.loc[df['future_return'] <= -LABEL_THRESH, 'label'] = 'SELL'
    df = df.iloc[:-LABEL_HORIZON].reset_index(drop=True)
    dist = df['label'].value_counts().to_dict()
    log.info(f"1H label distribution: {dist}")
    return df


def main():
    log.info('=' * 60)
    log.info('FlinkTrade 1H Model Training (S51)')
    log.info('=' * 60)

    df = fetch_1h_candles(SYMBOL, FETCH_LIMIT)
    df = engineer_1h_features(df)
    df = create_labels_1h(df)

    df_clean = df.dropna(subset=FEATURE_COLS + ['label']).copy()
    log.info(f"Clean rows: {len(df_clean)}")

    if len(df_clean) < MIN_SAMPLES:
        log.error(f"Only {len(df_clean)} clean rows — need {MIN_SAMPLES}. Aborting.")
        sys.exit(1)

    X = df_clean[FEATURE_COLS].values
    y = df_clean['label'].map(LABEL_MAP).values

    split_idx = int(len(X) * 0.75)
    X_train, X_test = X[:split_idx], X[split_idx:]
    y_train, y_test = y[:split_idx], y[split_idx:]
    log.info(f"Train: {len(X_train)} | Test: {len(X_test)}")

    counts  = Counter(y_train)
    total   = len(y_train)
    weights = np.array([total / (len(counts) * counts[yi]) for yi in y_train])

    try:
        from xgboost import XGBClassifier
        model = XGBClassifier(
            n_estimators=200, max_depth=4, learning_rate=0.05,
            subsample=0.8, colsample_bytree=0.8,
            eval_metric='mlogloss', random_state=42, verbosity=0,
        )
        model_name = 'XGBoost-1H'
    except ImportError:
        from sklearn.ensemble import RandomForestClassifier
        model = RandomForestClassifier(n_estimators=200, max_depth=6, random_state=42, n_jobs=-1)
        model_name = 'RandomForest-1H'

    log.info(f'Training {model_name}…')
    model.fit(X_train, y_train, sample_weight=weights)

    from sklearn.metrics import accuracy_score
    y_pred = model.predict(X_test)
    acc    = float(accuracy_score(y_test, y_pred))
    log.info(f"Test accuracy: {acc:.4f}")

    label_dist = df_clean['label'].value_counts().to_dict()

    bundle = {
        'model':      model,
        'features':   FEATURE_COLS,
        'label_map':  LABEL_MAP,
        'inv_label':  INV_LABEL,
        'model_name': model_name,
        'accuracy':   round(acc, 4),
        'n_samples':  len(X_train),
        'label_dist': {str(k): int(v) for k, v in label_dist.items()},
        'trained_at': datetime.now(timezone.utc).isoformat(),
        'build_fn':   '1h',
    }
    joblib.dump(bundle, MODEL_PATH)
    log.info(f"1H model saved → {MODEL_PATH}")
    log.info('=' * 60)
    log.info(f"SUCCESS  accuracy={acc:.4f}  samples={len(X_train)}")
    log.info('=' * 60)


if __name__ == '__main__':
    main()
