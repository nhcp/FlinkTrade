#!/usr/bin/env python3
"""
retrain_lgbm.py — Train LightGBM model with same features as S8 XGBoost.
Used by S43 GPT: LightGBM for algorithm comparison.

Usage:
    venv/bin/python scripts/retrain_lgbm.py

Cron (every Sunday 01:30 UTC):
    0 1 * * 0  cd /home/deploy/FlinkTrade && venv/bin/python scripts/retrain_lgbm.py >> logs/retrain_lgbm.log 2>&1
"""

import os
import sys
import logging
from datetime import datetime, timezone
from collections import Counter

import numpy as np
import pandas as pd
import joblib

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
MODEL_PATH = os.path.join(DATA_DIR, 'lgbm_model.pkl')

FEATURE_COLS = [
    'rsi', 'ema9', 'ema21', 'ema50', 'ema200',
    'macd', 'macd_sig', 'macd_hist',
    'vol_ratio', 'price_chg', 'price_chg_3',
    'hour', 'day_of_week',
    'current_funding_rate', 'funding_rate_ma',
]

LABEL_MAP = {'SELL': 0, 'HOLD': 1, 'BUY': 2}
INV_LABEL = {v: k for k, v in LABEL_MAP.items()}
MIN_SAMPLES   = 200
MIN_ACCURACY  = 0.50


def main():
    log.info('=' * 60)
    log.info('FlinkTrade LightGBM Training (S43)')
    log.info('=' * 60)

    try:
        import lightgbm as lgb
    except ImportError:
        log.error("LightGBM not installed. Run: venv/bin/pip install lightgbm")
        sys.exit(1)

    # Reuse the same training data as retrain.py
    sys.path.insert(0, BASE_DIR)
    from retrain import fetch_and_accumulate, engineer_features, create_labels

    df = fetch_and_accumulate()
    df = engineer_features(df)
    df = create_labels(df)

    df_clean = df.dropna(subset=FEATURE_COLS + ['label']).copy()
    log.info(f"Clean rows: {len(df_clean)}")

    if len(df_clean) < MIN_SAMPLES:
        log.error(f"Only {len(df_clean)} clean samples — need {MIN_SAMPLES}. Aborting.")
        sys.exit(1)

    X = df_clean[FEATURE_COLS]
    y = df_clean['label'].map(LABEL_MAP).values

    split_idx = int(len(X) * 0.75)
    X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
    y_train, y_test = y[:split_idx], y[split_idx:]
    log.info(f"Train: {len(X_train)} | Test: {len(X_test)}")

    counts  = Counter(y_train)
    total   = len(y_train)
    weights = np.array([total / (len(counts) * counts[yi]) for yi in y_train])

    model = lgb.LGBMClassifier(
        n_estimators=300,
        max_depth=5,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        verbosity=-1,
        num_class=3,
        objective='multiclass',
    )
    log.info('Training LightGBM…')
    model.fit(X_train.values, y_train, sample_weight=weights)

    from sklearn.metrics import accuracy_score
    y_pred = model.predict(X_test.values)
    acc    = float(accuracy_score(y_test, y_pred))
    log.info(f"Test accuracy: {acc:.4f}")

    label_dist = df_clean['label'].value_counts().to_dict()

    bundle = {
        'model':      model,
        'features':   FEATURE_COLS,
        'label_map':  LABEL_MAP,
        'inv_label':  INV_LABEL,
        'model_name': 'LightGBM',
        'accuracy':   round(acc, 4),
        'n_samples':  len(X_train),
        'label_dist': {str(k): int(v) for k, v in label_dist.items()},
        'trained_at': datetime.now(timezone.utc).isoformat(),
        'build_fn':   'original',
    }
    joblib.dump(bundle, MODEL_PATH)
    log.info(f"LightGBM model saved → {MODEL_PATH}")
    log.info('=' * 60)
    log.info(f"SUCCESS  accuracy={acc:.4f}  samples={len(X_train)}")
    log.info('=' * 60)


if __name__ == '__main__':
    main()
