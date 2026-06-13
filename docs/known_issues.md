# FlinkTrade — Known Issues Log
*Last updated: June 13 2026*
*Legend: ✅ RESOLVED | 🔴 OPEN (critical) | 🟡 OPEN (planned/in progress)*

---

## RESOLVED ISSUES

### R1 — Sample Count Myth ✅ RESOLVED June 13 2026
**Was:** 1,436 clean samples documented everywhere as "too small for walk-forward"
**Reality:** 7,799 clean samples confirmed June 13 2026
**Root cause:** Old `retrain.py` filtered out HOLD-labelled rows during `create_labels()`. Current code keeps all labels. Two additional NaN-generating bugs (see R3 and R4) were also masking samples.
**Impact:** Walk-forward threshold (4,032 samples) now comfortably exceeded (7,799 >> 4,032).
**Files:** retrain.py — no label filtering code change needed; fixed by R3 and R4.

---

### R2 — Random Split Temporal Leakage ✅ RESOLVED June 13 2026
**Was:** `train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)` — random shuffle allowed future candles into training set, artificially inflating accuracy.
**Fix:** Temporal 75/25 split deployed June 13 2026:
- Train: rows 0–5,849
- Test: rows 5,850–7,799
**Old (fake) accuracy:** 84.68%
**New (honest) accuracy:** 18.87% — failed 55% minimum threshold, model NOT saved. Old leaky model still live on S8.
**Decision:** New honest model will replace old model only after P2a (label + feature overhaul) brings accuracy above 55%.
**Files:** retrain.py lines 249–256

---

### R3 — Chunk Boundary NaN Gaps ✅ RESOLVED June 13 2026
**Was:** `t = t_end` at end of chunk fetch loop left ~85-minute gaps between 7-day chunks. These gaps produced NaN rows in EMA/MACD rolling calculations.
**Fix:** `t = t_end - 300` on intermediate chunks (overlap by one 5-minute candle between chunks). Final chunk unaffected.
**Impact:** NaN rows from gaps dropped from 724 to ~199. Clean sample count improved significantly.
**Files:** retrain.py — chunk fetch loop

---

### R4 — vol_ratio Zero Division ✅ RESOLVED June 13 2026
**Was:** `df["vol_ratio"] = df["volume"] / df["vol_ma"]` — when vol_ma was 0 (zero-volume windows at market open), produced 583 scattered NaN rows across training set.
**Fix:** `(df["volume"] / df["vol_ma"].replace(0, np.nan)).fillna(1.0)` — neutral 1.0 ratio for zero-volume windows.
**Impact:** 7,273 → 7,799 clean samples (+526 rows recovered).
**Files:** retrain.py `engineer_features()`

---

### R5 — Position Sizing 20× Leverage Bug ✅ RESOLVED June 13 2026
**Was:** 0.1% minimum SL floor (hardcoded in `_open_position()`) created $19,000 notional on a $910 balance = 20× leverage = ~$55 in round-trip costs per trade. This was systematically destroying strategy balances.
**Fix:** `MAX_NOTIONAL` dict added to strategy_lab.py, capping position size per strategy:
- S6/S18: 1× ($1,000) — multi-position grid strategies
- S1/S2/S4/S9/S12/S20: 2× ($2,000)
- All ML + trend strategies (S8, S21–S28): 3× ($3,000)

**Impact:** S8 costs dropped from ~$55/trade to ~$8.70/trade.
**Files:** app/strategy_lab.py — `MAX_NOTIONAL` dict + `_open_position()`

---

## OPEN ISSUES

### O1 — 84% HOLD Class Imbalance 🔴 OPEN — fix in P2a
**Severity: HIGH**
**Discovered:** June 13 2026 after honest retrain
**What is happening:** Label "first event wins ±0.5% in 6 candles" produces 84% HOLD because BTC rarely moves 0.5% in 30 minutes under normal conditions. XGBoost learns to predict HOLD most of the time — appears accurate but is useless for trading.

**Label distribution (June 13 honest retrain):**
| Label | Count | % |
|-------|-------|---|
| HOLD | 6,534 | 83.8% |
| SELL | 700 | 9.0% |
| BUY | 537 | 6.9% |

**Fix — P2a terminal return label:**
```python
# Replace "first event wins" loop in retrain.py create_labels():
future_return = (close[t + LABEL_HORIZON] - close[t]) / close[t]
if future_return >= LABEL_THRESHOLD:
    label = "BUY"
elif future_return <= -LABEL_THRESHOLD:
    label = "SELL"
else:
    label = "HOLD"
```
**Expected result:** HOLD drops from 84% to ~33%, BUY/SELL each ~33%.
**Gate:** Do not fix until S8 reaches ~500 trades AND S27/S28 show direction (est. 3 weeks).
**Files:** retrain.py `create_labels()` lines 202–215

---

### O2 — Model Learning Calendar Not Market Structure 🔴 OPEN — fix in P2a
**Severity: HIGH**
**Discovered:** June 13 2026 after honest retrain
**What is happening:** Feature importances after walk-forward retrain:

