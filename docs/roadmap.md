# FlinkTrade Development Roadmap v5.0
*Verified by: Claude Code (codebase audit) + Claude/Anthropic + ChatGPT + Gemini 2.5 Thinking*
*Version 5.0 — Updated June 13 2026 with all session findings*

---

# PART 1 — CURRENT STATE (v1)

## Server
- Hetzner 167.233.85.154, user: deploy, path: /home/deploy/FlinkTrade
- Stack: Python Flask + Gunicorn + Nginx + Cloudflare + Fail2ban + systemd
- GitHub: github.com/nhcp/FlinkTrade (private)
- URL: flinktrade.com/strategy-lab
- Memory: 25% of 37GB used — plenty of headroom
- Bot: bot.py via flinktrade-bot.service, ticks every 30 seconds

## Cron jobs on server
- Every Sunday 01:00 UTC: retrain.py
- Every 1st month 00:01 UTC: billing_cron.py
- Every day 08:00 UTC: check_payments.py
- Every day 03:00 UTC: deploy/backup_db.py
- Every 5 minutes: scripts/collect_oi_funding.py ← STARTED JUNE 13 2026

## 28 paper strategies — $1,000 each
*Note: S8 P&L updated to current as of June 13 2026*

| # | Name | Coins | Trades | Win% | P&L | Status | Notes |
|---|---|---|---|---|---|---|---|
| 1 | Conservative ML+Rules | BTC | 0 | — | $0 | Active | Fixed Jun 2026 — time gate removed |
| 2 | Multi-Coin Conservative | BTC/ETH/SOL | 0 | — | $0 | Paused | ETH/SOL dead — Version A BTC only |
| 3 | EMA Trend Following | BTC | 0 | — | $0 | Paused | No signal |
| 4 | Mean Reversion | BTC | 29 | 62.1% | -$123.26 | Active | SL 1.5×ATR, TP 3×ATR fixed |
| 5 | Momentum Scalping | BTC | 0 | — | $0 | Active | No signal |
| 6 | Grid Trading | BTC | 11 | 81.8% | +$0.34 | Active | 20 levels $25/level, pauses ADX>25 |
| 7 | Momentum Only | BTC/ETH/SOL | 6 | 50% | -$47.73 | Active | 1H EMA filter added |
| 8 | ML Only ★ | BTC | 219 | 51.6% | -$663.00 | Active/Drawdown | XGBoost ≥58% — leaky model running |
| 9 | Sentiment Contrarian | BTC/ETH/SOL | 100 | 53% | -$9.24 | Active | F&G+MACD, 4H RSI filter |
| 10 | Aggressive Multi-Coin | BTC/ETH/SOL | 3 | 66.7% | -$3.13 | Active | 50% size when ATR ratio >2 |
| 11 | SuperTrend + EMA | BTC | 13 | 30.8% | -$82.39 | Active | 1H SuperTrend filter |
| 12 | Bollinger Bands + RSI | BTC | 7 | 14.3% | -$154.39 | Active | Was paused — now active |
| 13 | VWAP Crossover ★ | BTC | 2 | 50% | +$32.02 | Active | Leading strategy |
| 14 | Random Forest ML | BTC | 74 | 58.1% | -$148.99 | Active/Drawdown | R:R problem |
| 15 | Ensemble ML | BTC | 51 | 56.9% | -$151.20 | Active/Drawdown | 62% avg confidence floor |
| 16 | Gradient Boosting ML | BTC | 67 | 55.2% | -$118.09 | Active/Drawdown | Miscalibrated |
| 17 | WaveTrend Oscillator | BTC/ETH/SOL | 0 | — | $0 | Active | No signal |
| 18 | DCA Bot | BTC | 0 | — | $0 | Active | 11 open positions |
| 19 | Volatility Breakout | BTC/ETH/SOL | 6 | 33.3% | -$47.95 | Active | 1H ATR expansion filter |
| 20 | Stat Arb BTC/ETH | BTC/ETH | 14 | 50% | +$12.05 | Active | Correlation gate ≥0.7 |
| 21 | ML Only 62% | BTC | 2 | 0% | -$21.70 | Active | Testing 62% threshold |
| 22 | ML Only 65% | BTC | 2 | 0% | -$18.93 | Active | Testing 65% threshold |
| 23 | ML Only 70% | BTC | 0 | — | $0 | Active | Testing 70% threshold |
| 24 | ML Only 58% 1x | BTC | 2 | 0% | -$7.24 | Active | Testing 1× sizing |
| 25 | ML Only 62% 1x | BTC | 2 | 0% | -$7.19 | Active | Testing 62% + 1× |
| 26 | ML Only 65% 1x | BTC | 2 | 0% | -$6.26 | Active | Testing 65% + 1× |
| 27 | ML Only 1H | BTC | 0 | — | $0 | Active | Testing 1H timeframe |
| 28 | ML Only 4H | BTC | 0 | — | $0 | Active | Testing 4H timeframe |

