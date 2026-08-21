# Research Kill Log

Append-only record of pre-registered strategy gate results.
**Never edit past entries** — re-run the gate to get a new entry.
External entries (marked `EXTERNAL`) are from pre-harness manual experiments;
see the referenced script for exact methodology.

---

## Standing findings

These are structural observations derived from multiple experiments.
They are part of the research record and inform gate design.

---

### Finding #1 — Taker cost makes 1H BTC/ETH trend strategies marginal

WF-SWEEP batch (2026-07-27, 10 families, 84 months OOS): all 10 KILL at taker
cost 0.00145. Median taker total-return gap vs maker: ~150–300%.  Four families
(dual_momentum, trend_pullback, volatility_expansion, volume_confirm) show
positive stitched OOS at maker cost, confirming the execution-cost wedge is
load-bearing at this notional level and trade frequency.

---

### Finding #2 — The informational maker column is an optimistic bound, not a fill model

The maker column in WF-SWEEP reports assumes every entry and exit fills at the
maker rate.  Real maker fill rates on limit orders at the signal bar's close
will be < 100% because the limit is placed at the CLOSE price; subsequent bars
that open above/below it do not fill the limit.  The actual improvement over
taker will be somewhere between 0 and the full maker-column gap depending on
fill rate and the proportion of exits that fall back to taker.  The *_maker_v1
experiments (2026-07-27) provide a pessimistic estimate of that gap under a
1-bar fill-window model.

---

### Finding #3 — Stop-check resolution is part of the strategy definition, not an implementation detail

Changing the bar resolution used to check exit conditions changes the strategy,
not just its implementation.  The error has two directions:

**Direction 1 — resolution too coarse → backtest worse than live (DCA v2 vs v3).**
DCA v2 ran on 1H bars with a −1.5% basket exit threshold.  A single −7.7% 1H
bar with 6 lots open delivered −47% reference equity before the exit fired at
bar close.  Moving to 5m (DCA v3) reduced the worst single bar to ~5-minute
exposure — improving the bar-level representation — but the strategy still
destroyed capital because the fundamental problem (iterative losses in bear
markets at N-lot leverage) is independent of resolution.  The divergence between
v2 (Sharpe −0.66) and v3 (Sharpe −1.28) shows the 5m simulation found MORE
loss cycles, not fewer.  See KILL_LOG dca_4h_v2 and dca_5m_v3 entries.

**Direction 2 — resolution too coarse → backtest better than live (C-13 confirmed).**
The live DCA strategy (S5) checks exit conditions every ~30 seconds.  The
dca_4h_v2 and dca_5m_v3 backtests check at 1H and 5m bar close respectively.
Live 5-min stop checks suppress the daily-close rule's addon mechanic — positions
that would extend through a bar close in simulation are exited earlier by the
live 30s check, missing the add-on return that the bar-close model collects at
the next bar open.  Forward-window data confirms this direction: live +2.84% vs
shadow-sim +9.72% over the same period.  The simulation outperforms live in
profitable regimes because it implicitly assumes a coarser exit clock that
preserves the add-on.  When C-13 evaluation concludes September 2026, compare
per-basket exit P&L to dca_5m_v3 to quantify the 30s-vs-5m gap precisely.

**Implication for gate design:** any strategy whose exit threshold is smaller
than a typical bar move at the chosen resolution has an uninterpretable
backtest.  The gate timeframe must be chosen so that bar moves are small relative
to the exit threshold, or the strategy must be modelled differently (e.g.
intra-bar path simulation).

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

---

## 2026-07-26 | dual_momentum | WF-SWEEP | 746a9860

**Family:** dual_momentum  
**Strategy:** dual_momentum  
**Mode:** walk-forward (IS: 18m, OOS: 6m, step: 6m)  
**Symbols:** BTCUSDT, ETHUSDT  
**Cost:** taker 0.00145 (gate) / maker 0.0006 (optimistic-bound)  
**Grid:** 192 combos, min_trades_is: 30  
**Windows:** 14, 84m total OOS coverage  

### Per-window results

| Symbol | W# | IS period | OOS period | IS Sh | IS Tr | OOS Sh(T) | OOS Ret%(T) | OOS Sh(M) | OOS Ret%(M) | OOS Tr | Params |
|--------|----|-----------|-----------|-------|-------|-----------|------------|-----------|------------|--------|--------|
| BTCUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +1.32 | 247 | +1.81 | +68.8 | +2.01 | +81.0 | 82 | {'long_period': 72, 'short_period': 12, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| BTCUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +1.80 | 253 | +1.01 | +22.3 | +1.28 | +31.8 | 88 | {'long_period': 72, 'short_period': 12, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| BTCUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +1.72 | 244 | +1.22 | +41.2 | +1.36 | +50.2 | 72 | {'long_period': 48, 'short_period': 6, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| BTCUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +2.09 | 310 | -0.53 | -30.1 | -0.25 | -21.9 | 131 | {'long_period': 24, 'short_period': 3, 'sl_mult': 2.0, 'tp_mult': 4.0} |
| BTCUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +1.74 | 347 | +0.96 | +25.5 | +1.22 | +40.3 | 131 | {'long_period': 72, 'short_period': 6, 'sl_mult': 2.0, 'tp_mult': 4.0} |
| BTCUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +1.65 | 360 | -1.98 | -51.1 | -1.57 | -44.2 | 154 | {'long_period': 72, 'short_period': 6, 'sl_mult': 2.0, 'tp_mult': 4.0} |
| BTCUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +1.28 | 259 | +0.68 | +12.1 | +0.91 | +21.5 | 95 | {'long_period': 72, 'short_period': 3, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| BTCUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +0.83 | 408 | +0.01 | -5.5 | +0.49 | +6.2 | 138 | {'long_period': 48, 'short_period': 3, 'sl_mult': 2.0, 'tp_mult': 3.0} |
| BTCUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +0.28 | 292 | -0.40 | -12.0 | +0.03 | -3.7 | 106 | {'long_period': 96, 'short_period': 3, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| BTCUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +0.35 | 460 | -0.72 | -17.3 | -0.06 | -5.3 | 159 | {'long_period': 72, 'short_period': 3, 'sl_mult': 2.0, 'tp_mult': 3.0} |
| BTCUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +0.35 | 263 | +0.10 | -4.6 | +0.42 | +4.2 | 103 | {'long_period': 48, 'short_period': 12, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| BTCUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +0.27 | 280 | +0.17 | -1.9 | +0.48 | +6.0 | 91 | {'long_period': 48, 'short_period': 12, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| BTCUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +0.57 | 253 | -1.78 | -35.5 | -1.43 | -30.2 | 92 | {'long_period': 24, 'short_period': 6, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| BTCUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | -0.05 | 230 | +0.27 | +1.1 | +0.58 | +8.3 | 81 | {'long_period': 24, 'short_period': 12, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| ETHUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +1.36 | 275 | +0.47 | +1.5 | +0.66 | +10.0 | 94 | {'long_period': 24, 'short_period': 12, 'sl_mult': 2.0, 'tp_mult': 4.0} |
| ETHUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +2.27 | 220 | +1.42 | +44.9 | +1.60 | +53.8 | 70 | {'long_period': 24, 'short_period': 3, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| ETHUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +2.23 | 249 | +1.72 | +84.0 | +1.88 | +99.5 | 95 | {'long_period': 48, 'short_period': 6, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| ETHUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +2.15 | 273 | +0.40 | -4.3 | +0.58 | +4.5 | 104 | {'long_period': 48, 'short_period': 3, 'sl_mult': 3.0, 'tp_mult': 2.0} |
| ETHUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +1.98 | 287 | +2.21 | +157.1 | +2.36 | +180.4 | 102 | {'long_period': 48, 'short_period': 3, 'sl_mult': 3.0, 'tp_mult': 2.0} |
| ETHUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +2.19 | 246 | -1.76 | -58.0 | -1.54 | -54.2 | 102 | {'long_period': 72, 'short_period': 12, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| ETHUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +1.45 | 273 | +1.47 | +58.4 | +1.65 | +71.8 | 95 | {'long_period': 72, 'short_period': 12, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| ETHUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +1.49 | 240 | -0.16 | -15.0 | +0.05 | -8.7 | 84 | {'long_period': 24, 'short_period': 3, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| ETHUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +0.69 | 447 | -1.90 | -37.2 | -1.30 | -28.2 | 156 | {'long_period': 48, 'short_period': 3, 'sl_mult': 2.0, 'tp_mult': 3.0} |
| ETHUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +0.72 | 472 | -1.56 | -32.7 | -0.78 | -19.9 | 204 | {'long_period': 48, 'short_period': 6, 'sl_mult': 1.5, 'tp_mult': 4.0} |
| ETHUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | -0.12 | 467 | -1.18 | -39.5 | -0.77 | -30.6 | 161 | {'long_period': 24, 'short_period': 3, 'sl_mult': 2.0, 'tp_mult': 2.0} |
| ETHUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +0.30 | 548 | -3.17 | -68.3 | -2.59 | -61.6 | 227 | {'long_period': 72, 'short_period': 3, 'sl_mult': 2.0, 'tp_mult': 2.0} |
| ETHUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | -0.08 | 323 | -0.25 | -19.5 | +0.03 | -11.1 | 118 | {'long_period': 48, 'short_period': 12, 'sl_mult': 3.0, 'tp_mult': 2.0} |
| ETHUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +0.39 | 245 | +0.58 | +8.7 | +0.79 | +16.7 | 84 | {'long_period': 24, 'short_period': 12, 'sl_mult': 3.0, 'tp_mult': 4.0} |

### OOS stitched metrics (taker = gate | maker = optimistic-bound)

| Symbol | Total%(T) | CAGR%(T) | Sh(T) | DD%(T) | Total%(M) | CAGR%(M) | Sh(M) | DD%(M) | BH% | BH Sh | BH DD% | Sh-BH | Trades | Tr/mo |
|--------|----------|----------|-------|--------|----------|----------|-------|--------|-----|-------|--------|-------|--------|-------|
| BTCUSDT | -41.1 | -7.3 | 0.19 | 88.1 | +115.1 | +11.6 | 0.49 | 68.5 | +1792.9 | 0.98 | 77.3 | -0.79 | 1523 | 18.13 |
| ETHUSDT | -73.4 | -17.2 | 0.15 | 98.2 | +12.8 | +1.7 | 0.41 | 95.6 | +1556.7 | 0.90 | 81.2 | -0.75 | 1696 | 20.19 |

### Gate conditions (taker column — OOS metrics only)

| Condition | BTCUSDT | ETHUSDT |
|-----------|---------|---------|
| `total_return_h1 > 0` | PASS | PASS |
| `total_return_h2 > 0` | FAIL (-61.057) | FAIL (-94.590) |
| `sharpe_minus_buyhold >= 0` | FAIL (-0.794) | FAIL (-0.750) |

### VERDICT: KILL


---

## 2026-07-26 | momentum_breakout | WF-SWEEP | 746a9860

**Family:** momentum_breakout  
**Strategy:** momentum_breakout  
**Mode:** walk-forward (IS: 18m, OOS: 6m, step: 6m)  
**Symbols:** BTCUSDT, ETHUSDT  
**Cost:** taker 0.00145 (gate) / maker 0.0006 (optimistic-bound)  
**Grid:** 240 combos, min_trades_is: 30  
**Windows:** 14, 84m total OOS coverage  

### Per-window results

| Symbol | W# | IS period | OOS period | IS Sh | IS Tr | OOS Sh(T) | OOS Ret%(T) | OOS Sh(M) | OOS Ret%(M) | OOS Tr | Params |
|--------|----|-----------|-----------|-------|-------|-----------|------------|-----------|------------|--------|--------|
| BTCUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +1.23 | 460 | +0.26 | -3.8 | +0.63 | +9.8 | 155 | {'breakout_period': 20, 'sl_mult': 2.0, 'time_exit_bars': 48, 'tp_mult': 4.0} |
| BTCUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +1.05 | 317 | +2.33 | +75.1 | +2.61 | +89.2 | 91 | {'breakout_period': 40, 'sl_mult': 2.0, 'time_exit_bars': 96, 'tp_mult': 5.0} |
| BTCUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +1.70 | 294 | +1.22 | +38.9 | +1.45 | +52.5 | 110 | {'breakout_period': 40, 'sl_mult': 2.0, 'time_exit_bars': 96, 'tp_mult': 5.0} |
| BTCUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +1.62 | 300 | -0.19 | -17.7 | +0.10 | -8.8 | 121 | {'breakout_period': 40, 'sl_mult': 2.0, 'time_exit_bars': 96, 'tp_mult': 5.0} |
| BTCUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +1.30 | 401 | -0.43 | -26.8 | -0.11 | -17.5 | 141 | {'breakout_period': 40, 'sl_mult': 1.5, 'time_exit_bars': 96, 'tp_mult': 5.0} |
| BTCUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +0.98 | 405 | -2.09 | -51.2 | -1.66 | -44.4 | 152 | {'breakout_period': 40, 'sl_mult': 3.0, 'time_exit_bars': 48, 'tp_mult': 5.0} |
| BTCUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +0.56 | 220 | +0.88 | +20.2 | +1.08 | +28.8 | 81 | {'breakout_period': 20, 'sl_mult': 3.0, 'time_exit_bars': 96, 'tp_mult': 4.0} |
| BTCUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +0.69 | 411 | -0.13 | -8.5 | +0.41 | +4.1 | 152 | {'breakout_period': 15, 'sl_mult': 1.5, 'time_exit_bars': 96, 'tp_mult': 5.0} |
| BTCUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +0.95 | 223 | -1.59 | -31.8 | -1.22 | -26.3 | 91 | {'breakout_period': 15, 'sl_mult': 3.0, 'time_exit_bars': 96, 'tp_mult': 5.0} |
| BTCUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +1.12 | 382 | +1.19 | +23.3 | +1.74 | +38.3 | 135 | {'breakout_period': 10, 'sl_mult': 1.5, 'time_exit_bars': 96, 'tp_mult': 5.0} |
| BTCUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +0.71 | 390 | -0.87 | -26.7 | -0.35 | -15.7 | 165 | {'breakout_period': 10, 'sl_mult': 1.5, 'time_exit_bars': 96, 'tp_mult': 5.0} |
| BTCUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +0.67 | 488 | -1.03 | -26.2 | -0.34 | -13.0 | 194 | {'breakout_period': 10, 'sl_mult': 1.5, 'time_exit_bars': 96, 'tp_mult': 3.0} |
| BTCUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +1.01 | 233 | -0.96 | -22.8 | -0.65 | -17.4 | 80 | {'breakout_period': 10, 'sl_mult': 3.0, 'time_exit_bars': 96, 'tp_mult': 5.0} |
| BTCUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +0.66 | 237 | +0.04 | -3.9 | +0.30 | +1.8 | 68 | {'breakout_period': 10, 'sl_mult': 3.0, 'time_exit_bars': 96, 'tp_mult': 5.0} |
| ETHUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +1.41 | 209 | +0.38 | -2.2 | +0.52 | +3.9 | 71 | {'breakout_period': 10, 'sl_mult': 3.0, 'time_exit_bars': 96, 'tp_mult': 5.0} |
| ETHUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +1.98 | 282 | +1.76 | +61.5 | +2.02 | +75.7 | 99 | {'breakout_period': 20, 'sl_mult': 2.0, 'time_exit_bars': 96, 'tp_mult': 4.0} |
| ETHUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +2.09 | 356 | -0.26 | -30.8 | -0.00 | -21.5 | 148 | {'breakout_period': 10, 'sl_mult': 1.5, 'time_exit_bars': 96, 'tp_mult': 4.0} |
| ETHUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +1.72 | 478 | +0.71 | +12.0 | +0.99 | +27.8 | 155 | {'breakout_period': 20, 'sl_mult': 2.0, 'time_exit_bars': 48, 'tp_mult': 5.0} |
| ETHUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +2.10 | 453 | +1.26 | +45.6 | +1.52 | +66.2 | 156 | {'breakout_period': 40, 'sl_mult': 2.0, 'time_exit_bars': 48, 'tp_mult': 3.0} |
| ETHUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +1.83 | 456 | -2.49 | -64.3 | -2.01 | -57.5 | 203 | {'breakout_period': 40, 'sl_mult': 2.0, 'time_exit_bars': 48, 'tp_mult': 3.0} |
| ETHUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +1.27 | 346 | +0.89 | +21.4 | +1.09 | +33.1 | 108 | {'breakout_period': 15, 'sl_mult': 3.0, 'time_exit_bars': 48, 'tp_mult': 3.0} |
| ETHUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +1.04 | 355 | -1.14 | -37.8 | -0.78 | -30.1 | 136 | {'breakout_period': 20, 'sl_mult': 3.0, 'time_exit_bars': 48, 'tp_mult': 3.0} |
| ETHUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +0.85 | 594 | -1.83 | -36.0 | -0.96 | -22.7 | 223 | {'breakout_period': 10, 'sl_mult': 1.5, 'time_exit_bars': 48, 'tp_mult': 3.0} |
| ETHUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +0.85 | 349 | -0.47 | -14.4 | -0.07 | -6.3 | 107 | {'breakout_period': 20, 'sl_mult': 2.0, 'time_exit_bars': 96, 'tp_mult': 5.0} |
| ETHUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +0.23 | 344 | +0.55 | +7.5 | +0.85 | +18.8 | 117 | {'breakout_period': 20, 'sl_mult': 2.0, 'time_exit_bars': 96, 'tp_mult': 5.0} |
| ETHUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +0.75 | 226 | -0.24 | -17.2 | -0.02 | -11.1 | 83 | {'breakout_period': 15, 'sl_mult': 3.0, 'time_exit_bars': 96, 'tp_mult': 5.0} |
| ETHUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +0.80 | 224 | +0.29 | -3.0 | +0.46 | +3.4 | 76 | {'breakout_period': 10, 'sl_mult': 3.0, 'time_exit_bars': 96, 'tp_mult': 5.0} |
| ETHUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +0.73 | 479 | -2.45 | -54.8 | -1.94 | -47.6 | 175 | {'breakout_period': 40, 'sl_mult': 1.5, 'time_exit_bars': 96, 'tp_mult': 5.0} |

### OOS stitched metrics (taker = gate | maker = optimistic-bound)

| Symbol | Total%(T) | CAGR%(T) | Sh(T) | DD%(T) | Total%(M) | CAGR%(M) | Sh(M) | DD%(M) | BH% | BH Sh | BH DD% | Sh-BH | Trades | Tr/mo |
|--------|----------|----------|-------|--------|----------|----------|-------|--------|-----|-------|--------|-------|--------|-------|
| BTCUSDT | -74.5 | -17.7 | -0.03 | 94.1 | +11.8 | +1.6 | 0.32 | 82.3 | +1792.9 | 0.98 | 77.3 | -1.01 | 1736 | 20.67 |
| ETHUSDT | -89.7 | -27.8 | -0.05 | 97.3 | -50.2 | -9.5 | 0.25 | 90.4 | +1556.7 | 0.90 | 81.2 | -0.95 | 1857 | 22.11 |

### Gate conditions (taker column — OOS metrics only)

| Condition | BTCUSDT | ETHUSDT |
|-----------|---------|---------|
| `total_return_h1 > 0` | FAIL (-11.244) | FAIL (-23.199) |
| `total_return_h2 > 0` | FAIL (-71.237) | FAIL (-86.636) |
| `sharpe_minus_buyhold >= 0` | FAIL (-1.014) | FAIL (-0.955) |

### VERDICT: KILL


---

## 2026-07-27 | trend_pullback | WF-SWEEP | df6cfa03

**Family:** trend_pullback  
**Strategy:** trend_pullback  
**Mode:** walk-forward (IS: 18m, OOS: 6m, step: 6m)  
**Symbols:** BTCUSDT, ETHUSDT  
**Cost:** taker 0.00145 (gate) / maker 0.0006 (optimistic-bound)  
**Grid:** 192 combos, min_trades_is: 30  
**Windows:** 14, 84m total OOS coverage  

### Per-window results

| Symbol | W# | IS period | OOS period | IS Sh | IS Tr | OOS Sh(T) | OOS Ret%(T) | OOS Sh(M) | OOS Ret%(M) | OOS Tr | Params |
|--------|----|-----------|-----------|-------|-------|-----------|------------|-----------|------------|--------|--------|
| BTCUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +0.98 | 196 | +2.04 | +35.4 | +2.38 | +42.9 | 63 | {'ema_period': 100, 'rsi_pullback_lo': 42, 'sl_mult': 1.5, 'tp_mult': 4.0} |
| BTCUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +1.94 | 199 | -1.35 | -16.4 | -0.82 | -10.8 | 76 | {'ema_period': 100, 'rsi_pullback_lo': 42, 'sl_mult': 1.0, 'tp_mult': 4.0} |
| BTCUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +0.74 | 186 | -1.35 | -25.3 | -1.05 | -20.8 | 68 | {'ema_period': 100, 'rsi_pullback_lo': 42, 'sl_mult': 2.0, 'tp_mult': 4.0} |
| BTCUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +0.39 | 202 | +0.79 | +11.2 | +1.11 | +17.4 | 64 | {'ema_period': 50, 'rsi_pullback_lo': 46, 'sl_mult': 3.0, 'tp_mult': 2.0} |
| BTCUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +0.67 | 443 | +0.85 | +17.7 | +1.36 | +36.7 | 176 | {'ema_period': 100, 'rsi_pullback_lo': 50, 'sl_mult': 2.0, 'tp_mult': 3.0} |
| BTCUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +1.96 | 220 | +1.38 | +12.4 | +2.01 | +19.0 | 67 | {'ema_period': 50, 'rsi_pullback_lo': 46, 'sl_mult': 1.0, 'tp_mult': 2.0} |
| BTCUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +2.64 | 213 | -0.58 | -7.0 | -0.07 | -1.8 | 64 | {'ema_period': 50, 'rsi_pullback_lo': 46, 'sl_mult': 1.0, 'tp_mult': 2.0} |
| BTCUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +2.16 | 210 | -0.67 | -5.6 | +0.09 | +0.1 | 69 | {'ema_period': 50, 'rsi_pullback_lo': 46, 'sl_mult': 1.0, 'tp_mult': 2.0} |
| BTCUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +0.64 | 191 | -0.09 | -1.6 | +0.61 | +4.7 | 72 | {'ema_period': 50, 'rsi_pullback_lo': 46, 'sl_mult': 3.0, 'tp_mult': 2.0} |
| BTCUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +0.80 | 30 | +1.26 | +4.5 | +1.55 | +5.6 | 12 | {'ema_period': 50, 'rsi_pullback_lo': 42, 'sl_mult': 1.5, 'tp_mult': 5.0} |
| BTCUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +1.77 | 38 | +0.51 | +1.5 | +0.62 | +1.9 | 4 | {'ema_period': 50, 'rsi_pullback_lo': 42, 'sl_mult': 2.0, 'tp_mult': 5.0} |
| BTCUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +1.50 | 94 | -1.26 | -7.1 | -0.78 | -4.5 | 32 | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 1.5, 'tp_mult': 3.0} |
| BTCUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +1.14 | 92 | -2.33 | -11.6 | -1.94 | -9.8 | 24 | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 1.5, 'tp_mult': 5.0} |
| BTCUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +0.12 | 82 | -0.71 | -5.1 | -0.33 | -2.7 | 30 | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 1.5, 'tp_mult': 5.0} |
| ETHUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +1.38 | 493 | +0.76 | +14.2 | +1.30 | +31.9 | 170 | {'ema_period': 50, 'rsi_pullback_lo': 50, 'sl_mult': 1.5, 'tp_mult': 3.0} |
| ETHUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +1.98 | 398 | +0.52 | +7.0 | +1.10 | +21.2 | 147 | {'ema_period': 50, 'rsi_pullback_lo': 50, 'sl_mult': 2.0, 'tp_mult': 4.0} |
| ETHUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +1.41 | 414 | -0.77 | -28.4 | -0.44 | -20.5 | 122 | {'ema_period': 50, 'rsi_pullback_lo': 50, 'sl_mult': 2.0, 'tp_mult': 4.0} |
| ETHUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +1.15 | 65 | -0.62 | -12.4 | -0.49 | -10.4 | 26 | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| ETHUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +0.55 | 74 | +1.33 | +22.5 | +1.49 | +25.8 | 32 | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 1.0, 'tp_mult': 5.0} |
| ETHUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +1.24 | 76 | -1.31 | -15.5 | -1.02 | -12.5 | 40 | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 1.0, 'tp_mult': 4.0} |
| ETHUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +0.96 | 98 | -0.40 | -4.5 | -0.11 | -1.9 | 32 | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 1.0, 'tp_mult': 2.0} |
| ETHUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +0.96 | 224 | -1.73 | -22.0 | -1.24 | -16.7 | 77 | {'ema_period': 50, 'rsi_pullback_lo': 46, 'sl_mult': 1.5, 'tp_mult': 3.0} |
| ETHUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +0.72 | 105 | -1.07 | -7.5 | -0.68 | -5.0 | 32 | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 3.0, 'tp_mult': 2.0} |
| ETHUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +0.52 | 96 | +0.47 | +2.1 | +0.90 | +4.3 | 25 | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 1.0, 'tp_mult': 3.0} |
| ETHUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +0.81 | 91 | +2.09 | +15.9 | +2.42 | +18.6 | 28 | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 1.5, 'tp_mult': 3.0} |
| ETHUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +1.22 | 78 | +0.20 | +1.0 | +0.43 | +3.1 | 24 | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 3.0, 'tp_mult': 3.0} |
| ETHUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +1.82 | 74 | +0.90 | +9.9 | +1.10 | +12.6 | 29 | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| ETHUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +1.51 | 79 | -1.95 | -20.4 | -1.72 | -18.4 | 30 | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 3.0, 'tp_mult': 5.0} |

### OOS stitched metrics (taker = gate | maker = optimistic-bound)

| Symbol | Total%(T) | CAGR%(T) | Sh(T) | DD%(T) | Total%(M) | CAGR%(M) | Sh(M) | DD%(M) | BH% | BH Sh | BH DD% | Sh-BH | Trades | Tr/mo |
|--------|----------|----------|-------|--------|----------|----------|-------|--------|-----|-------|--------|-------|--------|-------|
| BTCUSDT | -11.0 | -1.7 | 0.07 | 49.8 | +78.9 | +8.7 | 0.45 | 42.3 | +1792.9 | 0.98 | 77.3 | -0.91 | 821 | 9.77 |
| ETHUSDT | -42.9 | -7.7 | -0.09 | 60.8 | +14.2 | +1.9 | 0.22 | 48.9 | +1556.7 | 0.90 | 81.2 | -0.99 | 814 | 9.69 |

### Gate conditions (taker column — OOS metrics only)

| Condition | BTCUSDT | ETHUSDT |
|-----------|---------|---------|
| `total_return_h1 > 0` | PASS | FAIL (-19.874) |
| `total_return_h2 > 0` | FAIL (-25.670) | FAIL (-28.737) |
| `sharpe_minus_buyhold >= 0` | FAIL (-0.915) | FAIL (-0.989) |

### VERDICT: KILL


---

## 2026-07-27 | volatility_expansion | WF-SWEEP | df6cfa03

**Family:** volatility_expansion  
**Strategy:** volatility_expansion  
**Mode:** walk-forward (IS: 18m, OOS: 6m, step: 6m)  
**Symbols:** BTCUSDT, ETHUSDT  
**Cost:** taker 0.00145 (gate) / maker 0.0006 (optimistic-bound)  
**Grid:** 128 combos, min_trades_is: 30  
**Windows:** 14, 84m total OOS coverage  

### Per-window results

| Symbol | W# | IS period | OOS period | IS Sh | IS Tr | OOS Sh(T) | OOS Ret%(T) | OOS Sh(M) | OOS Ret%(M) | OOS Tr | Params |
|--------|----|-----------|-----------|-------|-------|-----------|------------|-----------|------------|--------|--------|
| BTCUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +1.25 | 66 | -1.87 | -23.3 | -1.70 | -21.5 | 27 | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 3.0} |
| BTCUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +1.63 | 93 | +1.58 | +24.2 | +1.81 | +28.6 | 41 | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 2.0} |
| BTCUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +1.67 | 111 | +0.27 | -0.1 | +0.39 | +3.1 | 37 | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 2.0} |
| BTCUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +1.31 | 32 | +3.74 | +16.5 | +3.83 | +17.1 | 6 | {'atr_period': 21, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 2.0} |
| BTCUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +0.87 | 72 | +0.00 | -2.8 | +0.05 | -2.0 | 10 | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 5.0} |
| BTCUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +1.04 | 30 | +0.67 | +3.7 | +0.75 | +4.2 | 6 | {'atr_period': 21, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 2.0} |
| BTCUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +0.74 | 44 | -1.08 | -4.5 | -0.87 | -3.7 | 10 | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 2.0} |
| BTCUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +1.26 | 72 | +1.84 | +24.7 | +2.21 | +30.7 | 56 | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 3.0} |
| BTCUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +1.88 | 114 | +0.65 | +5.3 | +1.21 | +11.1 | 62 | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 3.0} |
| BTCUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +1.38 | 149 | +0.97 | +9.3 | +1.46 | +14.9 | 59 | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 2.0} |
| BTCUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +1.61 | 176 | -0.95 | -14.2 | -0.65 | -10.4 | 51 | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 2.0} |
| BTCUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +1.18 | 36 | -2.94 | -9.4 | -2.82 | -9.0 | 5 | {'atr_period': 21, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 4.0} |
| BTCUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +0.54 | 30 | -2.12 | -4.7 | -2.00 | -4.4 | 4 | {'atr_period': 21, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 2.0} |
| BTCUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | -0.69 | 78 | -0.26 | -1.4 | +0.09 | +0.2 | 19 | {'atr_period': 21, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 2.0} |
| ETHUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +0.44 | 30 | +1.65 | +14.7 | +1.75 | +15.6 | 10 | {'atr_period': 21, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 3.0} |
| ETHUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +1.70 | 70 | +0.85 | +9.4 | +0.96 | +10.9 | 16 | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 4.0} |
| ETHUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +1.82 | 78 | +0.36 | +3.2 | +0.46 | +5.5 | 26 | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 2.0} |
| ETHUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +1.16 | 30 | -0.82 | -6.6 | -0.77 | -6.2 | 5 | {'atr_period': 21, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 3.0} |
| ETHUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +0.77 | 54 | +0.52 | +6.9 | +0.56 | +7.8 | 10 | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 4.0} |
| ETHUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +0.68 | 48 | -0.04 | -1.3 | +0.05 | -0.4 | 10 | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 4.0} |
| ETHUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +0.65 | 65 | +0.47 | +3.8 | +0.58 | +5.1 | 14 | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 4.0} |
| ETHUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +0.35 | 55 | -0.16 | -5.0 | +0.02 | -2.3 | 33 | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 4.0} |
| ETHUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +1.32 | 46 | -1.44 | -11.8 | -1.06 | -8.9 | 38 | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 5.0} |
| ETHUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +0.87 | 66 | +0.74 | +6.0 | +1.07 | +9.1 | 34 | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 5.0} |
| ETHUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +0.56 | 99 | +0.04 | -1.3 | +0.18 | +0.6 | 22 | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 5.0} |
| ETHUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +0.11 | 91 | -0.52 | -8.7 | -0.37 | -6.8 | 24 | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 5.0} |
| ETHUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +0.40 | 120 | -0.53 | -11.7 | -0.37 | -9.3 | 32 | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 5.0} |
| ETHUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +0.30 | 68 | +0.67 | +5.3 | +0.97 | +8.0 | 30 | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 2.0} |

