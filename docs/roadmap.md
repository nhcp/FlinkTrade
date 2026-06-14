# FlinkTrade Development Roadmap v6.0
*Verified by: Claude Code (codebase audit) + Claude/Anthropic + ChatGPT + Gemini 2.5 Thinking*
*Version 6.0 — Updated June 14 2026 with all position management fixes and June 14 session findings*

---

# PART 1 — CURRENT STATE (v1)

## Server
- Hetzner 167.233.85.154, user: deploy, path: /home/deploy/FlinkTrade
- Stack: Python Flask + Gunicorn + Nginx + Cloudflare + Fail2ban + systemd
- GitHub: github.com/nhcp/FlinkTrade (private)
- URL: flinktrade.com/strategy-lab
- Memory: 25% of 37GB used — plenty of headroom
- Bot: bot.py via flinktrade-bot.service, ticks every 30 seconds
- Web UI: flinktrade.service (separate from bot — BOTH must restart after code changes)

## Two services — BOTH must restart after any code change
```bash
sudo systemctl restart flinktrade-bot.service   # trading bot
sudo systemctl restart flinktrade.service        # web UI / Flask
```
CRITICAL: safe_restart.sh only restarts flinktrade-bot. After Flask/template changes,
restart flinktrade.service separately or dashboard shows stale data.

## Cron jobs on server
- Every Sunday 01:00 UTC: retrain.py
- Every 1st month 00:01 UTC: billing_cron.py
- Every day 08:00 UTC: check_payments.py
- Every 6 hours (00/06/12/18 UTC): deploy/backup_db.py (upgraded June 13 2026)
- Every 5 minutes: scripts/collect_oi_funding.py — STARTED JUNE 13 2026

## Backup files — naming convention
- state_backup_YYYYMMDD_HHMMSS.json — automatic 6-hourly backups
- state_pre_deploy_YYYYMMDD_HHMMSS.json — created by safe_restart.sh before each deploy
- state_pre_10fix_YYYYMMDD_HHMMSS.json — created before June 14 fixes

---

# PART 2 — 58 PAPER STRATEGIES (current state June 14 2026)

All strategies run with $1,000 MAX_NOTIONAL (fixed June 14 2026 — was $3,000 for most).
Round-trip cost: $2.90 per trade at $1,000 notional (was $8.70 at $3,000).

## Strategy type classification (used for SL/TP assignment)
| Type | SL mult | TP mult | R:R | Time stop | Notes |
|---|---|---|---|---|---|
| ml | 1.2×ATR | 2.4×ATR | 1:2 | 30 min | All XGBoost/RF/GB strategies |
| trend | 1.5×ATR | 4.5×ATR | 1:3 | None | 5m trend strategies |
| trend_htf | 2.0×ATR | 4.0×ATR | 1:2 | None | 1H/4H signal — unchanged |
| mean_rev | 1.0×ATR | 1.5×ATR | 1:1.5 | None | Mean reversion |
| breakout | 1.5×ATR | 3.0×ATR | 1:2 | None | Breakout strategies |
| funding | 2.0×ATR | 4.0×ATR | 1:2 | None | Time-based exit |