## What S21-S28 are testing (results in 3 weeks)
| Question | Strategies | Answer comes from |
|---|---|---|
| Does higher confidence fix S8? | S21(62%) S22(65%) S23(70%) vs S8(58%) | Better net P&L despite fewer trades? |
| Does lower leverage help? | S24(1×) S25(62%+1×) S26(65%+1×) vs S8(3×) | Cost $2.90 vs $8.70 — which wins? |
| Does 1H/4H timeframe fix fees? | S27(1H) S28(4H) vs S8(5m) | Gemini's structural argument confirmed? |

## Risk management — live settings
- Hard stop: $40 per position (4% of $1,000) — HARD_STOP_AMOUNT in strategy_lab.py
- Drawdown protection: $200 per strategy (20%) — DRAWDOWN_PROTECTION_THRESHOLD
- Volatile pause: 4h after 3% BTC move in 15min — toggle OFF during testing
- Circuit breaker: REMOVED — conflicts with data collection philosophy
- Position caps (MAX_NOTIONAL): S6/S18=1× S1/S2/S4/S9/S12/S20=2× All ML/trend=3×

## Real trading costs — live from June 13 2026
- Kraken taker fee: 0.075% per side
- Slippage: 0.05% per side (30s tick lag)
- Spread: 0.02% per side (PI_XBTUSD typical)
- Funding: wall-clock hours ÷ 4 × rate × notional
- Total round trip: ~0.30%
- At $3,000 notional (S8): ~$8.70 per trade
- At $1,000 notional (S24-S26): ~$2.90 per trade
- Historical trades (before June 13): gross P&L only — no cost deduction
- Strategy detail page: click Total Costs cell → popup breakdown

---

# PART 2 — ML PIPELINE (CURRENT STATE)

## Three model files
| File | Algorithm | Strategy | Accuracy | Reality |
|---|---|---|---|---|
| data/ml_model.pkl | XGBoost | S8 ML Only | 84.68% → 18.87% honest | LEAKY model still serving S8 |
| data/rf_model.pkl | RandomForest | S14 | Unknown | Unknown |
| data/gb_model.pkl | GradientBoosting | S16 | Unknown | Unknown |

## Training pipeline — exact state after June 13 2026 fixes
- File: retrain.py
- Lookback: 28 days (FETCH_DAYS = 28, line 51)
- Raw candles: ~8,000 per run
- Clean samples: 7,799 (NOT 1,436 — that was a stale myth)
- Split: TEMPORAL 75/25 — fixed June 13 2026
  Train: rows 0-5,849 | Test: rows 5,850-7,799
- Walk-forward threshold (4,032): NOW CROSSED ✅
- Label: "first event wins ±0.5% in 6 candles" — STILL BROKEN (fix in P2a)
- Honest walk-forward accuracy: 18.87% (first real measurement)
- Old leaky model (84.68%): still in data/ml_model.pkl, still serving S8
- New 18.87% model: NOT saved — failed 55% minimum threshold
- Retraining: cron every Sunday 01:00 UTC

