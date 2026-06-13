# FlinkTrade v2 — Exact Claude Code Prompts
*Ready to paste — each prompt has exact file, line numbers, and expected output*
*Updated June 13 2026 — all line numbers confirmed by Claude Code audit*

---

# PREREQUISITES CHECKLIST — before running any prompt
- [x] OI collection running (data/oi_funding_history.csv) ✅ June 13 2026
- [x] Walk-forward split fixed in retrain.py ✅ June 13 2026
- [x] Feature importance logging added ✅ June 13 2026
- [x] Honest baseline measured: 18.87% walk-forward accuracy ✅ June 13 2026
- [ ] S8 reaches ~500 paper trades (currently 219 — est. 2 more weeks)
- [ ] S27/S28 show 3-week comparison data (timeframe decision)
- [ ] A/B deployment done

---

# COMPLETED PROMPTS

## ✅ Prompt 0 — OI + Funding Collection
DONE June 13 2026
File: scripts/collect_oi_funding.py
Cron: */5 * * * * on server
Output: data/oi_funding_history.csv
Collecting: timestamp_utc, open_interest, funding_rate, mark_price, last_price
Ready for training: September 11 2026 (90 days minimum)
Check: wc -l data/oi_funding_history.csv — needs ≥25,920 rows

## ✅ Prompt 0.5 — Data Diagnostic
DONE June 13 2026 — RESOLVED
Finding: 1,436 sample myth was wrong. Actual: 7,799 clean samples.
Root cause of myth: old retrain.py filtered HOLD labels. Current code keeps all labels.
Walk-forward threshold (4,032) already crossed — no need to extend to 90 days urgently.

## ✅ Prompt 1 — Walk-Forward Split + Feature Importance
DONE June 13 2026
File: retrain.py lines 254-256
Removed: train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
Added: temporal 75/25 split
Added: feature importance logging after model.fit()
Added to retrain_log.json: split_type, n_train, n_test, feature_importances, label_dist
Result: honest baseline 18.87% (was fake 84.68%)

## ✅ Prompt 9 — Realistic Trading Costs
DONE June 13 2026
File: app/strategy_lab.py _close_position()
Added: TAKER_FEE_RATE=0.00075, SLIPPAGE_RATE=0.0005, SPREAD_RATE=0.0002
Added: get_funding_rate() in app/fetcher.py
Added: cost_breakdown per trade (fee_cost, slip_cost, spread_cost, funding_cost, total_cost)
Added: cost breakdown modal in strategy_detail.html
Added: cost_summary in API response
Result: S8 costs $8.70/trade (was $55 due to leverage bug)

---

# PENDING PROMPTS — DO NOT RUN UNTIL PREREQUISITES MET

## Prompt 2.5 — Locked Holdout Partition
*Run BEFORE any retraining — prevents research overfitting*
*ChatGPT critical finding: 20 strategies + dozens of tweaks = multiple hypothesis bias*

```
Before any P2a retraining, add a locked holdout
partition to retrain.py.

Read retrain.py fully before changing anything.

WHAT THIS DOES:
Reserves the last 20% of available data permanently.
This data is NEVER used for training or validation
during development. It is only evaluated ONCE —
when v2 is considered complete.

This prevents research overfitting: finding combinations
that look profitable purely by chance after testing
many variations against the same data.

CHANGE — Add to train_and_save() after data is fetched:
# Calculate holdout boundary
total_rows = len(df_clean)
holdout_start = int(total_rows * 0.80)
holdout_end = total_rows

# Save holdout info to log — never train on this
holdout_info = {
    'holdout_start_idx': holdout_start,
    'holdout_start_date': str(df_clean.index[holdout_start]),
    'holdout_end_date': str(df_clean.index[-1]),
    'holdout_rows': holdout_end - holdout_start,
    'WARNING': 'DO NOT EVALUATE UNTIL V2 COMPLETE'
}

# Train only on first 80%
df_train_val = df_clean.iloc[:holdout_start]

# Then apply temporal 75/25 split to the 80%:
split_idx = int(len(df_train_val) * 0.75)
X_train = X.iloc[:split_idx]
X_test  = X.iloc[split_idx:holdout_start]
y_train = y.iloc[:split_idx]
y_test  = y.iloc[split_idx:holdout_start]

# Save holdout_info to retrain_log.json alongside metrics

Do NOT evaluate against holdout yet.
Do NOT change any other logic.
Show me the change before pushing.
```

**Expected output:**
- Training now uses first 60% of data
- Validation uses next 20%
- Last 20% locked — never touched until final v2 evaluation
- holdout_info saved to retrain_log.json for reference

---

## Prompt 2a — Terminal Return Label + 19 New Features
*Run after S8 hits 500 trades AND S27/S28 show 3-week comparison*
*This is the most important single change in the entire v2 roadmap*

