# FlinkTrade Development Roadmap v4.0
*Quad-reviewed: Claude Code (full codebase audit) + Claude/Anthropic + ChatGPT + Gemini — June 13 2026*
*Version 4.0 — all sections specific with exact files, line context, code, and numbers*

---

# PART 1 — WHERE WE ARE NOW (v1)

## What is live on the server
- Server: Hetzner 167.233.85.154, user: deploy, path: /home/deploy/FlinkTrade
- Process: bot.py via systemd service flinktrade-bot
- Nginx + Gunicorn + Cloudflare + Fail2ban
- GitHub: github.com/nhcp/FlinkTrade (private)
- URL: flinktrade.com/strategy-lab

## 28 paper strategies — $1,000 each (S21–S28 added June 13 2026)
| # | Name | Coins | Status | P&L (scaled) | Notes |
|---|---|---|---|---|---|
| 1 | Conservative ML+Rules | BTC | Active | $0 | Fixed Jun 2026 — was blocked 56% hours |
| 2 | Multi-Coin Conservative | BTC/ETH/SOL | Active | $0 | ETH/SOL slots dead — Version A BTC only |
| 3 | EMA Trend Following | BTC | Active | $0 | No signal in ranging market |
| 4 | Mean Reversion | BTC | Active | -$93.27 | SL fixed to 1.5×ATR, TP to 3×ATR Jun 2026 |
| 5 | Momentum Scalping | BTC | Active | $0 | No signal in current conditions |
| 6 | Grid Trading | BTC | Active | +$0.29 | 20 levels, $25/level, paused ADX>25 |
| 7 | Momentum Only | BTC/ETH/SOL | Active | -$47.73 | HTF 1H filter added Jun 2026 |
| 8 | ML Only ★ | BTC | Active | -$663.00 | XGBoost ≥58% confidence — 219 trades, 51.6% WR, DRAWDOWN ($336.96) |
| 9 | Sentiment Contrarian | BTC/ETH/SOL | Active | +$30.17 | F&G + MACD, 4H RSI filter added |
| 10 | Aggressive Multi-Coin | BTC/ETH/SOL | Active | -$9.23 | 50% size when 1H ATR ratio >2.0 |
| 11 | SuperTrend + EMA | BTC | Active | -$21.94 | 1H SuperTrend filter added |
| 12 | Bollinger Bands + RSI | BTC | PAUSED | -$124.61 | 0% win rate — regime filter needed |
| 13 | VWAP Crossover | BTC | Active | +$32.02 | 1H EMA filter added |
| 14 | Random Forest ML | BTC | Active | -$142.18 | 70% WR but negative P&L — R:R problem |
| 15 | Ensemble ML | BTC | Active | -$131.31 | 62% avg confidence floor added Jun 2026 |
| 16 | Gradient Boosting ML | BTC | Active | -$127.63 | 48% WR at 70%+ confidence — miscalibrated |
| 17 | WaveTrend Oscillator | BTC/ETH/SOL | Active | $0 | No signal yet |
| 18 | DCA Bot | BTC | Active | $0 | RSI-based buy sizing active |
| 19 | Volatility Breakout | BTC/ETH/SOL | Active | -$47.94 | 1H ATR expansion filter added |
| 20 | Stat Arb BTC/ETH | BTC/ETH | Active | +$7.94 | Correlation gate ≥0.7 active |
| 21 | ML Only 62% | BTC | Active | — | Pure ML ≥62% confidence, 3× notional ($3,000 cap) |
| 22 | ML Only 65% | BTC | Active | — | Pure ML ≥65% confidence, 3× notional |
| 23 | ML Only 70% | BTC | Active | — | Pure ML ≥70% confidence, 3× notional |
| 24 | ML Only 58% 1× | BTC | Active | — | Pure ML ≥58% confidence, 1× notional ($1,000 cap) |
| 25 | ML Only 62% 1× | BTC | Active | — | Pure ML ≥62% confidence, 1× notional |
| 26 | ML Only 65% 1× | BTC | Active | — | Pure ML ≥65% confidence, 1× notional |
| 27 | ML Only 1H | BTC | Active | — | ML ≥58% on 1H candles, 3× notional — testing timeframe |
| 28 | ML Only 4H | BTC | Active | — | ML ≥58% on 4H candles, 3× notional — testing timeframe |

## Risk management — live settings
- Hard stop per position: $40 (4% of $1,000) — file: app/strategy_lab.py HARD_STOP_AMOUNT
- Drawdown protection per strategy: $200 (20% of $1,000) — file: app/strategy_lab.py DRAWDOWN_PROTECTION_THRESHOLD
- Volatile pause: 4 hours after 3% BTC move in 15min — toggle OFF during testing
- Drawdown warning threshold: $900 — file: app/strategy_lab.py line with `< 900`
- Circuit breaker: removed — conflicts with data collection philosophy

## ML models — 3 files
| File | Algorithm | Strategy | Accuracy | Training date |
|---|---|---|---|---|
| data/ml_model.pkl | XGBoost | S8 ML Only | 84.68%* | 2026-06-10 10:47 UTC |
| data/rf_model.pkl | RandomForest | S14 Random Forest | unknown | unknown |
| data/gb_model.pkl | GradientBoosting | S16 Gradient Boosting | unknown | unknown |

84.68% was inflated by random split leakage. Walk-forward (temporal 75/25) = 18.87% — below 55% threshold, model NOT saved. Old leaky model still live on S8.