## Current 15 features — problems identified
| Feature | Status | Problem | Fix in |
|---|---|---|---|
| rsi | Keep | OK | — |
| ema9 | REMOVE | Raw non-stationary value | P2a |
| ema21 | REMOVE | Raw non-stationary value | P2a |
| ema50 | REMOVE | Raw non-stationary value | P2a |
| ema200 | REMOVE | 5m proxy = 1,000min ≠ 1H = 12,000min | P2a |
| macd | REMOVE | Raw non-stationary | P2a |
| macd_sig | REMOVE | Raw non-stationary | P2a |
| macd_hist | REMOVE | Raw non-stationary | P2a |
| vol_ratio | Keep | OK — already ratio | — |
| price_chg | Keep | OK | — |
| price_chg_3 | Keep | OK — rename return_15m | P2a |
| hour | Keep | OK | — |
| day_of_week | Keep | OK but ranked 4th — calendar learning | Watch |
| current_funding_rate | REMOVE | 0.0 importance — funding near zero | P2a |
| funding_rate_ma | REMOVE | 0.0 importance | P2a |

## Honest walk-forward retrain results (June 13 2026)
- Test accuracy: 18.87% (below random 33% for 3 classes)
- Label distribution: HOLD 83.8%, SELL 9%, BUY 6.9%
- Feature importances ranked:
  1. ema21: 0.108 (raw — non-stationary)
  2. ema9: 0.108 (raw — non-stationary)
  3. ema50: 0.104 (raw — non-stationary)
  4. day_of_week: 0.097 ← RED FLAG: learning calendar
  5. hour: 0.090 ← RED FLAG: learning time patterns
  6. ema200: 0.086 (5m proxy — wrong timeframe)
  7-10. macd_hist/sig/line/rsi: 0.069-0.072
  11-13. price_chg/vol_ratio/price_chg_3: 0.034-0.056
  14. current_funding_rate: 0.000 (useless)
  15. funding_rate_ma: 0.000 (useless)
- SELL precision 0.08, recall 0.76 — predicting SELL for everything
- HOLD precision 0.86, recall 0.14 — barely predicts HOLD
- BUY precision 0.07, recall 0.08 — essentially noise
- Model NOT saved: failed 55% threshold

---

# PART 3 — CONFIRMED PROBLEMS

## Problem 1 — "First event wins" label (CRITICAL — fix in P2a)
File: retrain.py lines 202-215
Constants: LABEL_THRESHOLD=0.005 (line 56), LABEL_HORIZON=6 (line 57)

What's wrong: label captures first volatility spike direction, not sustained direction.
Example: BTC +0.5% at candle 2 → label=BUY, but BTC -1.5% at candle 6 → real loss.
Result: 84% HOLD labels, model learns noise not signal.

Fix (P2a):
```python
future_return = (close[t+6] - close[t]) / close[t]
if future_return >= 0.005: label = 'BUY'
elif future_return <= -0.005: label = 'SELL'
else: label = 'HOLD'
```
Expected: HOLD drops from 84% to ~33%

## Problem 2 — Raw non-stationary features (HIGH — fix in P2a)
File: retrain.py feature engineering
Problem: ema9=63,646 at BTC $64k vs ema9=30,000 at BTC $30k. Model can't compare.
Fix: use distances and ratios (scale-invariant)

## Problem 3 — 5m timeframe structural fee problem (HIGH — testing via S27/S28)
Gemini finding: avg alpha on 5m BTC = 5-10 basis points, cost = 30 basis points.
Costs are 3-6× expected alpha. Mathematically impossible to profit at 5m with taker orders.
Evidence: S8 gross +$262 across 166 trades, estimated costs -$464, net -$201.
Test: S27 (1H) and S28 (4H) running to confirm. Results in 3 weeks.

## Problem 4 — Research overfitting risk (ChatGPT finding)
20 strategies + dozens of parameter tweaks = multiple hypothesis bias.
Some combinations will look profitable by pure chance after enough testing.
Fix: Prompt 2.5 — locked holdout partition (reserve Nov-Dec 2026, never touch)

## Problem 5 — Class imbalance 84% HOLD
Root cause: ±0.5% threshold rarely triggered in 30 minutes.
Fix: terminal return label in P2a collapses to ~33% HOLD.

## Problem 6 — Backtester never tested XGBoost (HIGH)
File: app/backtester.py (211 lines)
Tests rules engine only — XGBoost profitability never measured with real costs.
Fix: P3a — ML-aware backtester with fees/slippage/funding.