```
Read retrain.py fully before changing anything.
Confirm these exact lines first:
- Lines 202-215: "first event wins" label loop
- Line 56: LABEL_THRESHOLD = 0.005
- Line 57: LABEL_HORIZON = 6
- Lines 60-66: FEATURE_COLS list
- Line 163: df["ema200"] = ta.ema(df["close"], length=200)

CHANGE 1 — Fix label (lines 202-215):
REMOVE the "first event wins" loop entirely:
for i in range(len(closes)):
    label = "HOLD"
    current = closes[i]
    for j in range(1, LABEL_HORIZON + 1):
        ...

REPLACE with terminal return:
for i in range(len(closes)):
    if i + LABEL_HORIZON >= len(closes):
        labels.append("HOLD")
        continue
    future_return = (closes[i + LABEL_HORIZON] - closes[i]) / closes[i]
    if future_return >= LABEL_THRESHOLD:
        labels.append("BUY")
    elif future_return <= -LABEL_THRESHOLD:
        labels.append("SELL")
    else:
        labels.append("HOLD")

Print label distribution after change:
from collections import Counter
dist = Counter(labels)
print(f"BUY: {dist['BUY']} ({dist['BUY']/len(labels)*100:.1f}%)")
print(f"SELL: {dist['SELL']} ({dist['SELL']/len(labels)*100:.1f}%)")
print(f"HOLD: {dist['HOLD']} ({dist['HOLD']/len(labels)*100:.1f}%)")
Expected: HOLD drops from 84% to ~33%

CHANGE 2 — Fetch 1H and daily candles for new features:
After fetching 5m candles, also fetch:
candles_1h = get_candles('PI_XBTUSD', '1h', days=FETCH_DAYS)
candles_1d = get_candles('PI_XBTUSD', '1d', days=FETCH_DAYS)

Convert timestamps and align to 5m index using merge_asof
(direction='backward' — no lookahead bias)

CHANGE 3 — Add 13 new features after existing indicator code:

# TREND — EMA distances (scale invariant)
df['ema20']      = ta.ema(df['close'], length=20)
df['ema20_dist'] = (df['close'] - df['ema20']) / df['ema20']
df['ema50_dist'] = (df['close'] - df['ema50']) / df['ema50']

# 1H EMA200 (real trend — not 5m proxy)
df_1h['ema200_1h'] = ta.ema(df_1h['close'], length=200)
df = pd.merge_asof(df, df_1h[['timestamp','ema200_1h']], on='timestamp', direction='backward')
df['ema200_1h_dist'] = (df['close'] - df['ema200_1h']) / df['ema200_1h']

# MOMENTUM
df['macd_hist_norm'] = df['macd_hist'] / df['close']
df['return_1h']      = df['close'].pct_change(12)
df['return_1m']      = df['close'].pct_change(1)

# VOLATILITY
df['atr_ratio']    = ta.atr(df['high'], df['low'], df['close'], length=14) / df['close']
df['realized_vol'] = df['close'].pct_change().rolling(20).std()

# VOLUME
# vol_ratio already exists — keep
df['vol_spike'] = (df['volume'] > df['vol_ma'] * 3).astype(int)

# MARKET STRUCTURE — from daily candles
df = pd.merge_asof(df, df_1d[['timestamp','high','low']].rename(
    columns={'high':'daily_high','low':'daily_low'}), on='timestamp', direction='backward')
df['daily_high_dist'] = (df['daily_high'] - df['close']) / df['close']
df['daily_low_dist']  = (df['close'] - df['daily_low']) / df['close']
# Breakout: close above previous day high
df['prev_daily_high'] = df['daily_high'].shift(288)  # 288 x 5m = 1 day
df['breakout_flag']   = (df['close'] > df['prev_daily_high']).astype(int)

# BOLLINGER BAND POSITION
bb = ta.bbands(df['close'], length=20)
df['bb_upper']    = bb['BBU_20_2.0']
df['bb_lower']    = bb['BBL_20_2.0']
df['bb_position'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])

# ADX TREND STRENGTH (already in regime cache — zero extra API calls)
adx_df = ta.adx(df['high'], df['low'], df['close'], length=14)
df['adx_norm'] = adx_df['ADX_14'] / 100

# SESSION FLAG
df['session'] = pd.cut(
    df['hour'], bins=[0,8,16,24],
    labels=[0,1,2], include_lowest=True
).astype(int)

CHANGE 4 — Update FEATURE_COLS (lines 60-66):
REMOVE: ema9, ema21, ema50, ema200, macd, macd_sig,
        macd_hist, current_funding_rate, funding_rate_ma

REPLACE with:
FEATURE_COLS = [
    # Trend
    'ema20_dist', 'ema50_dist', 'ema200_1h_dist',
    # Momentum
    'rsi', 'macd_hist_norm', 'return_1h', 'return_1m',
    # Volatility
    'atr_ratio', 'realized_vol',
    # Volume
    'vol_ratio', 'vol_spike',
    # Market structure
    'daily_high_dist', 'daily_low_dist', 'breakout_flag', 'bb_position',
    # Trend strength
    'adx_norm',
    # Time
    'hour', 'day_of_week', 'session',
]
# Total: 19 features

CHANGE 5 — Add metrics to retrain_log.json:
After model evaluation, add to metrics dict:
wins = (y_pred == y_test).sum()
losses = (y_pred != y_test).sum()
prediction_accuracy_ratio = round(
    float(wins/losses) if losses > 0 else float('inf'), 3
)
# Add to metrics:
"prediction_accuracy_ratio": prediction_accuracy_ratio,
"label_distribution_train": {
    "BUY": int((y_train=='BUY').sum()),
    "SELL": int((y_train=='SELL').sum()),
    "HOLD": int((y_train=='HOLD').sum())
}

DO NOT run retrain yet.
Show me all changes before pushing.
Confirm daily candle fetch is feasible without
hitting Kraken API rate limits.
```

