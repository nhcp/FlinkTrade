# FlinkTrade v2 — Exact Claude Code Prompts
*Ready to paste — each prompt has exact file, line numbers, and expected output*
*Source: Claude Code audit June 2026 — retrain.py line numbers confirmed*

---

## BEFORE RUNNING ANY PROMPT — Prerequisites checklist
- [ ] S8 has ~500 paper trades (currently 219 as of June 13 — est. ~2 weeks)
- [ ] A/B deployment done (deferred — lower priority)
- [x] OI collection cron job running — data/oi_funding_history.csv confirmed June 13 2026
- [x] Prompt 0 completed June 13 2026 (scripts/collect_oi_funding.py)
- [x] Prompt 1 effectively completed — 7,799 samples (NaN fixes gave enough without 90-day extension)
- [x] Prompt 2 completed June 13 2026 — temporal split + feature importance deployed, honest baseline: 18.87%

---

## Prompt 0 — Start OI + Funding Collection ✅ COMPLETED June 13 2026
*This needs 90 days to accumulate — start now*

```
Read retrain.py and bot.py before touching anything.

Add OI and funding rate historical collection to the server.
This runs every 5 minutes and appends to data/oi_funding_history.csv.

TASK 1 — Create collection script:
Create new file scripts/collect_oi_funding.py:

import requests
import csv
from datetime import datetime, timezone
from pathlib import Path
import sys

def collect():
    try:
        r = requests.get(
            'https://futures.kraken.com/derivatives/api/v3/tickers',
            timeout=10
        )
        data = r.json()
        for ticker in data.get('tickers', []):
            if ticker['symbol'] == 'PI_XBTUSD':
                csv_path = Path('data/oi_funding_history.csv')
                write_header = not csv_path.exists()
                with open(csv_path, 'a', newline='') as f:
                    writer = csv.writer(f)
                    if write_header:
                        writer.writerow([
                            'timestamp_utc',
                            'open_interest',
                            'funding_rate',
                            'mark_price',
                            'last_price'
                        ])
                    writer.writerow([
                        datetime.now(timezone.utc).isoformat(),
                        ticker.get('openInterest', ''),
                        ticker.get('fundingRate', ''),
                        ticker.get('markPrice', ''),
                        ticker.get('last', '')
                    ])
                print(f"OI collected: {datetime.now(timezone.utc).isoformat()}")
                return True
    except Exception as e:
        print(f"OI collection error: {e}", file=sys.stderr)
        return False

if __name__ == '__main__':
    collect()

TASK 2 — Add to crontab on server:
Add this line to the existing crontab (crontab -e):
*/5 * * * * cd /home/deploy/FlinkTrade && /home/deploy/FlinkTrade/venv/bin/python scripts/collect_oi_funding.py >> /home/deploy/FlinkTrade/logs/oi_collection.log 2>&1

Current crontab already has:
0 1 * * 0 cd /home/deploy/FlinkTrade && /home/deploy/FlinkTrade/venv/bin/python retrain.py >> /home/deploy/FlinkTrade/logs/retrain.log 2>&1

Add the new line alongside it. Do not remove the existing retrain line.

TASK 3 — Run once immediately to verify:
venv/bin/python scripts/collect_oi_funding.py
Then verify: head data/oi_funding_history.csv
Expected: header row + 1 data row with timestamp, OI, funding_rate, mark_price, last_price

TASK 4 — Confirm cron is registered:
crontab -l
Show me the full crontab output.

Do NOT touch retrain.py, bot.py, or any strategy files.
```

**Expected output after this prompt:**
- data/oi_funding_history.csv exists with at least 1 row
- crontab -l shows the */5 line
- Collection runs automatically every 5 minutes from now
- In 90 days: ~26,000 rows available for training

---

## Prompt 1 — P1a: Extend Training to 90 Days ✅ EFFECTIVELY COMPLETED June 13 2026
*Note: NaN bug fixes (chunk boundary + vol_ratio) gave 7,799 samples from 28 days — walk-forward threshold (4,032) cleared without needing 90-day extension. 90-day extension still recommended for more data diversity but is no longer blocking.*
*File: retrain.py*
*Lines touched: 51, 52*