## Current 15 features — all 5m candles only
| Feature | File | Calculation | Problem |
|---|---|---|---|
| rsi | retrain.py | RSI(14) on 5m close | OK |
| ema9 | retrain.py | EMA(9) on 5m close | Should be ratio: ema9/ema21 |
| ema21 | retrain.py | EMA(21) on 5m close | Should be ratio: ema21/ema50 |
| ema50 | retrain.py | EMA(50) on 5m close | OK as ratio denominator |
| ema200 | retrain.py | EMA(200) on 5m — 1,000min lookback | WRONG: should be 1H EMA200 = 12,000min |
| macd | retrain.py | MACD line (12/26/9) | Should be normalised: macd/close |
| macd_sig | retrain.py | MACD signal line | Should be normalised: macd_sig/close |
| macd_hist | retrain.py | MACD histogram | Should be normalised: macd_hist/close |
| vol_ma | retrain.py | Volume 20-period rolling mean | OK |
| vol_ratio | retrain.py | volume / vol_ma | OK — already a ratio |
| price_chg | retrain.py | (close − open) / open | OK |
| price_chg_3 | retrain.py | 3-candle % change | OK |
| hour | retrain.py | Hour of day 0–23 | OK |
| day_of_week | retrain.py | Day of week 0=Mon | OK |
| current_funding_rate | retrain.py + fetcher.py | Raw from /derivatives/api/v3/tickers | Needs zscore transformation |
| funding_rate_ma | retrain.py | 5-period rolling mean | Weak — needs zscore_24h, zscore_7d |

## Training pipeline — exact state
- File: retrain.py
- Training cache: data/training_data.pkl (97 KB)
- Training log: data/retrain_log.json (last 100 runs)
- Fetch: get_candles('PI_XBTUSD', '5m') — 28 days, 7-day chunks, Kraken API cap ~2,000/request
- Raw candles: ~8,064 → 7,799 clean samples ✅ (chunk boundary + vol_ratio NaN fixes applied June 13; was 1,436 before)
- Split: temporal 75/25 ✅ FIXED June 13 2026 (Train: rows 0–5,849 / Test: rows 5,850–7,799)
- Walk-forward threshold: if len(X) >= 4032 — ✅ NOW TRIGGERED (7,799 > 4,032) — temporal split active
- Label: "first move ±0.5% in next 6 candles (30min) — first event wins" — SPIKE BIAS
- Label classes: SELL=0, HOLD=1, BUY=2
- Backtester: app/backtester.py (211 lines) — tests rules engine only, NOT XGBoost

---

# PART 2 — 6 CONFIRMED PROBLEMS (SPECIFIC)

## Problem 1 — Random Split Causes Temporal Leakage ✅ RESOLVED June 13 2026
**Severity: CRITICAL → RESOLVED**
**File: retrain.py**
**Fix: temporal 75/25 split deployed — see known_issues.md R2**

What is happening: candles from June 10 appear in training while candles from June 8 appear in test. Model sees the future during training. Accuracy is artificially inflated.

Real numbers:
- Reported accuracy: 84.68% in data/retrain_log.json
- Real walk-forward accuracy: estimated 55–65% (unknown until fixed)
- Every metric in data/retrain_log.json is unreliable

Cannot fix alone: needs Problem 2 fixed first (need 4,032+ samples before walk-forward is meaningful).

Fix (apply after Problem 2):
```python
# retrain.py — replace random split with temporal split
# REMOVE this:
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)
# ADD this:
split_idx = int(len(X) * 0.75)
X_train = X.iloc[:split_idx]
X_test  = X.iloc[split_idx:]
y_train = y.iloc[:split_idx]
y_test  = y.iloc[split_idx:]
```

## Problem 2 — Sample Count Myth ✅ RESOLVED June 13 2026
**Severity: CRITICAL → RESOLVED**
**File: retrain.py**
**Reality: 7,799 clean samples (not 1,436) — see known_issues.md R1, R3, R4**

What is happening:
- 28 days × 288 candles/day = 8,064 raw candles
- Minus EMA200 warmup (250 candles) = 7,814 rows
- Minus last 6 rows (no future for labels) = 7,808 rows
- Minus NaN rows from other indicators = ~1,436 clean samples
- Walk-forward needs 4,032 minimum — 1,436 is 35% of minimum
- Walk-forward code exists at "if len(X) >= 4032" — NEVER REACHED

Fix (do this FIRST — before Problem 1):
```python
# retrain.py — change lookback from 28 to 90 days
# CHANGE: days=28 → days=90
# Result: ~25,920 raw candles → ~4,300+ clean samples
# Walk-forward threshold (4,032) will now be crossed

# Also check chunk fetching loop — Kraken caps at ~2,000 candles/request
# Current: 4 chunks of 7 days
# Needed: 13 chunks of 7 days for 90 days
# Verify the chunk loop in retrain.py handles this correctly
```

## Problem 3 — "First Event Wins" Label Creates Spike Bias
**Severity: HIGH**
**File: retrain.py**
**Search for: 0.005 or threshold or label generation block**

What is happening:
- Candle t: BTC = $100,000
- Candle t+2: BTC = $100,505 — label = BUY (0.5% threshold crossed)
- Candle t+6: BTC = $98,000 — trade was actually a loss
- Model learned to predict spike direction, not sustained direction
- Explains gap: 84.68% training accuracy vs 58.8% real paper win rate

Fix Stage 1 — immediate (one-line change):
```python
# retrain.py — replace "first event wins" with terminal return
# REMOVE current logic (approximate):
for i in range(1, 7):
    if close[t+i] >= close[t] * 1.005:
        label = 2; break  # BUY
    elif close[t+i] <= close[t] * 0.995:
        label = 0; break  # SELL
else:
    label = 1  # HOLD

# ADD terminal return:
future_return = (close[t+6] - close[t]) / close[t]
if future_return >= 0.005:
    label = 2   # BUY
elif future_return <= -0.005:
    label = 0   # SELL
else:
    label = 1   # HOLD
```

