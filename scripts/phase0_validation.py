"""
Phase 0 Step 3 — small-scale validation (June 2026).

Go/no-go check BEFORE committing to a full historical download or the
32-feature build. Fetches 6 months of 1H BTC candles, applies the new
SL/TP-outcome labeling scheme, runs a walk-forward (never random) split
with an explicit leakage guard, trains one basic untuned XGBoost model,
and reports an idealized Profit Factor on the held-out slice.

Read-only against production: only talks to Kraken's public candle API
and writes its own output file (data/phase0_validation_result.json).
Does not touch state.db, trades.json, or any live config.

Deliberately NOT in scope here (do not add): the 32-feature set, OI/
funding/liquidation features, execution-realism slippage, hyperparameter
tuning, multi-window (2yr/3yr/5yr) comparison. This script answers one
question only: is the signal promising enough on a small slice to justify
that later work, or not.
"""
import sys
sys.path.insert(0, '.')

import json
import time
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pandas_ta as ta
import requests
from xgboost import XGBClassifier
from sklearn.metrics import classification_report, confusion_matrix

SYMBOL       = 'PI_XBTUSD'
CHARTS_URL   = 'https://futures.kraken.com/api/charts/v1/trade'
FETCH_DAYS   = 182          # ~6 months
CHUNK_DAYS   = 60           # 60d x 24 = 1440 candles/chunk, safely under Kraken's ~2000 cap
SL_MULT      = 1.2          # matches SL_TP_BY_TYPE['ml'] in strategy_lab.py
TP_MULT      = 2.4
HORIZON      = 6            # 6x 1H candles = 6 hours, per Phase 0 step 8
TRAIN_FRAC   = 0.75         # temporal 75/25 split, no shuffling

OUT_PATH = 'data/phase0_validation_result.json'


# ── Step 1: fetch 6 months of 1H candles, paginated ─────────────────────────

def fetch_1h_candles() -> pd.DataFrame:
    now_s   = int(datetime.now(timezone.utc).timestamp())
    start_s = int((datetime.now(timezone.utc) - timedelta(days=FETCH_DAYS)).timestamp())
    chunk_s = CHUNK_DAYS * 24 * 60 * 60

    print(f"Fetching {FETCH_DAYS}d of {SYMBOL} 1H candles in "
          f"{-(-FETCH_DAYS // CHUNK_DAYS)} chunks...")

    frames = []
    t = start_s
    while t < now_s - 60:
        t_end = min(t + chunk_s, now_s)
        try:
            r = requests.get(f"{CHARTS_URL}/{SYMBOL}/1h",
                              params={"from": t, "to": t_end}, timeout=15)
            r.raise_for_status()
            candles = r.json().get("candles", [])
            if candles:
                df_c = pd.DataFrame(candles)
                df_c["time"] = pd.to_datetime(df_c["time"], unit="ms")
                for col in ["open", "high", "low", "close", "volume"]:
                    df_c[col] = pd.to_numeric(df_c[col], errors="coerce")
                frames.append(df_c[["time", "open", "high", "low", "close", "volume"]])
                print(f"  chunk {df_c['time'].iloc[0]} -> {df_c['time'].iloc[-1]}: "
                      f"{len(candles)} candles")
            else:
                print(f"  chunk {t}->{t_end}: 0 candles returned")
        except Exception as e:
            print(f"  chunk request failed: {e}")
        t = t_end - 3600 if t_end < now_s else t_end   # overlap by 1 candle, no infinite loop
        time.sleep(0.3)

    if not frames:
        raise RuntimeError("All chunks failed — no data fetched.")

    df = (pd.concat(frames, ignore_index=True)
            .drop_duplicates(subset="time")
            .sort_values("time")
            .reset_index(drop=True)
            .dropna(subset=["open", "high", "low", "close", "volume"]))
    span = df["time"].iloc[-1] - df["time"].iloc[0]
    print(f"Total: {len(df)} candles spanning {span.days}d")
    return df


# ── Step 2: minimal scale-invariant feature set (NOT the full 32) ──────────