```
Read retrain.py fully before changing anything.
Confirm you can see these exact lines before proceeding:
- Line 51: FETCH_DAYS = 28
- Line 52: CHUNK_DAYS = 7
- Line 248: two_weeks = 14 * 24 * 12
- Line 249: if len(X) > two_weeks * 2:

CHANGE 1 — Line 51:
FETCH_DAYS = 28  →  FETCH_DAYS = 90

CHANGE 2 — Line 52:
CHUNK_DAYS = 7  →  CHUNK_DAYS = 7
(keep chunk size at 7 days — just need more chunks)

After the change, verify the chunk loop correctly
handles 13 chunks (90 ÷ 7 = 12.8 → 13 chunks).
Show me the chunk fetching loop and confirm it
handles any number of chunks, not hardcoded to 4.
If it is hardcoded to 4 chunks, fix it to use:
num_chunks = math.ceil(FETCH_DAYS / CHUNK_DAYS)

CHANGE 3 — Add sample count verification after
data is fetched and cleaned. Find where X is
built (around line 240) and add:
print(f"[retrain] Clean samples: {len(X)}")
print(f"[retrain] Walk-forward threshold: {two_weeks * 2}")
print(f"[retrain] Will use walk-forward: {len(X) > two_weeks * 2}")

Do NOT run retrain.py yet.
Do NOT change anything else.
Show me lines 48-60 and the chunk loop after changes.
```

**Expected output after this prompt:**
- FETCH_DAYS = 90 confirmed at line 51
- Chunk loop handles 13 chunks dynamically
- Print statements added showing sample count
- retrain.py NOT yet run

---

## Prompt 2 — P1b: Walk-Forward Validation + Feature Importance Logging ✅ COMPLETED June 13 2026
*Result: honest baseline 18.87% (temporal 75/25, train 5,849 / test 1,950). Model NOT saved (below 55% threshold). Feature importances logged to data/retrain_log.json. Key finding: day_of_week (0.097) and hour (0.090) ranked above real market indicators — model learned calendar patterns.*
*File: retrain.py*
*Lines touched: 254-256, 286, 322-327*

```
Read retrain.py fully. Confirm these exact lines:
- Lines 254-256: train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
- Line 286: model.fit(X_train, y_train, sample_weight=weights)
- Lines 322-327: the metrics dict saved to retrain_log.json

CHANGE 1 — Lines 254-256, replace random split with temporal split:
REMOVE:
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

ADD:
# Temporal split — train on first 75%, test on last 25%
# Preserves time order — no leakage of future data into training
split_idx = int(len(X) * 0.75)
X_train = X.iloc[:split_idx]
X_test  = X.iloc[split_idx:]
y_train = y.iloc[:split_idx]
y_test  = y.iloc[split_idx:]
print(f"[retrain] Train samples: {len(X_train)} ({X_train.index[0]} to {X_train.index[-1]})")
print(f"[retrain] Test samples:  {len(X_test)} ({X_test.index[0]} to {X_test.index[-1]})")

NOTE: The walk-forward threshold check at line 249
(if len(X) > two_weeks * 2) may also have a
walk-forward path. Read it and check if it needs
updating too — if it runs a different split, make
both consistent with temporal ordering.

CHANGE 2 — After line 286 (model.fit), add feature importance extraction:
# Add immediately after model.fit():
importances = dict(zip(FEATURE_COLS, model.feature_importances_))
sorted_importances = sorted(importances.items(), key=lambda x: x[1], reverse=True)
print("[retrain] Feature importances (ranked):")
for feat, imp in sorted_importances:
    print(f"  {feat}: {imp:.4f}")

CHANGE 3 — Lines 322-327, extend metrics dict to include new fields:
Find the metrics dict returned by train_and_save() and ADD these fields:
"n_train_samples":    len(X_train),
"n_test_samples":     len(X_test),
"train_period_start": str(X_train.index[0]),
"train_period_end":   str(X_train.index[-1]),
"test_period_start":  str(X_test.index[0]),
"test_period_end":    str(X_test.index[-1]),
"split_type":         "temporal_75_25",
"feature_importances": sorted_importances,
"label_distribution": {
    "BUY":  int((y_train == "BUY").sum()),
    "SELL": int((y_train == "SELL").sum()),
    "HOLD": int((y_train == "HOLD").sum())
}

Do NOT run retrain.py yet.
Show me the full changed sections after edits.
```

**Expected output after this prompt:**
- Temporal split confirmed replacing random split
- Feature importance extraction added after model.fit()
- metrics dict extended with 9 new fields
- retrain.py NOT yet run

---

## Prompt 2.5 — Locked Holdout Partition
*Run BEFORE starting P2a label overhaul*
*Gate: S8 ~500 trades AND S27/S28 show direction (est. 3 weeks from June 13)*
*Purpose: prevent research overfitting / multiple hypothesis bias (ChatGPT critical finding)*
*File: retrain.py*