## Full strategy list
| # | Name | TF | Type | SL | TP | Trailing | Maker | Regime | ATR filter | Time stop | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Conservative ML+Rules | 5m | ml | 1.2× | 2.4× | OFF | NEW | YES | YES | 30m | Active |
| 2 | Multi-Coin Conservative | 5m | ml | 1.2× | 2.4× | OFF | NEW | ADD | YES | 30m | Active |
| 3 | EMA Trend Following | 1H | trend_htf | 2.0× | 4.0× | KEEP | NEW | YES | YES | — | Active |
| 4 | Mean Reversion | 5m | mean_rev | 1.0× | 1.5× | OFF | NEW | YES | YES | — | Active |
| 5 | Momentum Scalping | 1m | trend | 1.5× | 4.5× | OFF | TAKER | YES | YES | — | Active |
| 6 | Grid Trading | N/A | grid | unchanged | unchanged | — | — | SKIP | SKIP | — | EXCLUDED |
| 7 | Momentum Only | 5m | trend | 1.5× | 4.5× | OFF | NEW | ADD | YES | — | Active |
| 8 | ML Only | 5m | ml | 1.2× | 2.4× | OFF | NEW | YES | YES | 30m | Active/Drawdown |
| 9 | Sentiment Contrarian | 5m | funding | unchanged | unchanged | — | — | SKIP | SKIP | — | EXCLUDED |
| 10 | Aggressive Multi-Coin | 5m | ml | 1.2× | 2.4× | OFF | NEW | YES | YES | 30m | Active |
| 11 | SuperTrend + EMA | 5m | trend | 1.5× | 4.5× | OFF | NEW | ADD | YES | — | Active |
| 12 | Bollinger Bands + RSI | 5m | mean_rev | 1.0× | 1.5× | OFF | NEW | ADD | YES | — | Active |
| 13 | VWAP Crossover | 5m | trend | 1.5× | 4.5× | OFF | NEW | ADD | YES | — | Active |
| 14 | Random Forest ML | 5m | ml | 1.2× | 2.4× | OFF | NEW | YES | YES | 30m | Active |
| 15 | Ensemble ML | 5m | ml | 1.2× | 2.4× | OFF | NEW | YES | YES | 30m | Active |
| 16 | Gradient Boosting ML | 5m | ml | 1.2× | 2.4× | OFF | NEW | YES | YES | 30m | Active |
| 17 | WaveTrend Oscillator | 5m | trend | 1.5× | 4.5× | OFF | NEW | ADD | YES | — | Active |
| 18 | DCA Bot | 4H | dca | unchanged | unchanged | — | — | SKIP | SKIP | — | EXCLUDED |
| 19 | Volatility Breakout | 5m+4H | breakout | 1.5× | 3.0× | OFF | NEW | YES | YES | — | Active |
| 20 | Stat Arb BTC/ETH | 5m | stat_arb | unchanged | unchanged | — | — | SKIP | SKIP | — | EXCLUDED |
| 21 | ML Only 62% | 5m | ml | 1.2× | 2.4× | OFF | NEW | YES | YES | 30m | Active |
| 22 | ML Only 65% | 5m | ml | 1.2× | 2.4× | OFF | NEW | YES | YES | 30m | Active |
| 23 | ML Only 70% | 5m | ml | 1.2× | 2.4× | OFF | NEW | YES | YES | 30m | Active |
| 24 | ML Only 58% 1× | 5m | ml | 1.2× | 2.4× | OFF | NEW | YES | YES | 30m | Active |
| 25 | ML Only 62% 1× | 5m | ml | 1.2× | 2.4× | OFF | NEW | YES | YES | 30m | Active |
| 26 | ML Only 65% 1× | 5m | ml | 1.2× | 2.4× | OFF | NEW | YES | YES | 30m | Active |
| 27 | ML Only 1H | 1H | ml_htf | — | — | — | — | — | — | — | EXCLUDED (paused) |
| 28 | ML Only 4H | 4H | ml_htf | — | — | — | — | — | — | — | EXCLUDED (control) |
| 29 | CC: Rules Baseline | 5m+1H | trend | 1.5× | 4.5× | OFF | NEW | ADD | YES | — | Active |
| 30 | CC: Maker Orders | 5m | ml | 1.2× | 2.4× | OFF | EXIST | YES | YES | 30m | Active |
| 31 | CC: ADX Regime Filter | 5m | ml | 1.2× | 2.4× | OFF | NEW | ADD | YES | 30m | Active |
| 32 | CC: Session Filter | 5m | ml | 1.2× | 2.4× | OFF | NEW | YES | YES | 30m | Active |
| 33 | CC: Label Fix | 5m | ml | — | — | — | — | — | — | — | AUTO-PAUSED |
| 34 | CC: Full P2a | 5m | ml | — | — | — | — | — | — | — | AUTO-PAUSED |
| 35 | GPT: Rules Baseline | 5m+1H | trend | 1.5× | 4.5× | OFF | NEW | ADD | YES | — | Active |
| 36 | GPT: Pure Trend | 1H | trend_htf | 2.0× | 4.0× | KEEP | NEW | YES | YES | — | Active |
| 37 | GPT: Mean Reversion | 5m | mean_rev | 1.0× | 1.5× | OFF | NEW | YES | YES | — | Active |
| 38 | GPT: Pure Breakout | 5m | breakout | 1.5× | 3.0× | OFF | NEW | YES | YES | — | Active |
| 39 | GPT: Vol Squeeze | 5m | breakout | 1.5× | 3.0× | OFF | NEW | ADD | YES | — | Active |
| 40 | GPT: Maker ML | 5m | ml | 1.2× | 2.4× | OFF | EXIST | YES | YES | 30m | Active |
| 41 | GPT: Funding Contrarian | 5m | funding | 2.0× | 4.0× | OFF | NEW | YES | YES | — | Active |
| 42 | GPT: Funding Momentum | 5m | funding | 2.0× | 4.0× | OFF | NEW | YES | YES | — | Active |
| 43 | GPT: LightGBM | 5m | ml | — | — | — | — | — | — | — | AUTO-PAUSED |
| 44 | GPT: Trend Regime ML | 5m | ml | 1.2× | 2.4× | OFF | NEW | ADD | YES | 30m | Active |
| 45 | GPT: Range Regime ML | 5m | ml | 1.2× | 2.4× | OFF | NEW | YES | YES | 30m | Active |
| 46 | GPT: Long Only ML | 5m | ml | 1.2× | 2.4× | OFF | NEW | YES | YES | 30m | Active |
| 47 | GPT: Short Only ML | 5m | ml | 1.2× | 2.4× | OFF | NEW | YES | YES | 30m | Active |
| 48 | GPT: High Confidence ML | 5m | ml | 1.2× | 2.4× | OFF | NEW | YES | YES | 30m | Active |
| 49 | GEM: Rules Baseline | 5m+1H | trend | 1.5× | 4.5× | OFF | NEW | ADD | YES | — | Active |
| 50 | GEM: Macro Sniper | 5m+1H | ml | 1.2× | 2.4× | OFF | NEW | ADD | YES | 30m | Active |
| 51 | GEM: 1H Retrained | 1H | ml_htf | — | — | — | — | — | — | — | AUTO-PAUSED |
| 52 | GEM: Funding Z-Score | 5m | funding | 2.0× | 4.0× | OFF | NEW | YES | YES | — | Active |
| 53 | GEM: Tail Risk Guardian | 5m | ml | 1.2× | 2.4× | OFF | NEW | YES | YES | 30m | Active |
| 54 | OP: Confidence 65% | 5m | ml | 1.2× | 2.4× | OFF | NEW | YES | YES | 30m | Active |
| 55 | OP: VWAP Volume | 5m | trend | 1.5× | 4.5× | OFF | NEW | YES | YES | — | Active |
| 56 | OP: MTF Confirmation | 5m+1H | ml | 1.2× | 2.4× | OFF | NEW | ADD | YES | 30m | Active |
| 57 | OP: Momentum Continuation | 1H | trend_htf | 2.0× | 4.0× | KEEP | NEW | YES | YES | — | Active |
| 58 | OP: Vol Compression | 5m+1H | breakout | 1.5× | 3.0× | OFF | NEW | ADD | YES | — | Active |