---

# PART 4 — WHAT WAS FIXED TODAY (June 13 2026)

## Fix 1 — Chunk boundary NaN gaps
File: retrain.py fetch_and_accumulate()
Change: t = t_end → t = t_end - 300 (overlap chunks by 1 candle)
Result: NaN rows from gaps reduced significantly

## Fix 2 — vol_ratio zero division
File: retrain.py
Change: volume / vol_ma → (volume / vol_ma.replace(0, np.nan)).fillna(1.0)
Result: 583 scattered NaN → 0. Clean samples: 7,273 → 7,799

## Fix 3 — Walk-forward temporal split
File: retrain.py lines 254-256
Removed: train_test_split(random_state=42) — was causing temporal leakage
Added: temporal 75/25 split preserving time order
Result: Honest 18.87% accuracy revealed (was fake 84.68%)

## Fix 4 — Feature importance logging
File: retrain.py after line 286
Added: extract feature_importances_ after model.fit()
Added to retrain_log.json: split_type, n_train, n_test, feature_importances, label_dist

## Fix 5 — Position sizing 20× leverage bug
File: app/strategy_lab.py
Problem: 0.1% minimum SL floor created $19,000 notional on $910 balance
Added: MAX_NOTIONAL dict per strategy. S8 capped at $3,000 (3× leverage)
Result: costs $55/trade → $8.70/trade for new positions
Cap confirmation in logs: "[S8] Position capped: would be $X, capped to $3,000"

## Fix 6 — Realistic trading costs
File: app/strategy_lab.py _close_position()
Added: fees (0.075%×2) + slippage (0.05%×2) + spread (0.02%×2) + funding
Added: get_funding_rate() public wrapper in app/fetcher.py
Added: cost_breakdown dict stored per trade (gross_pnl, fee_cost, slip_cost, spread_cost, funding_cost, total_cost)
Added: cost breakdown modal in strategy_detail.html (click Total Costs cell)
Added: historical disclaimer in strategy_lab.html
Added: cost_summary in /api/strategy-lab/<id>/detail response

## Fix 7 — OI + funding data collection
File: scripts/collect_oi_funding.py (new)
Cron: */5 * * * * (every 5 minutes)
Output: data/oi_funding_history.csv
Fields: timestamp_utc, open_interest, funding_rate, mark_price, last_price
Started: June 13 2026 13:08 UTC
Ready for training: September 11 2026 (90 days minimum)
Check readiness: wc -l data/oi_funding_history.csv — needs ≥25,920 rows

## Fix 8 — S21-S28 variant strategies
File: app/strategy_lab.py
Added: 8 new ML variant strategies to test confidence thresholds and timeframes
State migration: automatic via _load_state() on restart

---

# PART 5 — V2 PLAN (SPECIFIC)

## Architecture decision
v2 = ONE strong XGBoost model with correct validation + better features
NOT meta model (moved to v3)
NOT specialist agents (moved to v3)

## Timeline
- Calendar time: 6-9 months (part-time, baby July 2026, bootcamp)
- Actual working time: 3-4 months
- Most likely start: October 2026

## Gate to start v2
- [ ] S8 reaches ~500 paper trades (currently 219 — est. 2-3 more weeks)
- [ ] S27/S28 show 3-week comparison vs S8 (timeframe decision)
- [ ] OI collection confirmed running (✅ done June 13 2026)
- [ ] A/B deployment done (Bot A vs Bot B with ATR SL)

## V2 FEATURE PLAN — ChatGPT Ideal V1 (19 features total)

### REMOVE from current 15 features (9 removed):
- ema9, ema21, ema50 — raw non-stationary values
- ema200 — wrong timeframe (5m proxy)
- macd, macd_sig, macd_hist — raw non-stationary
- current_funding_rate — 0.0 importance
- funding_rate_ma — 0.0 importance

### KEEP from current 15 features (6 kept):
- rsi — OK
- vol_ratio — OK (already ratio)
- price_chg — OK
- price_chg_3 — OK (rename return_15m)
- hour — OK
- day_of_week — OK (watch importance ranking)