```
Read retrain.py fully before changing anything.

Context: We have run 28 strategies with dozens of parameter tweaks against
the same data. ChatGPT flagged this as multiple hypothesis bias — some
strategies will look profitable by pure chance. To get a clean final
evaluation, we must lock away a holdout partition NOW before any P2a changes.

TASK — Add holdout split to retrain.py:

After the data is fetched and cleaned (after dropna, before any training),
add this block:

# ── Locked holdout partition ──────────────────────────────────────────────
# Reserve last 20% of data — NEVER touch until v2 is complete.
# This prevents overfitting to the full dataset during P2a/P2b/P3 development.
holdout_idx = int(len(df_clean) * 0.80)
df_dev   = df_clean.iloc[:holdout_idx].copy()   # use for all training/validation
df_hold  = df_clean.iloc[holdout_idx:].copy()   # never use until final eval
print(f"[retrain] Dev set:     {len(df_dev)} rows")
print(f"[retrain] Holdout set: {len(df_hold)} rows (LOCKED — do not use)")
print(f"[retrain] Holdout period: {df_hold['time'].iloc[0]} to {df_hold['time'].iloc[-1]}")

# Replace df_clean with df_dev for all subsequent training
df_clean = df_dev

After this change, ALL subsequent training (P2a, P2b, P3a) uses df_dev only.
The holdout df_hold is printed but discarded — it stays in the raw CSV.
The final evaluation (once v2 is complete) will re-fetch data and use the
holdout period as the out-of-sample test.

Do NOT run retrain.py yet.
Show me the changed section after the edit.
```

**Expected output after this prompt:**
- Holdout partition code added to retrain.py
- Dev/holdout split printed on every retrain run
- No training yet — confirm code before running

---

## Prompt 3 — Run Retrain and Measure Real Baseline
*Run after Prompts 1 and 2 are confirmed*
*This is the first time real walk-forward accuracy is measured*

```
Run retrain.py now and report everything.

Command:
cd /home/deploy/FlinkTrade && venv/bin/python retrain.py

While it runs, watch for:
- "[retrain] Clean samples: X" — must show ≥4,032
- "[retrain] Will use walk-forward: True" — must be True
- "[retrain] Train samples: X" and "[retrain] Test samples: X"
- "[retrain] Feature importances (ranked):" — show full list
- Final accuracy line

After it completes:
1. Show me the full output from retrain.log:
   tail -50 logs/retrain.log

2. Show me the last entry in retrain_log.json:
   venv/bin/python3 -c "
   import json
   log = json.load(open('data/retrain_log.json'))
   print(json.dumps(log[-1], indent=2))
   "

3. Report these specific numbers:
   - Clean sample count (must be ≥4,032)
   - Walk-forward accuracy (will be lower than 84.68% — this is correct)
   - Top 5 features by importance
   - Label distribution (BUY/SELL/HOLD counts)
   - Train period: from date to date
   - Test period: from date to date

This walk-forward accuracy is the official v2 baseline.
Write it down — every future improvement must beat this number.

Do NOT change any strategy or bot settings after retraining.
The new model (data/ml_model.pkl) is automatically live
since S8 loads it on next tick.
```

**Expected output after this prompt:**
- Clean samples ≥4,032 confirmed
- Walk-forward accuracy measured (expect 55-68%)
- Feature importances ranked — check if ema200 is high (confirms wrong proxy)
- Official baseline recorded in retrain_log.json
- New model live on S8

**DECISION POINT after Prompt 3:**
- If walk-forward accuracy >55% AND any positive Sharpe → proceed to Prompt 4
- If walk-forward accuracy <50% → STOP, diagnose before continuing
- Do not proceed to P2 fixes if baseline is clearly broken

---

## Prompt 4 — P2a: Fix Label Definition (Terminal Return)
*Run after Prompt 3 baseline is confirmed acceptable*
*File: retrain.py*
*Lines touched: 202-215*
*Constants: LABEL_THRESHOLD line 56, LABEL_HORIZON line 57*

```
Read retrain.py lines 200-220 before changing anything.
Confirm the exact "first event wins" label block at lines 202-215:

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

CHANGE — Replace lines 202-215 with terminal return label:
for i in range(len(closes)):
    # Terminal return: compare close at t+LABEL_HORIZON vs close at t
    # Eliminates spike bias — measures sustained direction not first noise
    if i + LABEL_HORIZON >= len(closes):
        labels.append("HOLD")  # not enough future data
        continue
    future_return = (closes[i + LABEL_HORIZON] - closes[i]) / closes[i]
    if future_return >= LABEL_THRESHOLD:
        label = "BUY"
    elif future_return <= -LABEL_THRESHOLD:
        label = "SELL"
    else:
        label = "HOLD"
    labels.append(label)

After the change, add a label distribution print
immediately after label generation:
from collections import Counter
dist = Counter(labels)
print(f"[retrain] Label distribution after terminal return fix:")
print(f"  BUY:  {dist['BUY']} ({dist['BUY']/len(labels)*100:.1f}%)")
print(f"  SELL: {dist['SELL']} ({dist['SELL']/len(labels)*100:.1f}%)")
print(f"  HOLD: {dist['HOLD']} ({dist['HOLD']/len(labels)*100:.1f}%)")

Do NOT run retrain.py yet.
Show me lines 200-220 after the change.
```