### OOS stitched metrics (taker = gate | maker = optimistic-bound)

| Symbol | Total%(T) | CAGR%(T) | Sh(T) | DD%(T) | Total%(M) | CAGR%(M) | Sh(M) | DD%(M) | BH% | BH Sh | BH DD% | Sh-BH | Trades | Tr/mo |
|--------|----------|----------|-------|--------|----------|----------|-------|--------|-----|-------|--------|-------|--------|-------|
| BTCUSDT | +12.0 | +1.6 | 0.19 | 42.0 | +56.4 | +6.6 | 0.38 | 38.9 | +1792.9 | 0.98 | 77.3 | -0.79 | 393 | 4.68 |
| ETHUSDT | -1.5 | -0.2 | 0.13 | 47.1 | +27.6 | +3.5 | 0.26 | 43.7 | +1556.7 | 0.90 | 81.2 | -0.77 | 304 | 3.62 |

### Gate conditions (taker column — OOS metrics only)

| Condition | BTCUSDT | ETHUSDT |
|-----------|---------|---------|
| `total_return_h1 > 0` | PASS | PASS |
| `total_return_h2 > 0` | PASS | FAIL (-25.647) |
| `sharpe_minus_buyhold >= 0` | FAIL (-0.792) | FAIL (-0.772) |

### VERDICT: KILL


---

## 2026-07-27 | guarded_meanrev | WF-SWEEP | df6cfa03

**Family:** guarded_meanrev  
**Strategy:** guarded_meanrev  
**Mode:** walk-forward (IS: 18m, OOS: 6m, step: 6m)  
**Symbols:** BTCUSDT, ETHUSDT  
**Cost:** taker 0.00145 (gate) / maker 0.0006 (optimistic-bound)  
**Grid:** 162 combos, min_trades_is: 30  
**Windows:** 14, 84m total OOS coverage  

### Per-window results

| Symbol | W# | IS period | OOS period | IS Sh | IS Tr | OOS Sh(T) | OOS Ret%(T) | OOS Sh(M) | OOS Ret%(M) | OOS Tr | Params |
|--------|----|-----------|-----------|-------|-------|-----------|------------|-----------|------------|--------|--------|
| BTCUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | -0.31 | 304 | -3.13 | -57.2 | -2.83 | -53.8 | 91 | {'bb_period': 120, 'bb_std': 1.5, 'rsi_entry': 30, 'sl_mult': 1.5, 'tp_mult': 2.0} |
| BTCUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | -1.18 | 344 | -3.12 | -53.6 | -2.74 | -49.4 | 102 | {'bb_period': 80, 'bb_std': 1.5, 'rsi_entry': 35, 'sl_mult': 1.5, 'tp_mult': 3.0} |
| BTCUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | -1.68 | 324 | -1.39 | -45.3 | -1.13 | -40.2 | 106 | {'bb_period': 80, 'bb_std': 1.5, 'rsi_entry': 30, 'sl_mult': 1.0, 'tp_mult': 3.0} |
| BTCUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | -1.33 | 205 | -1.61 | -31.4 | -1.34 | -27.5 | 66 | {'bb_period': 120, 'bb_std': 2.5, 'rsi_entry': 35, 'sl_mult': 1.5, 'tp_mult': 2.0} |
| BTCUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | -0.97 | 260 | -0.00 | -6.2 | +0.25 | -0.1 | 74 | {'bb_period': 120, 'bb_std': 2.0, 'rsi_entry': 30, 'sl_mult': 2.0, 'tp_mult': 2.0} |
| BTCUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | -0.34 | 176 | -3.06 | -41.5 | -2.83 | -39.2 | 46 | {'bb_period': 120, 'bb_std': 2.5, 'rsi_entry': 30, 'sl_mult': 2.0, 'tp_mult': 3.0} |
| BTCUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | -0.47 | 324 | +0.37 | +2.9 | +0.74 | +12.9 | 108 | {'bb_period': 120, 'bb_std': 1.5, 'rsi_entry': 35, 'sl_mult': 2.0, 'tp_mult': 3.0} |
| BTCUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +0.19 | 325 | -1.23 | -22.5 | -0.79 | -15.9 | 95 | {'bb_period': 120, 'bb_std': 1.5, 'rsi_entry': 35, 'sl_mult': 2.0, 'tp_mult': 3.0} |
| BTCUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | -0.44 | 332 | +1.37 | +22.6 | +1.98 | +36.0 | 122 | {'bb_period': 120, 'bb_std': 1.5, 'rsi_entry': 40, 'sl_mult': 1.0, 'tp_mult': 3.0} |
| BTCUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +0.02 | 337 | -1.79 | -27.4 | -1.21 | -20.1 | 112 | {'bb_period': 120, 'bb_std': 1.5, 'rsi_entry': 40, 'sl_mult': 1.0, 'tp_mult': 3.0} |
| BTCUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | -0.52 | 396 | -1.80 | -37.7 | -1.31 | -30.1 | 135 | {'bb_period': 60, 'bb_std': 1.5, 'rsi_entry': 35, 'sl_mult': 1.5, 'tp_mult': 3.0} |
| BTCUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | -0.70 | 436 | -1.07 | -25.0 | -0.54 | -15.7 | 138 | {'bb_period': 60, 'bb_std': 1.5, 'rsi_entry': 40, 'sl_mult': 2.0, 'tp_mult': 3.0} |
| BTCUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | -1.01 | 345 | -1.15 | -18.5 | -0.58 | -10.9 | 104 | {'bb_period': 120, 'bb_std': 1.5, 'rsi_entry': 40, 'sl_mult': 2.0, 'tp_mult': 3.0} |
| BTCUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | -0.61 | 438 | -1.93 | -34.4 | -1.34 | -26.2 | 138 | {'bb_period': 60, 'bb_std': 1.5, 'rsi_entry': 40, 'sl_mult': 2.0, 'tp_mult': 3.0} |
| ETHUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +0.13 | 182 | -1.93 | -37.7 | -1.70 | -34.4 | 59 | {'bb_period': 120, 'bb_std': 2.5, 'rsi_entry': 30, 'sl_mult': 2.0, 'tp_mult': 2.0} |
| ETHUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | -1.35 | 175 | -3.91 | -57.8 | -3.67 | -55.5 | 60 | {'bb_period': 120, 'bb_std': 2.5, 'rsi_entry': 35, 'sl_mult': 1.0, 'tp_mult': 3.0} |
| ETHUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | -1.60 | 401 | -2.58 | -71.1 | -2.32 | -67.8 | 126 | {'bb_period': 80, 'bb_std': 1.5, 'rsi_entry': 35, 'sl_mult': 1.5, 'tp_mult': 2.0} |
| ETHUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | -1.35 | 208 | -1.03 | -26.4 | -0.78 | -21.9 | 70 | {'bb_period': 120, 'bb_std': 2.5, 'rsi_entry': 35, 'sl_mult': 1.5, 'tp_mult': 2.0} |
| ETHUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | -1.43 | 319 | -2.07 | -57.4 | -1.86 | -54.0 | 90 | {'bb_period': 60, 'bb_std': 2.5, 'rsi_entry': 30, 'sl_mult': 1.0, 'tp_mult': 3.0} |
| ETHUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | -0.13 | 234 | -2.83 | -46.7 | -2.59 | -44.0 | 58 | {'bb_period': 120, 'bb_std': 2.5, 'rsi_entry': 35, 'sl_mult': 1.0, 'tp_mult': 2.0} |
| ETHUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | -0.37 | 328 | -1.13 | -31.1 | -0.81 | -25.0 | 100 | {'bb_period': 120, 'bb_std': 2.0, 'rsi_entry': 35, 'sl_mult': 1.0, 'tp_mult': 2.0} |
| ETHUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | -0.24 | 286 | -1.93 | -33.8 | -1.57 | -29.0 | 82 | {'bb_period': 120, 'bb_std': 2.0, 'rsi_entry': 30, 'sl_mult': 1.0, 'tp_mult': 2.0} |
| ETHUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | -0.15 | 426 | +0.86 | +12.7 | +1.59 | +28.1 | 150 | {'bb_period': 60, 'bb_std': 1.5, 'rsi_entry': 35, 'sl_mult': 2.0, 'tp_mult': 3.0} |
| ETHUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +0.18 | 307 | -1.70 | -26.2 | -1.16 | -19.4 | 104 | {'bb_period': 80, 'bb_std': 2.0, 'rsi_entry': 30, 'sl_mult': 2.0, 'tp_mult': 3.0} |
| ETHUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +0.31 | 316 | -2.09 | -42.1 | -1.78 | -37.6 | 87 | {'bb_period': 80, 'bb_std': 2.0, 'rsi_entry': 30, 'sl_mult': 2.0, 'tp_mult': 3.0} |
| ETHUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | -0.75 | 438 | -0.50 | -18.4 | -0.02 | -7.3 | 150 | {'bb_period': 60, 'bb_std': 1.5, 'rsi_entry': 35, 'sl_mult': 1.0, 'tp_mult': 3.0} |
| ETHUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | -0.74 | 453 | -1.51 | -44.4 | -1.11 | -36.9 | 150 | {'bb_period': 60, 'bb_std': 1.5, 'rsi_entry': 40, 'sl_mult': 1.0, 'tp_mult': 3.0} |
| ETHUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | -0.71 | 349 | -0.52 | -18.0 | -0.16 | -10.0 | 109 | {'bb_period': 120, 'bb_std': 1.5, 'rsi_entry': 40, 'sl_mult': 1.0, 'tp_mult': 3.0} |

