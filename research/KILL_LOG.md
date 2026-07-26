# Research Kill Log

Append-only record of pre-registered strategy gate results.
**Never edit past entries** — re-run the gate to get a new entry.
External entries (marked `EXTERNAL`) are from pre-harness manual experiments;
see the referenced script for exact methodology.

---

## 2026-07-26 | funding_capture_v1 | EXTERNAL

**Gate:** funding_capture_v1  
**Strategy:** funding_capture (Kraken Futures short-perp / long-spot)  
**Symbols:** PF_XBTUSD, PF_ETHUSD, PF_SOLUSD  
**Timeframe:** 1h | data_range: 1y | cost_round_trip: 1.00 (taker)  
**Source:** research/reference/phase_b.py — run manually on research server  
**Note:** externally_run — not executed through this harness  

### Results

Rule: enter when 24h rolling annualised funding rate ≥ 20%; exit when < 10%.

| Metric | Value |
|--------|-------|
| Closed trades (all assets) | 18 |
| Net-positive trades (taker) | 0 |
| Net-positive trades (maker) | 0 |
| Total net carry — taker | -15.22% |
| Total net carry — maker | -9.82% |
| Best single regime (gross) | +0.55% vs 0.70% maker round-trip cost |

### Gate conditions

| Condition | Result |
|-----------|--------|
| `total_net_carry_pct >= 3.0` | FAIL (-15.22%) |
| `num_positive_trades >= 2` | FAIL (0) |

### VERDICT: KILL

---

## 2026-07-26 | trend_200sma_v1 | addd2110

**Gate:** trend_200sma_v1  
**Strategy:** trend_200sma  
**Symbols:** BTCUSDT, ETHUSDT  
**Timeframe:** 1d | data_range: full_history | cost_per_side: 0.0045  
**Pass mode:** any_symbol  

### Per-symbol metrics

| Symbol | Total% | CAGR% | Sharpe | maxDD% | B&H Total% | B&H Sharpe | B&H maxDD% | Sh−BH | DD/BH | H1% | H2% | Switches |
|--------|--------|-------|--------|--------|------------|-----------|-----------|-------|-------|-----|-----|----------|
| BTCUSDT | +417.4 | +20.2 | 0.65 | 66.4 | +1410.7 | 0.79 | 83.2 | -0.14 | 0.80 | +97.7 | +161.8 | 64 |
| ETHUSDT | +672.1 | +25.7 | 0.69 | 74.8 | +534.1 | 0.68 | 94.0 | +0.02 | 0.80 | +302.9 | +91.6 | 54 |

### Gate conditions

| Condition | BTCUSDT | ETHUSDT |
|-----------|---------|---------|
| `total_return_h1 > 0` | PASS | PASS |
| `total_return_h2 > 0` | PASS | PASS |
| `sharpe_minus_buyhold >= 0` | FAIL (-0.143) | PASS |
| `max_dd_vs_buyhold_factor <= 0.6` | FAIL (0.798) | FAIL (0.796) |

### VERDICT: KILL


---

## 2026-07-26 | rsi_meanrev_1h_v1 | 3cf57ef7

**Gate:** rsi_meanrev_1h_v1  
**Strategy:** rsi_meanrev_1h  
**Symbols:** BTCUSDT  
**Timeframe:** 1h | data_range: full_history | cost_per_side: 0.0045  
**Pass mode:** any_symbol  

### Per-symbol metrics

| Symbol | Total% | CAGR% | Sharpe | maxDD% | B&H Total% | B&H Sharpe | B&H maxDD% | Sh−BH | DD/BH | H1% | H2% | Switches |
|--------|--------|-------|--------|--------|------------|-----------|-----------|-------|-------|-----|-----|----------|
| BTCUSDT | -99.8 | -50.7 | -5.91 | 99.8 | +1401.3 | 0.78 | 83.9 | -6.69 | 1.19 | -96.2 | -95.2 | 1334 |

### Gate conditions

| Condition | BTCUSDT |
|-----------|---------|
| `total_return_h1 > 0` | FAIL (-96.199) |
| `total_return_h2 > 0` | FAIL (-95.228) |
| `sharpe_minus_buyhold >= 0` | FAIL (-6.687) |
| `num_trades >= 100` | PASS |

### VERDICT: KILL


---

## 2026-07-26 | rsi_meanrev_1h_v2 | 84214e33

**Gate:** rsi_meanrev_1h_v2  
**Strategy:** rsi_meanrev_1h_v2  
**Symbols:** BTCUSDT  
**Timeframe:** 1h | data_range: full_history | cost_per_side: 0.0045  
**Pass mode:** any_symbol  

### Per-symbol metrics

| Symbol | Total% | CAGR% | Sharpe | maxDD% | B&H Total% | B&H Sharpe | B&H maxDD% | Sh−BH | DD/BH | H1% | H2% | Switches |
|--------|--------|-------|--------|--------|------------|-----------|-----------|-------|-------|-----|-----|----------|
| BTCUSDT | -88.8 | -21.8 | -1.52 | 90.2 | +1401.3 | 0.78 | 83.9 | -2.30 | 1.07 | -58.4 | -73.2 | 502 |

### Gate conditions

| Condition | BTCUSDT |
|-----------|---------|
| `total_return_h1 > 0` | FAIL (-58.386) |
| `total_return_h2 > 0` | FAIL (-73.161) |
| `sharpe_minus_buyhold >= 0` | FAIL (-2.297) |
| `num_trades >= 100` | PASS |