**Expected output after this prompt:**
- Terminal return logic replaces first-event-wins
- Label distribution print added
- retrain.py NOT yet run (run with Prompt 5 below)

---

## Prompt 5 — P2b: Fix EMA200 + Add Ratios + Run Retrain
*Run after Prompt 4 is confirmed*
*File: retrain.py*
*Lines touched: 60-66 (FEATURE_COLS), 163 (ema200)*

```
Read retrain.py lines 60-66 and line 163 before changing.
Confirm:
- Line 163: df["ema200"] = ta.ema(df["close"], length=200)
- Lines 60-66: FEATURE_COLS list with "ema200" in it

CHANGE 1 — Line 163, replace 5m EMA200 with 1H EMA200:
After the existing candle fetch for 5m data,
add a separate 1H candle fetch and compute real EMA200:

# Add after the 5m candles are fetched and df_5m is built:
# Fetch 1H candles for real EMA200 (not 5m proxy)
candles_1h = get_candles('PI_XBTUSD', '1h', days=FETCH_DAYS)
if candles_1h is not None and len(candles_1h) > 200:
    candles_1h['ema200_1h'] = ta.ema(candles_1h['close'], length=200)
    # Align to 5m index using forward-fill (no lookahead bias)
    candles_1h['timestamp'] = pd.to_datetime(candles_1h['timestamp'], unit='ms')
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df = pd.merge_asof(
        df.sort_values('timestamp'),
        candles_1h[['timestamp', 'ema200_1h']].sort_values('timestamp'),
        on='timestamp',
        direction='backward'
    )
    # Scale-invariant ratio: where is price relative to 1H EMA200?
    df['ema200_1h_ratio'] = df['close'] / df['ema200_1h']
else:
    print("[retrain] WARNING: 1H candles failed — skipping ema200_1h_ratio")
    df['ema200_1h_ratio'] = 1.0  # neutral fallback

# Remove the old 5m proxy:
# Line 163 — REMOVE: df["ema200"] = ta.ema(df["close"], length=200)

CHANGE 2 — Add scale-invariant EMA ratios:
# Add after existing EMA computations:
df['ema9_21_ratio']  = df['ema9']  / df['ema21']   # >1 = bullish, <1 = bearish
df['ema21_50_ratio'] = df['ema21'] / df['ema50']   # momentum direction
df['macd_hist_norm'] = df['macd_hist'] / df['close']  # scale-invariant MACD

CHANGE 3 — Update FEATURE_COLS at lines 60-66:
REMOVE from FEATURE_COLS: "ema200", "ema9", "ema21", "ema50", "macd", "macd_sig", "macd_hist"
ADD to FEATURE_COLS: "ema200_1h_ratio", "ema9_21_ratio", "ema21_50_ratio", "macd_hist_norm"
KEEP in FEATURE_COLS: "rsi", "vol_ratio", "price_chg", "price_chg_3", "hour", "day_of_week", "current_funding_rate", "funding_rate_ma"

Final FEATURE_COLS should be:
FEATURE_COLS = [
    "rsi",
    "ema9_21_ratio",
    "ema21_50_ratio",
    "ema200_1h_ratio",
    "macd_hist_norm",
    "vol_ratio",
    "price_chg",
    "price_chg_3",
    "hour",
    "day_of_week",
    "current_funding_rate",
    "funding_rate_ma",
]

After all changes are confirmed, run retrain.py:
cd /home/deploy/FlinkTrade && venv/bin/python retrain.py

Report:
1. Full output including feature importances
2. New accuracy vs Prompt 3 baseline
3. Label distribution (expect more HOLD labels with terminal return)
4. Whether ema200_1h_ratio appears in top 5 features
5. Whether ema9_21_ratio and ema21_50_ratio rank higher than old raw EMAs

If accuracy improves vs Prompt 3 baseline: changes are working.
If accuracy drops significantly: investigate before continuing.
```

**Expected output after this prompt:**
- 1H EMA200 ratio replaces 5m proxy
- Scale-invariant ratios replacing raw values
- FEATURE_COLS updated to 12 features
- Retrain runs and reports new accuracy
- Feature importances show whether ratios are more useful

---

## Prompt 6 — P3a: ML-Aware Backtester
*Run after Prompt 5 retrain is confirmed*
*File: app/backtester.py (211 lines currently)*