### OOS stitched metrics (taker = gate | maker = optimistic-bound)

| Symbol | Total%(T) | CAGR%(T) | Sh(T) | DD%(T) | Total%(M) | CAGR%(M) | Sh(M) | DD%(M) | BH% | BH Sh | BH DD% | Sh-BH | Trades | Tr/mo |
|--------|----------|----------|-------|--------|----------|----------|-------|--------|-----|-------|--------|-------|--------|-------|
| BTCUSDT | -99.3 | -50.5 | -1.37 | 99.4 | -97.5 | -41.1 | -0.97 | 98.0 | +1792.9 | 0.98 | 77.3 | -2.35 | 1437 | 17.11 |
| ETHUSDT | -99.9 | -62.5 | -1.62 | 99.9 | -99.7 | -55.6 | -1.30 | 99.7 | +1556.7 | 0.90 | 81.2 | -2.52 | 1395 | 16.61 |

### Gate conditions (taker column — OOS metrics only)

| Condition | BTCUSDT | ETHUSDT |
|-----------|---------|---------|
| `total_return_h1 > 0` | FAIL (-95.799) | FAIL (-99.123) |
| `total_return_h2 > 0` | FAIL (-82.737) | FAIL (-88.140) |
| `sharpe_minus_buyhold >= 0` | FAIL (-2.349) | FAIL (-2.524) |

### VERDICT: KILL


---

## 2026-07-27 | volume_confirm | WF-SWEEP | df6cfa03

**Family:** volume_confirm  
**Strategy:** volume_confirm  
**Mode:** walk-forward (IS: 18m, OOS: 6m, step: 6m)  
**Symbols:** BTCUSDT, ETHUSDT  
**Cost:** taker 0.00145 (gate) / maker 0.0006 (optimistic-bound)  
**Grid:** 192 combos, min_trades_is: 30  
**Windows:** 14, 84m total OOS coverage  

### Per-window results

| Symbol | W# | IS period | OOS period | IS Sh | IS Tr | OOS Sh(T) | OOS Ret%(T) | OOS Sh(M) | OOS Ret%(M) | OOS Tr | Params |
|--------|----|-----------|-----------|-------|-------|-----------|------------|-----------|------------|--------|--------|
| BTCUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +2.13 | 221 | +0.37 | +3.4 | +0.82 | +12.8 | 103 | {'lookback': 10, 'sl_mult': 2.0, 'tp_mult': 3.0, 'vol_mult': 3.0} |
| BTCUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +1.99 | 293 | +1.11 | +19.1 | +1.71 | +33.3 | 133 | {'lookback': 20, 'sl_mult': 1.5, 'tp_mult': 3.0, 'vol_mult': 3.0} |
| BTCUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +1.52 | 352 | -0.22 | -11.7 | +0.19 | -1.8 | 125 | {'lookback': 30, 'sl_mult': 1.0, 'tp_mult': 2.0, 'vol_mult': 3.0} |
| BTCUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +1.51 | 499 | -1.21 | -26.8 | -0.54 | -15.2 | 173 | {'lookback': 30, 'sl_mult': 1.0, 'tp_mult': 3.0, 'vol_mult': 2.0} |
| BTCUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +1.14 | 324 | -0.21 | -9.3 | +0.05 | -3.8 | 69 | {'lookback': 30, 'sl_mult': 1.0, 'tp_mult': 4.0, 'vol_mult': 3.0} |
| BTCUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +0.91 | 260 | -1.09 | -16.7 | -0.45 | -8.5 | 111 | {'lookback': 10, 'sl_mult': 1.0, 'tp_mult': 2.0, 'vol_mult': 3.0} |
| BTCUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +1.19 | 262 | +0.03 | -1.4 | +0.76 | +8.7 | 114 | {'lookback': 30, 'sl_mult': 1.0, 'tp_mult': 2.0, 'vol_mult': 3.0} |
| BTCUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +1.17 | 353 | +0.16 | +0.6 | +0.97 | +9.6 | 100 | {'lookback': 30, 'sl_mult': 1.5, 'tp_mult': 2.0, 'vol_mult': 2.5} |
| BTCUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +1.27 | 236 | -2.49 | -26.5 | -1.73 | -19.5 | 107 | {'lookback': 30, 'sl_mult': 1.5, 'tp_mult': 4.0, 'vol_mult': 3.0} |
| BTCUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | -0.17 | 399 | -0.05 | -2.4 | +0.92 | +11.2 | 154 | {'lookback': 30, 'sl_mult': 1.0, 'tp_mult': 3.0, 'vol_mult': 2.5} |
| BTCUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +0.14 | 367 | -1.37 | -24.6 | -0.71 | -14.9 | 142 | {'lookback': 30, 'sl_mult': 2.0, 'tp_mult': 3.0, 'vol_mult': 2.5} |
| BTCUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | -0.21 | 483 | -0.36 | -8.6 | +0.46 | +5.1 | 164 | {'lookback': 15, 'sl_mult': 1.5, 'tp_mult': 4.0, 'vol_mult': 2.5} |
| BTCUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +0.99 | 351 | -0.67 | -11.2 | +0.04 | -1.5 | 122 | {'lookback': 10, 'sl_mult': 3.0, 'tp_mult': 3.0, 'vol_mult': 3.0} |
| BTCUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +0.67 | 364 | +1.63 | +24.7 | +2.41 | +39.9 | 135 | {'lookback': 10, 'sl_mult': 3.0, 'tp_mult': 3.0, 'vol_mult': 3.0} |
| ETHUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +1.07 | 426 | +0.01 | -14.6 | +0.33 | -2.8 | 152 | {'lookback': 15, 'sl_mult': 3.0, 'tp_mult': 3.0, 'vol_mult': 1.5} |
| ETHUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +2.22 | 468 | +2.29 | +74.2 | +2.88 | +104.2 | 187 | {'lookback': 20, 'sl_mult': 1.5, 'tp_mult': 3.0, 'vol_mult': 2.0} |
| ETHUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +2.12 | 359 | +1.88 | +62.8 | +2.28 | +84.2 | 145 | {'lookback': 20, 'sl_mult': 1.5, 'tp_mult': 2.0, 'vol_mult': 3.0} |
| ETHUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +2.74 | 356 | +0.00 | -5.2 | +0.34 | +2.5 | 92 | {'lookback': 20, 'sl_mult': 1.5, 'tp_mult': 4.0, 'vol_mult': 3.0} |
| ETHUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +2.54 | 333 | +0.73 | +13.8 | +0.91 | +20.2 | 64 | {'lookback': 15, 'sl_mult': 2.0, 'tp_mult': 4.0, 'vol_mult': 3.0} |
| ETHUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +2.11 | 260 | -2.02 | -43.5 | -1.64 | -37.7 | 114 | {'lookback': 10, 'sl_mult': 2.0, 'tp_mult': 4.0, 'vol_mult': 3.0} |
| ETHUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +1.31 | 272 | +0.06 | -2.6 | +0.51 | +6.3 | 103 | {'lookback': 10, 'sl_mult': 1.0, 'tp_mult': 4.0, 'vol_mult': 3.0} |
| ETHUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +1.24 | 239 | +1.10 | +20.3 | +1.50 | +30.8 | 98 | {'lookback': 30, 'sl_mult': 3.0, 'tp_mult': 2.0, 'vol_mult': 3.0} |
| ETHUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +1.63 | 334 | -2.30 | -24.0 | -1.32 | -15.0 | 132 | {'lookback': 30, 'sl_mult': 1.0, 'tp_mult': 2.0, 'vol_mult': 3.0} |
| ETHUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +0.75 | 322 | +0.58 | +7.0 | +1.16 | +17.2 | 107 | {'lookback': 20, 'sl_mult': 3.0, 'tp_mult': 4.0, 'vol_mult': 3.0} |
| ETHUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +0.64 | 363 | +0.87 | +15.3 | +1.29 | +26.3 | 108 | {'lookback': 30, 'sl_mult': 2.0, 'tp_mult': 2.0, 'vol_mult': 3.0} |
| ETHUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +0.43 | 502 | -1.86 | -37.3 | -1.23 | -27.7 | 167 | {'lookback': 20, 'sl_mult': 2.0, 'tp_mult': 2.0, 'vol_mult': 2.5} |
| ETHUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +0.81 | 486 | +0.17 | -2.2 | +0.72 | +12.5 | 165 | {'lookback': 30, 'sl_mult': 2.0, 'tp_mult': 2.0, 'vol_mult': 2.0} |
| ETHUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +0.87 | 434 | -0.35 | -11.7 | +0.25 | +0.7 | 154 | {'lookback': 30, 'sl_mult': 1.0, 'tp_mult': 4.0, 'vol_mult': 2.5} |

### OOS stitched metrics (taker = gate | maker = optimistic-bound)

| Symbol | Total%(T) | CAGR%(T) | Sh(T) | DD%(T) | Total%(M) | CAGR%(M) | Sh(M) | DD%(M) | BH% | BH Sh | BH DD% | Sh-BH | Trades | Tr/mo |
|--------|----------|----------|-------|--------|----------|----------|-------|--------|-----|-------|--------|-------|--------|-------|
| BTCUSDT | -67.4 | -14.8 | -0.28 | 85.4 | +44.8 | +5.4 | 0.33 | 57.4 | +1792.9 | 0.98 | 77.3 | -1.27 | 1752 | 20.86 |
| ETHUSDT | -12.2 | -1.8 | 0.21 | 76.0 | +301.7 | +22.0 | 0.65 | 54.7 | +1556.7 | 0.90 | 81.2 | -0.69 | 1788 | 21.29 |

### Gate conditions (taker column — OOS metrics only)

| Condition | BTCUSDT | ETHUSDT |
|-----------|---------|---------|
| `total_return_h1 > 0` | FAIL (-40.778) | PASS |
| `total_return_h2 > 0` | FAIL (-44.916) | FAIL (-38.955) |
| `sharpe_minus_buyhold >= 0` | FAIL (-1.265) | FAIL (-0.691) |

### VERDICT: KILL


---

## 2026-07-27 | time_patterns | WF-SWEEP | df6cfa03

**Family:** time_patterns  
**Strategy:** time_patterns  
**Mode:** walk-forward (IS: 18m, OOS: 6m, step: 6m)  
**Symbols:** BTCUSDT, ETHUSDT  
**Cost:** taker 0.00145 (gate) / maker 0.0006 (optimistic-bound)  
**Grid:** 288 combos, min_trades_is: 30  
**Windows:** 14, 84m total OOS coverage  

### Per-window results