Fix Stage 2 — end goal (SL/TP simulation label):
```python
# "Does price hit ATR×4 TP before ATR×2 SL in next N candles?"
# Requires ATR pre-computation at every training bar (see below)
atr_at_t = df['atr'].iloc[t]   # ATR(14) pre-computed for every bar
sl = close[t] - (atr_at_t * 2)
tp = close[t] + (atr_at_t * 4)
label = 1  # default HOLD
for i in range(1, 13):  # 13 candles = 65 minutes
    if high[t+i] >= tp:
        label = 2; break   # BUY — TP hit first
    elif low[t+i] <= sl:
        label = 0; break   # SELL — SL hit first

# Pre-computation needed in feature engineering:
df['atr'] = pandas_ta.atr(df['high'], df['low'], df['close'], length=14)
# This requires 14 candles warmup before first usable label
```

## Problem 4 — EMA200 on 5m Is Wrong Signal
**Severity: HIGH**
**File: retrain.py**
**Feature: ema200 — pandas_ta.ema(close_5m, length=200)**

What is happening:
- EMA200 on 5m = 200 × 5min = 1,000min = 16.7 hours lookback
- EMA200 on 1H = 200 × 60min = 12,000min = 8.3 days lookback
- These are completely different signals
- 5m EMA200 flips multiple times per day — measures intraday noise
- 1H EMA200 flips once per several days — measures real trend
- Real 1H trend direction is not represented anywhere in current 15 features

Also: raw EMA values (ema9=63,646, ema21=63,458) are not stationary.
At BTC $30k the values are 30,000. At BTC $100k the values are 100,000.
XGBoost learned from $30k–$100k price range — model degrades as price moves.
Fix: use ratios (ema9/ema21) which are scale-invariant across price regimes.

Fix:
```python
# retrain.py — replace raw EMA200 with 1H EMA200 ratio
# Step 1: fetch 1H candles alongside 5m
candles_1h = get_candles('PI_XBTUSD', '1h', days=90)
ema200_1h = pandas_ta.ema(candles_1h['close'], length=200)

# Step 2: align to 5m index (forward-fill, no lookahead)
df_1h = candles_1h[['timestamp']].assign(ema200_1h=ema200_1h)
df_5m = pd.merge_asof(df_5m, df_1h, on='timestamp', direction='backward')

# Step 3: replace raw value with ratio (scale-invariant)
df_5m['ema200_1h_ratio'] = df_5m['close'] / df_5m['ema200_1h']

# Step 4: also fix other raw EMAs to ratios
df_5m['ema9_21_ratio']  = df_5m['ema9']  / df_5m['ema21']   # trend direction
df_5m['ema21_50_ratio'] = df_5m['ema21'] / df_5m['ema50']   # momentum

# Step 5: also normalise MACD values
df_5m['macd_hist_norm'] = df_5m['macd_hist'] / df_5m['close']

# Step 6: update FEATURES list — remove raw, add ratios
FEATURES = [
    'rsi', 'ema9_21_ratio', 'ema21_50_ratio', 'ema200_1h_ratio',
    'macd_hist_norm', 'vol_ratio', 'price_chg', 'price_chg_3',
    'hour', 'day_of_week', 'funding_zscore_24h', 'funding_rate_ma'
]
```

## Problem 5 — Backtester Does Not Test XGBoost
**Severity: HIGH**
**File: app/backtester.py (211 lines)**

What is happening:
- Backtester uses rules engine signals (EMA200 trend + MACD crossover + RSI + volume)
- XGBoost model (data/ml_model.pkl) is never loaded or called in backtester.py
- No fees, slippage, or funding simulated
- S8 ML Only shows +$150.80 paper P&L — but real net P&L after costs is unknown

Real cost impact on S8 (103 trades, ~$1,000 positions):
- Kraken taker fee: 0.075% × 2 sides × $1,000 × 103 trades = $154.50 in fees
- Slippage estimate: 0.05% × 2 × $1,000 × 103 = $103.00
- Total estimated cost: ~$257.50
- If gross P&L is +$150.80, net P&L after costs is approximately -$107

This means S8 may currently be UNPROFITABLE after real costs — unknown until backtested.

Fix — add to app/backtester.py:
```python
def backtest_ml_model(
    model_path='data/ml_model.pkl',
    feature_df=None,
    price_df=None,
    confidence_threshold=0.58,
    fee_rate=0.00075,       # Kraken taker 0.075%
    slippage_rate=0.0005,   # 0.05% slippage estimate
    funding_interval_h=4    # Kraken funding every 4 hours
):
    import joblib
    model = joblib.load(model_path)
    probs = model.predict_proba(feature_df)
    pred_classes = probs.argmax(axis=1)
    confidences = probs.max(axis=1)

    trades = []
    position = None

    for i in range(len(feature_df)):
        price = price_df['close'].iloc[i]
        funding = price_df['funding_rate'].iloc[i]
        signal = pred_classes[i]
        conf = confidences[i]

        # Only trade above confidence threshold
        if conf < confidence_threshold:
            signal = 1  # force HOLD

        if signal == 2 and position is None:  # BUY entry
            entry = price * (1 + slippage_rate)
            position = {
                'entry': entry,
                'entry_fee': entry * fee_rate,
                'bars': 0,
                'funding_paid': 0.0
            }

        elif signal == 0 and position is not None:  # SELL exit
            exit_p = price * (1 - slippage_rate)
            exit_fee = exit_p * fee_rate
            funding_cost = (position['bars'] / (funding_interval_h * 12)) * abs(funding) * price
            gross = exit_p - position['entry']
            net = gross - position['entry_fee'] - exit_fee - funding_cost
            trades.append({
                'gross_pnl': gross,
                'net_pnl': net,
                'fees': position['entry_fee'] + exit_fee,
                'funding': funding_cost,
                'bars_held': position['bars']
            })
            position = None

        if position:
            position['bars'] += 1

    # Metrics
    net_pnls = [t['net_pnl'] for t in trades]
    wins = [p for p in net_pnls if p > 0]
    losses = [p for p in net_pnls if p <= 0]
    total_pnl = sum(net_pnls)
    win_rate = len(wins) / len(trades) if trades else 0
    avg_win = sum(wins) / len(wins) if wins else 0
    avg_loss = sum(losses) / len(losses) if losses else 0
    profit_factor = abs(sum(wins) / sum(losses)) if losses else float('inf')
    sharpe = (sum(net_pnls) / (pd.Series(net_pnls).std() + 1e-9)) * (252 ** 0.5)

    return {
        'total_trades': len(trades),
        'win_rate': win_rate,
        'total_net_pnl': total_pnl,
        'profit_factor': profit_factor,
        'sharpe_ratio': sharpe,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'total_fees': sum(t['fees'] for t in trades),
        'total_funding': sum(t['funding'] for t in trades),
        'trades': trades
    }
```