```
Read app/backtester.py fully before changing anything.
Confirm it tests rules engine signals only and does not
load data/ml_model.pkl anywhere.

Add a new function backtest_ml_model() to app/backtester.py.
Do NOT change any existing functions — only add new code.

Add this complete function at the end of backtester.py:

def backtest_ml_model(
    model_path='data/ml_model.pkl',
    days=90,
    confidence_threshold=0.58,
    fee_rate=0.00075,
    slippage_rate=0.0005,
    funding_interval_h=4
):
    """
    Backtest XGBoost model (data/ml_model.pkl) with realistic costs.
    Fees: 0.075% taker (Kraken rate)
    Slippage: 0.05% per side
    Funding: Kraken 4-hourly funding rate
    Returns dict with full metrics and trade log.
    """
    import joblib
    import pandas as pd
    import numpy as np
    from app.fetcher import get_candles
    from app.ml_model import engineer_features

    # Load model
    model = joblib.load(model_path)

    # Fetch data
    candles = get_candles('PI_XBTUSD', '5m', days=days)
    if candles is None or len(candles) < 500:
        return {'error': 'Insufficient candle data for backtest'}

    df = pd.DataFrame(candles)
    df = engineer_features(df)
    df = df.dropna()

    from retrain import FEATURE_COLS
    feature_df = df[FEATURE_COLS]
    price_df = df[['close', 'current_funding_rate']].copy()
    price_df.columns = ['close', 'funding_rate']

    # Generate signals
    probs = model.predict_proba(feature_df)
    pred_classes = probs.argmax(axis=1)
    confidences = probs.max(axis=1)

    # Simulate trades
    trades = []
    position = None
    LABEL_MAP = {0: 'SELL', 1: 'HOLD', 2: 'BUY'}

    for i in range(len(feature_df)):
        price = price_df['close'].iloc[i]
        funding = price_df['funding_rate'].iloc[i]
        signal = LABEL_MAP[pred_classes[i]]
        conf = confidences[i]

        if conf < confidence_threshold:
            signal = 'HOLD'

        if signal == 'BUY' and position is None:
            entry = price * (1 + slippage_rate)
            position = {
                'entry': entry,
                'entry_fee': entry * fee_rate,
                'bars': 0,
                'entry_idx': i
            }

        elif signal == 'SELL' and position is not None:
            exit_p = price * (1 - slippage_rate)
            exit_fee = exit_p * fee_rate
            funding_periods = position['bars'] / (funding_interval_h * 12)
            funding_cost = funding_periods * abs(funding) * price
            gross = exit_p - position['entry']
            net = gross - position['entry_fee'] - exit_fee - funding_cost
            trades.append({
                'entry_idx':   position['entry_idx'],
                'exit_idx':    i,
                'entry_price': position['entry'],
                'exit_price':  exit_p,
                'gross_pnl':   gross,
                'net_pnl':     net,
                'fees':        position['entry_fee'] + exit_fee,
                'funding':     funding_cost,
                'bars_held':   position['bars']
            })
            position = None

        if position:
            position['bars'] += 1

    if not trades:
        return {'error': 'No trades generated — check confidence threshold'}

    # Metrics
    net_pnls = [t['net_pnl'] for t in trades]
    wins = [p for p in net_pnls if p > 0]
    losses = [p for p in net_pnls if p <= 0]

    sharpe = 0.0
    if len(net_pnls) > 1:
        std = np.std(net_pnls)
        if std > 0:
            sharpe = (np.mean(net_pnls) / std) * np.sqrt(252 * 24 * 12)

    return {
        'total_trades':    len(trades),
        'win_rate':        len(wins) / len(trades),
        'total_gross_pnl': sum(t['gross_pnl'] for t in trades),
        'total_net_pnl':   sum(net_pnls),
        'total_fees':      sum(t['fees'] for t in trades),
        'total_funding':   sum(t['funding'] for t in trades),
        'profit_factor':   abs(sum(wins) / sum(losses)) if losses else float('inf'),
        'sharpe_ratio':    sharpe,
        'avg_win':         sum(wins) / len(wins) if wins else 0,
        'avg_loss':        sum(losses) / len(losses) if losses else 0,
        'max_loss':        min(net_pnls),
        'max_win':         max(net_pnls),
        'avg_bars_held':   sum(t['bars_held'] for t in trades) / len(trades),
        'days_tested':     days,
        'confidence_threshold': confidence_threshold,
        'fee_rate':        fee_rate,
        'slippage_rate':   slippage_rate,
        'trades':          trades
    }

Also add a CLI runner at the bottom so it can be run directly:
if __name__ == '__main__':
    import json
    print("Running ML-aware backtest on data/ml_model.pkl...")
    result = backtest_ml_model()
    if 'error' in result:
        print(f"Error: {result['error']}")
    else:
        print(f"Trades:        {result['total_trades']}")
        print(f"Win rate:      {result['win_rate']*100:.1f}%")
        print(f"Gross P&L:     ${result['total_gross_pnl']:.2f}")
        print(f"Total fees:    ${result['total_fees']:.2f}")
        print(f"Total funding: ${result['total_funding']:.2f}")
        print(f"Net P&L:       ${result['total_net_pnl']:.2f}")
        print(f"Profit factor: {result['profit_factor']:.2f}")
        print(f"Sharpe ratio:  {result['sharpe_ratio']:.2f}")

After adding the function, run it:
cd /home/deploy/FlinkTrade && venv/bin/python app/backtester.py

Report the full output.
Key number to watch: total_net_pnl
If negative after costs: model needs improvement before v3
If positive: real edge confirmed — proceed to v3
```