| Symbol | W# | IS period | OOS period | IS Sh | IS Tr | OOS Sh(T) | OOS Ret%(T) | OOS Sh(M) | OOS Ret%(M) | OOS Tr | Params |
|--------|----|-----------|-----------|-------|-------|-----------|------------|-----------|------------|--------|--------|
| BTCUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +1.90 | 663 | +1.41 | +41.4 | +1.98 | +69.3 | 212 | {'entry_hour': 13, 'momentum_bars': 8, 'sl_mult': 2.0, 'tp_mult': 4.0} |
| BTCUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +1.38 | 750 | +0.90 | +14.8 | +1.95 | +40.7 | 239 | {'entry_hour': 7, 'momentum_bars': 5, 'sl_mult': 1.5, 'tp_mult': 4.0} |
| BTCUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +1.82 | 720 | -1.46 | -43.6 | -0.72 | -28.5 | 278 | {'entry_hour': 7, 'momentum_bars': 5, 'sl_mult': 1.5, 'tp_mult': 4.0} |
| BTCUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +1.26 | 683 | -0.21 | -14.8 | +0.46 | +4.9 | 244 | {'entry_hour': 9, 'momentum_bars': 8, 'sl_mult': 2.0, 'tp_mult': 4.0} |
| BTCUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +0.98 | 634 | -2.61 | -67.8 | -2.14 | -61.5 | 210 | {'entry_hour': 13, 'momentum_bars': 5, 'sl_mult': 3.0, 'tp_mult': 3.0} |
| BTCUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +0.13 | 583 | -2.52 | -54.7 | -1.91 | -46.1 | 205 | {'entry_hour': 13, 'momentum_bars': 12, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| BTCUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +0.42 | 580 | -1.42 | -41.8 | -0.88 | -31.1 | 198 | {'entry_hour': 2, 'momentum_bars': 8, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| BTCUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | -0.27 | 584 | -0.60 | -15.9 | +0.16 | -1.0 | 191 | {'entry_hour': 15, 'momentum_bars': 5, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| BTCUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +0.41 | 652 | -3.62 | -48.3 | -2.55 | -37.7 | 220 | {'entry_hour': 15, 'momentum_bars': 5, 'sl_mult': 3.0, 'tp_mult': 3.0} |
| BTCUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | -0.22 | 652 | -1.52 | -25.7 | -0.48 | -10.8 | 215 | {'entry_hour': 15, 'momentum_bars': 5, 'sl_mult': 3.0, 'tp_mult': 3.0} |
| BTCUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | -0.35 | 640 | -0.02 | -5.9 | +0.71 | +11.7 | 202 | {'entry_hour': 7, 'momentum_bars': 8, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| BTCUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | -0.12 | 632 | -0.76 | -18.7 | +0.15 | -1.3 | 228 | {'entry_hour': 7, 'momentum_bars': 8, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| BTCUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | -0.16 | 671 | -1.69 | -29.4 | -0.70 | -15.2 | 216 | {'entry_hour': 9, 'momentum_bars': 3, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| BTCUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +0.08 | 670 | -3.77 | -52.2 | -2.68 | -41.3 | 241 | {'entry_hour': 9, 'momentum_bars': 3, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| ETHUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +1.43 | 585 | -0.72 | -33.5 | -0.26 | -21.0 | 203 | {'entry_hour': 9, 'momentum_bars': 3, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| ETHUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +2.45 | 908 | +1.04 | +19.7 | +2.23 | +55.5 | 308 | {'entry_hour': 7, 'momentum_bars': 5, 'sl_mult': 1.5, 'tp_mult': 2.0} |
| ETHUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +2.93 | 728 | -0.33 | -22.6 | +0.29 | -2.8 | 268 | {'entry_hour': 7, 'momentum_bars': 5, 'sl_mult': 1.5, 'tp_mult': 4.0} |
| ETHUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +1.40 | 809 | -1.10 | -40.4 | -0.42 | -24.0 | 285 | {'entry_hour': 7, 'momentum_bars': 3, 'sl_mult': 1.5, 'tp_mult': 3.0} |
| ETHUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +1.76 | 606 | -0.32 | -33.9 | +0.02 | -21.5 | 201 | {'entry_hour': 9, 'momentum_bars': 12, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| ETHUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +1.35 | 611 | -1.91 | -55.9 | -1.43 | -47.5 | 205 | {'entry_hour': 9, 'momentum_bars': 12, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| ETHUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +0.95 | 616 | -0.88 | -40.6 | -0.45 | -29.4 | 204 | {'entry_hour': 2, 'momentum_bars': 12, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| ETHUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +0.76 | 607 | -2.87 | -60.2 | -2.26 | -52.4 | 210 | {'entry_hour': 2, 'momentum_bars': 12, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| ETHUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +0.72 | 696 | -1.94 | -32.0 | -0.81 | -16.4 | 242 | {'entry_hour': 15, 'momentum_bars': 8, 'sl_mult': 2.0, 'tp_mult': 4.0} |
| ETHUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +0.66 | 751 | -1.26 | -23.4 | -0.05 | -4.1 | 264 | {'entry_hour': 15, 'momentum_bars': 8, 'sl_mult': 1.5, 'tp_mult': 4.0} |
| ETHUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | -0.44 | 831 | -2.76 | -51.1 | -1.80 | -38.5 | 270 | {'entry_hour': 9, 'momentum_bars': 8, 'sl_mult': 3.0, 'tp_mult': 2.0} |
| ETHUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | -0.11 | 699 | -2.98 | -57.3 | -2.18 | -47.3 | 248 | {'entry_hour': 15, 'momentum_bars': 8, 'sl_mult': 2.0, 'tp_mult': 4.0} |
| ETHUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +0.17 | 636 | -0.83 | -29.7 | -0.25 | -15.9 | 211 | {'entry_hour': 9, 'momentum_bars': 3, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| ETHUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +0.42 | 604 | +0.89 | +18.9 | +1.53 | +42.4 | 212 | {'entry_hour': 13, 'momentum_bars': 12, 'sl_mult': 3.0, 'tp_mult': 4.0} |

### OOS stitched metrics (taker = gate | maker = optimistic-bound)

| Symbol | Total%(T) | CAGR%(T) | Sh(T) | DD%(T) | Total%(M) | CAGR%(M) | Sh(M) | DD%(M) | BH% | BH Sh | BH DD% | Sh-BH | Trades | Tr/mo |
|--------|----------|----------|-------|--------|----------|----------|-------|--------|-----|-------|--------|-------|--------|-------|
| BTCUSDT | -99.4 | -52.4 | -1.18 | 99.7 | -92.3 | -30.7 | -0.45 | 97.4 | +1792.9 | 0.98 | 77.3 | -2.16 | 3099 | 36.89 |
| ETHUSDT | -99.8 | -58.0 | -1.03 | 99.9 | -96.1 | -37.1 | -0.40 | 99.0 | +1556.7 | 0.90 | 81.2 | -1.93 | 3331 | 39.65 |

### Gate conditions (taker column — OOS metrics only)

| Condition | BTCUSDT | ETHUSDT |
|-----------|---------|---------|
| `total_return_h1 > 0` | FAIL (-93.112) | FAIL (-93.484) |
| `total_return_h2 > 0` | FAIL (-91.987) | FAIL (-96.465) |
| `sharpe_minus_buyhold >= 0` | FAIL (-2.158) | FAIL (-1.928) |

### VERDICT: KILL


---

## 2026-07-27 | mtf_alignment | WF-SWEEP | df6cfa03

**Family:** mtf_alignment  
**Strategy:** mtf_alignment  
**Mode:** walk-forward (IS: 18m, OOS: 6m, step: 6m)  
**Symbols:** BTCUSDT, ETHUSDT  
**Cost:** taker 0.00145 (gate) / maker 0.0006 (optimistic-bound)  
**Grid:** 144 combos, min_trades_is: 30  
**Windows:** 14, 84m total OOS coverage  

### Per-window results

| Symbol | W# | IS period | OOS period | IS Sh | IS Tr | OOS Sh(T) | OOS Ret%(T) | OOS Sh(M) | OOS Ret%(M) | OOS Tr | Params |
|--------|----|-----------|-----------|-------|-------|-----------|------------|-----------|------------|--------|--------|
| BTCUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +0.83 | 326 | +2.99 | +145.2 | +3.22 | +165.4 | 93 | {'fast_ema': 21, 'htf_mult': 6, 'sl_mult': 2.0, 'slow_ema': 50, 'tp_mult': 4.0} |
| BTCUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +1.54 | 307 | +1.06 | +23.0 | +1.41 | +34.7 | 107 | {'fast_ema': 21, 'htf_mult': 6, 'sl_mult': 2.0, 'slow_ema': 50, 'tp_mult': 4.0} |
| BTCUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +1.52 | 222 | -0.90 | -43.2 | -0.74 | -39.0 | 84 | {'fast_ema': 21, 'htf_mult': 4, 'sl_mult': 3.0, 'slow_ema': 100, 'tp_mult': 4.0} |
| BTCUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +1.30 | 316 | +0.68 | +12.4 | +0.98 | +25.3 | 127 | {'fast_ema': 21, 'htf_mult': 6, 'sl_mult': 2.0, 'slow_ema': 50, 'tp_mult': 4.0} |
| BTCUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +1.51 | 236 | +0.73 | +13.4 | +0.89 | +21.9 | 85 | {'fast_ema': 9, 'htf_mult': 4, 'sl_mult': 3.0, 'slow_ema': 50, 'tp_mult': 3.0} |
| BTCUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +1.27 | 246 | -1.11 | -35.6 | -0.87 | -30.6 | 88 | {'fast_ema': 9, 'htf_mult': 4, 'sl_mult': 3.0, 'slow_ema': 50, 'tp_mult': 3.0} |
| BTCUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +1.37 | 264 | -0.97 | -34.1 | -0.70 | -28.1 | 102 | {'fast_ema': 14, 'htf_mult': 6, 'sl_mult': 3.0, 'slow_ema': 100, 'tp_mult': 3.0} |
| BTCUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +0.55 | 267 | +0.45 | +5.2 | +0.80 | +14.1 | 96 | {'fast_ema': 21, 'htf_mult': 6, 'sl_mult': 3.0, 'slow_ema': 100, 'tp_mult': 3.0} |
| BTCUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +0.50 | 268 | +0.69 | +10.3 | +1.06 | +18.9 | 88 | {'fast_ema': 9, 'htf_mult': 6, 'sl_mult': 3.0, 'slow_ema': 100, 'tp_mult': 4.0} |
| BTCUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +0.52 | 391 | -0.18 | -7.4 | +0.45 | +5.1 | 149 | {'fast_ema': 9, 'htf_mult': 4, 'sl_mult': 2.0, 'slow_ema': 100, 'tp_mult': 4.0} |
| BTCUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +0.76 | 272 | -0.77 | -22.7 | -0.43 | -15.7 | 102 | {'fast_ema': 9, 'htf_mult': 6, 'sl_mult': 3.0, 'slow_ema': 100, 'tp_mult': 4.0} |
| BTCUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +0.53 | 265 | +0.09 | -2.9 | +0.45 | +5.2 | 94 | {'fast_ema': 21, 'htf_mult': 6, 'sl_mult': 3.0, 'slow_ema': 100, 'tp_mult': 4.0} |
| BTCUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +0.48 | 337 | -2.17 | -34.7 | -1.43 | -25.2 | 159 | {'fast_ema': 21, 'htf_mult': 6, 'sl_mult': 2.0, 'slow_ema': 100, 'tp_mult': 4.0} |
| BTCUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +0.03 | 304 | -0.46 | -13.4 | -0.04 | -5.3 | 105 | {'fast_ema': 21, 'htf_mult': 4, 'sl_mult': 3.0, 'slow_ema': 50, 'tp_mult': 4.0} |
| ETHUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +0.70 | 236 | +0.90 | +22.0 | +1.07 | +30.5 | 79 | {'fast_ema': 21, 'htf_mult': 4, 'sl_mult': 3.0, 'slow_ema': 50, 'tp_mult': 4.0} |
| ETHUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +2.10 | 241 | +1.05 | +26.8 | +1.31 | +37.7 | 97 | {'fast_ema': 14, 'htf_mult': 4, 'sl_mult': 3.0, 'slow_ema': 50, 'tp_mult': 2.0} |
| ETHUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +1.68 | 240 | -0.09 | -25.2 | +0.08 | -18.9 | 95 | {'fast_ema': 14, 'htf_mult': 4, 'sl_mult': 3.0, 'slow_ema': 50, 'tp_mult': 3.0} |
| ETHUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +1.41 | 266 | +0.53 | +4.3 | +0.74 | +14.2 | 107 | {'fast_ema': 9, 'htf_mult': 6, 'sl_mult': 3.0, 'slow_ema': 100, 'tp_mult': 2.0} |
| ETHUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +1.00 | 267 | +0.96 | +25.3 | +1.12 | +36.2 | 98 | {'fast_ema': 9, 'htf_mult': 6, 'sl_mult': 3.0, 'slow_ema': 100, 'tp_mult': 3.0} |
| ETHUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +0.87 | 474 | -1.96 | -58.2 | -1.52 | -50.6 | 196 | {'fast_ema': 21, 'htf_mult': 4, 'sl_mult': 2.0, 'slow_ema': 50, 'tp_mult': 2.0} |
| ETHUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +0.56 | 428 | +0.88 | +21.1 | +1.18 | +36.4 | 140 | {'fast_ema': 14, 'htf_mult': 6, 'sl_mult': 2.0, 'slow_ema': 100, 'tp_mult': 3.0} |
| ETHUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +0.83 | 291 | +0.24 | -1.6 | +0.50 | +6.4 | 92 | {'fast_ema': 14, 'htf_mult': 6, 'sl_mult': 3.0, 'slow_ema': 100, 'tp_mult': 3.0} |
| ETHUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +0.60 | 279 | -1.68 | -31.8 | -1.22 | -25.2 | 109 | {'fast_ema': 9, 'htf_mult': 6, 'sl_mult': 3.0, 'slow_ema': 100, 'tp_mult': 3.0} |
| ETHUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +0.47 | 291 | -1.07 | -25.6 | -0.69 | -18.8 | 103 | {'fast_ema': 9, 'htf_mult': 6, 'sl_mult': 3.0, 'slow_ema': 50, 'tp_mult': 3.0} |
| ETHUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | -0.26 | 326 | +0.25 | -1.6 | +0.57 | +8.4 | 114 | {'fast_ema': 9, 'htf_mult': 6, 'sl_mult': 3.0, 'slow_ema': 100, 'tp_mult': 2.0} |
| ETHUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | -0.25 | 308 | -0.78 | -28.9 | -0.45 | -21.0 | 124 | {'fast_ema': 9, 'htf_mult': 6, 'sl_mult': 3.0, 'slow_ema': 100, 'tp_mult': 3.0} |
| ETHUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +0.27 | 312 | +0.54 | +6.8 | +0.78 | +16.1 | 98 | {'fast_ema': 9, 'htf_mult': 4, 'sl_mult': 3.0, 'slow_ema': 100, 'tp_mult': 4.0} |
| ETHUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +0.46 | 322 | -0.39 | -20.3 | -0.13 | -13.1 | 101 | {'fast_ema': 9, 'htf_mult': 4, 'sl_mult': 3.0, 'slow_ema': 100, 'tp_mult': 3.0} |

### OOS stitched metrics (taker = gate | maker = optimistic-bound)

| Symbol | Total%(T) | CAGR%(T) | Sh(T) | DD%(T) | Total%(M) | CAGR%(M) | Sh(M) | DD%(M) | BH% | BH Sh | BH DD% | Sh-BH | Trades | Tr/mo |
|--------|----------|----------|-------|--------|----------|----------|-------|--------|-----|-------|--------|-------|--------|-------|
| BTCUSDT | -57.7 | -11.6 | 0.08 | 93.5 | +48.8 | +5.8 | 0.39 | 81.1 | +1792.9 | 0.98 | 77.3 | -0.90 | 1479 | 17.61 |
| ETHUSDT | -77.3 | -19.1 | 0.08 | 94.7 | -14.7 | -2.3 | 0.34 | 83.4 | +1556.7 | 0.90 | 81.2 | -0.82 | 1553 | 18.49 |

### Gate conditions (taker column — OOS metrics only)

| Condition | BTCUSDT | ETHUSDT |
|-----------|---------|---------|
| `total_return_h1 > 0` | PASS | FAIL (-15.067) |
| `total_return_h2 > 0` | FAIL (-58.690) | FAIL (-73.221) |
| `sharpe_minus_buyhold >= 0` | FAIL (-0.896) | FAIL (-0.823) |

### VERDICT: KILL


---

## 2026-07-27 | statistical_zscore | WF-SWEEP | df6cfa03

**Family:** statistical_zscore  
**Strategy:** statistical_zscore  
**Mode:** walk-forward (IS: 18m, OOS: 6m, step: 6m)  
**Symbols:** BTCUSDT, ETHUSDT  
**Cost:** taker 0.00145 (gate) / maker 0.0006 (optimistic-bound)  
**Grid:** 144 combos, min_trades_is: 30  
**Windows:** 14, 84m total OOS coverage  

### Per-window results

| Symbol | W# | IS period | OOS period | IS Sh | IS Tr | OOS Sh(T) | OOS Ret%(T) | OOS Sh(M) | OOS Ret%(M) | OOS Tr | Params |
|--------|----|-----------|-----------|-------|-------|-----------|------------|-----------|------------|--------|--------|
| BTCUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +0.60 | 589 | +0.13 | -7.1 | +0.62 | +9.9 | 197 | {'sl_mult': 2.0, 'tp_mult': 3.0, 'window': 20, 'z_entry': 1.5} |
| BTCUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +0.04 | 456 | -2.22 | -38.8 | -1.59 | -30.3 | 153 | {'sl_mult': 1.0, 'tp_mult': 3.0, 'window': 100, 'z_entry': 2.5} |
| BTCUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +0.31 | 466 | -1.93 | -53.9 | -1.56 | -47.7 | 149 | {'sl_mult': 2.0, 'tp_mult': 3.0, 'window': 60, 'z_entry': 2.5} |
| BTCUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | -0.05 | 348 | -0.90 | -21.2 | -0.48 | -13.8 | 106 | {'sl_mult': 1.0, 'tp_mult': 4.0, 'window': 100, 'z_entry': 3.0} |
| BTCUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | -0.50 | 599 | -2.29 | -59.6 | -1.82 | -52.6 | 188 | {'sl_mult': 1.5, 'tp_mult': 3.0, 'window': 40, 'z_entry': 2.0} |
| BTCUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | -0.37 | 356 | -2.71 | -33.4 | -1.97 | -25.8 | 127 | {'sl_mult': 1.0, 'tp_mult': 2.0, 'window': 100, 'z_entry': 3.0} |
| BTCUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | -0.37 | 714 | -1.31 | -33.5 | -0.55 | -19.0 | 232 | {'sl_mult': 1.0, 'tp_mult': 2.0, 'window': 100, 'z_entry': 2.0} |
| BTCUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | -0.35 | 695 | -1.93 | -38.0 | -1.20 | -27.1 | 191 | {'sl_mult': 2.0, 'tp_mult': 2.0, 'window': 100, 'z_entry': 1.5} |
| BTCUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | -0.67 | 679 | -3.01 | -46.7 | -2.18 | -37.2 | 193 | {'sl_mult': 2.0, 'tp_mult': 2.0, 'window': 100, 'z_entry': 1.5} |
| BTCUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | -0.01 | 372 | -3.24 | -34.5 | -2.44 | -27.5 | 119 | {'sl_mult': 1.5, 'tp_mult': 3.0, 'window': 60, 'z_entry': 3.0} |
| BTCUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | -0.17 | 306 | -1.80 | -21.0 | -1.27 | -15.6 | 78 | {'sl_mult': 2.0, 'tp_mult': 4.0, 'window': 20, 'z_entry': 3.0} |
| BTCUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +0.69 | 355 | -2.41 | -32.9 | -1.74 | -25.5 | 124 | {'sl_mult': 1.5, 'tp_mult': 3.0, 'window': 100, 'z_entry': 3.0} |
| BTCUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | -0.32 | 516 | -4.03 | -49.9 | -3.17 | -42.2 | 168 | {'sl_mult': 1.5, 'tp_mult': 3.0, 'window': 60, 'z_entry': 2.5} |
| BTCUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | -0.57 | 659 | -0.71 | -16.8 | +0.31 | +2.2 | 241 | {'sl_mult': 1.5, 'tp_mult': 3.0, 'window': 60, 'z_entry': 1.5} |
| ETHUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +1.04 | 651 | -0.67 | -33.1 | -0.25 | -21.4 | 189 | {'sl_mult': 2.0, 'tp_mult': 2.0, 'window': 100, 'z_entry': 1.5} |
| ETHUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | -0.16 | 625 | -4.59 | -78.3 | -4.07 | -74.4 | 194 | {'sl_mult': 2.0, 'tp_mult': 2.0, 'window': 100, 'z_entry': 1.5} |
| ETHUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | -0.08 | 604 | +0.14 | -9.7 | +0.60 | +8.2 | 212 | {'sl_mult': 1.0, 'tp_mult': 3.0, 'window': 60, 'z_entry': 2.0} |
| ETHUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | -0.56 | 614 | -0.57 | -31.2 | -0.12 | -18.0 | 208 | {'sl_mult': 1.0, 'tp_mult': 3.0, 'window': 60, 'z_entry': 2.0} |
| ETHUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | -0.14 | 594 | -0.57 | -36.5 | -0.18 | -24.6 | 202 | {'sl_mult': 1.0, 'tp_mult': 4.0, 'window': 60, 'z_entry': 2.0} |
| ETHUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +1.00 | 644 | +0.89 | +21.5 | +1.33 | +43.6 | 197 | {'sl_mult': 2.0, 'tp_mult': 3.0, 'window': 20, 'z_entry': 1.5} |
| ETHUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +1.23 | 630 | -2.78 | -74.8 | -2.36 | -69.8 | 212 | {'sl_mult': 2.0, 'tp_mult': 3.0, 'window': 20, 'z_entry': 1.5} |
| ETHUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | -0.12 | 948 | -0.50 | -20.4 | +0.23 | -1.6 | 249 | {'sl_mult': 1.0, 'tp_mult': 2.0, 'window': 100, 'z_entry': 1.5} |
| ETHUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | -0.44 | 642 | +2.16 | +44.8 | +3.10 | +72.6 | 207 | {'sl_mult': 1.0, 'tp_mult': 4.0, 'window': 40, 'z_entry': 2.0} |
| ETHUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | -0.29 | 622 | -3.88 | -57.1 | -3.17 | -50.2 | 175 | {'sl_mult': 1.5, 'tp_mult': 3.0, 'window': 40, 'z_entry': 1.5} |
| ETHUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +0.57 | 548 | -1.64 | -45.2 | -1.05 | -34.3 | 214 | {'sl_mult': 1.5, 'tp_mult': 4.0, 'window': 20, 'z_entry': 1.5} |
| ETHUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | -0.44 | 581 | +1.55 | +45.2 | +2.20 | +76.0 | 226 | {'sl_mult': 1.5, 'tp_mult': 4.0, 'window': 20, 'z_entry': 1.5} |
| ETHUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | -0.22 | 629 | -2.32 | -59.2 | -1.84 | -51.9 | 192 | {'sl_mult': 1.5, 'tp_mult': 4.0, 'window': 20, 'z_entry': 1.5} |
| ETHUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | -0.75 | 836 | -1.96 | -50.2 | -1.20 | -37.2 | 274 | {'sl_mult': 2.0, 'tp_mult': 2.0, 'window': 20, 'z_entry': 1.5} |

### OOS stitched metrics (taker = gate | maker = optimistic-bound)

| Symbol | Total%(T) | CAGR%(T) | Sh(T) | DD%(T) | Total%(M) | CAGR%(M) | Sh(M) | DD%(M) | BH% | BH Sh | BH DD% | Sh-BH | Trades | Tr/mo |
|--------|----------|----------|-------|--------|----------|----------|-------|--------|-----|-------|--------|-------|--------|-------|
| BTCUSDT | -99.8 | -59.6 | -1.74 | 99.9 | -98.8 | -46.8 | -1.15 | 99.2 | +1792.9 | 0.98 | 77.3 | -2.73 | 2266 | 26.98 |
| ETHUSDT | -99.9 | -60.9 | -1.03 | 99.9 | -98.3 | -44.0 | -0.51 | 98.8 | +1556.7 | 0.90 | 81.2 | -1.93 | 2951 | 35.13 |

### Gate conditions (taker column — OOS metrics only)

| Condition | BTCUSDT | ETHUSDT |
|-----------|---------|---------|
| `total_return_h1 > 0` | FAIL (-96.306) | FAIL (-98.242) |
| `total_return_h2 > 0` | FAIL (-95.220) | FAIL (-92.011) |
| `sharpe_minus_buyhold >= 0` | FAIL (-2.725) | FAIL (-1.933) |

### VERDICT: KILL


---

## 2026-07-27 | composite | WF-SWEEP | df6cfa03

**Family:** composite  
**Strategy:** composite  
**Mode:** walk-forward (IS: 18m, OOS: 6m, step: 6m)  
**Symbols:** BTCUSDT, ETHUSDT  
**Cost:** taker 0.00145 (gate) / maker 0.0006 (optimistic-bound)  
**Grid:** 288 combos, min_trades_is: 30  
**Windows:** 14, 84m total OOS coverage  

### Per-window results

| Symbol | W# | IS period | OOS period | IS Sh | IS Tr | OOS Sh(T) | OOS Ret%(T) | OOS Sh(M) | OOS Ret%(M) | OOS Tr | Params |
|--------|----|-----------|-----------|-------|-------|-----------|------------|-----------|------------|--------|--------|
| BTCUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +1.34 | 375 | +0.79 | +16.3 | +1.12 | +29.5 | 126 | {'bb_period': 20, 'mom_period': 24, 'rsi_period': 21, 'sl_mult': 2.0, 'threshold': 0.6, 'tp_mult': 4.0} |
| BTCUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +1.70 | 336 | +1.58 | +32.6 | +2.08 | +46.5 | 118 | {'bb_period': 40, 'mom_period': 24, 'rsi_period': 21, 'sl_mult': 1.5, 'threshold': 0.6, 'tp_mult': 2.0} |
| BTCUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +1.51 | 382 | +0.51 | +4.5 | +0.79 | +16.9 | 132 | {'bb_period': 20, 'mom_period': 24, 'rsi_period': 21, 'sl_mult': 2.0, 'threshold': 0.5, 'tp_mult': 3.0} |
| BTCUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +1.76 | 359 | -0.84 | -36.2 | -0.51 | -27.8 | 145 | {'bb_period': 40, 'mom_period': 24, 'rsi_period': 21, 'sl_mult': 2.0, 'threshold': 0.4, 'tp_mult': 4.0} |
| BTCUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +1.46 | 372 | -0.38 | -20.9 | -0.02 | -10.8 | 141 | {'bb_period': 40, 'mom_period': 12, 'rsi_period': 21, 'sl_mult': 2.0, 'threshold': 0.6, 'tp_mult': 2.0} |
| BTCUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +0.97 | 389 | -0.25 | -10.2 | +0.25 | +0.5 | 132 | {'bb_period': 40, 'mom_period': 12, 'rsi_period': 21, 'sl_mult': 2.0, 'threshold': 0.6, 'tp_mult': 2.0} |
| BTCUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +0.47 | 408 | -0.43 | -14.0 | +0.08 | -3.3 | 138 | {'bb_period': 40, 'mom_period': 24, 'rsi_period': 21, 'sl_mult': 1.0, 'threshold': 0.6, 'tp_mult': 4.0} |
| BTCUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +0.60 | 396 | +1.03 | +15.7 | +1.64 | +28.3 | 121 | {'bb_period': 40, 'mom_period': 24, 'rsi_period': 21, 'sl_mult': 1.0, 'threshold': 0.6, 'tp_mult': 4.0} |
| BTCUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +1.06 | 391 | -1.16 | -17.3 | -0.35 | -6.9 | 139 | {'bb_period': 40, 'mom_period': 12, 'rsi_period': 21, 'sl_mult': 1.5, 'threshold': 0.6, 'tp_mult': 3.0} |
| BTCUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +0.69 | 434 | -0.03 | -2.3 | +0.85 | +10.4 | 143 | {'bb_period': 40, 'mom_period': 12, 'rsi_period': 21, 'sl_mult': 1.0, 'threshold': 0.6, 'tp_mult': 3.0} |
| BTCUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +0.82 | 410 | -1.90 | -28.4 | -1.01 | -17.3 | 170 | {'bb_period': 40, 'mom_period': 24, 'rsi_period': 21, 'sl_mult': 1.0, 'threshold': 0.6, 'tp_mult': 2.0} |
| BTCUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +0.30 | 358 | +0.18 | +0.1 | +0.75 | +10.5 | 116 | {'bb_period': 40, 'mom_period': 24, 'rsi_period': 21, 'sl_mult': 2.0, 'threshold': 0.6, 'tp_mult': 3.0} |
| BTCUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +0.31 | 417 | -1.27 | -27.1 | -0.62 | -16.3 | 162 | {'bb_period': 20, 'mom_period': 12, 'rsi_period': 14, 'sl_mult': 2.0, 'threshold': 0.3, 'tp_mult': 3.0} |
| BTCUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | -0.13 | 453 | -1.70 | -34.0 | -1.11 | -25.1 | 150 | {'bb_period': 40, 'mom_period': 12, 'rsi_period': 21, 'sl_mult': 2.0, 'threshold': 0.3, 'tp_mult': 3.0} |
| ETHUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +1.24 | 474 | -0.24 | -21.3 | +0.13 | -9.2 | 168 | {'bb_period': 20, 'mom_period': 24, 'rsi_period': 14, 'sl_mult': 1.5, 'threshold': 0.4, 'tp_mult': 4.0} |
| ETHUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +2.23 | 390 | +1.74 | +52.4 | +2.16 | +71.9 | 142 | {'bb_period': 20, 'mom_period': 12, 'rsi_period': 21, 'sl_mult': 2.0, 'threshold': 0.6, 'tp_mult': 3.0} |
| ETHUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +1.81 | 378 | +1.33 | +48.6 | +1.63 | +69.8 | 157 | {'bb_period': 20, 'mom_period': 12, 'rsi_period': 21, 'sl_mult': 2.0, 'threshold': 0.5, 'tp_mult': 4.0} |
| ETHUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +1.61 | 545 | -0.47 | -32.5 | -0.08 | -20.2 | 198 | {'bb_period': 20, 'mom_period': 12, 'rsi_period': 21, 'sl_mult': 1.5, 'threshold': 0.5, 'tp_mult': 3.0} |
| ETHUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +1.43 | 431 | +0.20 | -16.5 | +0.45 | -4.5 | 158 | {'bb_period': 20, 'mom_period': 12, 'rsi_period': 21, 'sl_mult': 2.0, 'threshold': 0.5, 'tp_mult': 4.0} |
| ETHUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +1.38 | 371 | -0.15 | -15.6 | +0.19 | -5.1 | 138 | {'bb_period': 40, 'mom_period': 12, 'rsi_period': 14, 'sl_mult': 2.0, 'threshold': 0.6, 'tp_mult': 4.0} |
| ETHUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +1.19 | 394 | -1.51 | -58.2 | -1.19 | -51.7 | 168 | {'bb_period': 20, 'mom_period': 12, 'rsi_period': 14, 'sl_mult': 2.0, 'threshold': 0.4, 'tp_mult': 3.0} |
| ETHUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +0.90 | 551 | +0.79 | +16.6 | +1.20 | +33.5 | 159 | {'bb_period': 20, 'mom_period': 12, 'rsi_period': 21, 'sl_mult': 1.5, 'threshold': 0.3, 'tp_mult': 3.0} |
| ETHUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +0.97 | 434 | -0.98 | -16.4 | -0.28 | -6.6 | 130 | {'bb_period': 40, 'mom_period': 24, 'rsi_period': 14, 'sl_mult': 2.0, 'threshold': 0.6, 'tp_mult': 2.0} |
| ETHUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +0.90 | 406 | +0.44 | +4.7 | +1.16 | +18.3 | 143 | {'bb_period': 40, 'mom_period': 24, 'rsi_period': 14, 'sl_mult': 2.0, 'threshold': 0.6, 'tp_mult': 2.0} |
| ETHUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +0.39 | 407 | +0.08 | -3.8 | +0.58 | +8.6 | 142 | {'bb_period': 40, 'mom_period': 24, 'rsi_period': 14, 'sl_mult': 2.0, 'threshold': 0.6, 'tp_mult': 2.0} |
| ETHUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +0.04 | 419 | -1.99 | -53.9 | -1.57 | -47.0 | 165 | {'bb_period': 20, 'mom_period': 24, 'rsi_period': 14, 'sl_mult': 2.0, 'threshold': 0.3, 'tp_mult': 3.0} |
| ETHUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +0.32 | 416 | +0.37 | +2.9 | +0.88 | +17.1 | 152 | {'bb_period': 40, 'mom_period': 12, 'rsi_period': 21, 'sl_mult': 2.0, 'threshold': 0.6, 'tp_mult': 2.0} |
| ETHUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +0.46 | 427 | -0.87 | -20.8 | -0.31 | -10.7 | 141 | {'bb_period': 40, 'mom_period': 24, 'rsi_period': 21, 'sl_mult': 1.0, 'threshold': 0.6, 'tp_mult': 4.0} |

### OOS stitched metrics (taker = gate | maker = optimistic-bound)

| Symbol | Total%(T) | CAGR%(T) | Sh(T) | DD%(T) | Total%(M) | CAGR%(M) | Sh(M) | DD%(M) | BH% | BH Sh | BH DD% | Sh-BH | Trades | Tr/mo |
|--------|----------|----------|-------|--------|----------|----------|-------|--------|-----|-------|--------|-------|--------|-------|
| BTCUSDT | -79.7 | -20.4 | -0.20 | 93.0 | +4.9 | +0.7 | 0.26 | 71.4 | +1792.9 | 0.98 | 77.3 | -1.19 | 1933 | 23.01 |
| ETHUSDT | -86.9 | -25.2 | -0.08 | 96.5 | -17.7 | -2.8 | 0.30 | 86.4 | +1556.7 | 0.90 | 81.2 | -0.98 | 2161 | 25.73 |

### Gate conditions (taker column — OOS metrics only)

| Condition | BTCUSDT | ETHUSDT |
|-----------|---------|---------|
| `total_return_h1 > 0` | FAIL (-37.171) | FAIL (-62.588) |
| `total_return_h2 > 0` | FAIL (-67.750) | FAIL (-65.053) |
| `sharpe_minus_buyhold >= 0` | FAIL (-1.185) | FAIL (-0.980) |

### VERDICT: KILL


---

## 2026-07-27 | dca_4h_v2 | 0fa31f56

**Gate:** dca_4h_v2  
**Strategy:** dca_4h_v2  
**Symbols:** BTCUSDT  
**Timeframe:** 1h | data_range: full_history | cost_per_side: 0.00145  
**Pass mode:** any_symbol  

### Per-symbol metrics

| Symbol | Total% | CAGR% | Sharpe | maxDD% | B&H Total% | B&H Sharpe | B&H maxDD% | Sh−BH | DD/BH | H1% | H2% | Lots |
|--------|--------|-------|--------|--------|------------|-----------|-----------|-------|-------|-----|-----|----------|
| BTCUSDT | -100.0 | -89.6 | -0.66 | 100.0 | +1409.0 | 0.78 | 83.9 | -1.44 | 1.19 | -100.0 | -100.0 | 7900 |

### Gate conditions

| Condition | BTCUSDT |
|-----------|---------|
| `total_return_h1 > 0` | FAIL (-99.979) |
| `total_return_h2 > 0` | FAIL (-99.999) |
| `sharpe_minus_buyhold >= 0` | FAIL (-1.442) |
| `win_rate >= 0.5` | FAIL (0.483) |
| `num_trades >= 1000` | PASS |

### VERDICT: KILL


---

## 2026-07-27 | dca_4h_v1 | 0fa31f56

**Gate:** dca_4h_v1  
**Strategy:** dca_4h  
**Symbols:** BTCUSDT  
**Timeframe:** 1h | data_range: full_history | cost_per_side: 0.00145  
**Pass mode:** any_symbol  

### Per-symbol metrics

| Symbol | Total% | CAGR% | Sharpe | maxDD% | B&H Total% | B&H Sharpe | B&H maxDD% | Sh−BH | DD/BH | H1% | H2% | Lots |
|--------|--------|-------|--------|--------|------------|-----------|-----------|-------|-------|-----|-----|----------|
| BTCUSDT | -100.0 | -100.0 | -0.53 | 100.0 | +1409.0 | 0.78 | 83.9 | -1.32 | 1.19 | -100.0 | -100.0 | 11537 |

### Gate conditions

| Condition | BTCUSDT |
|-----------|---------|
| `total_return_h1 > 0` | FAIL (-100.000) |
| `total_return_h2 > 0` | FAIL (-100.000) |
| `sharpe_minus_buyhold >= 0` | FAIL (-1.316) |
| `win_rate >= 0.5` | FAIL (0.476) |
| `num_trades >= 1000` | PASS |

### VERDICT: KILL


---

## 2026-07-27 | dca_4h_v2 | 45434684

**Gate:** dca_4h_v2  
**Strategy:** dca_4h_v2  
**Symbols:** BTCUSDT  
**Timeframe:** 1h | data_range: full_history | cost_per_side: 0.00145  
**Pass mode:** any_symbol  

### Per-symbol metrics

| Symbol | Total% | CAGR% | Sharpe | maxDD% | B&H Total% | B&H Sharpe | B&H maxDD% | Sh−BH | DD/BH | H1% | H2% | Lots |
|--------|--------|-------|--------|--------|------------|-----------|-----------|-------|-------|-----|-----|----------|
| BTCUSDT | -100.0 | -89.6 | -0.66 | 100.0 | +1409.0 | 0.78 | 83.9 | -1.44 | 1.19 | -100.0 | -100.0 | 7900 |

### Gate conditions

| Condition | BTCUSDT |
|-----------|---------|
| `total_return_h1 > 0` | FAIL (-99.979) |
| `total_return_h2 > 0` | FAIL (-99.999) |
| `sharpe_minus_buyhold >= 0` | FAIL (-1.442) |
| `win_rate >= 0.5` | FAIL (0.483) |
| `num_trades >= 1000` | PASS |

### VERDICT: KILL


---

## 2026-07-27 | dca_5m_v3 | d37af98b

**Gate:** dca_5m_v3  
**Strategy:** dca_5m_v3  
**Symbols:** BTCUSDT  
**Timeframe:** 5m | data_range: full_history | cost_per_side: 0.00145  
**Pass mode:** any_symbol  

### Per-symbol metrics

| Symbol | Total% | CAGR% | Sharpe | maxDD% | B&H Total% | B&H Sharpe | B&H maxDD% | Sh−BH | DD/BH | H1% | H2% | Lots |
|--------|--------|-------|--------|--------|------------|-----------|-----------|-------|-------|-----|-----|----------|
| BTCUSDT | -100.0 | -93.4 | -1.28 | 100.0 | +1424.6 | 0.78 | 84.0 | -2.06 | 1.19 | -100.0 | -100.0 | 10197 |

### Gate conditions

| Condition | BTCUSDT |
|-----------|---------|
| `total_return_h1 > 0` | FAIL (-100.000) |
| `total_return_h2 > 0` | FAIL (-99.998) |
| `sharpe_minus_buyhold >= 0` | FAIL (-2.056) |
| `win_rate >= 0.5` | FAIL (0.473) |
| `num_trades >= 1000` | PASS |

### VERDICT: KILL


---

## 2026-07-27 | dual_momentum_maker_v1 | WF-SWEEP-MAKER | 266a5524

**Family:** dual_momentum_maker_v1  
**Strategy:** dual_momentum  
**Mode:** walk-forward maker-fill (IS: 18m, OOS: 6m, step: 6m)  
**Execution:** maker_v1 — limit entry 1-bar fill check, SL=taker, TP/time=maker-or-taker-fallback  
**Symbols:** BTCUSDT, ETHUSDT  
**Cost:** maker 0.0006 / taker 0.00145 (SL + fallback)  
**Grid:** 192 combos, min_trades_is: 30  
**Windows:** 14, 84m total OOS coverage  

### Per-window results

| Symbol | W# | IS period | OOS period | IS Sh | IS Tr | OOS Sh | OOS Ret% | OOS Tr | Fill% | Tkr% | Params |
|--------|----|-----------|-----------|-------|-------|--------|----------|--------|-------|------|--------|
| BTCUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +1.18 | 309 | +0.60 | +8.9 | 110 | 96% | 39% | {'long_period': 24, 'short_period': 3, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| BTCUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +1.33 | 274 | -0.72 | -22.7 | 90 | 93% | 39% | {'long_period': 96, 'short_period': 3, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| BTCUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +1.45 | 304 | +0.49 | +2.8 | 104 | 98% | 35% | {'long_period': 72, 'short_period': 12, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| BTCUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +1.68 | 332 | +0.29 | -2.8 | 120 | 98% | 55% | {'long_period': 48, 'short_period': 3, 'sl_mult': 2.0, 'tp_mult': 5.0} |
| BTCUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +1.60 | 284 | +0.17 | -10.5 | 88 | 99% | 39% | {'long_period': 72, 'short_period': 12, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| BTCUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +1.74 | 381 | -2.40 | -56.3 | 146 | 100% | 73% | {'long_period': 72, 'short_period': 6, 'sl_mult': 1.5, 'tp_mult': 5.0} |
| BTCUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +1.16 | 311 | -0.05 | -12.6 | 109 | 100% | 42% | {'long_period': 72, 'short_period': 3, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| BTCUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +0.80 | 335 | -1.19 | -28.8 | 124 | 99% | 58% | {'long_period': 48, 'short_period': 6, 'sl_mult': 2.0, 'tp_mult': 5.0} |
| BTCUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +0.32 | 341 | -0.87 | -19.9 | 119 | 95% | 60% | {'long_period': 72, 'short_period': 6, 'sl_mult': 2.0, 'tp_mult': 5.0} |
| BTCUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +0.44 | 351 | -1.45 | -28.1 | 121 | 98% | 57% | {'long_period': 72, 'short_period': 6, 'sl_mult': 2.0, 'tp_mult': 5.0} |
| BTCUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | -0.01 | 303 | +0.29 | +0.5 | 109 | 98% | 46% | {'long_period': 48, 'short_period': 6, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| BTCUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +0.12 | 571 | -1.60 | -34.4 | 193 | 97% | 48% | {'long_period': 72, 'short_period': 3, 'sl_mult': 2.0, 'tp_mult': 2.0} |
| BTCUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +0.23 | 464 | -3.74 | -55.8 | 176 | 99% | 59% | {'long_period': 72, 'short_period': 3, 'sl_mult': 2.0, 'tp_mult': 3.0} |
| BTCUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | -0.11 | 387 | -2.26 | -41.0 | 139 | 99% | 62% | {'long_period': 24, 'short_period': 6, 'sl_mult': 2.0, 'tp_mult': 5.0} |
| ETHUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +1.05 | 364 | +0.26 | -5.8 | 114 | 99% | 35% | {'long_period': 24, 'short_period': 3, 'sl_mult': 3.0, 'tp_mult': 3.0} |
| ETHUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +2.04 | 292 | +1.45 | +45.5 | 96 | 95% | 38% | {'long_period': 24, 'short_period': 12, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| ETHUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +1.88 | 289 | +0.04 | -18.9 | 102 | 96% | 43% | {'long_period': 24, 'short_period': 12, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| ETHUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +1.74 | 385 | +0.71 | +12.1 | 133 | 96% | 53% | {'long_period': 48, 'short_period': 3, 'sl_mult': 2.0, 'tp_mult': 4.0} |
| ETHUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +1.75 | 312 | +1.21 | +43.8 | 111 | 100% | 41% | {'long_period': 48, 'short_period': 12, 'sl_mult': 3.0, 'tp_mult': 4.0} |
| ETHUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +2.27 | 376 | -2.29 | -64.7 | 132 | 98% | 64% | {'long_period': 72, 'short_period': 12, 'sl_mult': 2.0, 'tp_mult': 4.0} |
| ETHUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +1.68 | 296 | +1.53 | +61.7 | 98 | 100% | 41% | {'long_period': 72, 'short_period': 12, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| ETHUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +1.76 | 294 | +0.68 | +12.2 | 97 | 98% | 41% | {'long_period': 72, 'short_period': 12, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| ETHUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +0.90 | 290 | -2.36 | -42.3 | 100 | 99% | 52% | {'long_period': 72, 'short_period': 12, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| ETHUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +0.72 | 297 | -1.88 | -37.1 | 108 | 98% | 49% | {'long_period': 24, 'short_period': 3, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| ETHUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | -0.15 | 423 | -1.61 | -46.1 | 157 | 99% | 70% | {'long_period': 48, 'short_period': 3, 'sl_mult': 1.5, 'tp_mult': 5.0} |
| ETHUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +0.13 | 574 | -4.42 | -76.7 | 215 | 99% | 57% | {'long_period': 72, 'short_period': 3, 'sl_mult': 2.0, 'tp_mult': 2.0} |
| ETHUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +0.02 | 385 | -0.27 | -19.3 | 131 | 100% | 59% | {'long_period': 72, 'short_period': 6, 'sl_mult': 2.0, 'tp_mult': 5.0} |
| ETHUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +0.12 | 354 | -0.13 | -13.7 | 115 | 98% | 46% | {'long_period': 24, 'short_period': 6, 'sl_mult': 3.0, 'tp_mult': 4.0} |

### OOS stitched metrics (maker-fill simulation)

| Symbol | Total% | CAGR% | Sharpe | maxDD% | BH% | BH Sh | Sh-BH | Trades | Tr/mo | Fill% | Tkr% | H1% | H2% |
|--------|--------|-------|--------|--------|-----|-------|-------|--------|-------|-------|------|-----|-----|
| BTCUSDT | -98.0 | -42.7 | -0.62 | 98.7 | +1792.9 | 0.98 | -1.60 | 1748 | 20.81 | 98% | 52% | -69.5 | -93.4 |
| ETHUSDT | -96.4 | -37.7 | -0.24 | 99.2 | +1556.7 | 0.90 | -1.14 | 1709 | 20.35 | 98% | 51% | +2.2 | -96.4 |

### Gate conditions (maker-sim metrics — OOS only)

| Condition | BTCUSDT | ETHUSDT |
|-----------|---------|---------|
| `total_return_h1 > 0` | FAIL (-69.537) | PASS |
| `total_return_h2 > 0` | FAIL (-93.363) | FAIL (-96.434) |
| `sharpe_minus_buyhold >= 0` | FAIL (-1.604) | FAIL (-1.145) |

### VERDICT: KILL


---

## 2026-07-27 | trend_pullback_maker_v1 | WF-SWEEP-MAKER | 266a5524

**Family:** trend_pullback_maker_v1  
**Strategy:** trend_pullback  
**Mode:** walk-forward maker-fill (IS: 18m, OOS: 6m, step: 6m)  
**Execution:** maker_v1 — limit entry 1-bar fill check, SL=taker, TP/time=maker-or-taker-fallback  
**Symbols:** BTCUSDT, ETHUSDT  
**Cost:** maker 0.0006 / taker 0.00145 (SL + fallback)  
**Grid:** 192 combos, min_trades_is: 30  
**Windows:** 14, 84m total OOS coverage  

### Per-window results

| Symbol | W# | IS period | OOS period | IS Sh | IS Tr | OOS Sh | OOS Ret% | OOS Tr | Fill% | Tkr% | Params |
|--------|----|-----------|-----------|-------|-------|--------|----------|--------|-------|------|--------|
| BTCUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +0.91 | 204 | +0.79 | +14.5 | 65 | 100% | 56% | {'ema_period': 50, 'rsi_pullback_lo': 50, 'sl_mult': 1.5, 'tp_mult': 5.0} |
| BTCUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +2.02 | 101 | -1.68 | -20.9 | 38 | 100% | 66% | {'ema_period': 100, 'rsi_pullback_lo': 42, 'sl_mult': 1.5, 'tp_mult': 4.0} |
| BTCUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +0.97 | 93 | -1.16 | -22.8 | 34 | 100% | 62% | {'ema_period': 100, 'rsi_pullback_lo': 42, 'sl_mult': 2.0, 'tp_mult': 4.0} |
| BTCUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +0.71 | 101 | +1.04 | +16.1 | 32 | 100% | 31% | {'ema_period': 50, 'rsi_pullback_lo': 46, 'sl_mult': 3.0, 'tp_mult': 2.0} |
| BTCUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +0.95 | 214 | +2.72 | +100.5 | 80 | 100% | 46% | {'ema_period': 50, 'rsi_pullback_lo': 50, 'sl_mult': 2.0, 'tp_mult': 3.0} |
| BTCUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +2.32 | 110 | +1.70 | +16.1 | 34 | 100% | 48% | {'ema_period': 50, 'rsi_pullback_lo': 46, 'sl_mult': 1.0, 'tp_mult': 2.0} |
| BTCUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +2.98 | 107 | -0.20 | -3.2 | 32 | 97% | 62% | {'ema_period': 50, 'rsi_pullback_lo': 46, 'sl_mult': 1.0, 'tp_mult': 2.0} |
| BTCUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +2.51 | 105 | +0.74 | +5.7 | 35 | 100% | 50% | {'ema_period': 50, 'rsi_pullback_lo': 46, 'sl_mult': 1.0, 'tp_mult': 2.0} |
| BTCUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +1.06 | 96 | +0.20 | +1.0 | 36 | 100% | 36% | {'ema_period': 50, 'rsi_pullback_lo': 46, 'sl_mult': 3.0, 'tp_mult': 2.0} |
| BTCUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +1.00 | 41 | +1.41 | +10.0 | 16 | 100% | 38% | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 2.0, 'tp_mult': 4.0} |
| BTCUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +1.77 | 46 | +2.33 | +17.2 | 16 | 100% | 44% | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 1.5, 'tp_mult': 4.0} |
| BTCUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +1.99 | 47 | -0.73 | -4.3 | 16 | 100% | 62% | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 1.5, 'tp_mult': 3.0} |
| BTCUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +1.48 | 47 | -1.51 | -7.0 | 13 | 100% | 69% | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 1.5, 'tp_mult': 3.0} |
| BTCUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +0.52 | 41 | -0.41 | -3.2 | 15 | 100% | 73% | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 1.5, 'tp_mult': 5.0} |
| ETHUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +1.31 | 178 | +2.47 | +99.6 | 61 | 100% | 28% | {'ema_period': 50, 'rsi_pullback_lo': 50, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| ETHUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +2.31 | 191 | +0.74 | +12.6 | 71 | 100% | 52% | {'ema_period': 50, 'rsi_pullback_lo': 50, 'sl_mult': 2.0, 'tp_mult': 5.0} |
| ETHUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +1.77 | 228 | -0.07 | -10.1 | 65 | 100% | 55% | {'ema_period': 50, 'rsi_pullback_lo': 50, 'sl_mult': 2.0, 'tp_mult': 3.0} |
| ETHUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +1.45 | 32 | -0.61 | -12.3 | 13 | 100% | 62% | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| ETHUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +0.62 | 39 | +1.36 | +22.7 | 18 | 100% | 56% | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 1.0, 'tp_mult': 5.0} |
| ETHUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +1.22 | 41 | -1.23 | -14.9 | 20 | 100% | 75% | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 1.0, 'tp_mult': 4.0} |
| ETHUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +1.12 | 120 | -0.79 | -14.1 | 41 | 98% | 61% | {'ema_period': 50, 'rsi_pullback_lo': 46, 'sl_mult': 1.0, 'tp_mult': 2.0} |
| ETHUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +1.13 | 116 | -1.17 | -14.8 | 42 | 100% | 56% | {'ema_period': 50, 'rsi_pullback_lo': 46, 'sl_mult': 1.5, 'tp_mult': 2.0} |
| ETHUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +0.90 | 53 | -0.78 | -5.7 | 16 | 100% | 38% | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 3.0, 'tp_mult': 2.0} |
| ETHUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +0.86 | 50 | +0.96 | +4.7 | 13 | 100% | 42% | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 1.0, 'tp_mult': 3.0} |
| ETHUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +1.28 | 49 | +2.74 | +20.8 | 14 | 100% | 43% | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 1.0, 'tp_mult': 3.0} |
| ETHUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +1.55 | 39 | +0.36 | +2.5 | 12 | 100% | 50% | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 3.0, 'tp_mult': 3.0} |
| ETHUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +2.12 | 37 | +1.04 | +11.9 | 15 | 100% | 29% | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 3.0, 'tp_mult': 5.0} |
| ETHUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +1.72 | 40 | -2.34 | -23.5 | 14 | 93% | 64% | {'ema_period': 100, 'rsi_pullback_lo': 38, 'sl_mult': 3.0, 'tp_mult': 5.0} |

### OOS stitched metrics (maker-fill simulation)

| Symbol | Total% | CAGR% | Sharpe | maxDD% | BH% | BH Sh | Sh-BH | Trades | Tr/mo | Fill% | Tkr% | H1% | H2% |
|--------|--------|-------|--------|--------|-----|-------|-------|--------|-------|-------|------|-----|-----|
| BTCUSDT | +116.7 | +11.7 | 0.53 | 47.4 | +1792.9 | 0.98 | -0.45 | 462 | 5.50 | 100% | 52% | +89.6 | +14.3 |
| ETHUSDT | +41.8 | +5.1 | 0.32 | 54.4 | +1556.7 | 0.90 | -0.59 | 415 | 4.94 | 100% | 50% | +62.1 | -12.5 |

### Gate conditions (maker-sim metrics — OOS only)

| Condition | BTCUSDT | ETHUSDT |
|-----------|---------|---------|
| `total_return_h1 > 0` | PASS | PASS |
| `total_return_h2 > 0` | PASS | FAIL (-12.511) |
| `sharpe_minus_buyhold >= 0` | FAIL (-0.452) | FAIL (-0.586) |

### VERDICT: KILL


---

## 2026-07-27 | volatility_expansion_maker_v1 | WF-SWEEP-MAKER | 266a5524

**Family:** volatility_expansion_maker_v1  
**Strategy:** volatility_expansion  
**Mode:** walk-forward maker-fill (IS: 18m, OOS: 6m, step: 6m)  
**Execution:** maker_v1 — limit entry 1-bar fill check, SL=taker, TP/time=maker-or-taker-fallback  
**Symbols:** BTCUSDT, ETHUSDT  
**Cost:** maker 0.0006 / taker 0.00145 (SL + fallback)  
**Grid:** 128 combos, min_trades_is: 30  
**Windows:** 14, 84m total OOS coverage  

### Per-window results

| Symbol | W# | IS period | OOS period | IS Sh | IS Tr | OOS Sh | OOS Ret% | OOS Tr | Fill% | Tkr% | Params |
|--------|----|-----------|-----------|-------|-------|--------|----------|--------|-------|------|--------|
| BTCUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +1.22 | 60 | +0.75 | +10.8 | 25 | 93% | 32% | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 3.0} |
| BTCUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +1.69 | 45 | +0.26 | +1.5 | 17 | 100% | 41% | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 2.0} |
| BTCUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +1.57 | 59 | -0.30 | -12.0 | 19 | 100% | 47% | {'atr_period': 21, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 2.0} |
| BTCUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +0.43 | 57 | -2.42 | -25.0 | 20 | 100% | 60% | {'atr_period': 21, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 2.0} |
| BTCUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +0.29 | 88 | +0.36 | +3.3 | 9 | 100% | 22% | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 2.0} |
| BTCUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +0.17 | 68 | +3.21 | +40.8 | 16 | 100% | 12% | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 2.0} |
| BTCUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +1.22 | 56 | +1.72 | +23.2 | 19 | 100% | 26% | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 2.0} |
| BTCUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +1.50 | 45 | +3.48 | +51.4 | 38 | 100% | 34% | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 3.0} |
| BTCUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +2.83 | 79 | +1.22 | +10.8 | 41 | 91% | 48% | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 2.0} |
| BTCUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +2.22 | 97 | +0.07 | -0.5 | 43 | 98% | 53% | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 3.0} |
| BTCUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +2.04 | 134 | -0.66 | -10.2 | 48 | 98% | 52% | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 2.0} |
| BTCUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +0.88 | 75 | -1.40 | -12.8 | 20 | 100% | 45% | {'atr_period': 21, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 2.0} |
| BTCUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | -0.01 | 71 | +0.35 | +1.6 | 10 | 100% | 40% | {'atr_period': 21, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 2.0} |
| BTCUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +0.08 | 54 | +0.47 | +1.9 | 10 | 100% | 30% | {'atr_period': 21, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 2.0} |
| ETHUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +0.29 | 36 | -0.01 | -2.6 | 10 | 100% | 30% | {'atr_period': 21, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 4.0} |
| ETHUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +1.80 | 38 | +1.41 | +15.3 | 10 | 100% | 30% | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 4.0} |
| ETHUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +2.00 | 43 | +1.13 | +20.3 | 13 | 93% | 31% | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 4.0} |
| ETHUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +1.26 | 39 | -1.91 | -21.7 | 8 | 89% | 75% | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 4.0} |
| ETHUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +1.59 | 34 | -0.70 | -18.1 | 4 | 100% | 25% | {'atr_period': 21, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 5.0} |
| ETHUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +1.03 | 47 | +0.44 | +4.7 | 14 | 100% | 36% | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 4.0} |
| ETHUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +0.90 | 43 | +1.25 | +12.2 | 7 | 100% | 71% | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 4.0} |
| ETHUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +0.60 | 33 | -0.48 | -7.9 | 22 | 100% | 55% | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 5.0} |
| ETHUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +0.85 | 48 | -2.10 | -15.3 | 27 | 93% | 62% | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 3.0} |
| ETHUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +1.22 | 41 | +0.17 | +0.7 | 21 | 100% | 19% | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 2.0} |
| ETHUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +1.01 | 62 | -0.76 | -11.8 | 14 | 93% | 43% | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 2.0} |
| ETHUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +0.36 | 57 | +0.03 | -1.3 | 13 | 100% | 69% | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 4.0} |
| ETHUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +0.53 | 73 | +0.07 | -1.9 | 20 | 100% | 50% | {'atr_period': 14, 'avg_period': 40, 'expansion_mult': 1.5, 'sl_mult': 2.5, 'tp_mult': 5.0} |
| ETHUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +0.59 | 41 | +1.73 | +15.6 | 20 | 100% | 35% | {'atr_period': 14, 'avg_period': 20, 'expansion_mult': 1.5, 'sl_mult': 1.5, 'tp_mult': 2.0} |

