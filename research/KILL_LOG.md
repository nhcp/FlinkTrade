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