**Expected output after this prompt:**
- backtest_ml_model() added to backtester.py
- First ever real P&L measurement of XGBoost after fees/slippage/funding
- Sharpe ratio and profit factor reported
- Decision point: positive net P&L = proceed to v3, negative = diagnose

---

## Prompt 7 — P3b: Feature Drift Monitor
*Run after Prompt 6 backtester is confirmed*
*New file: scripts/drift_monitor.py*

```
Create a new file scripts/drift_monitor.py that detects
when live feature distributions diverge from training.

Do NOT touch retrain.py, bot.py, or strategy files.

Create scripts/drift_monitor.py:

"""
Feature drift monitor for FlinkTrade.
Compares live feature distributions to training distributions.
Uses Population Stability Index (PSI) — threshold >0.2 = model likely degraded.
Run daily via cron or manually.
"""

import json
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime, timezone, timedelta
from app.fetcher import get_candles
from app.ml_model import engineer_features

PSI_WARNING_THRESHOLD = 0.1   # yellow alert
PSI_ALERT_THRESHOLD   = 0.2   # red alert — model likely degraded

def compute_psi(expected: np.ndarray, actual: np.ndarray, buckets: int = 10) -> float:
    """Population Stability Index. >0.1 = warning, >0.2 = model degraded."""
    breakpoints = np.percentile(expected, np.linspace(0, 100, buckets + 1))
    breakpoints[0]  = -np.inf
    breakpoints[-1] = np.inf
    expected_pcts = np.histogram(expected, bins=breakpoints)[0] / len(expected) + 1e-6
    actual_pcts   = np.histogram(actual,   bins=breakpoints)[0] / len(actual)   + 1e-6
    psi = np.sum((actual_pcts - expected_pcts) * np.log(actual_pcts / expected_pcts))
    return float(psi)

def run_drift_check():
    # Load training feature distributions from last retrain
    log_path = Path('data/retrain_log.json')
    if not log_path.exists():
        print("ERROR: data/retrain_log.json not found")
        return

    log = json.load(open(log_path))
    last_run = log[-1] if log else None
    if not last_run or 'feature_importances' not in last_run:
        print("ERROR: No feature importances in retrain log — run Prompt 2 first")
        return

    # Fetch recent live data (last 7 days)
    candles = get_candles('PI_XBTUSD', '5m', days=7)
    if candles is None:
        print("ERROR: Could not fetch live candles")
        return

    df_live = pd.DataFrame(candles)
    df_live = engineer_features(df_live)
    df_live = df_live.dropna()

    # Fetch training data (same period used in last retrain)
    from retrain import FETCH_DAYS, FEATURE_COLS
    candles_train = get_candles('PI_XBTUSD', '5m', days=FETCH_DAYS)
    df_train = pd.DataFrame(candles_train)
    df_train = engineer_features(df_train)
    df_train = df_train.dropna()

    # Compute PSI per feature
    results = []
    alerts = []
    for feat in FEATURE_COLS:
        if feat not in df_train.columns or feat not in df_live.columns:
            continue
        psi = compute_psi(
            df_train[feat].values,
            df_live[feat].values
        )
        status = 'OK'
        if psi > PSI_ALERT_THRESHOLD:
            status = 'ALERT'
            alerts.append(feat)
        elif psi > PSI_WARNING_THRESHOLD:
            status = 'WARNING'
        results.append({'feature': feat, 'psi': round(psi, 4), 'status': status})

    # Save drift log
    drift_entry = {
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'features_checked': len(results),
        'alerts': alerts,
        'results': results
    }

    drift_log_path = Path('data/drift_log.json')
    drift_log = json.load(open(drift_log_path)) if drift_log_path.exists() else []
    drift_log.append(drift_entry)
    json.dump(drift_log, open(drift_log_path, 'w'), indent=2)

    # Print summary
    print(f"\n[drift_monitor] {datetime.now(timezone.utc).isoformat()}")
    print(f"Features checked: {len(results)}")
    for r in sorted(results, key=lambda x: x['psi'], reverse=True):
        print(f"  {r['feature']:25s} PSI={r['psi']:.4f} {r['status']}")

    if alerts:
        print(f"\n⚠️  ALERT: {len(alerts)} features drifted above threshold {PSI_ALERT_THRESHOLD}")
        print(f"   Affected: {', '.join(alerts)}")
        print("   Consider retraining model")
    else:
        print(f"\n✅ All features stable (PSI < {PSI_ALERT_THRESHOLD})")

if __name__ == '__main__':
    run_drift_check()

After creating the file, add to crontab to run daily:
0 2 * * * cd /home/deploy/FlinkTrade && /home/deploy/FlinkTrade/venv/bin/python scripts/drift_monitor.py >> /home/deploy/FlinkTrade/logs/drift_monitor.log 2>&1

Then run it once immediately to verify:
venv/bin/python scripts/drift_monitor.py

Show me the full output.
```

