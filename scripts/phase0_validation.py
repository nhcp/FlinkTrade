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

import argparse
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

def fetch_1h_candles(end_dt: datetime = None) -> pd.DataFrame:
    """Fetch FETCH_DAYS of 1H candles ending at end_dt (defaults to now).
    Pass a fixed end_dt to pull a specific, non-overlapping historical
    window instead of the most recent 6 months."""
    end_dt  = end_dt or datetime.now(timezone.utc)
    now_s   = int(end_dt.timestamp())
    start_s = int((end_dt - timedelta(days=FETCH_DAYS)).timestamp())
    chunk_s = CHUNK_DAYS * 24 * 60 * 60

    print(f"Fetching {FETCH_DAYS}d of {SYMBOL} 1H candles ending {end_dt.isoformat()} "
          f"in {-(-FETCH_DAYS // CHUNK_DAYS)} chunks...")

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

# Round-trip cost, expressed as a BTC price-move equivalent (matches the
# units gross_win/gross_loss are already in — see roadmap Part 7: cost%
# and qty both scale with notional, so the break-even price move is the
# same figure at any notional). Source: docs/roadmap.md Part 7.
ROUND_TRIP_COST_TAKER_USD = 185.60
ROUND_TRIP_COST_MAKER_USD = 115.00