## Strategy counts
- Fully excluded (no changes): 6 — S6, S9, S18, S20, S27, S28
- Auto-paused (model not ready): 4 — S33, S34, S43, S51
- Partially excluded (skip Fix 2 only): 2 — S30, S40
- Active with all fixes: 46
- Total: 58

---

# PART 3 — WHAT WAS FIXED JUNE 13 2026 (v5.0 session)

## Fix 1 — Chunk boundary NaN gaps (retrain.py)
Change: t = t_end → t = t_end - 300 (overlap chunks by 1 candle)

## Fix 2 — vol_ratio zero division (retrain.py)
Change: volume / vol_ma → (volume / vol_ma.replace(0, np.nan)).fillna(1.0)
Result: Clean samples 7,273 → 7,799

## Fix 3 — Walk-forward temporal split (retrain.py)
Removed: train_test_split(random_state=42) — was causing temporal leakage
Added: temporal 75/25 split preserving time order
Result: Honest 18.87% accuracy revealed (was fake 84.68%)

## Fix 4 — Feature importance logging (retrain.py)
Added: feature_importances_, split_type, n_train, n_test, label_dist to retrain_log.json

## Fix 5 — Position sizing 20× leverage bug (strategy_lab.py)
Added: MAX_NOTIONAL dict per strategy. All strategies capped.

## Fix 6 — Realistic trading costs (_close_position)
Added: fees (0.075%×2) + slippage (0.05%×2) + spread (0.02%×2) + funding
Added: cost breakdown modal in strategy_detail.html

## Fix 7 — OI + funding data collection
File: scripts/collect_oi_funding.py (new)
Cron: every 5 minutes. Started June 13 2026 13:08 UTC.
Ready for training: September 11 2026 (90 days minimum)

## Fix 8 — S21-S28 variant strategies added
8 new ML variant strategies to test confidence thresholds and timeframes.

---

# PART 4 — WHAT WAS FIXED JUNE 14 2026 (v6.0 session — position management overhaul)

## Background — three AI reviews conducted
All three reviewed the same detailed prompt covering position sizing, trailing stops,
SL/TP settings, 5m viability, professional practices, and missing variables.

| Reviewer | Key unique finding |
|---|---|
| ChatGPT | Entry quality is the real problem not exit logic. Regime block suggestion. |
| Gemini | Mathematical proof trailing stop can never beat $2.90 cost. Win rate matrix. |
| Claude Code | Break-even math error ($62 vs $185). Maker orders already coded unused. Label mismatch. |

## Critical math correction (all 3 AIs confirmed)
Old roadmap stated: break-even BTC move = $62 (0.10%)
CORRECT number: $185.60 at ANY notional (cost % and qty both scale together)
At $1,000 notional: $2.90 / 0.015625 BTC = $185.60 break-even move required
Median 5m BTC move in 6 minutes: $30-50. Gap is 3-6× the typical move.

## Fix 1 — Trailing stop removed for all 5m strategies
File: app/strategy_lab.py
Before: TRAILING_SKIP_IDS = {4, 12, 18, 20} — trailing ON for most strategies
After: TRAILING_KEEP_IDS = {3, 36, 57} — trailing ONLY for 1H/4H signal strategies

Mathematical proof trailing stop cannot work at 5m:
- Max capture = 0.5×ATR × qty = 0.5×$200×0.015625 = $1.56 gross
- Round-trip cost = $2.90
- Net = $1.56 - $2.90 = -$1.34 even on a perfectly executed winning trade
- Required ATR > $371 just to break even on trailing stop — normal range $100-$300

Why trailing kept for S3/S36/S57 (1H signals):
- 1H ATR ≈ $800
- Max capture = 0.5×$800×0.015625 = $6.25 gross
- After cost = $6.25 - $2.90 = +$3.35 net — ✓ trailing makes sense here

New fixed SL/TP by strategy type (all at ATR=$200 example):
- ML: SL=1.2×=$240, TP=2.4×=$480, net if TP hit = +$4.60
- Trend: SL=1.5×=$300, TP=4.5×=$900, net if TP hit = +$11.16
- Mean rev: SL=1.0×=$200, TP=1.5×=$300, net if TP hit = +$1.79
- Breakout: SL=1.5×=$300, TP=3.0×=$600, net if TP hit = +$6.48
- HTF: SL=2.0×=$400, TP=4.0×=$800 — unchanged
- SL floor: max(atr × multiplier, $50) — was $0.50, now $50

## Fix 2 — Maker entry orders enabled for all 5m strategies
File: app/strategy_lab.py
MAKER_FEE_RATE = 0.0002 and MAKER_WAIT_MINS already existed — just not being used.
Now enabled for all strategies in _MAKER_NEW_IDS (all except S5, S30, S40, excluded).
S5 excluded: 10min maker wait on 20min max hold kills 50% of trade lifetime.
S30/S40: already have working maker entry — not changed.