### OOS stitched metrics (maker-fill simulation)

| Symbol | Total% | CAGR% | Sharpe | maxDD% | BH% | BH Sh | Sh-BH | Trades | Tr/mo | Fill% | Tkr% | H1% | H2% |
|--------|--------|-------|--------|--------|-----|-------|-------|--------|-------|-------|------|-----|-----|
| BTCUSDT | +79.8 | +8.7 | 0.45 | 56.9 | +1792.9 | 0.98 | -0.53 | 335 | 3.99 | 98% | 42% | +36.7 | +31.5 |
| ETHUSDT | -21.1 | -3.3 | 0.02 | 65.7 | +1556.7 | 0.90 | -0.88 | 203 | 2.42 | 98% | 45% | +1.7 | -22.4 |

### Gate conditions (maker-sim metrics — OOS only)

| Condition | BTCUSDT | ETHUSDT |
|-----------|---------|---------|
| `total_return_h1 > 0` | PASS | PASS |
| `total_return_h2 > 0` | PASS | FAIL (-22.446) |
| `sharpe_minus_buyhold >= 0` | FAIL (-0.530) | FAIL (-0.882) |

### VERDICT: KILL


---

## 2026-07-27 | volume_confirm_maker_v1 | WF-SWEEP-MAKER | 266a5524