## Problem 6 — No Open Interest Data
**Severity: HIGH**
**File: retrain.py — no OI fetch anywhere**
**File: app/fetcher.py — no OI endpoint called**
**Available but unused: /derivatives/api/v3/tickers returns openInterest field**

What is happening:
- OI tells you if a BTC move is a real trend or a squeeze
- Price ↑ + OI ↑ = new longs entering = real trend
- Price ↑ + OI ↓ = shorts covering = squeeze, likely reverses
- Price ↓ + OI ↑ = new shorts entering = bearish conviction
- Price ↓ + OI ↓ = profit taking = trend weakening
- Without OI the model cannot distinguish real trends from temporary squeezes
- Every professional BTC futures model uses OI as a primary feature

Blocker: /derivatives/api/v3/tickers returns LIVE OI only — no historical data.
Training requires 90 days of 5m historical OI — does not exist.

Resolution — start collecting NOW (free, takes 90 days):
```python
# Add to bot.py — runs every 5 minutes alongside existing bot loop
# OR add as separate cron job: */5 * * * * /home/deploy/FlinkTrade/venv/bin/python collect_oi.py

import requests, csv
from datetime import datetime
from pathlib import Path

def collect_oi_and_funding():
    """Collect OI and funding rate every 5 minutes to data/oi_funding_history.csv"""
    try:
        r = requests.get(
            'https://futures.kraken.com/derivatives/api/v3/tickers',
            timeout=10
        )
        data = r.json()
        for ticker in data.get('tickers', []):
            if ticker['symbol'] == 'PI_XBTUSD':
                row = [
                    datetime.utcnow().isoformat(),
                    ticker.get('openInterest', ''),
                    ticker.get('fundingRate', ''),
                    ticker.get('markPrice', ''),
                    ticker.get('last', '')
                ]
                csv_path = Path('data/oi_funding_history.csv')
                write_header = not csv_path.exists()
                with open(csv_path, 'a', newline='') as f:
                    writer = csv.writer(f)
                    if write_header:
                        writer.writerow(['timestamp', 'open_interest',
                                        'funding_rate', 'mark_price', 'last_price'])
                    writer.writerow(row)
                break
    except Exception as e:
        print(f'OI collection error: {e}')
```

Resolution — source historically (fast, costs money):
- Coinalyze.net — has Kraken historical OI at 5m resolution, reasonable price
- Glassnode — institutional grade, more expensive
- Budget: 1–2 weeks for sourcing, cleaning, and aligning to existing 5m candle index

OI features to build once 90 days of data collected:
```python
# In retrain.py feature engineering:
df['oi_change_5m']       = df['open_interest'].diff(1)              # 5min delta
df['oi_change_1h']       = df['open_interest'].diff(12)             # 1hr delta (12×5m)
df['oi_acceleration']    = df['oi_change_5m'].diff(1)               # rate of change
df['oi_ratio']           = df['open_interest'] / df['open_interest'].rolling(12).mean()

# Key signal: OI vs price divergence
df['price_dir']          = np.sign(df['close'].diff(1))
df['oi_dir']             = np.sign(df['oi_change_5m'])
df['oi_price_divergence'] = df['price_dir'] * df['oi_dir']
# +1 = price and OI moving same direction = trend confirmation
# -1 = price and OI moving opposite = squeeze or reversal signal

# Funding transformation (works on existing data — no historical gap):
df['funding_zscore_24h'] = (
    (df['funding_rate'] - df['funding_rate'].rolling(288).mean())
    / (df['funding_rate'].rolling(288).std() + 1e-9)
)  # 288 = 24h × 12 bars/hour
df['funding_zscore_7d']  = (
    (df['funding_rate'] - df['funding_rate'].rolling(2016).mean())
    / (df['funding_rate'].rolling(2016).std() + 1e-9)
)  # 2016 = 7d × 288
df['funding_momentum']   = df['funding_rate'].diff(12)  # 1hr momentum
df['funding_extreme']    = (df['funding_zscore_24h'].abs() > 2).astype(int)
```

---

# PART 3 — V2 PLAN (SPECIFIC)

## Architecture decision — confirmed by Claude Code AND ChatGPT
**Meta model removed from v2. Moved to v3.**

Three specialist models each need own historical features, own valid labels,
own walk-forward validation = 3× pipeline work before any of them can be tested.
Fix single model first. Meta model only after single model proves real edge.