### ADD 13 new features:

**Trend (EMA distances — scale invariant):**
```python
df['ema20_dist'] = (df['close'] - df['ema20']) / df['ema20']
df['ema50_dist'] = (df['close'] - df['ema50']) / df['ema50']
df['ema200_1h_dist'] = (df['close'] - df['ema200_1h']) / df['ema200_1h']
# Fetch 1H candles for ema200_1h — align with merge_asof
```

**Momentum:**
```python
df['macd_hist_norm'] = df['macd_hist'] / df['close']
df['return_1h'] = df['close'].pct_change(12)   # 12×5m = 1 hour
df['return_1m'] = df['close'].pct_change(1)    # 1 candle
```

**Volatility:**
```python
df['atr_ratio'] = df['atr'] / df['close']
df['realized_vol'] = df['close'].pct_change().rolling(20).std()
```

**Volume:**
```python
# vol_ratio kept from existing
df['vol_spike'] = (df['volume'] > df['vol_ma'] * 3).astype(int)
```

**Market structure (ChatGPT + Gemini recommended):**
```python
# Fetch daily candles — align to 5m with merge_asof
df['daily_high_dist'] = (df['daily_high'] - df['close']) / df['close']
df['daily_low_dist']  = (df['close'] - df['daily_low']) / df['close']
df['breakout_flag']   = (df['close'] > df['prev_daily_high']).astype(int)
```

**Bollinger Band position:**
```python
df['bb_position'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])
# 0 = at lower band, 0.5 = middle, 1 = at upper band
```

**ADX trend strength:**
```python
df['adx_norm'] = df['adx_14'] / 100
# Already computed in regime cache — zero new API calls
```

**Session flag:**
```python
# 0=Asian(00-08 UTC), 1=European(08-16 UTC), 2=US(16-24 UTC)
df['session'] = pd.cut(df['hour'], bins=[0,8,16,24], labels=[0,1,2]).astype(int)
```

### Final FEATURE_COLS for P2a (19 features):
```python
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
```

## V2 PRIORITY ORDER — STRICT, DO NOT REORDER

### COMPLETED ✅
- P0: OI collection cron job (June 13 2026)
- P1a: Walk-forward temporal split (June 13 2026)
- P1b: Feature importance logging (June 13 2026)
- P1c: NaN fixes — chunk boundary + vol_ratio (June 13 2026)

### NEXT — Prompt 2.5 (do before any retraining)
**Locked holdout partition — prevents research overfitting**
Reserve last 20% of available data — NEVER touch until final v2 evaluation.
This is the single most important control missing from the current plan.
Example: if training on Jan-Aug 2026, lock Sep-Oct as holdout.
Only evaluate against holdout ONCE when v2 is "complete".

### P2a — Terminal return label + 19 new features
File: retrain.py
When: After S8 hits 500 trades AND S27/S28 show 3-week data

Step 1 — Fix label (lines 202-215):
```python
# REMOVE "first event wins" loop
# ADD terminal return:
future_return = (close[t+6] - close[t]) / close[t]
if future_return >= 0.005: label = 'BUY'
elif future_return <= -0.005: label = 'SELL'
else: label = 'HOLD'
```

Step 2 — Add new features (see feature plan above)

Step 3 — Update FEATURE_COLS (see 19 features above)

Step 4 — Add metrics to retrain_log.json:
```python
# After model evaluation add:
wins = (y_pred == y_test).sum()
losses = (y_pred != y_test).sum()
prediction_accuracy_ratio = round(float(wins/losses) if losses > 0 else float('inf'), 3)
# Also add: sharpe_ratio, max_drawdown_test, monthly_return_estimate
```

### P3a — ML-aware backtester
File: app/backtester.py
Add: backtest_ml_model() function
Include: fees 0.075%, slippage 0.05%, funding payments
Purpose: First time XGBoost real profitability will be known

### P3b — SQLite trade journal
Replace: state.json trade history with SQLite database
Store per trade: timestamp, features_at_entry, prediction, confidence,
                 gross_pnl, net_pnl, cost_breakdown
This becomes training dataset for v2 meta model