**Family:** volume_confirm_maker_v1  
**Strategy:** volume_confirm  
**Mode:** walk-forward maker-fill (IS: 18m, OOS: 6m, step: 6m)  
**Execution:** maker_v1 — limit entry 1-bar fill check, SL=taker, TP/time=maker-or-taker-fallback  
**Symbols:** BTCUSDT, ETHUSDT  
**Cost:** maker 0.0006 / taker 0.00145 (SL + fallback)  
**Grid:** 192 combos, min_trades_is: 30  
**Windows:** 14, 84m total OOS coverage  

### Per-window results

| Symbol | W# | IS period | OOS period | IS Sh | IS Tr | OOS Sh | OOS Ret% | OOS Tr | Fill% | Tkr% | Params |
|--------|----|-----------|-----------|-------|-------|--------|----------|--------|-------|------|--------|
| BTCUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +1.51 | 103 | -0.09 | -6.5 | 46 | 96% | 54% | {'lookback': 10, 'sl_mult': 2.0, 'tp_mult': 4.0, 'vol_mult': 3.0} |
| BTCUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +2.19 | 149 | +1.92 | +27.1 | 66 | 99% | 50% | {'lookback': 30, 'sl_mult': 1.0, 'tp_mult': 2.0, 'vol_mult': 3.0} |
| BTCUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +1.63 | 174 | -0.59 | -18.2 | 62 | 97% | 58% | {'lookback': 30, 'sl_mult': 1.0, 'tp_mult': 2.0, 'vol_mult': 3.0} |
| BTCUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +1.94 | 169 | +0.05 | -2.1 | 41 | 98% | 54% | {'lookback': 20, 'sl_mult': 1.5, 'tp_mult': 4.0, 'vol_mult': 3.0} |
| BTCUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +1.68 | 187 | +1.22 | +20.1 | 35 | 100% | 57% | {'lookback': 20, 'sl_mult': 1.0, 'tp_mult': 2.0, 'vol_mult': 3.0} |
| BTCUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +1.55 | 178 | -0.98 | -21.3 | 70 | 99% | 55% | {'lookback': 15, 'sl_mult': 2.0, 'tp_mult': 4.0, 'vol_mult': 2.5} |
| BTCUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +1.24 | 121 | +0.01 | -1.9 | 52 | 95% | 48% | {'lookback': 20, 'sl_mult': 1.5, 'tp_mult': 2.0, 'vol_mult': 3.0} |
| BTCUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +1.13 | 131 | -0.31 | -3.0 | 27 | 100% | 56% | {'lookback': 20, 'sl_mult': 1.5, 'tp_mult': 2.0, 'vol_mult': 3.0} |
| BTCUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +1.21 | 107 | -2.63 | -28.7 | 51 | 98% | 47% | {'lookback': 30, 'sl_mult': 3.0, 'tp_mult': 4.0, 'vol_mult': 3.0} |
| BTCUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +0.37 | 119 | +0.16 | +0.3 | 67 | 100% | 46% | {'lookback': 30, 'sl_mult': 2.0, 'tp_mult': 4.0, 'vol_mult': 3.0} |
| BTCUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +0.61 | 226 | -0.46 | -10.7 | 90 | 97% | 51% | {'lookback': 10, 'sl_mult': 2.0, 'tp_mult': 3.0, 'vol_mult': 2.5} |
| BTCUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +0.80 | 275 | -0.70 | -11.9 | 97 | 98% | 45% | {'lookback': 20, 'sl_mult': 2.0, 'tp_mult': 2.0, 'vol_mult': 2.5} |
| BTCUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +1.05 | 263 | +0.36 | +3.1 | 81 | 98% | 32% | {'lookback': 20, 'sl_mult': 3.0, 'tp_mult': 2.0, 'vol_mult': 2.5} |
| BTCUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +0.73 | 258 | -1.52 | -21.5 | 88 | 96% | 37% | {'lookback': 20, 'sl_mult': 3.0, 'tp_mult': 2.0, 'vol_mult': 2.5} |
| ETHUSDT | W1 | 2017-08-17→2019-02-17 | 2019-02-17→2019-08-17 | +1.16 | 199 | -0.17 | -14.3 | 79 | 98% | 31% | {'lookback': 30, 'sl_mult': 3.0, 'tp_mult': 3.0, 'vol_mult': 2.0} |
| ETHUSDT | W2 | 2018-02-17→2019-08-17 | 2019-08-17→2020-02-17 | +2.63 | 183 | -0.17 | -7.1 | 83 | 97% | 59% | {'lookback': 30, 'sl_mult': 1.5, 'tp_mult': 3.0, 'vol_mult': 2.5} |
| ETHUSDT | W3 | 2018-08-17→2020-02-17 | 2020-02-17→2020-08-17 | +2.50 | 183 | +1.59 | +44.7 | 67 | 93% | 51% | {'lookback': 30, 'sl_mult': 1.0, 'tp_mult': 2.0, 'vol_mult': 3.0} |
| ETHUSDT | W4 | 2019-02-17→2020-08-17 | 2020-08-17→2021-02-17 | +2.94 | 191 | -0.27 | -8.3 | 48 | 98% | 54% | {'lookback': 20, 'sl_mult': 1.5, 'tp_mult': 2.0, 'vol_mult': 3.0} |
| ETHUSDT | W5 | 2019-08-17→2021-02-17 | 2021-02-17→2021-08-17 | +2.13 | 163 | +1.49 | +42.1 | 32 | 100% | 44% | {'lookback': 15, 'sl_mult': 2.0, 'tp_mult': 4.0, 'vol_mult': 3.0} |
| ETHUSDT | W6 | 2020-02-17→2021-08-17 | 2021-08-17→2022-02-17 | +2.60 | 137 | -1.44 | -29.8 | 60 | 98% | 53% | {'lookback': 10, 'sl_mult': 2.0, 'tp_mult': 2.0, 'vol_mult': 3.0} |
| ETHUSDT | W7 | 2020-08-17→2022-02-17 | 2022-02-17→2022-08-17 | +1.94 | 131 | +1.00 | +16.6 | 48 | 98% | 60% | {'lookback': 10, 'sl_mult': 1.0, 'tp_mult': 4.0, 'vol_mult': 3.0} |
| ETHUSDT | W8 | 2021-02-17→2022-08-17 | 2022-08-17→2023-02-17 | +1.59 | 117 | +0.91 | +13.7 | 61 | 97% | 56% | {'lookback': 30, 'sl_mult': 1.5, 'tp_mult': 4.0, 'vol_mult': 3.0} |
| ETHUSDT | W9 | 2021-08-17→2023-02-17 | 2023-02-17→2023-08-17 | +1.73 | 151 | -1.42 | -17.6 | 61 | 94% | 64% | {'lookback': 30, 'sl_mult': 1.5, 'tp_mult': 4.0, 'vol_mult': 3.0} |
| ETHUSDT | W10 | 2022-02-17→2023-08-17 | 2023-08-17→2024-02-17 | +1.10 | 167 | -2.26 | -28.8 | 65 | 98% | 42% | {'lookback': 10, 'sl_mult': 3.0, 'tp_mult': 4.0, 'vol_mult': 3.0} |
| ETHUSDT | W11 | 2022-08-17→2024-02-17 | 2024-02-17→2024-08-17 | +1.37 | 219 | -0.53 | -13.1 | 69 | 97% | 57% | {'lookback': 20, 'sl_mult': 1.5, 'tp_mult': 3.0, 'vol_mult': 3.0} |
| ETHUSDT | W12 | 2023-02-17→2024-08-17 | 2024-08-17→2025-02-17 | +1.21 | 302 | -0.97 | -17.8 | 103 | 98% | 61% | {'lookback': 20, 'sl_mult': 1.0, 'tp_mult': 2.0, 'vol_mult': 2.5} |
| ETHUSDT | W13 | 2023-08-17→2025-02-17 | 2025-02-17→2025-08-17 | +1.13 | 270 | +1.51 | +25.0 | 80 | 98% | 59% | {'lookback': 30, 'sl_mult': 1.0, 'tp_mult': 2.0, 'vol_mult': 2.5} |
| ETHUSDT | W14 | 2024-02-17→2025-08-17 | 2025-08-17→2026-02-17 | +1.42 | 251 | +1.13 | +18.0 | 94 | 100% | 51% | {'lookback': 30, 'sl_mult': 1.0, 'tp_mult': 2.0, 'vol_mult': 2.5} |