v2 = one strong XGBoost model + 90 days data + walk-forward validation + ML-aware backtester.

## Timeline — honest
- Calendar time: 6–9 months (part-time, baby arriving July 2026, Ironhack bootcamp)
- Actual working time: 3–4 months
- Longest delay risk: OI historical data sourcing (unpredictable, 1–4 weeks)
- Second longest: debugging leakage issues after walk-forward shows lower accuracy

## Gate to start v2
- [ ] S8 reaches ~500 paper trades (currently 219 as of June 13 — est. ~2 weeks)
- [ ] A/B deployment complete (Bot A no SL vs Bot B with ATR SL)
- [ ] Decision made on OI historical data source
- [x] OI/funding collection script running — scripts/collect_oi_funding.py, cron */5, started June 13 2026

## Fix order — STRICT — do not reorder

### P1a — Extend training to 90 days (do first — enables everything else)
- File: retrain.py
- Change: lookback 28 days → 90 days
- Check: chunk fetching loop handles 13 chunks (not 4)
- Result: ~4,300+ clean samples — walk-forward becomes possible
- Verify: print(f"Clean samples: {len(X)}") must show ≥4,032

### P1b — Walk-forward validation ✅ COMPLETED June 13 2026
- File: retrain.py
- Change: replace train_test_split with temporal split (code in Problem 1 above)
- Measure: print real S8 walk-forward Sharpe to data/retrain_log.json
- Expected: accuracy will drop from 84.68% — this is correct, not a failure
- This number becomes the official baseline that v2 must beat

### P1c — Feature importance logging ✅ COMPLETED June 13 2026
- File: retrain.py
- Add after model.fit():
```python
importances = dict(zip(FEATURES, model.feature_importances_))
sorted_imp = sorted(importances.items(), key=lambda x: x[1], reverse=True)
# Append to retrain_log.json alongside accuracy
log_entry['feature_importances'] = sorted_imp
```
- This tells you which of the 15 features actually matter
- If ema200 (5m proxy) ranks high it confirms it's overfitting to wrong signal

### P2.5 — Locked holdout partition (run BEFORE any P2 retraining)
- File: retrain.py
- Reserve last 20% of data as untouchable holdout (est. Nov–Dec 2026 candles)
- Never include in training or validation during development
- Only evaluate against holdout ONCE — when v2 is complete
- Prevents research overfitting / multiple hypothesis bias (ChatGPT critical finding)

**Wait for:** S8 ~500 trades (currently 219) AND S27/S28 1H/4H direction confirmed (3 weeks)

### P2a — Terminal return label (after P2.5 and wait gates cleared)
- File: retrain.py
- Change: replace "first event wins" with close[t+6] vs close[t] (code in Problem 3 above)
- Expect: class distribution will change — more HOLD labels likely

### P2b — EMA200 and ratio fixes (after P2a confirmed)
- File: retrain.py
- Changes: ema200_1h_ratio, ema9_21_ratio, ema21_50_ratio, macd_hist_norm (code in Problem 4 above)
- Update FEATURES list — remove raw values, add ratios

### P2c — Regime-based training validation (ChatGPT addition)
- File: retrain.py
- After building training set, verify it contains all three regimes:
```python
# Check regime coverage in training and test sets
from app.strategy_lab import _regime_cache
# Map each training bar's timestamp to its regime
# Ensure train set has bull + bear + sideways samples
# Ensure test set has all three regimes
# BTC is regime-driven — a test set of only ranging bars
# cannot validate trending performance
print(f"Train regime distribution: {train_regime_counts}")
print(f"Test regime distribution: {test_regime_counts}")
# If test set has <10% of any regime, flag as incomplete validation
```

### P3a — ML-aware backtester (after P2 confirmed)
- File: app/backtester.py
- Add: backtest_ml_model() function (full code in Problem 5 above)
- Run on data/ml_model.pkl with 90-day feature DataFrame
- Report: total net P&L after fees (0.075%), slippage (0.05%), funding
- This is the first time real profitability will be known

### P3b — Position sizing validation (ChatGPT addition — add with P3a)
- File: app/backtester.py
- Add to backtest_ml_model():
```python
# Check: does sizing survive volatile regimes?
# Current: 2% risk per trade, ATR-based SL
# Add: max simultaneous exposure check
# Add: regime-conditional position scaling
# If ADX > 30 (trending) → reduce size to 50% of normal
# If ATR_ratio > 1.5 (volatile) → reduce size to 75% of normal
# Prevents correlated losses when multiple strategies fire simultaneously
```

### P3c — Feature drift monitoring (ChatGPT addition — add before going live)
- New file: app/drift_monitor.py
- Purpose: detect when live feature distributions diverge from training distributions
```python
# Population Stability Index (PSI) per feature
# Run every 24 hours, compare last 7 days of live features
# to training feature distributions
# Alert threshold: PSI > 0.2 for any feature = model likely degraded
# Log to data/drift_log.json
# Send Resend email alert when threshold crossed
def compute_psi(expected, actual, buckets=10):
    breakpoints = np.percentile(expected, np.linspace(0, 100, buckets+1))
    expected_pcts = np.histogram(expected, bins=breakpoints)[0] / len(expected)
    actual_pcts = np.histogram(actual, bins=breakpoints)[0] / len(actual)
    psi = np.sum((actual_pcts - expected_pcts) * np.log((actual_pcts + 1e-6) / (expected_pcts + 1e-6)))
    return psi
```