Fill logic (already existed for S30/S40, now applied to all):
- Limit placed at current_price ± spread (0.02%)
- Fills only when price moves $0.50 THROUGH limit price
- 65% fill probability (adverse selection simulation)
- Expires after MAKER_WAIT_MINS = 10 minutes

Cost impact:
- Before: $2.90 round-trip (taker entry + taker exit)
- After: $1.80 round-trip (maker entry + taker exit)
- Break-even BTC move: $185 → $115
- Saving per trade: $1.10 (38% cost reduction, zero model work)

## Fix 3 — Position sizing simplified
File: app/strategy_lab.py _open_position()
Removed dead code:
  risk_amt = balance * 0.02
  qty = risk_amt / sl_dist
  (cap fires every trade making this formula meaningless)
Replaced with:
  qty = MAX_NOTIONAL[strategy_id] / price
  sl_dist = max(atr * sl_multiplier, 50.0)
  tp_dist = sl_dist * (tp_multiplier / sl_multiplier)

Why the old formula was dead:
- risk_amt = $20, sl_dist = $400 → qty = 0.05 BTC → notional = $3,200
- Cap fires: qty = $1,000/$64,000 = 0.015625 BTC
- Actual risk at SL = 0.015625 × $400 = $6.25 = 0.625% (not the intended 2%)
- 2% risk rule is a swing trading concept — meaningless for 1× leverage scalping

## Fix 4 — Macro regime filter (block shorts in uptrend)
File: app/strategy_lab.py _tick_strategy()
Logic: fetch 1H EMA9 and EMA21 for XBTUSD from _regime_cache
If EMA9_1H > EMA21_1H: block all SHORT signals for 5m strategies
LONG signals always pass through.
Log blocked: {"blocked": true, "reason": "macro_regime_block"}
S47 (Short Only ML) will go completely offline during BTC uptrends — accepted by design.

Evidence this was needed: S53 fired 37 SHORT trades on June 14 2026
in a strong BTC uptrend (ADX 40+), lost $240.19 in one day.
Regime filter would have blocked all 37 trades.

## Fix 5 — ATR entry filter
File: app/strategy_lab.py _tick_strategy()
ATR_MIN_ENTRY = 150.0
If current 5m ATR < $150: skip signal entirely
Log skipped: {"skipped": true, "reason": "atr_below_minimum", "atr": value}
Reason: at ATR=$90, max possible move in 6 min is ~$45 — cannot reach $115 break-even.

## Fix 6 — Enhanced trade logging
Added to every trade at entry:
  atr_at_entry, regime, ema9_1h_at_entry, ema21_1h_at_entry,
  funding_rate_at_entry, maker_entry, sl_multiplier, tp_multiplier,
  constraint_bound (LEVERAGE_CAP or RISK_BUDGET)
Added to every trade at exit:
  exit_reason (tp_hit/sl_hit/time_stop/maker_not_filled/regime_filter/atr_filter/manual)
  funding_received_usd, net_pnl_after_funding

## Fix 7 — Time-based exit for ML strategies
File: app/strategy_lab.py _check_sl_tp_hold()
ML_STRATEGY_IDS: all XGBoost/RF/GB strategies on 5m timeframe
TIME_STOP_CANDLES = 6 (30 minutes)
If candles_held >= 6 and no TP/SL hit: force close at market
Log exit_reason: "time_stop_6_candles"
Reason: ML signal edge exists near entry. After 30 min, prediction is stale.

## Fix 8 — Realistic paper trade fill simulation
Already existed for S30/S40 ($0.50 price-through + 65% fill rate).
Confirmed existing logic is correct — no changes needed.
Applied to all new maker strategies via same _check_and_fill_maker_order() function.

## Fix 9 — Funding rate direction bug fixed
File: app/strategy_lab.py _close_position()
Bug 1 (sign): abs() made funding always a cost regardless of side
  - SHORT + positive funding rate → should RECEIVE (negative cost)
  - Was treating it as additional expense
Bug 2 (timing): rate was fetched at EXIT, not ENTRY
  - Rate at close ≠ rate when trade opened
Fix: store funding_rate_at_entry in trade dict at open
     Use stored rate at close with correct sign logic:
  - LONG + positive rate → paying (add to cost)
  - LONG + negative rate → receiving (subtract from cost)
  - SHORT + positive rate → receiving (subtract from cost)
  - SHORT + negative rate → paying (add to cost)
Impact: historical P&L was understating SHORT performance in positive funding environment.

## Fix 10 — ML label distribution preview (retraining pending approval)
File: retrain.py
Current labels (first-event-wins ±0.5% in 6 candles):
  BUY: 1,546 (6.0%) | SELL: 1,690 (6.6%) | HOLD: 22,498 (87.4%)
  Problem: model trained on 87.4% HOLD → learns to do nothing

New labels (SL=1.2×ATR / TP=2.4×ATR outcome in 6 candles):
  BUY: 6,429 (25.0%) | SELL: 6,430 (25.0%) | HOLD: 12,875 (50.0%)
  BUY/SELL ratio: 1.00× — perfectly balanced
  Tradeable signal density: 12.6% → 50% (4× more training signal)

STATUS: Distribution shown, models NOT retrained yet.
Awaiting approval after 30 days of clean data from new exit logic.

## Strategies auto-paused June 14 2026
S33 — model trained on broken pipeline, not production ready
S34 — same as S33
S43 — LightGBM model file never trained (data/ml_model_lgbm.pkl missing)
S51 — 1H model file never created (ml_model_1h.pkl missing)
These will be unpaused after Fix 10 retraining is complete.