**Expected output after this prompt:**
- Label distribution: HOLD ~33%, BUY ~33%, SELL ~33% (from 84%/9%/7%)
- 19 features replacing 15
- EMA distances instead of raw values
- Daily high/low/breakout structure features
- BB position and ADX added
- Session flag instead of just hour

**Then run retrain:**
```
Run retrain now:
cd /home/deploy/FlinkTrade && venv/bin/python retrain.py

Report:
1. New label distribution (expect ~33% each)
2. New walk-forward accuracy vs 18.87% baseline
3. Top 10 feature importances
4. Whether calendar features (day_of_week, hour) still rank high
5. Whether market structure features rank in top 5
6. Whether model passes 55% threshold and gets saved
```

**Decision after retrain:**
```
Accuracy < 50%    → diagnose before continuing
Accuracy 50-55%   → add OI features (P4), retest
Accuracy > 55%    + net P&L positive → proceed P3a
                  + net P&L negative → pivot to 1H timeframe
```

---

## Prompt 3a — ML-Aware Backtester
*Run after P2a retrain passes 55% threshold*

```
Read app/backtester.py fully before changing.
Confirm it tests rules engine only and never
loads data/ml_model.pkl.

Add backtest_ml_model() function to backtester.py.
Do NOT change any existing functions.

def backtest_ml_model(
    model_path='data/ml_model.pkl',
    days=90,
    confidence_threshold=0.58,
    fee_rate=0.00075,
    slippage_rate=0.0005,
    funding_interval_h=4
):
    import joblib
    model = joblib.load(model_path)
    # fetch candles, engineer features
    # generate signals with confidence filter
    # simulate trades with fees + slippage + funding
    # return: total_trades, win_rate, total_net_pnl,
    #         profit_factor, sharpe_ratio, avg_win,
    #         avg_loss, total_fees, total_funding

Also add CLI runner:
if __name__ == '__main__':
    result = backtest_ml_model()
    print(f"Net P&L: ${result['total_net_pnl']:.2f}")
    print(f"Profit factor: {result['profit_factor']:.2f}")
    print(f"Sharpe: {result['sharpe_ratio']:.2f}")

After adding, run:
venv/bin/python app/backtester.py

Key number: total_net_pnl
Positive = real edge confirmed
Negative = costs still winning, investigate
```

---

## Prompt 3b — SQLite Trade Journal
*Run after P3a backtester is confirmed*

```
Replace state.json trade history with SQLite.

Create data/trades.db with schema:
CREATE TABLE trades (
    id INTEGER PRIMARY KEY,
    strategy_id INTEGER,
    symbol TEXT,
    side TEXT,
    entry_price REAL,
    exit_price REAL,
    quantity REAL,
    notional REAL,
    entry_time TEXT,
    exit_time TEXT,
    close_reason TEXT,
    gross_pnl REAL,
    fee_cost REAL,
    slip_cost REAL,
    spread_cost REAL,
    funding_cost REAL,
    total_cost REAL,
    net_pnl REAL,
    confidence REAL,
    model_version TEXT
);

Migrate existing trades from state.json to SQLite.
Keep state.json for open positions only.
Update get_strategy_detail() to read from SQLite.
This becomes the training dataset for v2 meta model.
```

---

## Prompt 3c — Feature Drift Monitor
*Run after P3b SQLite is done*