### P3c — Feature drift monitor
New file: scripts/drift_monitor.py
Method: Population Stability Index (PSI) per feature
Alert: PSI > 0.2 = model likely degraded
Cron: daily at 02:00 UTC
Log: data/drift_log.json
Alert: Resend email when threshold crossed

### P4 — OI + funding features
When: September 2026 (after 90 days collection)
Check: wc -l data/oi_funding_history.csv — needs ≥25,920 rows
Features:
```python
df['oi_change_5m'] = df['open_interest'].diff(1)
df['oi_change_1h'] = df['open_interest'].diff(12)
df['oi_acceleration'] = df['oi_change_5m'].diff(1)
df['oi_price_divergence'] = np.sign(df['close'].diff(1)) * np.sign(df['oi_change_5m'])
df['funding_zscore_24h'] = (df['funding_rate'] - df['funding_rate'].rolling(288).mean()) / df['funding_rate'].rolling(288).std()
df['funding_zscore_7d'] = (df['funding_rate'] - df['funding_rate'].rolling(2016).mean()) / df['funding_rate'].rolling(2016).std()
df['funding_momentum'] = df['funding_rate'].diff(12)
df['funding_extreme'] = (df['funding_zscore_24h'].abs() > 2).astype(int)
```

---

# PART 6 — V2 GATES

## Gate to proceed after P2a retrain:
```
Accuracy < 50%    → diagnose features/data before continuing
Accuracy 50-55%   → add OI features (P4), retest
Accuracy > 55%    → 
  + net P&L positive → SUCCESS — proceed to v3
  + net P&L negative → PIVOT to 1H timeframe
                        (S27 data will confirm this direction)
```

## Profit factor gate (ChatGPT):
- Profit factor > 1.3 before building v2 meta model
- Profit factor > 1.5 before live trading
- Formula: gross_wins / abs(gross_losses)
- A 45% win rate with PF=1.7 makes money
- A 70% win rate with PF=0.9 loses money

## Live trading gate:
- Walk-forward Sharpe positive for 3+ consecutive months
- Profit factor > 1.5 sustained
- Max drawdown < 10%
- ML-aware backtest shows positive net P&L after ALL costs
- Kill switch tested and working
- Feature drift monitoring active
- Start with €1,000 maximum real capital
- Scale only after 3 profitable live months

---

# PART 7 — V3 PLAN

## Timeline: 12-18 months calendar
## Gate: single model walk-forward Sharpe confirmed positive + PF > 1.3

## Meta model — 3 specialists + 1 arbiter
Only build AFTER single model proves edge.

**Model A — Trend specialist**
File: data/model_trend.pkl | Algorithm: LightGBM
Features: ema20_dist, ema50_dist, ema200_1h_dist, macd_hist_norm, adx_norm, return_1h, rsi
Question: Will the trend continue for the next 30 minutes?

**Model B — Funding/OI specialist**
File: data/model_fundingoi.pkl | Algorithm: XGBoost
Features: funding_zscore_24h/7d, funding_momentum, funding_extreme,
          oi_change_5m/1h, oi_acceleration, oi_price_divergence
Requires: 90 days OI history (collecting from June 13 2026)
Question: Is the market overcrowded or is new conviction entering?

**Model C — Volatility specialist**
File: data/model_volatility.pkl | Algorithm: XGBoost
Features: atr_ratio, realized_vol, vol_ratio, vol_spike, bb_position, regime_encoded
Question: Is volatility expanding or contracting?

**Meta arbiter**
File: data/model_meta.pkl | Algorithm: XGBoost
Inputs: signals + confidences from A, B, C + adx_norm + session
Question: Which specialist should I trust right now?

## New data sources for v3
- Order book: Kraken WebSocket wss://futures.kraken.com/ws/v1
  Features: imbalance_10, depth_ratio, spread_bps
- Liquidations: Kraken futures endpoint
  Features: long_liq_pressure_1h, short_liq_pressure_1h
- Trade flow: Kraken WebSocket
  Features: aggressive_buy_ratio_5m, buy_sell_delta_5m