### OOS stitched metrics (maker-fill simulation)

| Symbol | Total% | CAGR% | Sharpe | maxDD% | BH% | BH Sh | Sh-BH | Trades | Tr/mo | Fill% | Tkr% | H1% | H2% |
|--------|--------|-------|--------|--------|-----|-------|-------|--------|-------|-------|------|-----|-----|
| BTCUSDT | -61.1 | -12.6 | -0.25 | 72.8 | +1792.9 | 0.98 | -1.23 | 873 | 10.39 | 98% | 48% | -9.9 | -56.8 |
| ETHUSDT | -13.7 | -2.1 | 0.16 | 67.4 | +1556.7 | 0.90 | -0.74 | 950 | 11.31 | 97% | 53% | +22.8 | -29.7 |

### Gate conditions (maker-sim metrics — OOS only)

| Condition | BTCUSDT | ETHUSDT |
|-----------|---------|---------|
| `total_return_h1 > 0` | FAIL (-9.866) | PASS |
| `total_return_h2 > 0` | FAIL (-56.838) | FAIL (-29.706) |
| `sharpe_minus_buyhold >= 0` | FAIL (-1.227) | FAIL (-0.745) |

### VERDICT: KILL

---

## 2026-07-27 | Sweep program complete

**Date:** July 27 2026

The walk-forward sweep program ran fourteen gated experiments beyond the original seven: ten WF-SWEEP families (dual_momentum, momentum_breakout, trend_pullback, volatility_expansion, guarded_meanrev, volume_confirm, time_patterns, mtf_alignment, statistical_zscore, composite) plus four pessimistic maker-fill retests of the four maker-positive families (dual_momentum_maker_v1, trend_pullback_maker_v1, volatility_expansion_maker_v1, volume_confirm_maker_v1). All fourteen produced KILL verdicts. Zero passes.

**Corrected diagnosis — alpha, not cost.** Fill rates across all four maker-fill retests were 97–100%, confirming that limit orders placed at the signal bar's close almost always fill on the next bar under a 1-bar fill window. Execution cost was never the binding constraint. Not one of the fourteen experiments beat buy-and-hold Sharpe on both symbols in stitched out-of-sample returns. The gap between taker and maker cost (roughly 150–300% total return across the families tested) is real but irrelevant when there is no gross alpha to preserve.

**Closest approach: trend_pullback.** Positive stitched OOS returns on both symbols (+116.7% BTC, +41.8% ETH, taker cost) with the highest fill rate of the four maker retests (100%). Fails the risk-adjusted gate (Sharpe below buy-and-hold) because its returns tracked bull-market exposure, not timing skill. The strategy profited from being long during an uptrend; it did not demonstrate an edge over simply holding.

**Next action:** Fix 10 retraining (P2a) — 30 days of clean trade data under the June 14 fixes have been collected. Pending explicit approval per CLAUDE.md Fix 10 gate before running retrain.py with the new 25/25/50 label distribution.

---

## 2026-07-27 | S10 Momentum 1H zero-trades investigation

**Strategy:** S10 (`_sig_op_momentum_continuation`)  
**Symptom:** Zero trades in approximately one month of live operation (July 2026)  
**Verdict:** Not a bug. Gate chain intentional design.

**Gate chain** (all five must fire simultaneously):

1. Regime not RANGING — `REGIME_RANGING = {2}` excludes S10 entirely when ADX-based regime is ranging
2. 1H ATR gate — `atr_1h_pct_btc >= 0.683%` (deployed June 20); skips entry when market too quiet
3. Volume spike — `vol_now > vol_avg * 1.5` where `vol_now` is the **current incomplete bar's** volume at tick time
4. Return threshold — `|return_last_closed_bar| >= 0.007` (0.7%) from the last fully closed 1H bar's close
5. 4H EMA direction — `_is_4h_bullish / _is_4h_bearish` from `_regime_cache`; fail-open (True) when cache missing, so this gate rarely blocks

**Diagnosis:** The binding constraint is gate 3. Volume is checked on the still-forming bar (`df.iloc[-1]` at tick time, not `df.iloc[-2]`). A partial bar accumulates volume throughout the hour; early in the bar, `vol_now` is a fraction of the eventual full-bar volume and rarely satisfies a 1.5× rolling-average threshold. Gates 3 and 4 must coincide on the same tick: a large move with enough volume mid-bar, both conditions true simultaneously, with the 1H ATR above 0.683%, regime not ranging, and 4H direction aligned.

Zero trades in one month is consistent with moderate-volatility BTC. S10's design selects for genuine breakout conditions with unusual volume confirmation — it is meant to be infrequent. No fix applied.

---

## 2026-08-02 | DCA (S5) lineage closed — closing summary

**Status:** Closed. Every generation of the DCA backtest program returned zero passes.

| Generation | Date | Entries in this log | Verdict |
|---|---|---|---|
| dca_4h_v1 (1H bars, no cap) | 2026-07-26 / 27 | `dca_4h_v1` (×2, hashes `01fce37e`, `0fa31f56`) | KILL |
| dca_4h_v2 (1H bars, lots-mode cap=6) | 2026-07-27 | `dca_4h_v2` (×2, hashes `0fa31f56`, `45434684`) | KILL |
| dca_5m_v3 (5m resolution) | 2026-07-27 | `dca_5m_v3` (hash `d37af98b`) | KILL — worse than v2 (Sharpe −1.28 vs −0.66), finer resolution found *more* loss cycles, not fewer |
| 31-variant / 7-family screen (F1 basket cap, F2 drift gate, F3 ATR exit, F4 time exit, F5 sizing taper, F6 trend gate, F7 cooldown, + D5 control + D2 bookend) | 2026-07-31 | **`KILL_LOG.md` at repo root** — not this file, see note below | 31/31 KILL, including the unmodified-rule (D5) control |

**Core finding, confirmed at both the 1H/5m backtest stage and the 31-variant stage:** DCA's occasional wins and its catastrophic losses are the same mechanism — uncapped averaging into a falling market — so a fix that caps the losses also removes the wins. The 31-variant screen's F1 family (basket-lot cap, the most obvious candidate fix) made absolute PnL *worse* in 6 of 7 tested cap levels for exactly this reason: capping forces baskets that would eventually have recovered to instead crystallize as losses, and BTC's 9-year history contains multi-year stretches (2018, 2022) where that recovery never comes. No family in the screen — cap, drift gate, ATR exit, time exit, sizing taper, trend gate, or cooldown — cleared `sharpe_minus_buyhold >= 0` against BTC full-history buy-and-hold.

**Recommendation:** pause live S5 in the Strategy Lab dashboard (`active: false`, dashboard action, not a code change). S5 has read as the best-performing paper strategy, but that reflects one uncapped basket's recovery inside a short live-paper sample (28 baskets, June 14 – July 31 2026), not a validated edge — the D5 control in the 31-variant screen is the exact rule S5 runs live today, and it KILLs.

**File-split note:** the 31-variant screen's full per-variant results table lives in `KILL_LOG.md` at the repo root (created 2026-07-31 alongside `docs/research-pipeline.md` for the dedicated DCA-harness program), not in this file. The two logs were built in separate sessions that did not discover each other, and `docs/research-pipeline.md` incorrectly states no prior `KILL_LOG` existed in this repo. Recorded here rather than silently merged — a deliberate reconciliation (merge or permanent cross-link) is still an open item.


---

## 2026-08-02 | c13_dip_entry_v1 | 375b8f83

**Gate:** c13_dip_entry_v1  
**Strategy:** c13_dip_entry (reconstructed birth-certificate backtest, see docs/research-pipeline.md 'C-13 dip-entry' section for full pre-registration)  
**Symbols:** BTCUSDT  
**Timeframe:** 1d | data_range: full_history (2017-08-17 -> 2026-08-02, 3273 bars) | cost: 0.25%/unit round-trip  
**Gate column:** low (live-realistic stop resolution; `close` column reported as an informational/optimistic bound only)  

### Per-column metrics

| Column | Rounds | Win% | Total% | H1% | H2% | Sharpe | Sh-BH | maxDD% | BH% |
|---|---|---|---|---|---|---|---|---|---|
| close | 677 | 58.2 | +35941.79 | +4111.27 | +755.84 | 1.81 | +1.03 | 33.6 | +1375.0 |
| low | 779 | 46.7 | +17278.97 | +2790.81 | +501.18 | 1.80 | +1.01 | 30.9 | +1375.0 |

### Regime breakdown (descriptive, not gating)

| Column | Year | Rounds | Win% | Net% | Profit | Stop | Force |
|---|---|---|---|---|---|---|---|
| close | 2018 | 90 | 46.7 | +20.84 | 42 | 47 | 1 |
| close | 2022 | 79 | 55.7 | +62.52 | 43 | 34 | 2 |
| low | 2018 | 96 | 41.7 | +57.01 | 33 | 63 | 0 |
| low | 2022 | 89 | 40.4 | +34.68 | 33 | 54 | 2 |

### Gate conditions (evaluated on `low`)

| Condition | Result |
|---|---|
| `total_return_h1 > 0` | PASS |
| `total_return_h2 > 0` | PASS |
| `sharpe_minus_buyhold >= 0` | PASS |
| `win_rate >= 0.5` | FAIL (0.467) |
| `num_trades >= 100` | PASS |

### VERDICT: KILL

---

## 2026-08-02 | funding_carry_dn_v1 | b325316

**Gate:** funding_carry_dn_v1
**Strategy:** funding_carry_dn (continuously-held, unit-hedged long-spot/short-perp delta-neutral carry — see docs/research-pipeline.md "Funding-carry pilot" section for full pre-registration)
**Symbols:** BTCUSDT, ETHUSDT
**Data:** Binance funding + spot + perp last-traded + perp mark price, full_history (2019-09-10 BTC / 2019-11-27 ETH -> 2026-08-02, 8h bars) — Kraken Futures funding history checked and found too thin (~1yr, 8,908 hourly rows) for this test
**Config:** $4,000/leg target notional, 3.0x leverage (perp margin, not cross-collateralized with spot), 15% rebalance-drift threshold, spot 0.25%/side taker, perp 0.145%/side taker

### Base backtest

| Symbol | Years | Funding bars | Funding $ | Basis $ | Cost $ | Rebalances | Net PnL $ | Capital deployed $ | Annualized yield | H1 net $ | H2 net $ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BTCUSDT | 6.89 | 4296 | +1905.68 | -15.42 | 232.22 | 71 | +1658.04 | 5333.33 | +4.51% | +1049.32 | +624.59 |
| ETHUSDT | 6.68 | 4084 | +2199.49 | -53.41 | 354.48 | 113 | +1791.60 | 5333.33 | +5.03% | +1231.43 | +576.56 |

### Stress tests

| Symbol | (a) funding sign-flip | (b) named-episode 24-48h freeze | (c) liquidation-cascade |
|---|---|---|---|
| BTCUSDT | SURVIVES (worst real streak -$33.11, synthetic 14d flip -$33.61 — both trivial vs $5,333 capital) | SURVIVES (COVID/Terra/FTX all favorable to the short-perp leg — margin ratio stayed 0.30-0.33) | **FAILS — liquidated 2020-08-02** (mark-price-confirmed melt-up wick, BTC ~$11.3k→$12.15k in ~30min) |
| ETHUSDT | SURVIVES (worst real streak -$26.48, synthetic 14d flip -$24.10) | SURVIVES (margin ratio stayed 0.27-0.32) | **FAILS — liquidated 2020-02-05** |

### Gate conditions

| Condition | BTCUSDT | ETHUSDT |
|---|---|---|
| `annualized_yield_pct > 15.0` | FAIL (+4.51%) | FAIL (+5.03%) |
| `stress_a_funding_sign_flip_survives` | PASS | PASS |
| `stress_b_named_episode_freeze_survives` | PASS | PASS |
| `stress_c_liquidation_cascade_survives` | FAIL | FAIL |

### VERDICT: KILL (both symbols, two independent grounds)

**Finding 1 — yield alone misses the gate by a wide margin, before any stress test.** At the pre-registered 3.0x leverage, net annualized yield on total deployed capital (spot notional + perp initial margin) was +4.51% (BTC) / +5.03% (ETH) against a >15% gate — funding income ($1,905-$2,199 over ~7 years on $4,000 notional) is real and positive, matching the historical "perpetual funding is structurally positive" prior, but nowhere close to compensating for tying up $5,333 of capital per symbol for seven years. This confirms the same core finding as the earlier `funding_capture_v1` KILL (funding income is thinner than it looks once realistic costs are applied), from a completely different, non-timed, hedged construction.

**Finding 2 — the realistic (non-cross-margined) implementation gets liquidated, and the named "cascade" scenarios in the original brief are not the actual danger.** The perp leg's margin wallet, modelled as not cross-collateralized with the spot wallet (the realistic case absent unified/portfolio margin — not the default on Kraken or most venues), was wiped out during a sharp upward mark-price move in both cases — BTC on 2020-08-02 (a real, mark-price-confirmed ~30-minute round trip roughly $11.3k → $12.15k → $10.5k, cross-checked against 1-minute perp last-traded, perp mark, and spot klines independently, all three confirming), ETH on 2020-02-05. **The three named crash-day episodes (2020-03 COVID, 2022-05 Terra, 2022-11 FTX) all survived comfortably (margin ratio 0.27-0.33)** — down-moves help a short-perp leg, they don't threaten it. The actual binding risk for this specific position is a melt-up, not a cascade: a full-history scan for the worst 24h/48h *upward* mark-price move (independent of the full-sim liquidation date) found 39.5%/44.2% (BTC) and 58.6%/65.1% (ETH) isolated-window moves, both of which liquidate a 3x-leveraged, non-cross-margined perp leg on their own.