### P4 — New features (only after P1–P3 confirmed and OI data collected)
- Add to retrain.py FEATURES list:
  - oi_change_5m, oi_change_1h, oi_acceleration, oi_price_divergence (need historical OI)
  - funding_zscore_24h, funding_zscore_7d, funding_momentum, funding_extreme (can do now)
  - rsi_1h, bb_pos_4h, atr_ratio_4h, regime_encoded (already in regime cache — zero new API calls)

## Gate to v3
The improved single model (after all P1–P4 fixes) must beat original S8 in:
- Walk-forward Sharpe ratio (vs baseline measured in P1b)
- ML-aware backtest net P&L after all costs (vs ~-$107 estimated current)

If it does not beat baseline: diagnose before adding complexity.

---

# PART 4 — V3 PLAN (SPECIFIC)

**Timeline: 12–18 months calendar**
**Gate from v2: single model walk-forward Sharpe confirmed positive**

## Meta model architecture — 3 specialists + 1 arbiter

### Model A — Trend specialist
- File: data/model_trend.pkl
- Algorithm: LightGBM (faster than XGBoost for sequential features)
- Features: ema9_21_ratio, ema21_50_ratio, ema200_1h_ratio, macd_hist_norm, adx_4h, price_chg, rsi_1h
- Label: same walk-forward SL/TP simulation label as v2
- Question: "Will the current trend continue for the next 30 minutes?"

### Model B — Funding/OI specialist
- File: data/model_fundingoi.pkl
- Algorithm: XGBoost
- Features: funding_zscore_24h, funding_zscore_7d, funding_momentum, funding_extreme, oi_change_5m, oi_change_1h, oi_acceleration, oi_price_divergence
- Requires: 90 days of historical OI + funding (Gap 1 and Gap 2 resolved)
- Question: "Is the market overcrowded or is new conviction entering?"

### Model C — Volatility specialist
- File: data/model_volatility.pkl
- Algorithm: XGBoost
- Features: atr_ratio_4h, vol_ratio, bb_pos_4h, regime_encoded, funding_extreme, oi_acceleration
- Question: "Is volatility expanding or contracting in the next 30 minutes?"

### Meta arbiter
- File: data/model_meta.pkl
- Algorithm: XGBoost
- Inputs: [modelA_signal, modelA_conf, modelB_signal, modelB_conf, modelC_signal, modelC_conf, regime_encoded, atr_ratio_4h, adx_4h]
- Output: final_direction (0/1/2) + confidence
- Training: walk-forward on outputs of A+B+C — NOT on raw features
- Question: "Given what all three specialists say, what should I do?"

## New data sources for v3
- Order book: Kraken WebSocket API wss://futures.kraken.com/ws/v1
  - Top 10 bid/ask levels every 5 seconds
  - Features: imbalance_10 (bids vs asks), depth_ratio, spread_bps
- Liquidations: Kraken /derivatives/api/v3/leveragebuybacks or exchange liquidation feed
  - Features: long_liq_pressure_1h, short_liq_pressure_1h, liq_cluster_score
- Trade flow: Kraken trade feed via WebSocket
  - Features: aggressive_buy_ratio_5m, buy_sell_delta_5m

## Infrastructure additions for v3
- PostgreSQL + TimescaleDB: replace state.json for trade history
  - Table: strategy_trades (id, strategy_id, entry_time, exit_time, pnl, features_at_entry)
  - Table: model_predictions (timestamp, model, signal, confidence, actual_outcome)
  - Table: feature_history (timestamp, feature_name, value) — enables drift monitoring
- MLflow: track all experiments
  - Log: model version, training dates, features used, walk-forward metrics, hyperparameters
  - Compare: v2 baseline vs v3 specialists vs v3 meta

## Gate to v4
- Multi-agent walk-forward Sharpe > v2 single model Sharpe
- Optuna hyperparameter tuning run on all 4 models before proceeding
- Feature drift monitoring active and validated

---

# PART 5 — V4 PLAN

**Timeline: 2–3 years**
**Gate from v3: 3+ months positive paper trading Sharpe**

## Execution infrastructure
- FastAPI replaces Flask — async, faster, better suited for high-frequency signals
- Redis — cache latest signal per strategy, avoid recomputing on every request
- Docker — containerise bot, strategy lab, data pipeline separately
- Kubernetes — orchestrate containers, auto-restart on failure
- Bybit and OKX — multi-exchange via ccxt (already installed in venv)
- Next.js — replace Flask Jinja2 templates with proper React frontend

## Reinforcement learning
- PPO via Stable Baselines 3:
  - Responsibility: position sizing per trade, capital allocation per strategy
  - Input state: [signal, confidence, regime, atr_ratio, current_drawdown, portfolio_exposure]
  - Action space: [position_size_multiplier 0.0–2.0]
  - Reward: risk-adjusted return (Sharpe increment per step)
  - Training: requires 100,000+ episodes — only viable with v1–v3 paper trade history
- SAC via Stable Baselines 3:
  - Responsibility: dynamic SL/TP adjustment, scaling in/out
  - Input state: [open_position_pnl, current_atr, bars_held, regime, oi_divergence]
  - Action space: [sl_multiplier 0.5–3.0, tp_multiplier 1.0–6.0, hold/scale/exit]
  - Walk-forward RL validation required — same discipline as ML models

## Gate to live trading
All of the following must be true:
- v3 walk-forward Sharpe positive for 3+ consecutive months
- ML-aware backtester shows positive expectancy after fees (0.075%), slippage (0.05%), funding
- Latency impact measured and below 100ms for signal-to-order
- Partial fill rate estimated and position sizing adjusted
- Liquidation risk modelled — maximum leverage validated against ATR regime
- Kill switch tested: stops all positions within 30 seconds
- Emergency shutdown tested: disconnects from exchange safely
- Feature drift monitoring active with email alerts
- Maximum live capital: start with €1,000 real, scale only after 3 profitable live months