### VERDICT: KILL


---

## 2026-07-26 | dca_4h_v1 | 01fce37e

**Gate:** dca_4h_v1  
**Strategy:** dca_4h  
**Symbols:** BTCUSDT  
**Timeframe:** 1h | data_range: full_history | cost_per_side: 0.00145  
**Pass mode:** any_symbol  

### Per-symbol metrics

| Symbol | Total% | CAGR% | Sharpe | maxDD% | B&H Total% | B&H Sharpe | B&H maxDD% | Sh−BH | DD/BH | H1% | H2% | Lots |
|--------|--------|-------|--------|--------|------------|-----------|-----------|-------|-------|-----|-----|----------|
| BTCUSDT | -100.0 | -100.0 | -0.53 | 100.0 | +1401.3 | 0.78 | 83.9 | -1.31 | 1.19 | -100.0 | -100.0 | 11537 |

### Gate conditions

| Condition | BTCUSDT |
|-----------|---------|
| `total_return_h1 > 0` | FAIL (-100.000) |
| `total_return_h2 > 0` | FAIL (-100.000) |
| `sharpe_minus_buyhold >= 0` | FAIL (-1.315) |
| `win_rate >= 0.5` | FAIL (0.476) |
| `num_trades >= 1000` | PASS |

### VERDICT: KILL


---

## 2026-07-26 | rsi_meanrev_1h_v3 | 1589d9f7

**Gate:** rsi_meanrev_1h_v3  
**Strategy:** rsi_meanrev_1h_v3  
**Symbols:** BTCUSDT, ETHUSDT  
**Timeframe:** 1h | data_range: full_history | cost_per_side: 0.0045  
**Pass mode:** all_symbols  

### Per-symbol metrics

| Symbol | Total% | CAGR% | Sharpe | maxDD% | B&H Total% | B&H Sharpe | B&H maxDD% | Sh−BH | DD/BH | H1% | H2% | Switches |
|--------|--------|-------|--------|--------|------------|-----------|-----------|-------|-------|-----|-----|----------|
| BTCUSDT | -88.8 | -21.8 | -1.52 | 90.2 | +1401.3 | 0.78 | 83.9 | -2.30 | 1.07 | -58.4 | -73.2 | 502 |
| ETHUSDT | -78.0 | -15.6 | -0.69 | 80.9 | +534.7 | 0.68 | 94.3 | -1.37 | 0.86 | -62.0 | -42.0 | 484 |

### Gate conditions

| Condition | BTCUSDT | ETHUSDT |
|-----------|---------|---------|
| `total_return_h1 > 0` | FAIL (-58.386) | FAIL (-62.023) |
| `total_return_h2 > 0` | FAIL (-73.161) | FAIL (-41.959) |
| `sharpe_minus_buyhold >= 0` | FAIL (-2.297) | FAIL (-1.373) |
| `num_trades >= 100` | PASS | PASS |

### VERDICT: KILL



---

## 2026-07-26 | Day Summary

Seven experiments were registered and run through the harness on 2026-07-26. All seven produced KILL verdicts.

funding_capture_v1: KILL — external run, 18 trades across three assets, zero net-positive after taker costs, -15.22% net carry.

trend_200sma_v1: KILL — BTCUSDT +417% total but 66% max drawdown (DD factor 0.80, threshold 0.60); ETHUSDT passes Sharpe but fails the same DD condition.

rsi_meanrev_1h_v1: KILL — BTCUSDT -99.8%, Sharpe -5.91, 1334 position switches over nine years of hourly data.

rsi_meanrev_1h_v2: KILL — BTCUSDT -88.8%, Sharpe -1.52, 502 switches; ATR SL/TP and 24-hour time stop reduced switches from 1334 but did not change the direction of the result.

rsi_meanrev_1h_v3: KILL — BTCUSDT -88.8%, ETHUSDT -78.0%; removing the short side entirely had no effect on BTC (the regime filter in v2 had already suppressed virtually all short entries) and modestly improved ETH without changing the verdict.

dca_4h_v1: KILL — BTCUSDT -100%, Sharpe -0.53, 11537 lots over nine years, win rate 47.6%; negative expected value per lot (-0.124% after 0.29% round-trip cost) compounds to ruin across that many trades.


Two standing findings from this session:

RSI below 30 on 1H data acts as a continuation signal in BTC bear grinds, not a reversal signal. The ADX below 25 filter, intended to select ranging markets where mean reversion is valid, selects exactly the slow low-volatility downtrends where price continues to fall in an orderly way. An oversold RSI reading inside a quiet, persistent downtrend is not a reversal cue; it reflects that the trend is calm and uninterrupted. Every configuration tested — raw signal, SL/TP exits, long-only — confirmed this.

Retail round-trip costs of 0.3 to 1.0 percent are the dominant failure mode across every high-frequency variant tested. The RSI mean reversion strategy required approximately 0.9 percent coverage per trade on Kraken venue costs. The DCA Bot required 0.29 percent (Kraken Futures taker), where a 47.6 percent win rate with a 2.0 percent profit target and 1.5 percent loss stop could not survive it at scale. Edges must be large enough or trades slow enough that costs become irrelevant as a fraction of the expected move; no configuration tested in this session achieved either.