def _pf(win, loss):
    return round(win / loss, 3) if loss > 0 else None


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

    # Build one per-trade record per non-HOLD prediction. Everything below
    # (fee adjustment, directional split, unresolved handling) derives from
    # this single list — no separate re-derivation, so the three follow-up
    # checks can't silently disagree with each other or with the headline
    # number.
    test = test.reset_index(drop=True)
    trades = []
    for i, pred in enumerate(preds):
        pred_label = inv_map[pred]
        if pred_label not in ('BUY', 'SELL'):
            continue
        atr = float(test.loc[i, 'atr'])
        outcome = test.loc[i, 'long_outcome'] if pred_label == 'BUY' else test.loc[i, 'short_outcome']
        if outcome == 'WIN':
            gross_pnl = TP_MULT * atr
        elif outcome == 'LOSS':
            gross_pnl = -SL_MULT * atr
        else:
            gross_pnl = None   # unresolved — price never hit TP or SL within HORIZON
        trades.append({'pred_label': pred_label, 'atr': atr, 'outcome': outcome,
                        'gross_pnl': gross_pnl})

    resolved = [t for t in trades if t['outcome'] in ('WIN', 'LOSS')]
    unresolved = [t for t in trades if t['outcome'] == 'NONE']

    # ── Original idealized PF (no fees, unresolved excluded) ───────────────
    gross_win  = sum(t['gross_pnl'] for t in resolved if t['gross_pnl'] > 0)
    gross_loss = sum(-t['gross_pnl'] for t in resolved if t['gross_pnl'] < 0)
    n_win  = sum(1 for t in resolved if t['gross_pnl'] > 0)
    n_loss = sum(1 for t in resolved if t['gross_pnl'] < 0)

    idealized = {
        'n_win': n_win, 'n_loss': n_loss, 'n_unresolved_excluded': len(unresolved),
        'gross_win': round(gross_win, 2), 'gross_loss': round(gross_loss, 2),
        'profit_factor': _pf(gross_win, gross_loss),
    }

    # ── Check 1: fee-adjusted PF, same resolved-trade set, side by side ────
    def fee_adjusted(cost):
        win, loss = 0.0, 0.0
        for t in resolved:
            net = t['gross_pnl'] - cost   # cost applies regardless of win/loss
            if net > 0:
                win += net
            else:
                loss += -net
        return {'cost_per_round_trip_usd': cost, 'gross_win': round(win, 2),
                 'gross_loss': round(loss, 2), 'profit_factor': _pf(win, loss)}

    fee_adjusted_check = {
        'before_no_fees': idealized,
        'after_taker_185.60': fee_adjusted(ROUND_TRIP_COST_TAKER_USD),
        'after_maker_115.00': fee_adjusted(ROUND_TRIP_COST_MAKER_USD),
    }

    # ── Check 2: directional breakdown (no fees, same resolved set) ────────
    directional_check = {}
    for direction in ('BUY', 'SELL'):
        sub = [t for t in resolved if t['pred_label'] == direction]
        w = sum(t['gross_pnl'] for t in sub if t['gross_pnl'] > 0)
        l = sum(-t['gross_pnl'] for t in sub if t['gross_pnl'] < 0)
        directional_check[direction] = {
            'n_win': sum(1 for t in sub if t['gross_pnl'] > 0),
            'n_loss': sum(1 for t in sub if t['gross_pnl'] < 0),
            'gross_win': round(w, 2), 'gross_loss': round(l, 2),
            'profit_factor': _pf(w, l),
        }

    # ── Check 3: unresolved counted as full-SL losses, no fees ─────────────
    # "Unresolved" = within HORIZON candles after entry, price touched
    # neither the TP level nor the SL level for the predicted direction —
    # the move just wasn't big enough either way in the window. Treating
    # them as losses (your instruction) means charging each one the same
    # loss magnitude as an actual stop-out (SL_MULT * its own ATR), i.e.
    # the conservative "what if this had been a forced time-stop at max
    # loss" reading — not a mark-to-market of what price actually did.
    unresolved_loss_total = sum(SL_MULT * t['atr'] for t in unresolved)
    gross_loss_with_unresolved = gross_loss + unresolved_loss_total
    unresolved_as_loss_check = {
        'definition': "price hit neither TP nor SL within HORIZON candles after entry",
        'n_unresolved_now_counted_as_loss': len(unresolved),
        'assumption': 'each charged a full SL_MULT*ATR loss (its own ATR), not mark-to-market',
        'gross_win_unchanged': round(gross_win, 2),
        'gross_loss_before': round(gross_loss, 2),
        'unresolved_loss_added': round(unresolved_loss_total, 2),
        'gross_loss_after': round(gross_loss_with_unresolved, 2),
        'profit_factor': _pf(gross_win, gross_loss_with_unresolved),
    }

    return {
        'classification_report': report,
        'confusion_matrix': cm,
        'confusion_matrix_label_order': ['SELL', 'HOLD', 'BUY'],
        'n_test_signals_traded': len(trades),
        'idealized_profit_factor_no_fees': idealized['profit_factor'],
        'gross_win': idealized['gross_win'],
        'gross_loss': idealized['gross_loss'],
        'n_win': n_win, 'n_loss': n_loss, 'n_unresolved_excluded': len(unresolved),
        'check1_fee_adjusted_pf': fee_adjusted_check,
        'check2_directional_breakdown': directional_check,
        'check3_unresolved_as_loss': unresolved_as_loss_check,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--end-date', type=str, default=None,
                         help='ISO date (YYYY-MM-DD) for the END of the 6-month window. '
                              'Defaults to now. Use this to test a different, '
                              'non-overlapping historical window.')
    parser.add_argument('--out', type=str, default=OUT_PATH,
                         help='Output JSON path (defaults to data/phase0_validation_result.json — '
                              'override so a second window run does not clobber the first).')
    args = parser.parse_args()

    end_dt = datetime.fromisoformat(args.end_date).replace(tzinfo=timezone.utc) if args.end_date else None

    raw = fetch_1h_candles(end_dt)
    window_start = raw['time'].iloc[0].isoformat() if len(raw) else None
    window_end   = raw['time'].iloc[-1].isoformat() if len(raw) else None
    print(f"Actual window tested: {window_start} -> {window_end}")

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
        result = {'window_start': window_start, 'window_end': window_end,
                   'label_distribution': dist.to_dict(), 'leak_check': leak_check,
                   'status': 'insufficient_data'}
    else:
        eval_result = evaluate(train, test)
        print("\nModel evaluation on held-out (temporal) test slice:")
        print(json.dumps(eval_result, indent=2, default=str))
        result = {
            'window_start': window_start,
            'window_end': window_end,
            'fetched_candles': len(raw),
            'label_distribution_counts': dist.to_dict(),
            'label_distribution_pct': dist_pct.to_dict(),
            'leak_check': leak_check,
            'eval': eval_result,
            'status': 'ok',
        }

    with open(args.out, 'w') as f:
        json.dump(result, f, indent=2, default=str)
    print(f"\nWrote {args.out}")


if __name__ == '__main__':
    main()