**Expected output after this prompt:**
- scripts/drift_monitor.py created
- Cron job runs daily at 02:00 UTC
- PSI reported per feature
- data/drift_log.json created
- All features should show OK immediately after retraining

---

## Prompt 8 — P4: Add OI + Funding Features to Training
*Run only after data/oi_funding_history.csv has 90 days of data*
*Check: wc -l data/oi_funding_history.csv — needs ~26,000 rows*

```
Before changing anything, verify:
wc -l data/oi_funding_history.csv
head -3 data/oi_funding_history.csv

If row count is below 25,000 — STOP.
Come back when 90 days of data is collected.

If row count is ≥25,000 — proceed:

Read retrain.py fully. Find the feature engineering
section where technical indicators are computed.

CHANGE 1 — Load OI/funding history and merge with candles:
# Add after df is built from 5m candles:
import csv
from pathlib import Path

oi_path = Path('data/oi_funding_history.csv')
if oi_path.exists():
    df_oi = pd.read_csv(oi_path, parse_dates=['timestamp_utc'])
    df_oi = df_oi.rename(columns={'timestamp_utc': 'timestamp'})
    df_oi = df_oi.sort_values('timestamp')

    # Align to 5m candle index
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df = pd.merge_asof(
        df.sort_values('timestamp'),
        df_oi[['timestamp', 'open_interest', 'funding_rate']].sort_values('timestamp'),
        on='timestamp',
        direction='backward',
        tolerance=pd.Timedelta('10min')
    )
    print(f"[retrain] OI data merged: {df['open_interest'].notna().sum()} rows with OI")
else:
    print("[retrain] WARNING: OI history not found — skipping OI features")
    df['open_interest'] = np.nan
    df['funding_rate_oi'] = np.nan

CHANGE 2 — Compute OI features:
# Add after merge:
if df['open_interest'].notna().sum() > 100:
    df['oi_change_5m']        = df['open_interest'].diff(1)
    df['oi_change_1h']        = df['open_interest'].diff(12)
    df['oi_acceleration']     = df['oi_change_5m'].diff(1)
    df['oi_ratio']            = df['open_interest'] / df['open_interest'].rolling(12).mean()
    df['price_dir']           = np.sign(df['close'].diff(1))
    df['oi_dir']              = np.sign(df['oi_change_5m'])
    df['oi_price_divergence'] = df['price_dir'] * df['oi_dir']

    # Funding transformations
    df['funding_zscore_24h'] = (
        (df['current_funding_rate'] - df['current_funding_rate'].rolling(288).mean())
        / (df['current_funding_rate'].rolling(288).std() + 1e-9)
    )
    df['funding_zscore_7d'] = (
        (df['current_funding_rate'] - df['current_funding_rate'].rolling(2016).mean())
        / (df['current_funding_rate'].rolling(2016).std() + 1e-9)
    )
    df['funding_momentum']  = df['current_funding_rate'].diff(12)
    df['funding_extreme']   = (df['funding_zscore_24h'].abs() > 2).astype(int)

    oi_features = [
        'oi_change_5m', 'oi_change_1h', 'oi_acceleration',
        'oi_ratio', 'oi_price_divergence',
        'funding_zscore_24h', 'funding_zscore_7d',
        'funding_momentum', 'funding_extreme'
    ]
else:
    print("[retrain] WARNING: Insufficient OI data — skipping OI features")
    oi_features = []

CHANGE 3 — Add MTF features from existing regime cache:
# These are already computed in strategy_lab.py — fetch 1H/4H candles:
candles_4h = get_candles('PI_XBTUSD', '4h', days=FETCH_DAYS)
if candles_4h is not None and len(candles_4h) > 50:
    df_4h = pd.DataFrame(candles_4h)
    df_4h['timestamp'] = pd.to_datetime(df_4h['timestamp'], unit='ms')
    df_4h['rsi_4h']    = ta.rsi(df_4h['close'], length=14)
    df_4h['bb_upper']  = ta.bbands(df_4h['close'], length=20)['BBU_20_2.0']
    df_4h['bb_lower']  = ta.bbands(df_4h['close'], length=20)['BBL_20_2.0']
    df_4h['bb_pos_4h'] = (df_4h['close'] - df_4h['bb_lower']) / (df_4h['bb_upper'] - df_4h['bb_lower'])
    df_4h['atr_4h']    = ta.atr(df_4h['high'], df_4h['low'], df_4h['close'], length=14)
    df_4h['atr_ratio_4h'] = df_4h['atr_4h'] / df_4h['atr_4h'].rolling(20).mean()

    df = pd.merge_asof(
        df.sort_values('timestamp'),
        df_4h[['timestamp', 'rsi_4h', 'bb_pos_4h', 'atr_ratio_4h']].sort_values('timestamp'),
        on='timestamp',
        direction='backward'
    )
    mtf_features = ['rsi_4h', 'bb_pos_4h', 'atr_ratio_4h']
else:
    mtf_features = []

CHANGE 4 — Update FEATURE_COLS to include new features:
FEATURE_COLS = [
    # Existing (from Prompt 5)
    "rsi", "ema9_21_ratio", "ema21_50_ratio", "ema200_1h_ratio",
    "macd_hist_norm", "vol_ratio", "price_chg", "price_chg_3",
    "hour", "day_of_week", "current_funding_rate", "funding_rate_ma",
    # New OI features (only if data available)
] + oi_features + mtf_features

After all changes, run retrain.py and report:
1. Row count after OI merge
2. Whether OI features were included or skipped
3. New feature importances — do OI features rank high?
4. New accuracy vs Prompt 5 baseline
5. New net P&L from backtester (run backtester.py after retrain)

Gate: if OI features appear in top 5 importances AND net P&L improves → v3 is justified.
```