FEATURE_COLS = ['rsi14', 'ema20_dist', 'ema50_dist', 'vol_ratio',
                'price_chg_1', 'price_chg_3', 'atr_pct']


def engineer_minimal_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df['rsi14']      = ta.rsi(df['close'], length=14)
    ema20            = ta.ema(df['close'], length=20)
    ema50            = ta.ema(df['close'], length=50)
    df['ema20_dist'] = (df['close'] - ema20) / ema20
    df['ema50_dist'] = (df['close'] - ema50) / ema50
    vol_ma           = df['volume'].rolling(20).mean()
    df['vol_ratio']  = (df['volume'] / vol_ma.replace(0, np.nan)).fillna(1.0)
    df['price_chg_1'] = df['close'].pct_change(1)
    df['price_chg_3'] = df['close'].pct_change(3)
    df['atr']        = ta.atr(df['high'], df['low'], df['close'], length=14)
    df['atr_pct']    = df['atr'] / df['close']
    return df


# ── Step 3: SL/TP-outcome labeling — symmetric long/short simulation ───────

def label_row(highs, lows, entry, atr):
    """Simulate a hypothetical long and short trade from `entry`, using the
    next HORIZON candles' high/low. Returns (long_outcome, short_outcome),
    each one of 'WIN' / 'LOSS' / 'NONE'. Same-candle SL+TP touch is resolved
    conservatively in favor of SL (standard, conservative convention)."""
    sl_dist, tp_dist = SL_MULT * atr, TP_MULT * atr
    long_tp,  long_sl  = entry + tp_dist, entry - sl_dist
    short_tp, short_sl = entry - tp_dist, entry + sl_dist

    long_outcome = short_outcome = 'NONE'
    for h, l in zip(highs, lows):
        if long_outcome == 'NONE':
            if l <= long_sl:
                long_outcome = 'LOSS'
            elif h >= long_tp:
                long_outcome = 'WIN'
        if short_outcome == 'NONE':
            if h >= short_sl:
                short_outcome = 'LOSS'
            elif l <= short_tp:
                short_outcome = 'WIN'
        if long_outcome != 'NONE' and short_outcome != 'NONE':
            break
    return long_outcome, short_outcome