## Code confirmation — all fixes verified live on server
```bash
grep -n 'TRAILING_KEEP_IDS\|time_stop\|macro_regime_block\|funding_received_usd\|auto-paused' app/strategy_lab.py
100:TRAILING_KEEP_IDS     = {3, 36, 57}
323:  'auto-paused: model not production-ready'
325:  'auto-paused: LightGBM not trained'
327:  'auto-paused: 1H model not trained'
1516: 'funding_received_usd': round(max(0.0, -funding_cost), 4)
1607: to_close.append((pos_key, 'time_stop'))
1627: if strat_id in TRAILING_KEEP_IDS:
3007: sig = {'signal': 'HOLD', 'reason': 'macro_regime_block'}
```
strategy_lab.py: 3,079 lines (was 2,951 — +128 lines). SYNTAX OK.

## Incident — dashboard showed stale data after deploy (June 14 2026)
Cause: safe_restart.sh only restarts flinktrade-bot. Flask web UI (flinktrade.service)
was still running old code in memory after git pull + bot restart.
Symptom: dashboard showed 0 trades on strategies that had history.
Resolution: sudo systemctl restart flinktrade.service + Ctrl+Shift+R browser refresh.
Data: NEVER lost. state.json had 61 S8 trades throughout. Dashboard was lying.
Prevention: CLAUDE.md updated. Always restart BOTH services after Flask/template code changes.

---

# PART 5 — ML PIPELINE (CURRENT STATE)

## Model files
| File | Algorithm | Strategies | Accuracy | Status |
|---|---|---|---|---|
| data/ml_model.pkl | XGBoost | S8,S21-S26,S30-S32,S44-S48,S50,S53-S54,S56 | 18.87% honest | Active — labels wrong |
| data/rf_model.pkl | RandomForest | S14 | Unknown | Active |
| data/gb_model.pkl | GradientBoosting | S16 | Unknown | Active |
| data/ml_model_s33.pkl | XGBoost (terminal return) | S33 | Unknown | PAUSED |
| data/ml_model_s34.pkl | XGBoost (P2a features) | S34 | Unknown | PAUSED |
| data/ml_model_lgbm.pkl | LightGBM | S43 | — | MISSING — not trained |
| data/ml_model_1h.pkl | XGBoost 1H | S51 | — | MISSING — not trained |

## Label mismatch problem (confirmed June 14 2026)
Current labels: "first event wins ±0.5% in 6 candles"
- Fires on candle 2 spike even if candle 6 is massively negative
- 87.4% HOLD → model learns to predict nothing
- Only 12.6% tradeable signals in 25,734 candles

New labels (pending approval): "fixed SL/TP outcome in 6 candles"
- label=1 if price reaches TP distance before SL distance within 6 candles
- label=0 if SL hit first OR time expires (6 candles)
- 50% tradeable signals — 4× more training data per epoch
- Perfectly balanced: BUY 25% / SELL 25% / HOLD 50%

## Current 15 features — problems identified
| Feature | Status | Problem |
|---|---|---|
| rsi | Keep | OK |
| ema9 | REMOVE | Raw non-stationary value |
| ema21 | REMOVE | Raw non-stationary value |
| ema50 | REMOVE | Raw non-stationary value |
| ema200 | REMOVE | 5m proxy = wrong timeframe |
| macd | REMOVE | Raw non-stationary |
| macd_sig | REMOVE | Raw non-stationary |
| macd_hist | REMOVE | Raw non-stationary |
| vol_ratio | Keep | OK — already ratio |
| price_chg | Keep | OK |
| price_chg_3 | Keep | OK — rename return_15m |
| hour | Keep | OK |
| day_of_week | Keep | Watch — ranked 4th, may be calendar learning |
| current_funding_rate | REMOVE | 0.0 importance |
| funding_rate_ma | REMOVE | 0.0 importance |

## Honest walk-forward retrain results (June 13 2026)
- Test accuracy: 18.87% (below random 33% for 3 classes)
- Label distribution: HOLD 83.8%, SELL 9%, BUY 6.9%
- SELL precision 0.08 — predicting SELL for almost everything
- BUY precision 0.07 — essentially noise
- Model NOT saved: failed 55% minimum threshold

---

# PART 6 — CONFIRMED PROBLEMS

## Problem 1 — "First event wins" label (CRITICAL — fix in P2a)
Root cause: label captures first volatility spike direction, not sustained direction.
Fix (new labels): label = 1 if price reaches TP before SL within 6 candles.
Status: distribution confirmed (25/25/50), awaiting 30-day clean data before retraining.

## Problem 2 — Raw non-stationary features (HIGH — fix in P2a)
ema9=63,646 at BTC $64k vs ema9=30,000 at BTC $30k. Model cannot compare.
Fix: use distances and ratios (scale-invariant).

## Problem 3 — 5m timeframe structural fee problem (HIGH)
Cost = 0.29% ($2.90), median 5m move = $30-50 (0.05-0.08%).
Cost is 3-6× the typical alpha. Mathematically impossible to profit at 5m with taker orders.
Partial fix: maker entry reduces break-even from $185 to $115.
Remaining gap: median 5m move still $30-50, still below $115.
Long-term fix: move to 15m+ timeframe OR massively improve signal quality.
Minimum viable timeframe for taker-fee profit: 15-30 minutes (avg moves $150-300).

## Problem 4 — Research overfitting risk
58 strategies + parameter tweaks = multiple hypothesis bias.
Fix: Prompt 2.5 — locked holdout partition (reserve last 20%, never touch).