**Leverage sensitivity (informational, full curve in `docs/research-pipeline.md`).** Every tested leverage from 1.0x (full notional posted as margin, no leverage) through 5.0x liquidated BTC's perp leg at some point in 2019-2026; ETH liquidated through 2.0x. The lowest leverage that survived the full history without liquidation was ~0.2x-0.3x — i.e., posting **3.3x-5x the position's own notional as margin** ($13,333-$24,000 to back a $4,000 short) — at which point annualized yield falls to +0.3%-1.6%, below any meaningful risk premium and likely below the risk-free rate. There is no leverage level in the tested range that is simultaneously capital-efficient enough to be worth doing and survives the realistic margin model.

**Structural takeaway.** A delta-neutral funding carry is, in dollar terms, genuinely hedged — but "hedged" and "immune to liquidation" are not the same claim unless the two legs' collateral is unified. On a standard (non-portfolio-margin) account, the short perp leg is only as safe as its own isolated margin buffer, and that buffer has to absorb the full mark-to-market swing of a leveraged short position during a melt-up with no help from the spot leg's simultaneous, offsetting, but inaccessible gain. This mechanism — not funding-rate sign flips, not crash-day cascades — is what kills this pilot's realistic configuration.

Full pre-registration, data-source disclosure, mark-price-vs-last-price methodology note, and open items: `docs/research-pipeline.md`, "Funding-carry pilot — delta-neutral (long spot / short perp) pre-registration" section. Code: `research/funding_carry/`.


---

## 2026-08-21 | leveraged_token_rebal_v1 | b5352461

**Gate:** leveraged_token_rebal_v1  
**Strategy:** leveraged_token_rebal — fade the top-decile trailing-180d move on BTCUP/BTCDOWN, fixed 3-bar hold, no pyramiding  
**Symbols:** BTCUPUSDT, BTCDOWNUSDT (real traded Binance BLVT price, 2020-05-14 to 2023-02-07)  
**Timeframe:** 1d | cost_per_side: 0.0030 (0.30%, disclosed conservative assumption — see gate.json)  
**Pass mode:** all_symbols_all_conditions  

**OVERRIDE LOGGED.** `research/STATUS.md` documents this program as suspended for new strategy families pending Fix 10 (unrelated ML label-pipeline rebuild, gated on explicit approval per `CLAUDE.md`) — confirmed still active as of this run (retrain cron disabled, model files unchanged since June, STATUS.md/roadmap.md unchanged since Aug 2). Leveraged-token rebalancing is a new family under this program's own definition. **The user explicitly authorized running this specific gate as a one-off exception**, in writing, after being told the suspension was confirmed active — not a resumption of the general program, does not lift the suspension for any other family. Stated rationale: Fix 10 is specific to the ML SL/TP-label pipeline (S7/S9/S33/S34/S43/S51's models); this strategy is fixed-rule/mechanical (percentile trigger, fixed fade direction, fixed hold) with no ML model, training data, or label anywhere in its inputs or logic — Fix 10's scope does not touch it. Recorded here for auditability; the judgment call itself is the user's, not re-litigated by this entry. Gate/strategy/engine ran exactly as pre-registered in commit `f91c4fb`; the only code change before this run (`b535246`) was a wiring bugfix (`run_gate.py` read a nonexistent `gate["cost_per_side"]` key instead of the pre-registered `cost_model.cost_per_side_pct` — fixed the field access only, the 0.30% value itself was never touched, and this was caught by a crash before any data was fetched, not by seeing a result).

### Walk-forward metrics

| Symbol | Window | Period | Total% | Sharpe | maxDD% | Trades | Win% |
|--------|--------|--------|-------:|-------:|-------:|-------:|-----:|
| BTCUPUSDT | IS | 2020-05-14→2021-05-13 | -64.3 | -1.12 | 73.5 | 23 | 43.5 |
| BTCUPUSDT | OOS1 | 2021-05-14→2022-03-31 | +13.0 | +0.54 | 47.2 | 26 | 61.5 |
| BTCUPUSDT | OOS2 | 2022-04-01→2023-02-07 | -67.6 | -1.24 | 70.4 | 17 | 41.2 |
| BTCUPUSDT | OOS (stitched) | 2021-05-14→2023-02-07 | -63.4 | -0.41 | 79.8 | 43 | 53.5 |
| BTCDOWNUSDT | IS | 2020-05-14→2021-05-13 | -65.2 | -0.91 | 79.0 | 23 | 47.8 |
| BTCDOWNUSDT | OOS1 | 2021-05-14→2022-03-31 | +30.2 | +0.77 | 43.3 | 28 | 57.1 |
| BTCDOWNUSDT | OOS2 | 2022-04-01→2023-02-07 | -71.1 | -1.13 | 81.3 | 20 | 55.0 |
| BTCDOWNUSDT | OOS (stitched) | 2021-05-14→2023-02-07 | -62.4 | -0.28 | 81.3 | 48 | 56.3 |

Both symbols cleared the trade-count floor comfortably (43 and 48 stitched-OOS trades vs. the 30 minimum, 17-28 per window vs. the 15 minimum) — this is a well-powered null result, not an underpowered one. Win rate alone (53.5%/56.3%) clears the 50% floor on both symbols; the strategy loses money anyway because losing trades are larger than winning ones — the same negative-skew fingerprint (many small wins, occasional large losses) documented for DCA-style rules elsewhere in this log. OOS1 (2021-05→2022-03, choppy/topping market) was mildly positive on both symbols; OOS2 (2022-04→2023-02, sustained bear trend) was sharply negative on both — a fade-the-move rule getting run over by trend continuation in a trending regime, the same failure mode as `guarded_meanrev`/`statistical_zscore` (Track 1) and the FX/gold momentum-fighting failures (Track 3).

### Negative controls (500 iterations each, fixed seed, stitched-OOS window)

| Symbol | Control | Real Sharpe | Control mean | Control p95 | Real's percentile rank | One-sided p-value |
|--------|---------|------------:|--------------:|-------------:|------------------------:|-------------------:|
| BTCUPUSDT | Shuffled-price | -0.41 | -0.27 | +0.90 | 0.412 | 0.588 |
| BTCUPUSDT | Random-entry | -0.41 | -0.17 | +0.95 | 0.398 | 0.602 |
| BTCDOWNUSDT | Shuffled-price | -0.28 | -0.24 | +1.04 | 0.506 | 0.494 |
| BTCDOWNUSDT | Random-entry | -0.28 | -0.05 | +1.13 | 0.412 | 0.588 |

The real result sits in the middle of both control distributions (percentile rank ≈0.40-0.51, nowhere near the required ≥0.95) — the specific timing (right after a top-decile move) and the specific fade direction add nothing measurable beyond what matched-frequency random exposure to this volatile instrument already gets you. This is a clean, unambiguous negative — not "close but underpowered."

### Gate conditions

| Condition | BTCUPUSDT | BTCDOWNUSDT |
|-----------|-----------|-------------|
| `min_oos_trades_per_window >= 15` (both windows) | PASS (26, 17) | PASS (28, 20) |
| `min_oos_trades_total >= 30` | PASS (43) | PASS (48) |
| `min_oos_sharpe >= 1.0` | FAIL (-0.410) | FAIL (-0.275) |
| `both_oos_windows_positive` | FAIL (OOS2 -67.6%) | FAIL (OOS2 -71.1%) |
| `min_oos_win_rate >= 0.50` | PASS (0.535) | PASS (0.563) |
| `beats_shuffled_price_control` (p<0.05) | FAIL (p=0.588) | FAIL (p=0.494) |
| `beats_random_entry_control` (p<0.05) | FAIL (p=0.602) | FAIL (p=0.588) |

### VERDICT: KILL (both symbols, well-powered — not INSUFFICIENT_POWER)

4 of 7 conditions failed on both symbols, including both negative controls by a wide margin. The mechanism story (forced NAV-rebalancing flow → overshoot → reversion) is not supported by this data: real performance is statistically indistinguishable from randomly-timed exposure to the same instrument at the same frequency. Combined with the regime pattern (works in chop, fails hard in trend), this reads as ordinary mean-reversion-strategy behavior in a trending market, not a real forced-flow signature.

Known open items carried from pre-registration (unchanged by this run): BLVT's variable 1.5x-3x band is an imperfect proxy for a fixed-3x product; the 0.30%/side cost is a disclosed assumption, not calibrated against real BLVT spread data. Full pre-registration, mechanism writeup, and results: `docs/research-pipeline.md` ("Leveraged-token rebalancing pilot" section). Code: `research/leveraged_token_rebal/`. Gate: `research/gates/leveraged_token_rebal_v1.json`.

---

## 2026-08-21 | vrp_regime_gated_v1 | ab03a988

**Gate:** vrp_regime_gated_v1  
**Strategy:** vrp_regime_gated  
**Symbols:** BTC  
**Standing hold:** run under an explicit, disclosed exception to the research-program suspension for new strategy families (research/STATUS.md, Fix 10 gate) — see run_gate.py docstring.  

### VERDICT: KILL

- **checks:** {'min_oos_trades_per_window': True, 'min_oos_trades_total': True, 'min_oos_sharpe': False, 'both_oos_windows_positive': False, 'min_oos_win_rate': False, 'beats_shuffled_price_control': False, 'beats_random_entry_control': False, 'max_drawdown_pct': False, 'max_single_trade_loss_pct': False, 'named_episode_stress_pass': False}
- **IS:** {'total_return': -100.0, 'sharpe': -4.61929875347334, 'max_dd': 100.00236038394218, 'num_trades': 6, 'win_rate': 0.0, 'n_bars': 549}
- **OOS1:** {'total_return': -100.0, 'sharpe': -4.643592246068623, 'max_dd': 106.4100802887447, 'num_trades': 10, 'win_rate': 0.0, 'n_bars': 731}
- **OOS2:** {'total_return': -100.0, 'sharpe': -5.607224139224399, 'max_dd': 100.00004202487798, 'num_trades': 12, 'win_rate': 0.0, 'n_bars': 697}
- **OOS(stitched):** {'total_return': -100.0, 'sharpe': -5.017437348619573, 'max_dd': 106.4100802887447, 'num_trades': 22, 'win_rate': 0.0, 'n_bars': 1428}
- **shuffled_price_control p95 Sharpe:** -2.9597
- **random_entry_control p95 Sharpe:** -1.1194
- **worst_single_trade_return_pct:** -1198.03
- **named_episode_stress:** [{'episode': '2021-05-19 May 2021 crash', 'trade_open': False, 'survives': True}, {'episode': '2022-05 Terra/Luna collapse', 'trade_open': True, 'worst_trade_return_pct': -1075.605533404033, 'survives': False, 'exit_reasons': ['circuit_breaker']}, {'episode': '2022-06 Celsius/3AC deleverage', 'trade_open': False, 'survives': True}, {'episode': '2022-11 FTX collapse', 'trade_open': True, 'worst_trade_return_pct': -1198.0311052645168, 'survives': False, 'exit_reasons': ['circuit_breaker']}, {'episode': '2024-08-05 global carry unwind', 'trade_open': False, 'survives': True}]
- **n_trades total (full history):** 28

**INVALIDATED — 2026-08-21, same day.** The run above (commit `ab03a988`) contained two unit bugs in the payoff/cost formulas: the realized-variance leg was under-prorated by ~30x relative to the fixed leg, and the entry/exit cost charge was inflated ~100x by a missing vol-points-to-decimal conversion. Both are visible directly in the numbers above without needing to know the code: `max_dd` of 106% is impossible for any correctly-bounded position, and `total_return` of exactly -100.0 in every single window (IS, OOS1, OOS2) is the signature of a formula routinely driving the equity curve to zero, not a real result. Fixed in commit `5d6375a` (research/vrp_regime_gated/engine.py, research/gates/vrp_regime_gated_v1.json's payoff/cost-model description text) — verified against synthetic data only before the fix was committed, no threshold or parameter in the gate itself was touched. Left here rather than deleted per this log's append-only convention. Corrected re-run appended as a new entry below.

---

## 2026-08-21 | vrp_regime_gated_v1 | 5d6375ad

**Gate:** vrp_regime_gated_v1  
**Strategy:** vrp_regime_gated  
**Symbols:** BTC  
**Standing hold:** run under an explicit, disclosed exception to the research-program suspension for new strategy families (research/STATUS.md, Fix 10 gate) — see run_gate.py docstring.  

### VERDICT: KILL

- **checks:** {'min_oos_trades_per_window': True, 'min_oos_trades_total': True, 'min_oos_sharpe': False, 'both_oos_windows_positive': False, 'min_oos_win_rate': True, 'beats_shuffled_price_control': True, 'beats_random_entry_control': False, 'max_drawdown_pct': False, 'max_single_trade_loss_pct': True, 'named_episode_stress_pass': True}
- **IS:** {'total_return': 75.46766700987229, 'sharpe': 1.8071982394147135, 'max_dd': 20.97049472905287, 'num_trades': 6, 'win_rate': 0.8333333333333334, 'n_bars': 549}
- **OOS1:** {'total_return': -7.06757224122776, 'sharpe': -0.004005770466220691, 'max_dd': 33.75687259534911, 'num_trades': 10, 'win_rate': 0.5, 'n_bars': 731}
- **OOS2:** {'total_return': 43.86688615211647, 'sharpe': 1.224367608768301, 'max_dd': 14.531660061419895, 'num_trades': 12, 'win_rate': 0.6666666666666666, 'n_bars': 697}
- **OOS(stitched):** {'total_return': 33.69899004211043, 'sharpe': 0.4586437546977763, 'max_dd': 33.75687259534911, 'num_trades': 22, 'win_rate': 0.5909090909090909, 'n_bars': 1428}
- **shuffled_price_control p95 Sharpe:** 0.0769
- **random_entry_control p95 Sharpe:** 1.2992
- **worst_single_trade_return_pct:** -16.79
- **named_episode_stress:** [{'episode': '2021-05-19 May 2021 crash', 'trade_open': False, 'survives': True}, {'episode': '2022-05 Terra/Luna collapse', 'trade_open': True, 'worst_trade_return_pct': -17.505302053091235, 'survives': True, 'exit_reasons': ['circuit_breaker']}, {'episode': '2022-06 Celsius/3AC deleverage', 'trade_open': False, 'survives': True}, {'episode': '2022-11 FTX collapse', 'trade_open': True, 'worst_trade_return_pct': -3.6434765651596894, 'survives': True, 'exit_reasons': ['circuit_breaker']}, {'episode': '2024-08-05 global carry unwind', 'trade_open': False, 'survives': True}]
- **n_trades total (full history):** 28

---

## 2026-08-21 | ts_momentum_weekly_v1 | 5fef6d34

**Gate:** ts_momentum_weekly_v1  
**Strategy:** ts_momentum_weekly  
**Symbols:** BTCUSDT, ETHUSDT  
**Variants:** 10 (5 lookback_weeks x 2 signal_types)  
**Standing hold:** run under an explicit, disclosed exception to the research-program suspension for new strategy families (research/STATUS.md, Fix 10 gate) — see run_gate.py docstring.  
**Task-brief premise check:** no commit 2e60ab3 and no cross-sectional momentum test of any kind found anywhere in this repo (checked directly at pre-registration time) — see gates/ts_momentum_weekly_v1.json _readme.  

### Screen summary: 0/10 PASS, 4/10 KILL, 6/10 INSUFFICIENT_POWER

| Lookback | Signal | Symbol | OOS1 Tr | OOS2 Tr | OOS Sharpe | BH Sharpe | Sh-BH | Win% | vs Shuf | vs Rand | Verdict |
|----------|--------|--------|---------|---------|-----------|-----------|-------|------|---------|---------|---------|
| 4w | ret_sign | BTCUSDT | 25 | 38 | -0.06 | +0.47 | -0.52 | 35.5 | N | N | KILL |
| 4w | ret_sign | ETHUSDT | 33 | 27 | +0.46 | +0.29 | +0.17 | 37.3 | N | N | KILL |
| 4w | ma_slope | BTCUSDT | 18 | 21 | +0.08 | +0.47 | -0.38 | 38.5 | N | N | KILL |
| 4w | ma_slope | ETHUSDT | 17 | 15 | +0.40 | +0.29 | +0.11 | 54.8 | N | N | KILL |
| 8w | ret_sign | BTCUSDT | 17 | 25 | +0.50 | +0.47 | +0.03 | 41.5 | N | N | KILL |
| 8w | ret_sign | ETHUSDT | 13 | 17 | +0.68 | +0.29 | +0.39 | 51.7 | N | Y | KILL |
| 8w | ma_slope | BTCUSDT | 10 | 8 | +0.12 | +0.47 | -0.35 | 47.1 | N | N | INSUFFICIENT_POWER |
| 8w | ma_slope | ETHUSDT | 12 | 10 | -0.28 | +0.29 | -0.57 | 38.1 | N | N | KILL |
| 12w | ret_sign | BTCUSDT | 15 | 16 | -0.01 | +0.47 | -0.47 | 26.7 | N | N | KILL |
| 12w | ret_sign | ETHUSDT | 15 | 14 | -0.25 | +0.29 | -0.54 | 28.6 | N | N | KILL |
| 12w | ma_slope | BTCUSDT | 6 | 6 | -0.35 | +0.47 | -0.81 | 36.4 | N | N | INSUFFICIENT_POWER |
| 12w | ma_slope | ETHUSDT | 6 | 6 | -0.22 | +0.29 | -0.51 | 54.5 | N | N | INSUFFICIENT_POWER |
| 26w | ret_sign | BTCUSDT | 12 | 4 | -0.00 | +0.47 | -0.47 | 33.3 | N | N | INSUFFICIENT_POWER |
| 26w | ret_sign | ETHUSDT | 15 | 14 | -0.26 | +0.29 | -0.55 | 25.0 | N | N | KILL |
| 26w | ma_slope | BTCUSDT | 3 | 2 | +0.27 | +0.47 | -0.19 | 25.0 | N | N | INSUFFICIENT_POWER |
| 26w | ma_slope | ETHUSDT | 3 | 4 | -0.24 | +0.29 | -0.53 | 16.7 | N | N | INSUFFICIENT_POWER |
| 52w | ret_sign | BTCUSDT | 3 | 2 | +0.68 | +0.47 | +0.22 | 100.0 | N | N | INSUFFICIENT_POWER |
| 52w | ret_sign | ETHUSDT | 7 | 6 | +0.25 | +0.29 | -0.04 | 58.3 | N | N | INSUFFICIENT_POWER |
| 52w | ma_slope | BTCUSDT | 3 | 2 | -0.37 | +0.47 | -0.83 | 25.0 | N | N | INSUFFICIENT_POWER |
| 52w | ma_slope | ETHUSDT | 3 | 4 | -0.11 | +0.29 | -0.40 | 33.3 | N | N | INSUFFICIENT_POWER |

### VERDICT: 0/10 PASS (4 KILL, 6 INSUFFICIENT_POWER)