def build_labels(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    n = len(df)
    labels, long_outs, short_outs = [], [], []
    highs, lows, closes, atrs = df['high'].values, df['low'].values, df['close'].values, df['atr'].values

    for i in range(n):
        if i + HORIZON >= n or pd.isna(atrs[i]):
            labels.append(None); long_outs.append(None); short_outs.append(None)
            continue
        lo, so = label_row(highs[i+1:i+1+HORIZON], lows[i+1:i+1+HORIZON], closes[i], atrs[i])
        if lo == 'WIN':
            labels.append('BUY')
        elif so == 'WIN':
            labels.append('SELL')
        else:
            labels.append('HOLD')
        long_outs.append(lo); short_outs.append(so)

    df['label'] = labels
    df['long_outcome'] = long_outs
    df['short_outcome'] = short_outs
    return df


# ── Step 4: walk-forward split with explicit leakage guard ─────────────────

def walk_forward_split(df: pd.DataFrame):
    """Temporal split. Critically: training rows whose HORIZON-candle label
    window extends INTO the test period are dropped from training — using
    them would leak test-period price action into a training label."""
    valid = df.dropna(subset=FEATURE_COLS + ['label']).reset_index(drop=True)
    n = len(valid)
    split_idx = int(n * TRAIN_FRAC)

    # Leakage guard: a training row at index i has its label resolved using
    # rows i+1..i+HORIZON. If i+HORIZON >= split_idx, that label "saw" data
    # from the test side. Drop those rows from train entirely.
    train_end = split_idx - HORIZON
    train = valid.iloc[:train_end].copy()
    test  = valid.iloc[split_idx:].copy()

    leak_check = {
        'split_idx': split_idx,
        'train_end_after_guard': train_end,
        'rows_dropped_for_leakage_guard': split_idx - train_end,
        'train_rows': len(train),
        'test_rows': len(test),
        'train_last_label_window_end_index': train_end - 1 + HORIZON if len(train) else None,
        'confirms_train_label_window_stays_before_split': (train_end - 1 + HORIZON) < split_idx if len(train) else None,
    }
    return train, test, leak_check


# ── Step 5: basic untuned model + idealized Profit Factor ──────────────────

def evaluate(train: pd.DataFrame, test: pd.DataFrame):
    label_map = {'SELL': 0, 'HOLD': 1, 'BUY': 2}
    inv_map   = {v: k for k, v in label_map.items()}

    X_train, y_train = train[FEATURE_COLS], train['label'].map(label_map)
    X_test,  y_test  = test[FEATURE_COLS],  test['label'].map(label_map)

    model = XGBClassifier(n_estimators=100, max_depth=4, eval_metric='mlogloss',
                           use_label_encoder=False, random_state=42)
    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    report = classification_report(y_test, preds, target_names=['SELL', 'HOLD', 'BUY'],
                                     output_dict=True, zero_division=0)
    cm = confusion_matrix(y_test, preds).tolist()

    # Idealized Profit Factor: only counts trades that actually resolved
    # (WIN or LOSS) within HORIZON candles. Unresolved ('NONE') predictions
    # are excluded, not counted as breakeven. No fees/slippage — that's
    # deliberately deferred to Phase 0 step 10 (execution realism), this
    # step only gates raw signal quality.
    test = test.reset_index(drop=True)
    gross_win, gross_loss, n_win, n_loss, n_unresolved, n_traded = 0.0, 0.0, 0, 0, 0, 0
    for i, pred in enumerate(preds):
        pred_label = inv_map[pred]
        atr = test.loc[i, 'atr']
        if pred_label == 'BUY':
            outcome = test.loc[i, 'long_outcome']
        elif pred_label == 'SELL':
            outcome = test.loc[i, 'short_outcome']
        else:
            continue
        n_traded += 1
        if outcome == 'WIN':
            gross_win += TP_MULT * atr
            n_win += 1
        elif outcome == 'LOSS':
            gross_loss += SL_MULT * atr
            n_loss += 1
        else:
            n_unresolved += 1

    profit_factor = (gross_win / gross_loss) if gross_loss > 0 else None

    return {
        'classification_report': report,
        'confusion_matrix': cm,
        'confusion_matrix_label_order': ['SELL', 'HOLD', 'BUY'],
        'n_test_signals_traded': n_traded,
        'n_win': n_win,
        'n_loss': n_loss,
        'n_unresolved_excluded': n_unresolved,
        'gross_win': round(gross_win, 2),
        'gross_loss': round(gross_loss, 2),
        'idealized_profit_factor_no_fees': round(profit_factor, 3) if profit_factor else None,
    }


def main():
    raw = fetch_1h_candles()
    feat = engineer_minimal_features(raw)
    labeled = build_labels(feat)

    dist = labeled['label'].value_counts(dropna=True)
    dist_pct = (dist / dist.sum() * 100).round(2)
    print("\nLabel distribution:")
    print(dist)
    print(dist_pct)

    train, test, leak_check = walk_forward_split(labeled)
    print("\nLeakage guard check:")
    print(json.dumps(leak_check, indent=2, default=str))

    if len(train) < 200 or len(test) < 50:
        print("\nINSUFFICIENT DATA after leakage guard — stopping before training.")
        result = {'label_distribution': dist.to_dict(), 'leak_check': leak_check,
                   'status': 'insufficient_data'}
    else:
        eval_result = evaluate(train, test)
        print("\nModel evaluation on held-out (temporal) test slice:")
        print(json.dumps(eval_result, indent=2, default=str))
        result = {
            'fetched_candles': len(raw),
            'label_distribution_counts': dist.to_dict(),
            'label_distribution_pct': dist_pct.to_dict(),
            'leak_check': leak_check,
            'eval': eval_result,
            'status': 'ok',
        }

    with open(OUT_PATH, 'w') as f:
        json.dump(result, f, indent=2, default=str)
    print(f"\nWrote {OUT_PATH}")


if __name__ == '__main__':
    main()