## Problem 5 — Class imbalance 87% HOLD
Root cause: ±0.5% threshold rarely triggered in 5m candles.
Fix: SL/TP outcome labels collapse HOLD to 50%.

## Problem 6 — Backtester never tested XGBoost
Tests rules engine only. XGBoost profitability never measured with real costs.
Fix: P3a — ML-aware backtester.

## Problem 7 — Wrong-direction bias (confirmed June 14 2026)
Models output 76-79% SELL signals. Most strategies repeatedly SHORT a BTC uptrend.
Partial fix: regime filter blocks SHORTs when EMA9_1H > EMA21_1H.
Real fix: retrain with balanced labels (Fix 10) after 30 days clean data.

## Problem 8 — Win rate reality (confirmed June 14 2026)
Required win rate to break even at $1,000 notional with taker fees:
  ATR=$100 (low vol): need 64.3% win rate
  ATR=$200 (mid vol): need 48.8% win rate
  ATR=$300 (high vol): need 43.7% win rate
Current model precision: 21-24% (less than half the required minimum).
No position management change can fix a bad signal.

---

# PART 7 — TRADING COSTS (LIVE)

## Cost structure
- Kraken taker fee: 0.075% per side
- Slippage: 0.05% per side (30s tick lag)
- Spread: 0.02% per side (PI_XBTUSD typical)
- Kraken maker fee: 0.02% per side (now being used for entries)
- Total round trip (taker+taker): 0.29% = $2.90 at $1,000 notional
- Total round trip (maker+taker): 0.18% = $1.80 at $1,000 notional (after Fix 2)
- Funding: stored at entry, correct sign at exit (after Fix 9)

## Break-even requirements
- Taker entry: $185.60 BTC move needed at ANY notional
- Maker entry: $115.00 BTC move needed (38% improvement)
- Median 5m BTC move in 6 minutes: $30-50
- Gap: still 2-3× below break-even even with maker entry

## What reducing notional $3k→$1k did
- Dollar loss per trade: $8.70 → $2.90 (3× less bleeding)
- Break-even BTC move: UNCHANGED at $185.60
- The percentage cost rate did not change — only absolute dollar amounts

---

# PART 8 — RISK MANAGEMENT (CURRENT)

- Hard stop: $40 per position (4% of $1,000)
- Drawdown protection: $200 per strategy (20%) — triggers "Drawdown" badge
- Volatile pause: 4h after 3% BTC move in 15min — toggle in dashboard
- ATR entry filter: skip signals when 5m ATR < $150 (new June 14 2026)
- Regime filter: block SHORTs when EMA9_1H > EMA21_1H (new June 14 2026)
- Time stop: force close ML strategies after 30 minutes (new June 14 2026)
- MAX_NOTIONAL: $1,000 for all strategies (fixed June 14 2026 — was $3,000)

---

# PART 9 — V2 PLAN (SPECIFIC)

## Architecture decision
v2 = ONE strong XGBoost model with correct validation + better features.
NOT meta model (moved to v3). NOT specialist agents (moved to v3).

## Timeline
- Calendar time: 6-9 months (part-time, baby July 2026, bootcamp)
- Actual working time: 3-4 months
- Most likely start: October 2026

## Gate to start v2
- [ ] 30 days clean data from June 14 fixes (mid-July 2026)
- [ ] Fix 10 label retraining approved and completed
- [ ] S27/S28 show 3-week comparison vs S8 (timeframe decision)
- [ ] OI collection confirmed running (✓ done June 13 2026)
- [ ] Locked holdout partition created (Prompt 2.5)

## V2 FEATURE PLAN — 19 features total

### REMOVE from current 15 (9 removed):
ema9, ema21, ema50, ema200, macd, macd_sig, macd_hist,
current_funding_rate, funding_rate_ma

### KEEP from current 15 (6 kept):
rsi, vol_ratio, price_chg, price_chg_3, hour, day_of_week

### ADD 13 new features:
```python
# Trend (scale-invariant EMA distances)
df['ema20_dist'] = (df['close'] - df['ema20']) / df['ema20']
df['ema50_dist'] = (df['close'] - df['ema50']) / df['ema50']
df['ema200_1h_dist'] = (df['close'] - df['ema200_1h']) / df['ema200_1h']

# Momentum
df['macd_hist_norm'] = df['macd_hist'] / df['close']
df['return_1h'] = df['close'].pct_change(12)
df['return_1m'] = df['close'].pct_change(1)

# Volatility
df['atr_ratio'] = df['atr'] / df['close']
df['realized_vol'] = df['close'].pct_change().rolling(20).std()

# Volume
df['vol_spike'] = (df['volume'] > df['vol_ma'] * 3).astype(int)

# Market structure
df['daily_high_dist'] = (df['daily_high'] - df['close']) / df['close']
df['daily_low_dist']  = (df['close'] - df['daily_low']) / df['close']
df['breakout_flag']   = (df['close'] > df['prev_daily_high']).astype(int)
df['bb_position'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])

# Trend strength
df['adx_norm'] = df['adx_14'] / 100

# Session
df['session'] = pd.cut(df['hour'], bins=[0,8,16,24], labels=[0,1,2]).astype(int)
```

## V2 PRIORITY ORDER — STRICT

### COMPLETED ✓
- P0: OI collection cron (June 13 2026)
- P1a: Walk-forward temporal split (June 13 2026)
- P1b: Feature importance logging (June 13 2026)
- P1c: NaN fixes (June 13 2026)
- P1d: ALL position management fixes deployed (June 14 2026)