- PostgreSQL + TimescaleDB: permanent historical storage
- MLflow: experiment tracking, model versions, metrics
- SQLite → PostgreSQL migration for trade journal

## Note on algorithms
Order Flow Agent: LightGBM — NOT Transformer
Transformers excel at token sequences. For tabular financial features,
XGBoost/LightGBM consistently outperform. Confirmed by Claude Code audit.

---

# PART 8 — V4 PLAN

## Timeline: 2-3 years
## Gate: v3 shows 3+ months positive paper Sharpe

## Infrastructure
- FastAPI replaces Flask
- Redis signal caching
- Docker + Kubernetes
- Bybit + OKX (ccxt already installed)
- Next.js frontend replaces Flask templates
- Grafana + Prometheus monitoring

## Reinforcement learning (last — not first)
- PPO: position sizing, capital allocation
  Needs 100,000+ training episodes — only viable with v1-v3 paper history
- SAC: dynamic SL/TP, scaling in/out
- Walk-forward RL validation required

---

# PART 9 — 4-REVIEWER COMPARISON

| Issue | Claude Code | Claude | ChatGPT | Gemini |
|---|---|---|---|---|
| Random split leakage | ✅ | ✅ | ✅ | ✅ |
| OI missing | ✅ | ✅ | ✅ | — |
| Label spike bias | ✅ | ✅ | ✅ | ✅ |
| EMA200 wrong timeframe | ✅ | ✅ | — | — |
| 5m taker fee impossible | — | — | — | ✅ |
| Triple-barrier label | — | — | — | ✅ |
| Switch to 1H/4H | — | — | partial | ✅ |
| Research overfitting | — | — | ✅ | — |
| Locked holdout | — | — | ✅ | — |
| Time fragmentation risk | — | — | ✅ | ✅ |
| Profit factor metric | — | — | ✅ | — |
| Market structure features | — | — | ✅ | — |
| SQLite vs JSON | — | — | ✅ | ✅ |
| Session features | — | — | ✅ | — |
| ADX as feature | — | — | ✅ | — |
| BB position as feature | — | — | ✅ | — |

---

# PART 10 — COST ESTIMATES

| Version | Monthly server | Data feeds | Total/month |
|---|---|---|---|
| v1 now | €5-9 | Free | €5-9 |
| v2 | €5-9 | Free | €5-9 |
| v3 | €15-25 | €20-50 (Coinalyze OI) | €35-75 |
| v4 | €40-80 | €20-50 | €60-130 |

Live trading cost: ~0.30% round-trip per trade (~€3 per €1,000 position at 1×)

---

# PART 11 — REALISTIC RETURN TARGETS

| Target | Timeline | Requirements |
|---|---|---|
| Break even | 3-4 months | P2a label fix + 1H pivot confirmed |
| 5-10% monthly | 6-9 months | v2 full + OI features |
| 10-20% monthly | 12-18 months | v3 meta model |
| 20-30% monthly | 2+ years | v4 optimized |
| 50% monthly | Not realistic consistently | Best quant funds average 20-30% ANNUALLY |

---

# PART 12 — KEY PRINCIPLES

1. Fix foundation before adding features — leaky validation = false confidence
2. Edge = better data + correct validation + realistic costs — not more models
3. Walk-forward only — never random split on time-series data
4. Gate every version — no automatic progression without measurable improvement
5. OI is highest-value missing signal — collecting since June 13 2026
6. RL is last — needs 100,000+ episodes and proven signal quality
7. Accuracy is not profitability — measure P&L after fees, slippage, funding
8. Transformer wrong for tabular financial data — use XGBoost/LightGBM
9. Meta model needs working single model first — don't coordinate broken signals
10. Complexity kills — adding agents before proving edge makes debugging impossible
11. Ratios not raw values — ema20_dist not raw ema20 (scale-invariant)
12. Regime coverage — training and test must include bull, bear, sideways
13. Profit factor > win rate — 45% WR + PF 1.7 beats 70% WR + PF 0.9
14. Research overfitting — locked holdout prevents finding edge by chance

---

# PART 13 — BIGGEST RISK

"Increasing system complexity before proving edge exists."
Confirmed independently by all 4 reviewers.