**Expected output after this prompt:**
- OI + funding features added to training pipeline
- MTF features from 4H candles added
- FEATURE_COLS expanded from 12 to ~21 features
- Feature importances show whether OI adds real signal
- Backtest net P&L compared to Prompt 6 baseline

---

## Summary — Run Order

| Prompt | Status | File | What it does | Gate |
|---|---|---|---|---|
| 0 | ✅ DONE June 13 | scripts/collect_oi_funding.py | Start OI collection | — |
| 1 | ✅ DONE June 13 | retrain.py line 51 | 90-day extension (achieved via NaN fixes) | — |
| 2 | ✅ DONE June 13 | retrain.py lines 249-286 | Walk-forward split + feature importance | — |
| 2.5 | ⏳ NEXT | retrain.py | Locked holdout partition | S8 ~500 trades + S27/S28 direction |
| 3 | ⏳ NEXT | Run retrain.py | Measure baseline after P2a changes | After P2.5 + P4 label fix |
| 4 | Pending | retrain.py lines 202-215 | Terminal return label (P2a) | Prompt 2.5 done |
| 5 | Pending | retrain.py lines 60-66, 163 | Feature overhaul + retrain (P2b) | Prompt 4 confirmed |
| 6 | Pending | app/backtester.py | ML-aware backtester with fees | Prompt 5 confirmed |
| 7 | Pending | scripts/drift_monitor.py | Feature drift monitoring | Prompt 6 confirmed |
| 8 | Sept 11 2026 | retrain.py | Add OI + funding + MTF features | ≥25,920 OI rows |

---

## Key Numbers to Track

| Metric | Current (June 13) | Target after v2 | How to measure |
|---|---|---|---|
| Training samples | 7,799 ✅ | ≥7,799 (already met) | Print in retrain.py |
| Walk-forward accuracy | 18.87% (honest baseline) | >55% after P2a | data/retrain_log.json |
| Label distribution | HOLD 84%, BUY 7%, SELL 9% | ~33% each after P2a | retrain_log.json label_dist |
| Top feature | day_of_week (0.097) 🚩 | Should be market structure feature | retrain_log.json feature_importances |
| Net P&L after costs | Unknown | Positive | app/backtester.py after Prompt 6 |
| PSI per feature | Not monitored | All <0.1 | data/drift_log.json after Prompt 7 |
| S8 paper trades | 219 | ~500 before P2a | Strategy Lab UI |
| OI rows collected | ~4 (June 13) | ≥25,920 (Sept 11) | wc -l data/oi_funding_history.csv |
| Profit factor | Unknown | >1.3 | app/backtester.py |

---

*File: FlinkTrade_V2_Prompts.md*
*Last updated: June 13 2026*
*Prompts 0, 1, 2 completed. Next: Prompt 2.5 after S8 reaches ~500 trades and S27/S28 show direction.*
*Line numbers in Prompts 4–8 are approximate — re-read retrain.py before running each prompt.*