### NEXT — 30 days clean data collection
Let all 58 strategies run with new fixes.
Do NOT change any settings during this period.
Goal: collect clean trade data reflecting model signal quality, not structural drag.

### Prompt 2.5 — Locked holdout (before any retraining)
Reserve last 20% of available data — NEVER touch until final v2 evaluation.
Example: if training Jan-Aug 2026, lock Sep-Oct as holdout.
Only evaluate against holdout ONCE when v2 is "complete".

### P2a — Fix 10 retraining (after 30 days)
New label logic confirmed: label=1 if price reaches TP before SL within 6 candles.
Distribution confirmed: 25% BUY / 25% SELL / 50% HOLD (perfectly balanced).
Steps:
1. Update label generation in retrain.py
2. Show new label distribution — get approval
3. Retrain all ML models one at a time
4. Show accuracy metrics before saving each model
5. Gate: only save if > 55% accuracy

### P2a — New features (same session as label fix)
Add 19-feature set replacing current 15.
Retrain after label fix confirmed working.

### P3a — ML-aware backtester
Add backtest_ml_model() to app/backtester.py.
Include: fees 0.075%, slippage 0.05%, funding payments.
First time XGBoost real profitability will be measurable.

### P3b — SQLite trade journal
Replace state.json trade history with SQLite.
Store per trade: timestamp, features_at_entry, prediction, confidence,
gross_pnl, net_pnl, cost_breakdown.

### P3c — Feature drift monitor
New file: scripts/drift_monitor.py
Method: Population Stability Index (PSI) per feature.
Alert when PSI > 0.2 — model likely degraded.
Cron: daily 02:00 UTC. Alert via Resend email.

### P4 — OI + funding features
When: September 2026 (after 90 days collection).
Check: wc -l data/oi_funding_history.csv — needs ≥25,920 rows.
Features: oi_change_5m, oi_change_1h, oi_acceleration, oi_price_divergence,
          funding_zscore_24h, funding_zscore_7d, funding_momentum, funding_extreme.

---

# PART 10 — V2 GATES

## Gate after P2a retrain
```
Accuracy < 50%    → diagnose features/data before continuing
Accuracy 50-55%   → add OI features (P4), retest
Accuracy > 55%    → ✓
  + net P&L positive → SUCCESS → proceed to v3
  + net P&L negative → PIVOT to 15m timeframe
```

## Profit factor gate
- Profit factor > 1.3 before building v2 meta model
- Profit factor > 1.5 before live trading
- Formula: gross_wins / abs(gross_losses)

## Live trading gate
- Walk-forward Sharpe positive for 3+ consecutive months
- Profit factor > 1.5 sustained
- Max drawdown < 10%
- ML-aware backtest positive net P&L after ALL costs
- Kill switch tested and working
- Feature drift monitoring active
- Start with €1,000 maximum real capital
- Scale only after 3 profitable live months

---

# PART 11 — V3 PLAN

## Timeline: 12-18 months calendar
## Gate: single model walk-forward Sharpe confirmed positive + PF > 1.3

## Meta model — 3 specialists + 1 arbiter
Model A: Trend specialist (LightGBM) — EMA distances, MACD, ADX, RSI
Model B: Funding/OI specialist (XGBoost) — requires 90 days OI history
Model C: Volatility specialist (XGBoost) — ATR, realized vol, BB position
Meta arbiter (XGBoost): coordinates A/B/C signals

## New data sources for v3
- Order book: Kraken WebSocket — OBI, depth ratio, spread
- Liquidations: long/short liquidation pressure 1H
- Trade flow: aggressive buy ratio, buy/sell delta
- PostgreSQL + TimescaleDB for permanent storage
- MLflow for experiment tracking

---

# PART 12 — V4 PLAN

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
- SAC: dynamic SL/TP, scaling in/out
- Needs 100,000+ training episodes

---

# PART 13 — 4-REVIEWER COMPARISON

| Issue | Claude Code | Claude | ChatGPT | Gemini |
|---|---|---|---|---|
| Random split leakage | ✓ | ✓ | ✓ | ✓ |
| Label spike bias | ✓ | ✓ | ✓ | ✓ |
| 5m taker fee impossible | ✓ | ✓ | ✓ | ✓ |
| Trailing stop math proof | ✓ | ✓ | partial | ✓ |
| Break-even correction ($62→$185) | ✓ | ✓ | ✓ | ✓ |
| Maker orders already coded | ✓ | ✓ | ✓ | ✓ |
| Win rate reality (48.8% needed) | ✓ | ✓ | partial | ✓ |
| Regime filter (block shorts) | ✓ | ✓ | ✓ | ✓ |
| Data-label mismatch | ✓ | ✓ | ✓ | ✓ |
| Fill illusion (paper trading) | ✓ | ✓ | ✓ | ✓ |
| Funding sign bug | ✓ | ✓ | ✓ | ✓ |
| Research overfitting | ✓ | ✓ | ✓ | ✓ |
| Locked holdout | ✓ | ✓ | ✓ | ✓ |
| OI missing | ✓ | ✓ | ✓ | ✓ |
| EMA200 wrong timeframe | ✓ | ✓ | ✓ | ✓ |
| SQLite vs JSON | ✓ | ✓ | ✓ | ✓ |

---

# PART 14 — REALISTIC RETURN TARGETS