---

# PART 6 — KEY PRINCIPLES

1. Fix foundation before adding features — leaky validation gives false confidence
2. Edge = better data + correct validation + realistic cost simulation — not more models
3. Walk-forward only — never random split on time-series data
4. Gate every version — no automatic progression without measurable improvement
5. OI is the highest-value missing signal — resolve historical gap FIRST (start collecting NOW)
6. RL is last — needs hundreds of thousands of training episodes and proven signal quality
7. Accuracy is not profitability — always measure P&L after fees (0.075%), slippage (0.05%), funding
8. Transformer is wrong for tabular financial data — use XGBoost or LightGBM
9. Meta model needs working single model first — do not coordinate broken signals
10. Complexity kills — adding agents before proving edge makes debugging impossible
11. Ratios not raw values — ema9/ema21 not raw ema9 — scale-invariant across BTC price regimes
12. Regime coverage — training and test sets must include bull, bear, and sideways conditions

---

# PART 7 — BIGGEST RISK

**Increasing system complexity before proving edge exists.**

Confirmed independently by Claude Code and ChatGPT.

Symptoms:
- Adding OI features before fixing walk-forward split
- Adding meta model before single model is validated
- Adding specialist agents before meta model is validated
- Adding RL before any of the above

Why it kills projects:
- Complexity increases variance — harder to tell what is working
- Debugging becomes impossible — too many moving parts
- False confidence grows — "surely this new feature will fix it"
- You never isolate what actually works

The discipline rule: never proceed to the next phase without clearing the gate.
If the gate is not cleared, diagnose why before adding complexity.

---

# PART 8 — IMMEDIATE ACTION ITEMS

Before writing any v2 code:

- [x] OI/funding collection started June 13 2026 — scripts/collect_oi_funding.py, cron */5, confirmed 4 rows at 13:15 UTC
      Ready for Prompt 8: September 11 2026 (≥25,920 rows)

- [x] Decided on OI source: collecting own data (free, scripts/collect_oi_funding.py) — Coinalyze not needed

- [ ] Wait for S8 ~500 paper trades — currently 219 (June 13), need ~281 more (est. ~2 weeks)

- [ ] Complete A/B deployment:
      Bot A (flinktrade.com): current bot, no ATR SL
      Bot B (b.flinktrade.com): same code + ATR SL enabled
      Compare after 3–4 weeks

- [x] P1b walk-forward split deployed June 13 2026 — honest baseline: 18.87% (temporal 75/25)
      Old leaky model still on S8 — new model failed 55% threshold, will replace after P2a

- [ ] Wait for S27/S28 (1H/4H) to show direction before starting P2a (est. 3 weeks)

- [ ] After gates cleared: run P2.5 (locked holdout) then P2a (label + feature overhaul)

---

# PART 9 — LIVE OBSERVATIONS

## Observation — June 13 2026

**S14/S15/S16 fee bleed pattern confirmed**

S14 (RF), S15 (Ensemble), S16 (GB) all losing at similar rates despite different algorithms:
- S14 Random Forest: 58.6% WR, -$132.77 (70 trades)
- S15 Ensemble: 56.9% WR, -$151.20 (51 trades)
- S16 Gradient Boosting: 54.7% WR, -$112.89 (64 trades)

Hypothesis: problem is fee structure and R:R ratio, not model quality. If models were broken, different algorithms would diverge. Similarity suggests all three are profitable before costs but costs are eating the edge.

Estimated fee burden per strategy at 0.075% × 2 sides × ~$1,000:
- S14: ~$105 on 70 trades
- S15: ~$77 on 51 trades
- S16: ~$96 on 64 trades

Implication for v2: fixing SL/TP simulation label and measuring real costs in backtester (Prompts 6 and 7) should fix all three simultaneously without algorithm changes.

**Two improvements deployed — June 13 2026**

1. OI + funding collection started — `data/oi_funding_history.csv` now collecting every 5 minutes via crontab. Ready for Prompt 8 after 90 days (earliest September 11 2026).
   Check: `wc -l data/oi_funding_history.csv` needs ≥25,920 rows before running Prompt 8.

2. Realistic costs now applied to all trades:
   - Taker fee: 0.075% per side
   - Slippage: 0.05% per side
   - Spread: 0.02% per side
   - Funding: wall-clock elapsed ÷ 4h × rate
   - Total round trip: ~0.30% per trade
   - On $1,000 position: ~$3 per trade
   Strategy detail page now shows Gross P&L / Total Costs / Net P&L.
   Historical trades (pre June 13) show gross only — no cost data.

**S8 gate progress**

S8 at 219 trades — v2 gate (500 trades) estimated ~2 weeks at current rate. Balance: $336.96. Drawdown badge showing.

**Market regime**

ADX dropped to 19.69 — ranging market returned.
Regime filters working correctly — trend strategies (S3, S5) correctly firing 0 trades.
S4 Mean Reversion win rate improved 61.9% → 64.0%.
S6 Grid resumed with 81.8% win rate in ranging conditions.

---

## Observation — June 13 2026 (continued)

**Honest baseline established**

Walk-forward (temporal 75/25) accuracy: 18.87%
- Train: 5,849 samples, Test: 1,950 samples
- Label distribution: HOLD 83.8%, SELL 9.0%, BUY 6.9%
- Model NOT saved — failed 55% minimum threshold
- Old leaky model (84.68% fake) still running on S8

Feature importances confirm two structural problems:
- day_of_week (0.097) and hour (0.090) rank above real indicators → model learned calendar patterns
- current_funding_rate (0.000) and funding_rate_ma (0.000) completely useless features
- Raw EMAs (ema21: 0.108, ema9: 0.108) not stationary across BTC price regimes