Never proceed to next phase without clearing the gate.
If gate is not cleared, diagnose why before adding complexity.

---

# PART 13B — LIVE OBSERVATIONS (June 13 2026)

## Fix — SL floor bug found and fixed
File: app/strategy_lab.py line 1224
Before: sl_dist = max(sl_dist, price * 0.001)
After:  sl_dist = max(sl_dist, 0.50)

Impact of bug:
- SL was $64 away instead of $6.66 (4.8× too far)
- R:R was 0.2:1 instead of intended 2:1
- Required 83%+ win rate to break even
- Was silently destroying P&L from day one

Impact of fix:
- SL now 2×ATR = ~$6.66 ✅
- TP stays 4×ATR = ~$13.32 ✅
- R:R restored to 2:1 ✅
- Break-even win rate drops from 83% to 33%

Note: This bug was present from the beginning.
Not caught by any of the 4 AI reviewers until
Claude Code spotted it in a live open position.

## Incident — state.json reset (June 13 2026)
Cause: bot restart during docs update overwrote state.json
Lost: all trades from today after 03:00 UTC — permanently

Available backups at time of incident:
- Jun 11 23:17: 17KB (very early state)
- Jun 11 23:18: 17KB (very early state)
- Jun 12 03:00: 57KB (day 2 data)
- Jun 13 03:00: 212KB (best — restored this one)
No 06:00/12:00/18:00 backups existed — old cron ran once daily at 03:00.
New 6-hour cron takes effect from 00:00 UTC June 14 onward.

Restored: Jun 13 03:00 backup (212KB)
Recovery: 119 S8 trades, balance $1,026.23 (+$26.27)

Code features NOT lost — all in GitHub ✅:
- Cost breakdown modal in strategy_detail.html
- TAKER_FEE_RATE/SLIPPAGE_RATE/SPREAD_RATE constants
- get_funding_rate() in fetcher.py
- cost_breakdown fields in _close_position() lines 1310-1316
- MAX_NOTIONAL cap per strategy
- SL floor fix (0.50 instead of price*0.001)
- safe_restart.sh script
- scripts/collect_oi_funding.py
- S21-S28 variant strategies

What IS permanently lost:
- Trade history 03:00-22:00 June 13 2026
- Cost breakdown data on old trades (expected —
  historical trades always show gross P&L only)

Note: Next trade to close will be first with
real cost breakdown fields populated correctly.
Old trades show -$0.00 costs — this is correct behaviour.

## Prevention — COMPLETED June 13 2026
- safe_restart.sh created — always backs up before restart ✅
- Backup frequency: daily → every 6 hours (00/06/12/18 UTC) ✅
- CLAUDE.md created with critical rules ✅
- project_cryptobot.md updated with 4 rules ✅
- Max future data loss: 6 hours (was 20 hours) ✅


---

# PART 14 — IMMEDIATE ACTION ITEMS

- [x] OI collection running (June 13 2026) ✅
- [x] Real costs applied to all new trades ✅
- [x] Position sizing capped per strategy ✅
- [x] Walk-forward split fixed ✅
- [x] 28 strategies running ✅
- [x] SL floor bug fixed — R:R restored to 2:1 ✅
- [x] State.json restored from 03:00 backup ✅
- [x] Backup frequency increased to every 6 hours ✅
- [ ] S8 reaches 500 trades (currently 219 — ~2 weeks)
- [ ] S27/S28 show 3-week comparison (timeframe decision)
- [ ] Prompt 2.5 — locked holdout before any retraining
- [ ] A/B deployment (Bot A vs Bot B)
- [ ] September 2026: check OI ≥25,920 rows
- [ ] Update docs in GitHub docs/ folder

## Non-technical pending
- Reddit launch post for FlinkTrade
- IC Markets IB registration
- SEO meta tags
- Bildungsgutschein Bewilligungsbescheid from Herr Frömel
- Niederlassungserlaubnis — case with Holger Lörner

---

*Last updated: June 13 2026*
*Version: 5.0 — complete overhaul with all June 13 session findings*
*Sources: Claude Code, Claude/Anthropic, ChatGPT, Gemini 2.5 Thinking*