| Target | Timeline | Requirements |
|---|---|---|
| Break even | 3-4 months | P2a label fix + regime filter working |
| 5-10% monthly | 6-9 months | v2 full + OI features |
| 10-20% monthly | 12-18 months | v3 meta model |
| 20-30% monthly | 2+ years | v4 optimized |
| 50% monthly | Not realistic | Best quant funds average 20-30% ANNUALLY |

## Realistic daily P&L expectations
| Scenario | Win rate | Trades/day | Net/trade | Daily P&L |
|---|---|---|---|---|
| Today (post-fixes, pre-retrain) | 24% | 10-15 | -$1.20 | ~-$15 |
| After regime filter settles | 30% | 8 | -$0.20 | ~-$2 |
| After Fix 10 retraining | 38% | 10 | +$0.80 | ~+$8 |
| After v2 features | 50% | 10 | +$3.50 | ~+$35 |

---

# PART 15 — KEY PRINCIPLES

1. Fix foundation before adding features — leaky validation = false confidence
2. Edge = better data + correct validation + realistic costs — not more models
3. Walk-forward only — never random split on time-series data
4. Gate every version — no automatic progression without measurable improvement
5. OI is highest-value missing signal — collecting since June 13 2026
6. RL is last — needs 100,000+ episodes and proven signal quality
7. Accuracy is not profitability — measure P&L after fees, slippage, funding
8. Transformer wrong for tabular financial data — use XGBoost/LightGBM
9. Meta model needs working single model first
10. Complexity kills — don't add agents before proving edge
11. Ratios not raw values — ema20_dist not raw ema20 (scale-invariant)
12. Regime coverage — training and test must include bull, bear, sideways
13. Profit factor > win rate — 45% WR + PF 1.7 beats 70% WR + PF 0.9
14. Research overfitting — locked holdout prevents finding edge by chance
15. Position management cannot save a bad signal — entry quality is everything
16. Both services must restart after code changes — bot AND web UI

---

# PART 16 — BIGGEST RISK

"Increasing system complexity before proving edge exists."
Confirmed independently by all 4 reviewers.

Never proceed to next phase without clearing the gate.
If gate is not cleared, diagnose why before adding complexity.

---

# PART 17 — INCIDENTS LOG

## Incident 1 — state.json reset (June 13 2026)
Cause: bot restart during docs update overwrote state.json.
Lost: all trades from today after 03:00 UTC — permanently.
Restored: Jun 13 03:00 backup (212KB). Recovery: 119 S8 trades, balance $1,026.23.
Prevention: safe_restart.sh always backs up before restart. Backup every 6 hours.

## Incident 2 — Dashboard showed stale data (June 14 2026)
Cause: safe_restart.sh only restarts flinktrade-bot. flinktrade.service (Flask web UI)
kept serving old code from memory after git pull + bot restart.
Symptom: dashboard showed 0 trades on strategies that had history.
Resolution: sudo systemctl restart flinktrade.service + browser hard refresh.
Data: NEVER lost. state.json had 61 S8 trades throughout. Dashboard was lying.
Prevention: CLAUDE.md updated. Always restart BOTH services after Flask code changes.

---

# PART 18 — IMMEDIATE ACTION ITEMS

## Completed ✓
- [x] OI collection running (June 13 2026)
- [x] Real costs applied to all new trades
- [x] Walk-forward split fixed
- [x] 58 strategies running
- [x] SL floor bug fixed (was price*0.001, now $50)
- [x] State.json restored from backup
- [x] Backup frequency increased to every 6 hours
- [x] MAX_NOTIONAL = $1,000 for all strategies
- [x] Trailing stop removed for all 5m strategies
- [x] Fixed SL/TP by strategy type deployed
- [x] Maker entry orders enabled for all eligible strategies
- [x] Position sizing simplified (dead code removed)
- [x] Macro regime filter live (block SHORTs in uptrend)
- [x] ATR entry filter live (skip when ATR < $150)
- [x] Enhanced trade logging deployed
- [x] ML time stop deployed (30 min)
- [x] Funding rate direction bug fixed
- [x] S33/S34/S43/S51 auto-paused
- [x] Fix 10 label distribution confirmed (25/25/50)
- [x] safe_restart.sh and CLAUDE.md updated

## Pending — next 30 days
- [ ] Let bot run undisturbed for 30 days collecting clean data
- [ ] Pause S8 manually if drawdown continues below $300
- [ ] Monitor bot logs daily for regime/ATR filter activity
- [ ] Check OI collection: wc -l data/oi_funding_history.csv

## Pending — after 30 days (mid-July 2026)
- [ ] Approve Fix 10 retraining with new labels
- [ ] Retrain all ML models one at a time
- [ ] Prompt 2.5 — locked holdout partition
- [ ] Evaluate which of 58 strategies show real edge
- [ ] S27/S28 timeframe comparison decision

## Pending — September 2026
- [ ] Check OI ≥25,920 rows (90 days)
- [ ] Add OI features to training pipeline (P4)

## Non-technical pending
- [ ] Reddit launch post for FlinkTrade
- [ ] IC Markets IB registration
- [ ] SEO meta tags
- [ ] Bildungsgutschein Bewilligungsbescheid from Herr Frömel
- [ ] Niederlassungserlaubnis — case with Holger Lörner

---

*Last updated: June 14 2026*
*Version: 6.0 — complete overhaul with all June 14 position management session findings*
*Sources: Claude Code, Claude/Anthropic, ChatGPT, Gemini 2.5 Thinking*