**Real trading costs confirmed**

Cost structure validated on all new trades from June 13:
- Taker fee: 0.075% per side (Kraken rate)
- Slippage: 0.05% per side (30-second tick lag)
- Spread: 0.02% per side (PI_XBTUSD typical)
- Funding: wall-clock elapsed ÷ 4h × rate × notional
- Round trip at $3,000 notional: ~$8.70/trade (S8, S21–S28)
- Round trip at $1,000 notional: ~$2.90/trade (S24, S25, S26)
- Historical trades (pre June 13) show gross only — cost modal shows "not available"

**S21–S28 variant strategies launched**

Deployed to answer three questions in 3 weeks:
- Q1 (S21–S23 vs S8): Does higher ML confidence threshold fix S8?
- Q2 (S24–S26 vs S8): Does 1× position sizing outperform 3×?
- Q3 (S27–S28 vs S8): Does 1H/4H timeframe avoid the 5m fee problem?

Early readings (June 13, 2–3 trades each):
- S21 (62%): -$21.70, S22 (65%): -$18.93 — higher threshold not helping yet
- S24 (58% 1×): -$7.24, S25 (62% 1×): -$7.19 — lower costs but still losing
- S27 (1H): 0 trades — 1H candles fire less frequently (expected)
- S28 (4H): 0 trades — same

---

# PART 10 — 4-REVIEWER COMPARISON

*Sources: Claude Code (CC), Claude/Anthropic (C), ChatGPT (GPT), Gemini (G) — June 13 2026*

| Issue | CC | C | GPT | G |
|---|---|---|---|---|
| Random split leakage | ✅ | ✅ | ✅ | ✅ |
| OI missing signal | ✅ | ✅ | ✅ | — |
| Label spike bias | ✅ | ✅ | ✅ | ✅ |
| EMA200 wrong timeframe | ✅ | ✅ | — | — |
| 5m fee structure impossible | — | — | — | ✅ |
| Triple-barrier label | — | — | — | ✅ |
| Pivot to 1H/4H timeframe | — | — | partial | ✅ |
| Research overfitting risk | — | — | ✅ | — |
| Locked holdout partition | — | — | ✅ | — |
| Time fragmentation risk | — | — | ✅ | ✅ |
| Profit factor metric | — | — | ✅ | — |
| Market structure features | — | — | ✅ | — |
| SQLite vs JSON at scale | — | — | ✅ | ✅ |
| Raw EMA non-stationarity | ✅ | ✅ | ✅ | — |

**Consensus score by issue:**
- Random split + OI + label bias: all 4 reviewers agree → highest priority
- 5m timeframe problem: only Gemini flagged → testing via S27/S28
- Research overfitting: only ChatGPT flagged → added as P2.5

---

# PART 11 — UPDATED GATES

## Gate to start P2a
- [ ] S8 reaches ~500 trades (currently 219 — est. 2 weeks)
- [ ] S27/S28 (1H/4H) show direction — confirms whether to pivot timeframe (3 weeks)
- [x] OI collection confirmed running (June 13 2026)
- [ ] P2.5 locked holdout partition created FIRST (before any retraining)

## Gate to v3
- [ ] Walk-forward accuracy > 55% after P2a (currently 18.87%)
- [ ] Profit factor > 1.3 (ChatGPT gate)
- [ ] Net P&L positive in ML-aware backtest (P3a)
- [ ] If accuracy > 55% but P&L negative → pivot to 1H timeframe (S27/S28 will confirm)

## Decision tree after P2a retrain
| Accuracy | P&L | Action |
|---|---|---|
| < 50% | any | Diagnose features/data quality first |
| 50–55% | any | Add OI features, retest |
| > 55% | positive | Proceed to v3 |
| > 55% | negative | Pivot to 1H timeframe (S27/S28 results guide this) |

## Gate to live trading
- [ ] 3+ months positive paper Sharpe (sustained, not one lucky month)
- [ ] Profit factor > 1.5 sustained
- [ ] Max drawdown < 10%
- [ ] ML-aware backtester shows positive net P&L after all costs
- [ ] Kill switch tested (stops all positions in < 30 seconds)
- [ ] Feature drift monitor active and validated (PSI < 0.1 for all features)
- [ ] Start with €1,000 real — scale only after 3 profitable live months

---

# PART 12 — REALISTIC RETURN TARGETS

*Based on 4-reviewer consensus — June 13 2026*

| Timeline | Target | Gate |
|---|---|---|
| 3–4 months | Break even | P2a + 1H timeframe pivot |
| 6–9 months | 5–10% monthly | v2 + OI features |
| 12–18 months | 10–20% monthly | v3 + meta model |
| 2+ years | 20–30% monthly | v4 optimised |

**Context:** Best quant hedge funds average 20–30% **annually**. 50% monthly is not realistic consistently. Target break-even first.

---

# PART 13 — PENDING NON-TECHNICAL TASKS

- [ ] Reddit launch post for FlinkTrade
- [ ] IC Markets IB registration
- [ ] SEO meta tags for flinktrade.com
- [ ] Bildungsgutschein Bewilligungsbescheid from Herr Frömel (Ironhack bootcamp)
- [ ] Niederlassungserlaubnis — case with Holger Lörner, resubmitted April 2026

---

*File: FlinkTrade_Roadmap.md*
*Last updated: June 13 2026*
*Version: 4.1 — updated with honest walk-forward baseline, 28 strategies, 4-reviewer findings*
*Sources: Claude Code (full codebase audit), Claude/Anthropic, ChatGPT, Gemini*