| Feature | Importance | Status |
|---------|-----------|--------|
| ema21 | 0.108 | Raw non-stationary — overfits to BTC price level |
| ema9 | 0.108 | Raw non-stationary — overfits to BTC price level |
| ema50 | 0.104 | Raw non-stationary — overfits to BTC price level |
| day_of_week | 0.097 | 🚩 RED FLAG — learned spurious calendar patterns |
| hour | 0.090 | 🚩 RED FLAG — learned spurious time-of-day patterns |
| ema200 | 0.086 | 5m proxy — wrong timeframe (1,000min vs 12,000min) |
| current_funding_rate | 0.000 | Useless — funding rate near 0 constantly |
| funding_rate_ma | 0.000 | Useless — rolling mean of ~0 is ~0 |

`day_of_week` (0.097) and `hour` (0.090) ranking above real indicators means the model learned calendar correlations in training data, not market structure. Will not generalise.

**Fix — replace in P2a feature overhaul:**
- REMOVE (9): `ema9, ema21, ema50, ema200, macd, macd_sig, macd_hist, current_funding_rate, funding_rate_ma`
- ADD (9): `ema20_dist, ema50_dist, ema200_1h_dist, macd_hist_norm, return_1h, atr_ratio, realized_vol, vol_spike, daily_high_dist`
- KEEP (6): `rsi, vol_ratio, price_chg, price_chg_3, hour, day_of_week`

Note: keep `hour` and `day_of_week` for now — they may reflect genuine session liquidity patterns (Asia/EU/US open). Revisit after P2a retrain.
**Files:** retrain.py `FEATURE_COLS` + `engineer_features()`

---

### O3 — 5m Timeframe Structurally Unprofitable 🟡 BEING TESTED via S27/S28
**Severity: HIGH**
**Source:** Gemini review June 13 2026
**What is happening:**
- Average alpha on 5m BTC: 5–10 basis points
- Round-trip cost: ~30 basis points (fee 15bp + slippage 10bp + spread 4bp)
- Cost is 3–6× expected alpha — mathematically impossible to profit regardless of model quality

**Status:** S27 (ML ≥58% on 1H candles) and S28 (ML ≥58% on 4H candles) deployed June 13 2026. Results expected in 3 weeks.
**Decision rule:** If S27/S28 show positive P&L while S8 (5m) remains negative → pivot v2 ML training to 1H/4H candles.
**Files:** app/strategy_lab.py S27/S28 signal functions

---

### O4 — Research Overfitting / Multiple Hypothesis Bias 🟡 PLANNED — fix in P2.5
**Severity: MEDIUM**
**Source:** ChatGPT review June 13 2026
**What is happening:** 28 strategies + ongoing parameter tweaks + iterative model changes = testing many hypotheses against the same data. When you test 100 things on the same dataset, some look profitable by pure chance (multiple comparison problem).
**Fix — Prompt 2.5 locked holdout partition:**
- Reserve last 20% of available data as untouchable holdout (est. Nov–Dec 2026)
- Never include in training or validation during development
- Evaluate against holdout ONCE ONLY — when v2 is complete
- Prevents false confidence from over-tuning to known data

**Files:** retrain.py — add holdout split before any training

---

### O5 — Backtester Does Not Test XGBoost 🟡 PLANNED — fix in P3a
**Severity: HIGH**
**File:** app/backtester.py (211 lines)
**What is happening:** Backtester tests rules engine signals only. XGBoost model (data/ml_model.pkl) is never loaded. No fees, slippage, or funding simulated. True ML model profitability is unknown.
**Fix:** P3a — add `backtest_ml_model()` to app/backtester.py with realistic cost simulation.
**Gate:** After P2a label + feature overhaul confirmed.
**Files:** app/backtester.py — see docs/v2_prompts.md Prompt 6

---

### O6 — OI Data Historical Gap 🟡 COLLECTING — ready September 11 2026
**Severity: HIGH**
**What is happening:** No historical OI data exists. Kraken API returns live OI only. Training on OI features requires 90 days of 5m history.
**Status:** Collection started June 13 2026 via `scripts/collect_oi_funding.py` cron (`*/5 * * * *`).
- Fields: timestamp_utc, open_interest, funding_rate, mark_price, last_price
- Check: `wc -l data/oi_funding_history.csv`
- Ready: September 11 2026 (25,920 rows minimum)

**Gate for Prompt 8:** ≥25,920 rows in data/oi_funding_history.csv
**Files:** scripts/collect_oi_funding.py, data/oi_funding_history.csv

---

### O7 — EMA200 on 5m Is Wrong Proxy 🟡 PLANNED — fix in P2a feature overhaul
**Severity: HIGH**
**File:** retrain.py line 163
**What is happening:**
- `ta.ema(close_5m, length=200)` = 200 × 5min = 1,000min = 16.7 hours lookback
- True 1H EMA200 = 200 × 60min = 12,000min = 8.3 days lookback
- 5m EMA200 flips multiple times per day — measures intraday noise, not trend
- Feature importance (0.086) wasted on wrong proxy

**Fix:** Fetch 1H candles separately, compute real EMA200, align to 5m index via `merge_asof` (backward, no lookahead), add as ratio:
```python
df['ema200_1h_dist'] = (df['close'] - df['ema200_1h']) / df['ema200_1h']
```
**Files:** retrain.py `engineer_features()`

---

*File: docs/known_issues.md*
*Last updated: June 13 2026*