```
Create scripts/drift_monitor.py

Purpose: detect when live feature distributions
diverge from training distributions.
Uses Population Stability Index (PSI).
Alert threshold: PSI > 0.2 = model likely degraded.

Run daily at 02:00 UTC via cron.
Log to data/drift_log.json.
Send Resend email alert when PSI > 0.2.

def compute_psi(expected, actual, buckets=10):
    breakpoints = np.percentile(expected, np.linspace(0, 100, buckets+1))
    expected_pcts = np.histogram(expected, bins=breakpoints)[0] / len(expected) + 1e-6
    actual_pcts = np.histogram(actual, bins=breakpoints)[0] / len(actual) + 1e-6
    return np.sum((actual_pcts - expected_pcts) * np.log(actual_pcts / expected_pcts))

Check all 19 FEATURE_COLS per run.
Save per-feature PSI to drift_log.json.
```

---

## Prompt 4 — OI + Funding Features
*Run after September 2026 when OI data ≥25,920 rows*

```
Before starting, verify:
wc -l data/oi_funding_history.csv
Must show ≥25,920 rows. If not — STOP.

Load OI history and merge with 5m candles:
df_oi = pd.read_csv('data/oi_funding_history.csv',
                     parse_dates=['timestamp_utc'])
df = pd.merge_asof(df, df_oi, left_on='timestamp',
                   right_on='timestamp_utc', direction='backward',
                   tolerance=pd.Timedelta('10min'))

Add OI features:
df['oi_change_5m']       = df['open_interest'].diff(1)
df['oi_change_1h']       = df['open_interest'].diff(12)
df['oi_acceleration']    = df['oi_change_5m'].diff(1)
df['oi_price_divergence'] = np.sign(df['close'].diff(1)) * np.sign(df['oi_change_5m'])

Add funding features:
df['funding_zscore_24h'] = (
    (df['funding_rate'] - df['funding_rate'].rolling(288).mean())
    / (df['funding_rate'].rolling(288).std() + 1e-9)
)
df['funding_zscore_7d'] = (
    (df['funding_rate'] - df['funding_rate'].rolling(2016).mean())
    / (df['funding_rate'].rolling(2016).std() + 1e-9)
)
df['funding_momentum'] = df['funding_rate'].diff(12)
df['funding_extreme']  = (df['funding_zscore_24h'].abs() > 2).astype(int)

Add to FEATURE_COLS (extends 19 → 27 features):
'oi_change_5m', 'oi_change_1h', 'oi_acceleration', 'oi_price_divergence',
'funding_zscore_24h', 'funding_zscore_7d', 'funding_momentum', 'funding_extreme'

Run retrain and compare:
- Do OI features appear in top 5 importances?
- Does accuracy improve vs P2a baseline?
- Does net P&L improve in backtester?
```

---

# SUMMARY TABLE

| Prompt | Status | File | When | Expected outcome |
|---|---|---|---|---|
| 0 OI collection | ✅ DONE | scripts/collect_oi_funding.py | June 13 | Collecting every 5min |
| 0.5 Data diagnostic | ✅ DONE | retrain.py | June 13 | 7,799 samples confirmed |
| 1 Walk-forward split | ✅ DONE | retrain.py lines 254-256 | June 13 | 18.87% honest baseline |
| 9 Realistic costs | ✅ DONE | strategy_lab.py | June 13 | $8.70/trade (was $55) |
| 2.5 Locked holdout | ⏳ NEXT | retrain.py | Before retraining | Research overfitting protection |
| 2a Label + 19 features | ⏳ PENDING | retrain.py | After 500 S8 trades | HOLD 84%→33%, better signal |
| 3a ML backtester | ⏳ PENDING | app/backtester.py | After P2a passes 55% | Real XGBoost P&L known |
| 3b SQLite journal | ⏳ PENDING | data/trades.db | After P3a | Proper trade database |
| 3c Drift monitor | ⏳ PENDING | scripts/drift_monitor.py | After P3b | Model degradation alerts |
| 4 OI features | ⏳ PENDING | retrain.py | September 2026 | Highest alpha new signal |

---

# KEY NUMBERS TO TRACK

| Metric | Current | Target after P2a | How to measure |
|---|---|---|---|
| S8 paper trades | 219 | 500 (gate) | Strategy Lab UI |
| Walk-forward accuracy | 18.87% | >55% | retrain_log.json |
| Label HOLD % | 84% | ~33% | retrain output |
| Net P&L after costs | Unknown | Positive | backtester P3a |
| Profit factor | Unknown | >1.3 | backtester P3a |
| OI data rows | ~350+ | ≥25,920 | wc -l oi_funding_history.csv |
| S27 1H net P&L | 0 trades | Compare vs S8 | Strategy Lab in 3 weeks |

---

*File: FlinkTrade_V2_Prompts.md*
*Last updated: June 13 2026*
*Version: 3.0 — complete overhaul with all session findings*
*All line numbers confirmed by Claude Code codebase audit*
