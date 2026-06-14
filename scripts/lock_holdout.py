#!/usr/bin/env python3
"""
lock_holdout.py — Lock the last 20% of historical training data as a holdout set.

Run ONCE before any retraining with new labels/features.
This prevents the holdout from ever being trained on, ensuring clean final evaluation.

Usage:
    venv/bin/python scripts/lock_holdout.py
"""

import os
import sys
import pickle
import pandas as pd
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR   = os.path.join(BASE_DIR, 'data')
DATA_CACHE = os.path.join(DATA_DIR, 'training_data.pkl')
HOLDOUT_PATH = os.path.join(DATA_DIR, 'holdout_data.pkl')
HOLDOUT_META = os.path.join(DATA_DIR, 'holdout_meta.json')


def main():
    if not os.path.exists(DATA_CACHE):
        print("ERROR: training_data.pkl not found. Run retrain.py first to populate the cache.")
        sys.exit(1)

    if os.path.exists(HOLDOUT_PATH):
        print(f"WARNING: Holdout already locked at {HOLDOUT_PATH}")
        print("Remove it manually if you want to re-lock.")
        sys.exit(0)

    with open(DATA_CACHE, 'rb') as f:
        df = pickle.load(f)

    n_total   = len(df)
    n_holdout = int(n_total * 0.20)
    n_train   = n_total - n_holdout

    holdout = df.iloc[n_train:].reset_index(drop=True)
    train   = df.iloc[:n_train].reset_index(drop=True)

    holdout.to_pickle(HOLDOUT_PATH)
    # Overwrite the cache with training portion only
    train.to_pickle(DATA_CACHE)

    import json
    meta = {
        'locked_at':      datetime.now(timezone.utc).isoformat(),
        'total_rows':     n_total,
        'train_rows':     n_train,
        'holdout_rows':   n_holdout,
        'holdout_start':  str(holdout['time'].iloc[0]) if 'time' in holdout.columns else 'unknown',
        'holdout_end':    str(holdout['time'].iloc[-1]) if 'time' in holdout.columns else 'unknown',
    }
    with open(HOLDOUT_META, 'w') as f:
        json.dump(meta, f, indent=2)

    print(f"Holdout locked: {n_holdout} rows ({n_holdout/n_total*100:.1f}%)")
    print(f"Training cache: {n_train} rows ({n_train/n_total*100:.1f}%)")
    print(f"Holdout saved → {HOLDOUT_PATH}")
    print(f"Metadata saved → {HOLDOUT_META}")
    print("Run retrain.py --s33 or retrain.py --s34 next.")


if __name__ == '__main__':
    main()
