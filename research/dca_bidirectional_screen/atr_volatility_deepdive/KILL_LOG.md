# KILL_LOG — atr_volatility deep-dive

Append-only. Every one of the 180 pre-registered variants (140 broad-sweep
`WIDE*` + 40 frequency-isolation `FREQ*`) gets exactly one entry here, PASS
or KILL, no omissions, in the order run_screen.py runs them. Never edit or
delete a past entry — a revisited variant gets a new entry with a new name.

This is a focused follow-up to `research/dca_bidirectional_screen/` (the
parent screen, untouched by this program): atr_volatility was the
closest-to-viable of that screen's 5 families (avg OOS Sharpe -0.166 vs
-0.62 to -1.6 for the other 4; best single variant ATV15 at +0.298 Sharpe,
see the parent `KILL_LOG.md`). This subfolder does not touch, append to,
or replace:
- `/home/deploy/FlinkTrade/KILL_LOG.md` (root) — the live S5 DCA bot's own log.
- `research/KILL_LOG.md` — the general research-program shared log.
- `research/dca_bidirectional_screen/KILL_LOG.md` — the parent screen's log.
- `research/dca_harness/` — the original DCA backtest harness.

Same gate as the parent screen (`gate.json` in this folder — identical
conditions and thresholds, copied verbatim, calibrated against the same S5
baseline). See `variants.py` for the 180 pre-registered variant
definitions and `generate_variants.py`'s docstring for why Block B
(FREQ01-FREQ40) isolates transaction-cost bleed from signal quality.

---

---

## Run — 2026-08-05 — commit 805b89d2

180 variants (140 Block A broad-sweep + 40 Block B frequency-isolation), gate.json walk-forward config: is=24m / oos=12m / step=12m over 2017-08-17 -> 2026-07-31.


## WIDE001 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=20, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 2009, min trades/window: 280
- OOS Sharpe: -0.751 (buy&hold: 0.956, delta: -1.708)
- OOS Sortino: -0.732
- OOS win rate: 0.4026 (1073 discrete trades)
- OOS max drawdown: 97.38%
- OOS total return: -94.05% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.5 (worst trade -9.224%, avg losing trade -2.049%)
- Max consecutive losing trades: 12

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 280 | PASS |
| `min_oos_trades_total` | 120 | 2009 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.751 | FAIL |
| `min_oos_sortino` | 1.0 | -0.732 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4026 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 97.38 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.5 | PASS |
| `max_consecutive_losing_trades` | 11 | 12 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 280 | 0.467 | 10.61 |
| 2 | 2020-08-17 -> 2021-08-17 | 349 | -1.64 | -67.38 |
| 3 | 2021-08-17 -> 2022-08-17 | 340 | -0.121 | -17.34 |
| 4 | 2022-08-17 -> 2023-08-17 | 328 | -0.884 | -31.4 |
| 5 | 2023-08-17 -> 2024-08-17 | 322 | -0.932 | -34.58 |
| 6 | 2024-08-17 -> 2025-08-17 | 390 | -2.118 | -55.54 |


## WIDE002 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=20, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 630, min trades/window: 87
- OOS Sharpe: 0.071 (buy&hold: 0.956, delta: -0.886)
- OOS Sortino: 0.061
- OOS win rate: 0.4 (335 discrete trades)
- OOS max drawdown: 79.37%
- OOS total return: -33.65% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.0 (worst trade -15.007%, avg losing trade -3.756%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 87 | PASS |
| `min_oos_trades_total` | 120 | 630 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.071 | FAIL |
| `min_oos_sortino` | 1.0 | 0.061 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 79.37 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.0 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 95 | 0.348 | 3.71 |
| 2 | 2020-08-17 -> 2021-08-17 | 87 | -0.575 | -35.72 |
| 3 | 2021-08-17 -> 2022-08-17 | 89 | 1.941 | 129.09 |
| 4 | 2022-08-17 -> 2023-08-17 | 126 | -0.284 | -15.57 |
| 5 | 2023-08-17 -> 2024-08-17 | 110 | -0.005 | -5.64 |
| 6 | 2024-08-17 -> 2025-08-17 | 123 | -1.637 | -45.46 |


## WIDE003 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=20, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 793, min trades/window: 126
- OOS Sharpe: -0.865 (buy&hold: 0.956, delta: -1.821)
- OOS Sortino: -0.53
- OOS win rate: 0.3451 (397 discrete trades)
- OOS max drawdown: 89.27%
- OOS total return: -79.94% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 3.36 (worst trade -7.456%, avg losing trade -2.221%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 126 | PASS |
| `min_oos_trades_total` | 120 | 793 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.865 | FAIL |
| `min_oos_sortino` | 1.0 | -0.53 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3451 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 89.27 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.36 | PASS |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 126 | 1.322 | 42.52 |
| 2 | 2020-08-17 -> 2021-08-17 | 128 | -0.917 | -31.99 |
| 3 | 2021-08-17 -> 2022-08-17 | 132 | -1.491 | -38.96 |
| 4 | 2022-08-17 -> 2023-08-17 | 130 | -1.736 | -32.31 |
| 5 | 2023-08-17 -> 2024-08-17 | 134 | -0.556 | -13.0 |
| 6 | 2024-08-17 -> 2025-08-17 | 143 | -2.816 | -42.41 |


## WIDE004 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=20, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 314, min trades/window: 36
- OOS Sharpe: -0.397 (buy&hold: 0.956, delta: -1.354)
- OOS Sortino: -0.183
- OOS win rate: 0.4076 (157 discrete trades)
- OOS max drawdown: 69.07%
- OOS total return: -63.29% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.73 (worst trade -16.638%, avg losing trade -3.518%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 36 | PASS |
| `min_oos_trades_total` | 120 | 314 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.397 | FAIL |
| `min_oos_sortino` | 1.0 | -0.183 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4076 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 69.07 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.73 | PASS |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 50 | -0.548 | -28.33 |
| 2 | 2020-08-17 -> 2021-08-17 | 36 | -0.078 | -10.96 |
| 3 | 2021-08-17 -> 2022-08-17 | 38 | 1.249 | 30.34 |
| 4 | 2022-08-17 -> 2023-08-17 | 66 | -1.257 | -25.0 |
| 5 | 2023-08-17 -> 2024-08-17 | 58 | -0.455 | -11.76 |
| 6 | 2024-08-17 -> 2025-08-17 | 66 | -1.72 | -33.3 |


## WIDE005 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=20, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 382, min trades/window: 60
- OOS Sharpe: -0.313 (buy&hold: 0.956, delta: -1.269)
- OOS Sortino: -0.164
- OOS win rate: 0.3979 (191 discrete trades)
- OOS max drawdown: 63.3%
- OOS total return: -47.78% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 3.61 (worst trade -11.563%, avg losing trade -3.204%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 60 | PASS |
| `min_oos_trades_total` | 120 | 382 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.313 | FAIL |
| `min_oos_sortino` | 1.0 | -0.164 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3979 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 63.3 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.61 | PASS |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 60 | -0.002 | -3.54 |
| 2 | 2020-08-17 -> 2021-08-17 | 66 | -0.941 | -33.35 |
| 3 | 2021-08-17 -> 2022-08-17 | 60 | -0.372 | -10.69 |
| 4 | 2022-08-17 -> 2023-08-17 | 70 | -0.527 | -11.69 |
| 5 | 2023-08-17 -> 2024-08-17 | 62 | 0.67 | 11.15 |
| 6 | 2024-08-17 -> 2025-08-17 | 64 | -0.278 | -7.33 |


## WIDE006 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=34, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1725, min trades/window: 246
- OOS Sharpe: -0.504 (buy&hold: 0.956, delta: -1.461)
- OOS Sortino: -0.446
- OOS win rate: 0.4065 (888 discrete trades)
- OOS max drawdown: 93.99%
- OOS total return: -85.78% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.42 (worst trade -9.224%, avg losing trade -2.085%)
- Max consecutive losing trades: 21

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 246 | PASS |
| `min_oos_trades_total` | 120 | 1725 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.504 | FAIL |
| `min_oos_sortino` | 1.0 | -0.446 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4065 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 93.99 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.42 | PASS |
| `max_consecutive_losing_trades` | 11 | 21 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 246 | 0.65 | 23.52 |
| 2 | 2020-08-17 -> 2021-08-17 | 284 | -1.693 | -66.33 |
| 3 | 2021-08-17 -> 2022-08-17 | 293 | 0.212 | -1.15 |
| 4 | 2022-08-17 -> 2023-08-17 | 280 | -0.497 | -19.05 |
| 5 | 2023-08-17 -> 2024-08-17 | 290 | -0.486 | -20.5 |
| 6 | 2024-08-17 -> 2025-08-17 | 332 | -1.791 | -46.27 |


## WIDE007 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=34, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 587, min trades/window: 75
- OOS Sharpe: 0.186 (buy&hold: 0.956, delta: -0.771)
- OOS Sortino: 0.151
- OOS win rate: 0.4033 (305 discrete trades)
- OOS max drawdown: 71.47%
- OOS total return: -6.63% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 4.12 (worst trade -15.007%, avg losing trade -3.646%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 75 | PASS |
| `min_oos_trades_total` | 120 | 587 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.186 | FAIL |
| `min_oos_sortino` | 1.0 | 0.151 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4033 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 71.47 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.12 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 91 | 0.382 | 6.22 |
| 2 | 2020-08-17 -> 2021-08-17 | 75 | -0.242 | -22.22 |
| 3 | 2021-08-17 -> 2022-08-17 | 82 | 1.695 | 95.21 |
| 4 | 2022-08-17 -> 2023-08-17 | 115 | -0.21 | -12.85 |
| 5 | 2023-08-17 -> 2024-08-17 | 107 | 0.386 | 7.51 |
| 6 | 2024-08-17 -> 2025-08-17 | 117 | -1.402 | -38.21 |


## WIDE008 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=34, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 747, min trades/window: 120
- OOS Sharpe: -0.579 (buy&hold: 0.956, delta: -1.536)
- OOS Sortino: -0.348
- OOS win rate: 0.361 (374 discrete trades)
- OOS max drawdown: 83.44%
- OOS total return: -67.42% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 3.37 (worst trade -7.456%, avg losing trade -2.212%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 120 | PASS |
| `min_oos_trades_total` | 120 | 747 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.579 | FAIL |
| `min_oos_sortino` | 1.0 | -0.348 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.361 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 83.44 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.37 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 120 | 1.29 | 47.44 |
| 2 | 2020-08-17 -> 2021-08-17 | 122 | -1.414 | -42.11 |
| 3 | 2021-08-17 -> 2022-08-17 | 121 | -1.211 | -30.39 |
| 4 | 2022-08-17 -> 2023-08-17 | 124 | -0.86 | -16.66 |
| 5 | 2023-08-17 -> 2024-08-17 | 128 | -0.177 | -5.54 |
| 6 | 2024-08-17 -> 2025-08-17 | 132 | -2.091 | -30.34 |


## WIDE009 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=34, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 294, min trades/window: 34
- OOS Sharpe: -0.291 (buy&hold: 0.956, delta: -1.247)
- OOS Sortino: -0.128
- OOS win rate: 0.415 (147 discrete trades)
- OOS max drawdown: 61.07%
- OOS total return: -54.76% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.69 (worst trade -16.638%, avg losing trade -3.544%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 34 | PASS |
| `min_oos_trades_total` | 120 | 294 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.291 | FAIL |
| `min_oos_sortino` | 1.0 | -0.128 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.415 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 61.07 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.69 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 48 | -0.601 | -29.83 |
| 2 | 2020-08-17 -> 2021-08-17 | 36 | -0.078 | -10.96 |
| 3 | 2021-08-17 -> 2022-08-17 | 34 | 1.739 | 44.49 |
| 4 | 2022-08-17 -> 2023-08-17 | 58 | -0.682 | -14.2 |
| 5 | 2023-08-17 -> 2024-08-17 | 54 | -0.392 | -10.21 |
| 6 | 2024-08-17 -> 2025-08-17 | 64 | -1.863 | -34.96 |


## WIDE010 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=34, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 380, min trades/window: 60
- OOS Sharpe: -0.322 (buy&hold: 0.956, delta: -1.279)
- OOS Sortino: -0.161
- OOS win rate: 0.3684 (190 discrete trades)
- OOS max drawdown: 64.4%
- OOS total return: -48.99% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.45 (worst trade -13.531%, avg losing trade -3.039%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 60 | PASS |
| `min_oos_trades_total` | 120 | 380 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.322 | FAIL |
| `min_oos_sortino` | 1.0 | -0.161 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3684 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 64.4 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.45 | PASS |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 60 | -0.282 | -10.4 |
| 2 | 2020-08-17 -> 2021-08-17 | 64 | -0.719 | -27.65 |
| 3 | 2021-08-17 -> 2022-08-17 | 60 | -0.258 | -9.89 |
| 4 | 2022-08-17 -> 2023-08-17 | 70 | -1.165 | -21.52 |
| 5 | 2023-08-17 -> 2024-08-17 | 62 | 0.784 | 13.54 |
| 6 | 2024-08-17 -> 2025-08-17 | 64 | -0.014 | -1.99 |


## WIDE011 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=55, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1494, min trades/window: 228
- OOS Sharpe: -0.537 (buy&hold: 0.956, delta: -1.494)
- OOS Sortino: -0.434
- OOS win rate: 0.4029 (757 discrete trades)
- OOS max drawdown: 92.35%
- OOS total return: -84.76% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.34 (worst trade -9.224%, avg losing trade -2.125%)
- Max consecutive losing trades: 16

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 228 | PASS |
| `min_oos_trades_total` | 120 | 1494 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.537 | FAIL |
| `min_oos_sortino` | 1.0 | -0.434 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4029 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 92.35 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.34 | PASS |
| `max_consecutive_losing_trades` | 11 | 16 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 228 | 0.48 | 11.98 |
| 2 | 2020-08-17 -> 2021-08-17 | 244 | -1.729 | -63.37 |
| 3 | 2021-08-17 -> 2022-08-17 | 243 | 0.005 | -8.77 |
| 4 | 2022-08-17 -> 2023-08-17 | 236 | -0.403 | -15.71 |
| 5 | 2023-08-17 -> 2024-08-17 | 252 | -0.306 | -14.14 |
| 6 | 2024-08-17 -> 2025-08-17 | 291 | -1.776 | -43.74 |


## WIDE012 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=55, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 561, min trades/window: 73
- OOS Sharpe: 0.061 (buy&hold: 0.956, delta: -0.895)
- OOS Sortino: 0.049
- OOS win rate: 0.3979 (289 discrete trades)
- OOS max drawdown: 70.99%
- OOS total return: -31.24% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 4.14 (worst trade -15.007%, avg losing trade -3.628%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 73 | PASS |
| `min_oos_trades_total` | 120 | 561 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.061 | FAIL |
| `min_oos_sortino` | 1.0 | 0.049 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3979 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 70.99 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.14 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 84 | 0.164 | -5.61 |
| 2 | 2020-08-17 -> 2021-08-17 | 73 | -0.201 | -20.6 |
| 3 | 2021-08-17 -> 2022-08-17 | 76 | 1.235 | 56.75 |
| 4 | 2022-08-17 -> 2023-08-17 | 111 | -0.207 | -12.52 |
| 5 | 2023-08-17 -> 2024-08-17 | 104 | 0.274 | 3.79 |
| 6 | 2024-08-17 -> 2025-08-17 | 113 | -1.264 | -35.54 |


## WIDE013 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=55, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 717, min trades/window: 112
- OOS Sharpe: -0.638 (buy&hold: 0.956, delta: -1.594)
- OOS Sortino: -0.363
- OOS win rate: 0.3565 (359 discrete trades)
- OOS max drawdown: 82.64%
- OOS total return: -68.92% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 3.36 (worst trade -7.456%, avg losing trade -2.216%)
- Max consecutive losing trades: 12

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 112 | PASS |
| `min_oos_trades_total` | 120 | 717 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.638 | FAIL |
| `min_oos_sortino` | 1.0 | -0.363 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3565 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 82.64 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.36 | PASS |
| `max_consecutive_losing_trades` | 11 | 12 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 114 | 1.316 | 45.49 |
| 2 | 2020-08-17 -> 2021-08-17 | 112 | -0.677 | -24.48 |
| 3 | 2021-08-17 -> 2022-08-17 | 115 | -1.424 | -34.41 |
| 4 | 2022-08-17 -> 2023-08-17 | 124 | -1.982 | -32.31 |
| 5 | 2023-08-17 -> 2024-08-17 | 122 | -0.627 | -13.61 |
| 6 | 2024-08-17 -> 2025-08-17 | 130 | -1.812 | -26.26 |


## WIDE014 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=55, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 292, min trades/window: 34
- OOS Sharpe: -0.352 (buy&hold: 0.956, delta: -1.309)
- OOS Sortino: -0.154
- OOS win rate: 0.4041 (146 discrete trades)
- OOS max drawdown: 63.64%
- OOS total return: -59.62% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.62 (worst trade -16.638%, avg losing trade -3.598%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 34 | PASS |
| `min_oos_trades_total` | 120 | 292 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.352 | FAIL |
| `min_oos_sortino` | 1.0 | -0.154 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4041 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 63.64 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.62 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 48 | -0.712 | -32.94 |
| 2 | 2020-08-17 -> 2021-08-17 | 36 | -0.078 | -10.96 |
| 3 | 2021-08-17 -> 2022-08-17 | 34 | 1.739 | 44.49 |
| 4 | 2022-08-17 -> 2023-08-17 | 56 | -0.816 | -16.13 |
| 5 | 2023-08-17 -> 2024-08-17 | 54 | -0.392 | -10.21 |
| 6 | 2024-08-17 -> 2025-08-17 | 64 | -1.938 | -37.85 |


## WIDE015 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=55, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 373, min trades/window: 58
- OOS Sharpe: -0.411 (buy&hold: 0.956, delta: -1.367)
- OOS Sortino: -0.198
- OOS win rate: 0.3636 (187 discrete trades)
- OOS max drawdown: 70.7%
- OOS total return: -54.35% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.53 (worst trade -13.531%, avg losing trade -2.988%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 58 | PASS |
| `min_oos_trades_total` | 120 | 373 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.411 | FAIL |
| `min_oos_sortino` | 1.0 | -0.198 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3636 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 70.7 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.53 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 60 | -0.893 | -22.74 |
| 2 | 2020-08-17 -> 2021-08-17 | 62 | -1.304 | -41.23 |
| 3 | 2021-08-17 -> 2022-08-17 | 58 | -0.57 | -16.8 |
| 4 | 2022-08-17 -> 2023-08-17 | 67 | -0.14 | -4.08 |
| 5 | 2023-08-17 -> 2024-08-17 | 64 | 0.535 | 8.16 |
| 6 | 2024-08-17 -> 2025-08-17 | 62 | 0.905 | 16.49 |


## WIDE016 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=89, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1132, min trades/window: 171
- OOS Sharpe: -0.008 (buy&hold: 0.956, delta: -0.965)
- OOS Sortino: -0.006
- OOS win rate: 0.4321 (567 discrete trades)
- OOS max drawdown: 72.28%
- OOS total return: -37.52% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 4.31 (worst trade -9.499%, avg losing trade -2.202%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 171 | PASS |
| `min_oos_trades_total` | 120 | 1132 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.008 | FAIL |
| `min_oos_sortino` | 1.0 | -0.006 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4321 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 72.28 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.31 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 184 | 0.725 | 27.99 |
| 2 | 2020-08-17 -> 2021-08-17 | 194 | -0.975 | -43.65 |
| 3 | 2021-08-17 -> 2022-08-17 | 180 | 0.285 | 3.6 |
| 4 | 2022-08-17 -> 2023-08-17 | 171 | 0.139 | -0.01 |
| 5 | 2023-08-17 -> 2024-08-17 | 189 | 0.497 | 10.94 |
| 6 | 2024-08-17 -> 2025-08-17 | 214 | -0.881 | -24.62 |


## WIDE017 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=89, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 488, min trades/window: 66
- OOS Sharpe: 0.184 (buy&hold: 0.956, delta: -0.773)
- OOS Sortino: 0.134
- OOS win rate: 0.4073 (248 discrete trades)
- OOS max drawdown: 69.6%
- OOS total return: -4.07% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 3.74 (worst trade -14.178%, avg losing trade -3.788%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 66 | PASS |
| `min_oos_trades_total` | 120 | 488 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.184 | FAIL |
| `min_oos_sortino` | 1.0 | 0.134 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4073 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 69.6 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.74 | PASS |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 76 | 0.212 | -2.45 |
| 2 | 2020-08-17 -> 2021-08-17 | 66 | -0.707 | -36.3 |
| 3 | 2021-08-17 -> 2022-08-17 | 68 | 1.359 | 62.88 |
| 4 | 2022-08-17 -> 2023-08-17 | 91 | 0.576 | 14.78 |
| 5 | 2023-08-17 -> 2024-08-17 | 88 | 0.556 | 13.02 |
| 6 | 2024-08-17 -> 2025-08-17 | 99 | -0.933 | -26.94 |


## WIDE018 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=89, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 618, min trades/window: 98
- OOS Sharpe: -0.08 (buy&hold: 0.956, delta: -1.036)
- OOS Sortino: -0.044
- OOS win rate: 0.3981 (309 discrete trades)
- OOS max drawdown: 50.72%
- OOS total return: -26.78% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 4.06 (worst trade -9.499%, avg losing trade -2.338%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 98 | PASS |
| `min_oos_trades_total` | 120 | 618 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.08 | FAIL |
| `min_oos_sortino` | 1.0 | -0.044 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3981 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 50.72 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.06 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 100 | 0.657 | 17.55 |
| 2 | 2020-08-17 -> 2021-08-17 | 98 | 0.15 | -0.21 |
| 3 | 2021-08-17 -> 2022-08-17 | 102 | 0.091 | -1.14 |
| 4 | 2022-08-17 -> 2023-08-17 | 98 | -1.133 | -22.21 |
| 5 | 2023-08-17 -> 2024-08-17 | 106 | 0.085 | -0.32 |
| 6 | 2024-08-17 -> 2025-08-17 | 114 | -1.123 | -18.57 |


## WIDE019 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=89, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 277, min trades/window: 34
- OOS Sharpe: -0.375 (buy&hold: 0.956, delta: -1.332)
- OOS Sortino: -0.158
- OOS win rate: 0.4101 (139 discrete trades)
- OOS max drawdown: 65.47%
- OOS total return: -60.72% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.4 (worst trade -16.638%, avg losing trade -3.782%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 34 | PASS |
| `min_oos_trades_total` | 120 | 277 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.375 | FAIL |
| `min_oos_sortino` | 1.0 | -0.158 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4101 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 65.47 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.4 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 46 | -0.72 | -32.92 |
| 2 | 2020-08-17 -> 2021-08-17 | 34 | -0.142 | -12.83 |
| 3 | 2021-08-17 -> 2022-08-17 | 34 | 1.944 | 52.71 |
| 4 | 2022-08-17 -> 2023-08-17 | 53 | -1.353 | -23.61 |
| 5 | 2023-08-17 -> 2024-08-17 | 52 | -0.575 | -13.9 |
| 6 | 2024-08-17 -> 2025-08-17 | 58 | -1.685 | -33.11 |


## WIDE020 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=89, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 340, min trades/window: 52
- OOS Sharpe: -0.467 (buy&hold: 0.956, delta: -1.424)
- OOS Sortino: -0.206
- OOS win rate: 0.3647 (170 discrete trades)
- OOS max drawdown: 62.47%
- OOS total return: -51.77% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 3.77 (worst trade -11.563%, avg losing trade -3.067%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 52 | PASS |
| `min_oos_trades_total` | 120 | 340 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.467 | FAIL |
| `min_oos_sortino` | 1.0 | -0.206 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3647 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 62.47 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.77 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 52 | -0.942 | -19.22 |
| 2 | 2020-08-17 -> 2021-08-17 | 58 | -1.119 | -33.03 |
| 3 | 2021-08-17 -> 2022-08-17 | 54 | -0.062 | -3.25 |
| 4 | 2022-08-17 -> 2023-08-17 | 56 | -0.964 | -17.26 |
| 5 | 2023-08-17 -> 2024-08-17 | 60 | 1.217 | 21.64 |
| 6 | 2024-08-17 -> 2025-08-17 | 60 | -0.467 | -8.45 |


## WIDE021 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=144, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 867, min trades/window: 131
- OOS Sharpe: -0.037 (buy&hold: 0.956, delta: -0.994)
- OOS Sortino: -0.023
- OOS win rate: 0.4263 (434 discrete trades)
- OOS max drawdown: 68.37%
- OOS total return: -36.7% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 4.28 (worst trade -9.499%, avg losing trade -2.217%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 131 | PASS |
| `min_oos_trades_total` | 120 | 867 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.037 | FAIL |
| `min_oos_sortino` | 1.0 | -0.023 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4263 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 68.37 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.28 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 142 | 0.393 | 7.58 |
| 2 | 2020-08-17 -> 2021-08-17 | 148 | -0.426 | -23.96 |
| 3 | 2021-08-17 -> 2022-08-17 | 140 | 0.332 | 5.62 |
| 4 | 2022-08-17 -> 2023-08-17 | 131 | -0.161 | -7.02 |
| 5 | 2023-08-17 -> 2024-08-17 | 144 | 0.58 | 12.98 |
| 6 | 2024-08-17 -> 2025-08-17 | 162 | -1.39 | -30.25 |


## WIDE022 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=144, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 398, min trades/window: 52
- OOS Sharpe: 0.225 (buy&hold: 0.956, delta: -0.732)
- OOS Sortino: 0.15
- OOS win rate: 0.398 (201 discrete trades)
- OOS max drawdown: 54.03%
- OOS total return: 8.85% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.03 (worst trade -11.028%, avg losing trade -3.644%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 52 | PASS |
| `min_oos_trades_total` | 120 | 398 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.225 | FAIL |
| `min_oos_sortino` | 1.0 | 0.15 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.398 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 54.03 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.03 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 64 | 0.405 | 8.28 |
| 2 | 2020-08-17 -> 2021-08-17 | 52 | -0.159 | -15.29 |
| 3 | 2021-08-17 -> 2022-08-17 | 58 | 1.605 | 77.49 |
| 4 | 2022-08-17 -> 2023-08-17 | 76 | -0.244 | -11.33 |
| 5 | 2023-08-17 -> 2024-08-17 | 72 | 0.424 | 8.38 |
| 6 | 2024-08-17 -> 2025-08-17 | 76 | -1.305 | -30.43 |


## WIDE023 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=144, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 517, min trades/window: 80
- OOS Sharpe: 0.224 (buy&hold: 0.956, delta: -0.733)
- OOS Sortino: 0.121
- OOS win rate: 0.417 (259 discrete trades)
- OOS max drawdown: 50.22%
- OOS total return: 16.28% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 4.08 (worst trade -9.499%, avg losing trade -2.328%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 80 | PASS |
| `min_oos_trades_total` | 120 | 517 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.224 | FAIL |
| `min_oos_sortino` | 1.0 | 0.121 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.417 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 50.22 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.08 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 82 | 0.505 | 11.47 |
| 2 | 2020-08-17 -> 2021-08-17 | 80 | 1.095 | 30.86 |
| 3 | 2021-08-17 -> 2022-08-17 | 82 | 0.722 | 17.26 |
| 4 | 2022-08-17 -> 2023-08-17 | 81 | -0.742 | -16.12 |
| 5 | 2023-08-17 -> 2024-08-17 | 96 | -0.848 | -17.03 |
| 6 | 2024-08-17 -> 2025-08-17 | 96 | -0.069 | -2.32 |


## WIDE024 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=144, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 251, min trades/window: 30
- OOS Sharpe: -0.176 (buy&hold: 0.956, delta: -1.133)
- OOS Sortino: -0.071
- OOS win rate: 0.4365 (126 discrete trades)
- OOS max drawdown: 53.37%
- OOS total return: -41.86% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.58 (worst trade -16.638%, avg losing trade -3.631%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 30 | PASS |
| `min_oos_trades_total` | 120 | 251 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.176 | FAIL |
| `min_oos_sortino` | 1.0 | -0.071 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4365 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 53.37 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.58 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 44 | -0.534 | -26.61 |
| 2 | 2020-08-17 -> 2021-08-17 | 32 | 0.094 | -3.26 |
| 3 | 2021-08-17 -> 2022-08-17 | 30 | 2.333 | 67.09 |
| 4 | 2022-08-17 -> 2023-08-17 | 47 | -1.098 | -19.09 |
| 5 | 2023-08-17 -> 2024-08-17 | 48 | -0.337 | -9.0 |
| 6 | 2024-08-17 -> 2025-08-17 | 50 | -1.844 | -33.43 |


## WIDE025 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=144, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 305, min trades/window: 46
- OOS Sharpe: 0.388 (buy&hold: 0.956, delta: -0.568)
- OOS Sortino: 0.186
- OOS win rate: 0.4248 (153 discrete trades)
- OOS max drawdown: 35.03%
- OOS total return: 42.95% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 3.27 (worst trade -9.62%, avg losing trade -2.943%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 46 | PASS |
| `min_oos_trades_total` | 120 | 305 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.388 | FAIL |
| `min_oos_sortino` | 1.0 | 0.186 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4248 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 35.03 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.27 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 46 | -0.845 | -16.1 |
| 2 | 2020-08-17 -> 2021-08-17 | 46 | 0.722 | 18.66 |
| 3 | 2021-08-17 -> 2022-08-17 | 50 | 0.886 | 17.6 |
| 4 | 2022-08-17 -> 2023-08-17 | 47 | 0.106 | 0.28 |
| 5 | 2023-08-17 -> 2024-08-17 | 56 | 1.686 | 35.18 |
| 6 | 2024-08-17 -> 2025-08-17 | 60 | -0.532 | -9.94 |


## WIDE026 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=200, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 717, min trades/window: 105
- OOS Sharpe: 0.064 (buy&hold: 0.956, delta: -0.893)
- OOS Sortino: 0.036
- OOS win rate: 0.429 (359 discrete trades)
- OOS max drawdown: 69.28%
- OOS total return: -18.51% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 4.12 (worst trade -9.499%, avg losing trade -2.305%)
- Max consecutive losing trades: 14

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 105 | PASS |
| `min_oos_trades_total` | 120 | 717 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.064 | FAIL |
| `min_oos_sortino` | 1.0 | 0.036 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.429 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 69.28 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.12 | PASS |
| `max_consecutive_losing_trades` | 11 | 14 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 116 | 0.526 | 14.96 |
| 2 | 2020-08-17 -> 2021-08-17 | 134 | -0.721 | -30.38 |
| 3 | 2021-08-17 -> 2022-08-17 | 114 | 0.736 | 21.01 |
| 4 | 2022-08-17 -> 2023-08-17 | 105 | 0.241 | 2.94 |
| 5 | 2023-08-17 -> 2024-08-17 | 120 | 0.437 | 8.27 |
| 6 | 2024-08-17 -> 2025-08-17 | 128 | -1.169 | -24.5 |


## WIDE027 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=200, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 347, min trades/window: 46
- OOS Sharpe: 0.321 (buy&hold: 0.956, delta: -0.635)
- OOS Sortino: 0.194
- OOS win rate: 0.408 (174 discrete trades)
- OOS max drawdown: 49.02%
- OOS total return: 36.08% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 4.72 (worst trade -17.903%, avg losing trade -3.797%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 46 | PASS |
| `min_oos_trades_total` | 120 | 347 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.321 | FAIL |
| `min_oos_sortino` | 1.0 | 0.194 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.408 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 49.02 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.72 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 60 | 0.526 | 14.98 |
| 2 | 2020-08-17 -> 2021-08-17 | 46 | -0.185 | -14.16 |
| 3 | 2021-08-17 -> 2022-08-17 | 48 | 1.835 | 89.94 |
| 4 | 2022-08-17 -> 2023-08-17 | 67 | 0.148 | 0.11 |
| 5 | 2023-08-17 -> 2024-08-17 | 58 | 0.412 | 7.78 |
| 6 | 2024-08-17 -> 2025-08-17 | 68 | -1.658 | -32.73 |


## WIDE028 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=200, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 465, min trades/window: 72
- OOS Sharpe: 0.15 (buy&hold: 0.956, delta: -0.806)
- OOS Sortino: 0.073
- OOS win rate: 0.4206 (233 discrete trades)
- OOS max drawdown: 30.16%
- OOS total return: 5.31% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.98 (worst trade -9.499%, avg losing trade -2.39%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 72 | PASS |
| `min_oos_trades_total` | 120 | 465 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.15 | FAIL |
| `min_oos_sortino` | 1.0 | 0.073 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4206 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 30.16 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.98 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 76 | 0.371 | 6.88 |
| 2 | 2020-08-17 -> 2021-08-17 | 74 | -0.154 | -7.99 |
| 3 | 2021-08-17 -> 2022-08-17 | 72 | 0.886 | 19.38 |
| 4 | 2022-08-17 -> 2023-08-17 | 75 | -0.255 | -6.42 |
| 5 | 2023-08-17 -> 2024-08-17 | 82 | -0.126 | -4.53 |
| 6 | 2024-08-17 -> 2025-08-17 | 86 | 0.1 | 0.39 |


## WIDE029 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=200, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 225, min trades/window: 24
- OOS Sharpe: -0.339 (buy&hold: 0.956, delta: -1.295)
- OOS Sortino: -0.126
- OOS win rate: 0.4071 (113 discrete trades)
- OOS max drawdown: 59.29%
- OOS total return: -53.69% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.22 (worst trade -16.638%, avg losing trade -3.939%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 24 | PASS |
| `min_oos_trades_total` | 120 | 225 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.339 | FAIL |
| `min_oos_sortino` | 1.0 | -0.126 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4071 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 59.29 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.22 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 40 | -0.555 | -26.94 |
| 2 | 2020-08-17 -> 2021-08-17 | 24 | 0.009 | -5.15 |
| 3 | 2021-08-17 -> 2022-08-17 | 28 | 1.575 | 39.39 |
| 4 | 2022-08-17 -> 2023-08-17 | 41 | -0.746 | -13.23 |
| 5 | 2023-08-17 -> 2024-08-17 | 46 | -0.491 | -11.01 |
| 6 | 2024-08-17 -> 2025-08-17 | 46 | -2.351 | -37.91 |


## WIDE030 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=200, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 275, min trades/window: 44
- OOS Sharpe: 0.283 (buy&hold: 0.956, delta: -0.673)
- OOS Sortino: 0.125
- OOS win rate: 0.4203 (138 discrete trades)
- OOS max drawdown: 30.23%
- OOS total return: 24.81% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.07 (worst trade -9.499%, avg losing trade -3.098%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 44 | PASS |
| `min_oos_trades_total` | 120 | 275 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.283 | FAIL |
| `min_oos_sortino` | 1.0 | 0.125 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4203 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 30.23 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.07 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 44 | -1.109 | -20.58 |
| 2 | 2020-08-17 -> 2021-08-17 | 46 | 0.912 | 25.55 |
| 3 | 2021-08-17 -> 2022-08-17 | 46 | 0.575 | 10.45 |
| 4 | 2022-08-17 -> 2023-08-17 | 45 | -0.276 | -6.0 |
| 5 | 2023-08-17 -> 2024-08-17 | 44 | 1.872 | 34.59 |
| 6 | 2024-08-17 -> 2025-08-17 | 50 | -0.697 | -10.42 |


## WIDE031 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=300, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 581, min trades/window: 81
- OOS Sharpe: 0.026 (buy&hold: 0.956, delta: -0.931)
- OOS Sortino: 0.013
- OOS win rate: 0.4192 (291 discrete trades)
- OOS max drawdown: 67.25%
- OOS total return: -21.75% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 3.86 (worst trade -9.499%, avg losing trade -2.463%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 81 | PASS |
| `min_oos_trades_total` | 120 | 581 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.026 | FAIL |
| `min_oos_sortino` | 1.0 | 0.013 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4192 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 67.25 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.86 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 86 | 0.899 | 37.13 |
| 2 | 2020-08-17 -> 2021-08-17 | 118 | -1.226 | -39.63 |
| 3 | 2021-08-17 -> 2022-08-17 | 86 | 0.814 | 22.4 |
| 4 | 2022-08-17 -> 2023-08-17 | 81 | 0.11 | 0.06 |
| 5 | 2023-08-17 -> 2024-08-17 | 98 | 0.062 | -1.37 |
| 6 | 2024-08-17 -> 2025-08-17 | 112 | -1.12 | -21.75 |


## WIDE032 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=300, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 291, min trades/window: 36
- OOS Sharpe: 0.384 (buy&hold: 0.956, delta: -0.572)
- OOS Sortino: 0.208
- OOS win rate: 0.3904 (146 discrete trades)
- OOS max drawdown: 45.58%
- OOS total return: 54.68% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 4.77 (worst trade -17.903%, avg losing trade -3.757%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 36 | PASS |
| `min_oos_trades_total` | 120 | 291 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.384 | FAIL |
| `min_oos_sortino` | 1.0 | 0.208 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3904 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 45.58 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.77 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 48 | 0.8 | 30.91 |
| 2 | 2020-08-17 -> 2021-08-17 | 36 | 0.109 | -2.48 |
| 3 | 2021-08-17 -> 2022-08-17 | 36 | 1.839 | 82.57 |
| 4 | 2022-08-17 -> 2023-08-17 | 55 | 0.253 | 3.22 |
| 5 | 2023-08-17 -> 2024-08-17 | 52 | -0.286 | -9.66 |
| 6 | 2024-08-17 -> 2025-08-17 | 64 | -1.474 | -28.83 |


## WIDE033 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=300, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 387, min trades/window: 57
- OOS Sharpe: -0.32 (buy&hold: 0.956, delta: -1.277)
- OOS Sortino: -0.134
- OOS win rate: 0.3711 (194 discrete trades)
- OOS max drawdown: 56.52%
- OOS total return: -40.58% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.79 (worst trade -9.499%, avg losing trade -2.507%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 57 | PASS |
| `min_oos_trades_total` | 120 | 387 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.32 | FAIL |
| `min_oos_sortino` | 1.0 | -0.134 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3711 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 56.52 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.79 | PASS |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 62 | 0.367 | 6.76 |
| 2 | 2020-08-17 -> 2021-08-17 | 64 | 0.075 | -1.25 |
| 3 | 2021-08-17 -> 2022-08-17 | 58 | -0.233 | -6.97 |
| 4 | 2022-08-17 -> 2023-08-17 | 57 | -1.136 | -15.95 |
| 5 | 2023-08-17 -> 2024-08-17 | 70 | -1.028 | -17.18 |
| 6 | 2024-08-17 -> 2025-08-17 | 76 | -0.97 | -12.96 |


## WIDE034 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=300, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 201, min trades/window: 16
- OOS Sharpe: -0.334 (buy&hold: 0.956, delta: -1.29)
- OOS Sortino: -0.114
- OOS win rate: 0.4059 (101 discrete trades)
- OOS max drawdown: 59.23%
- OOS total return: -50.72% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.15 (worst trade -16.638%, avg losing trade -4.012%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 16 | FAIL |
| `min_oos_trades_total` | 120 | 201 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.334 | FAIL |
| `min_oos_sortino` | 1.0 | -0.114 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4059 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 59.23 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.15 | PASS |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 36 | -0.451 | -23.53 |
| 2 | 2020-08-17 -> 2021-08-17 | 16 | 0.677 | 16.18 |
| 3 | 2021-08-17 -> 2022-08-17 | 26 | 1.257 | 29.43 |
| 4 | 2022-08-17 -> 2023-08-17 | 39 | -1.0 | -16.27 |
| 5 | 2023-08-17 -> 2024-08-17 | 40 | -0.91 | -17.06 |
| 6 | 2024-08-17 -> 2025-08-17 | 44 | -2.496 | -38.29 |


## WIDE035 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=300, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 243, min trades/window: 36
- OOS Sharpe: 0.131 (buy&hold: 0.956, delta: -0.826)
- OOS Sortino: 0.052
- OOS win rate: 0.4016 (122 discrete trades)
- OOS max drawdown: 24.86%
- OOS total return: 4.13% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.03 (worst trade -9.499%, avg losing trade -3.133%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 36 | PASS |
| `min_oos_trades_total` | 120 | 243 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.131 | FAIL |
| `min_oos_sortino` | 1.0 | 0.052 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4016 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 24.86 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.03 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 42 | -0.936 | -17.62 |
| 2 | 2020-08-17 -> 2021-08-17 | 38 | 0.608 | 13.82 |
| 3 | 2021-08-17 -> 2022-08-17 | 36 | 1.0 | 19.1 |
| 4 | 2022-08-17 -> 2023-08-17 | 37 | -0.926 | -12.5 |
| 5 | 2023-08-17 -> 2024-08-17 | 40 | 1.27 | 22.89 |
| 6 | 2024-08-17 -> 2025-08-17 | 50 | -0.899 | -13.28 |


## WIDE036 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=20, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1989, min trades/window: 269
- OOS Sharpe: -0.738 (buy&hold: 0.956, delta: -1.695)
- OOS Sortino: -0.649
- OOS win rate: 0.4134 (1033 discrete trades)
- OOS max drawdown: 97.06%
- OOS total return: -91.64% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.67 (worst trade -9.169%, avg losing trade -1.963%)
- Max consecutive losing trades: 12

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 269 | PASS |
| `min_oos_trades_total` | 120 | 1989 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.738 | FAIL |
| `min_oos_sortino` | 1.0 | -0.649 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4134 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 97.06 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.67 | PASS |
| `max_consecutive_losing_trades` | 11 | 12 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 269 | 0.728 | 28.52 |
| 2 | 2020-08-17 -> 2021-08-17 | 301 | -1.732 | -66.68 |
| 3 | 2021-08-17 -> 2022-08-17 | 327 | 0.479 | 12.13 |
| 4 | 2022-08-17 -> 2023-08-17 | 340 | -0.857 | -27.79 |
| 5 | 2023-08-17 -> 2024-08-17 | 340 | -0.987 | -31.8 |
| 6 | 2024-08-17 -> 2025-08-17 | 412 | -3.14 | -64.65 |


## WIDE037 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=20, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 352, min trades/window: 40
- OOS Sharpe: -0.215 (buy&hold: 0.956, delta: -1.171)
- OOS Sortino: -0.124
- OOS win rate: 0.3536 (181 discrete trades)
- OOS max drawdown: 74.82%
- OOS total return: -56.44% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.31 (worst trade -11.091%, avg losing trade -3.352%)
- Max consecutive losing trades: 15

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 40 | PASS |
| `min_oos_trades_total` | 120 | 352 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.215 | FAIL |
| `min_oos_sortino` | 1.0 | -0.124 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3536 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 74.82 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.31 | PASS |
| `max_consecutive_losing_trades` | 11 | 15 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 50 | 0.158 | -4.66 |
| 2 | 2020-08-17 -> 2021-08-17 | 43 | -0.935 | -36.16 |
| 3 | 2021-08-17 -> 2022-08-17 | 40 | 1.545 | 64.37 |
| 4 | 2022-08-17 -> 2023-08-17 | 76 | -0.536 | -16.55 |
| 5 | 2023-08-17 -> 2024-08-17 | 64 | -0.471 | -14.8 |
| 6 | 2024-08-17 -> 2025-08-17 | 79 | -1.812 | -38.75 |


## WIDE038 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=20, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 736, min trades/window: 114
- OOS Sharpe: -0.098 (buy&hold: 0.956, delta: -1.054)
- OOS Sortino: -0.055
- OOS win rate: 0.4173 (369 discrete trades)
- OOS max drawdown: 50.59%
- OOS total return: -28.36% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.44 (worst trade -7.456%, avg losing trade -2.168%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 114 | PASS |
| `min_oos_trades_total` | 120 | 736 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.098 | FAIL |
| `min_oos_sortino` | 1.0 | -0.055 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4173 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 50.59 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.44 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 118 | -0.298 | -12.87 |
| 2 | 2020-08-17 -> 2021-08-17 | 114 | -0.307 | -14.54 |
| 3 | 2021-08-17 -> 2022-08-17 | 119 | 0.647 | 14.98 |
| 4 | 2022-08-17 -> 2023-08-17 | 128 | -0.633 | -12.32 |
| 5 | 2023-08-17 -> 2024-08-17 | 126 | 1.325 | 25.53 |
| 6 | 2024-08-17 -> 2025-08-17 | 131 | -1.505 | -23.98 |


## WIDE039 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=20, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 128, min trades/window: 14
- OOS Sharpe: -0.906 (buy&hold: 0.956, delta: -1.863)
- OOS Sortino: -0.235
- OOS win rate: 0.2812 (64 discrete trades)
- OOS max drawdown: 81.21%
- OOS total return: -77.64% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 5.51 (worst trade -25.837%, avg losing trade -4.689%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 14 | FAIL |
| `min_oos_trades_total` | 120 | 128 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.906 | FAIL |
| `min_oos_sortino` | 1.0 | -0.235 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.2812 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 81.21 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.51 | FAIL |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 20 | -0.86 | -33.3 |
| 2 | 2020-08-17 -> 2021-08-17 | 14 | -1.163 | -33.46 |
| 3 | 2021-08-17 -> 2022-08-17 | 18 | 0.442 | 7.85 |
| 4 | 2022-08-17 -> 2023-08-17 | 22 | -1.495 | -14.51 |
| 5 | 2023-08-17 -> 2024-08-17 | 38 | -1.999 | -32.59 |
| 6 | 2024-08-17 -> 2025-08-17 | 16 | -1.884 | -18.94 |


## WIDE040 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=20, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 326, min trades/window: 46
- OOS Sharpe: 0.097 (buy&hold: 0.956, delta: -0.86)
- OOS Sortino: 0.045
- OOS win rate: 0.439 (164 discrete trades)
- OOS max drawdown: 42.54%
- OOS total return: -0.91% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 2.74 (worst trade -7.78%, avg losing trade -2.838%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 46 | PASS |
| `min_oos_trades_total` | 120 | 326 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.097 | FAIL |
| `min_oos_sortino` | 1.0 | 0.045 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.439 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 42.54 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.74 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 52 | -0.197 | -7.9 |
| 2 | 2020-08-17 -> 2021-08-17 | 46 | -0.198 | -9.13 |
| 3 | 2021-08-17 -> 2022-08-17 | 50 | 2.083 | 44.09 |
| 4 | 2022-08-17 -> 2023-08-17 | 57 | -0.454 | -8.56 |
| 5 | 2023-08-17 -> 2024-08-17 | 58 | 0.365 | 4.7 |
| 6 | 2024-08-17 -> 2025-08-17 | 63 | -0.805 | -14.17 |


## WIDE041 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=34, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1644, min trades/window: 236
- OOS Sharpe: -0.438 (buy&hold: 0.956, delta: -1.394)
- OOS Sortino: -0.342
- OOS win rate: 0.4253 (830 discrete trades)
- OOS max drawdown: 92.05%
- OOS total return: -78.7% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.6 (worst trade -9.169%, avg losing trade -1.992%)
- Max consecutive losing trades: 16

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 236 | PASS |
| `min_oos_trades_total` | 120 | 1644 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.438 | FAIL |
| `min_oos_sortino` | 1.0 | -0.342 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4253 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 92.05 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.6 | PASS |
| `max_consecutive_losing_trades` | 11 | 16 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 236 | 0.808 | 33.95 |
| 2 | 2020-08-17 -> 2021-08-17 | 242 | -1.505 | -59.57 |
| 3 | 2021-08-17 -> 2022-08-17 | 278 | 0.812 | 29.05 |
| 4 | 2022-08-17 -> 2023-08-17 | 271 | -0.315 | -11.95 |
| 5 | 2023-08-17 -> 2024-08-17 | 282 | -1.006 | -28.99 |
| 6 | 2024-08-17 -> 2025-08-17 | 335 | -2.441 | -51.27 |


## WIDE042 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=34, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 320, min trades/window: 34
- OOS Sharpe: -0.104 (buy&hold: 0.956, delta: -1.061)
- OOS Sortino: -0.055
- OOS win rate: 0.3665 (161 discrete trades)
- OOS max drawdown: 63.16%
- OOS total return: -42.92% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.4 (worst trade -11.091%, avg losing trade -3.265%)
- Max consecutive losing trades: 13

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 34 | PASS |
| `min_oos_trades_total` | 120 | 320 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.104 | FAIL |
| `min_oos_sortino` | 1.0 | -0.055 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3665 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 63.16 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.4 | PASS |
| `max_consecutive_losing_trades` | 11 | 13 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 49 | -0.068 | -14.61 |
| 2 | 2020-08-17 -> 2021-08-17 | 36 | -0.427 | -21.33 |
| 3 | 2021-08-17 -> 2022-08-17 | 34 | 1.52 | 59.63 |
| 4 | 2022-08-17 -> 2023-08-17 | 69 | 0.192 | 1.68 |
| 5 | 2023-08-17 -> 2024-08-17 | 62 | -0.764 | -19.36 |
| 6 | 2024-08-17 -> 2025-08-17 | 70 | -1.742 | -35.08 |


## WIDE043 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=34, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 689, min trades/window: 107
- OOS Sharpe: 0.068 (buy&hold: 0.956, delta: -0.888)
- OOS Sortino: 0.037
- OOS win rate: 0.429 (345 discrete trades)
- OOS max drawdown: 51.45%
- OOS total return: -7.37% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.49 (worst trade -7.456%, avg losing trade -2.136%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 107 | PASS |
| `min_oos_trades_total` | 120 | 689 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.068 | FAIL |
| `min_oos_sortino` | 1.0 | 0.037 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.429 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 51.45 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.49 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 116 | 0.22 | 2.21 |
| 2 | 2020-08-17 -> 2021-08-17 | 108 | -0.308 | -13.65 |
| 3 | 2021-08-17 -> 2022-08-17 | 107 | -0.199 | -8.62 |
| 4 | 2022-08-17 -> 2023-08-17 | 120 | 0.237 | 2.67 |
| 5 | 2023-08-17 -> 2024-08-17 | 118 | 1.601 | 31.21 |
| 6 | 2024-08-17 -> 2025-08-17 | 120 | -0.991 | -14.74 |


## WIDE044 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=34, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 120, min trades/window: 14
- OOS Sharpe: -0.925 (buy&hold: 0.956, delta: -1.881)
- OOS Sortino: -0.232
- OOS win rate: 0.2667 (60 discrete trades)
- OOS max drawdown: 80.73%
- OOS total return: -77.98% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 5.41 (worst trade -25.837%, avg losing trade -4.778%)
- Max consecutive losing trades: 13

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 14 | FAIL |
| `min_oos_trades_total` | 120 | 120 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.925 | FAIL |
| `min_oos_sortino` | 1.0 | -0.232 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.2667 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 80.73 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.41 | FAIL |
| `max_consecutive_losing_trades` | 11 | 13 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 18 | -0.973 | -35.95 |
| 2 | 2020-08-17 -> 2021-08-17 | 14 | -1.163 | -33.46 |
| 3 | 2021-08-17 -> 2022-08-17 | 18 | 0.442 | 7.85 |
| 4 | 2022-08-17 -> 2023-08-17 | 18 | -1.026 | -9.32 |
| 5 | 2023-08-17 -> 2024-08-17 | 38 | -1.999 | -32.59 |
| 6 | 2024-08-17 -> 2025-08-17 | 14 | -2.326 | -21.63 |


## WIDE045 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=34, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 315, min trades/window: 46
- OOS Sharpe: 0.39 (buy&hold: 0.956, delta: -0.567)
- OOS Sortino: 0.179
- OOS win rate: 0.4557 (158 discrete trades)
- OOS max drawdown: 38.58%
- OOS total return: 40.86% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 2.6 (worst trade -7.069%, avg losing trade -2.715%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 46 | PASS |
| `min_oos_trades_total` | 120 | 315 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.39 | FAIL |
| `min_oos_sortino` | 1.0 | 0.179 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4557 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 38.58 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.6 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 48 | 0.734 | 14.25 |
| 2 | 2020-08-17 -> 2021-08-17 | 46 | -0.198 | -9.13 |
| 3 | 2021-08-17 -> 2022-08-17 | 46 | 2.101 | 42.29 |
| 4 | 2022-08-17 -> 2023-08-17 | 54 | -0.03 | -1.74 |
| 5 | 2023-08-17 -> 2024-08-17 | 56 | 0.795 | 12.22 |
| 6 | 2024-08-17 -> 2025-08-17 | 65 | -0.911 | -13.52 |


## WIDE046 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=55, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1449, min trades/window: 204
- OOS Sharpe: -0.447 (buy&hold: 0.956, delta: -1.403)
- OOS Sortino: -0.324
- OOS win rate: 0.4135 (728 discrete trades)
- OOS max drawdown: 90.98%
- OOS total return: -76.35% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.24 (worst trade -8.258%, avg losing trade -1.947%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 204 | PASS |
| `min_oos_trades_total` | 120 | 1449 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.447 | FAIL |
| `min_oos_sortino` | 1.0 | -0.324 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4135 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 90.98 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.24 | PASS |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 210 | 0.84 | 35.68 |
| 2 | 2020-08-17 -> 2021-08-17 | 204 | -1.267 | -50.39 |
| 3 | 2021-08-17 -> 2022-08-17 | 240 | 0.367 | 6.92 |
| 4 | 2022-08-17 -> 2023-08-17 | 234 | -0.228 | -9.24 |
| 5 | 2023-08-17 -> 2024-08-17 | 255 | -0.96 | -26.14 |
| 6 | 2024-08-17 -> 2025-08-17 | 306 | -2.566 | -50.97 |


## WIDE047 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=55, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 308, min trades/window: 30
- OOS Sharpe: -0.122 (buy&hold: 0.956, delta: -1.078)
- OOS Sortino: -0.062
- OOS win rate: 0.3548 (155 discrete trades)
- OOS max drawdown: 62.67%
- OOS total return: -44.34% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.41 (worst trade -11.091%, avg losing trade -3.249%)
- Max consecutive losing trades: 13

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 30 | PASS |
| `min_oos_trades_total` | 120 | 308 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.122 | FAIL |
| `min_oos_sortino` | 1.0 | -0.062 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3548 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 62.67 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.41 | PASS |
| `max_consecutive_losing_trades` | 11 | 13 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 45 | -0.036 | -13.01 |
| 2 | 2020-08-17 -> 2021-08-17 | 36 | -0.427 | -21.33 |
| 3 | 2021-08-17 -> 2022-08-17 | 30 | 1.554 | 60.85 |
| 4 | 2022-08-17 -> 2023-08-17 | 67 | 0.081 | -1.07 |
| 5 | 2023-08-17 -> 2024-08-17 | 60 | -0.601 | -15.92 |
| 6 | 2024-08-17 -> 2025-08-17 | 70 | -2.1 | -39.22 |


## WIDE048 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=55, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 667, min trades/window: 102
- OOS Sharpe: -0.025 (buy&hold: 0.956, delta: -0.982)
- OOS Sortino: -0.013
- OOS win rate: 0.4222 (334 discrete trades)
- OOS max drawdown: 49.18%
- OOS total return: -17.85% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 3.49 (worst trade -7.456%, avg losing trade -2.139%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 102 | PASS |
| `min_oos_trades_total` | 120 | 667 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.025 | FAIL |
| `min_oos_sortino` | 1.0 | -0.013 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4222 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 49.18 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.49 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 112 | 0.05 | -3.04 |
| 2 | 2020-08-17 -> 2021-08-17 | 102 | -0.287 | -12.85 |
| 3 | 2021-08-17 -> 2022-08-17 | 107 | 0.118 | 0.14 |
| 4 | 2022-08-17 -> 2023-08-17 | 116 | -0.486 | -9.46 |
| 5 | 2023-08-17 -> 2024-08-17 | 114 | 0.517 | 7.81 |
| 6 | 2024-08-17 -> 2025-08-17 | 116 | 0.04 | -0.54 |


## WIDE049 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=55, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 116, min trades/window: 14
- OOS Sharpe: -0.877 (buy&hold: 0.956, delta: -1.833)
- OOS Sortino: -0.216
- OOS win rate: 0.2759 (58 discrete trades)
- OOS max drawdown: 79.18%
- OOS total return: -76.21% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 5.35 (worst trade -25.837%, avg losing trade -4.832%)
- Max consecutive losing trades: 13

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 14 | FAIL |
| `min_oos_trades_total` | 120 | 116 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.877 | FAIL |
| `min_oos_sortino` | 1.0 | -0.216 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.2759 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 79.18 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.35 | FAIL |
| `max_consecutive_losing_trades` | 11 | 13 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 18 | -0.973 | -35.95 |
| 2 | 2020-08-17 -> 2021-08-17 | 14 | -1.163 | -33.46 |
| 3 | 2021-08-17 -> 2022-08-17 | 16 | 0.677 | 13.74 |
| 4 | 2022-08-17 -> 2023-08-17 | 18 | -1.026 | -9.32 |
| 5 | 2023-08-17 -> 2024-08-17 | 36 | -1.941 | -30.94 |
| 6 | 2024-08-17 -> 2025-08-17 | 14 | -2.326 | -21.63 |


## WIDE050 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=55, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 307, min trades/window: 46
- OOS Sharpe: 0.043 (buy&hold: 0.956, delta: -0.914)
- OOS Sortino: 0.018
- OOS win rate: 0.4351 (154 discrete trades)
- OOS max drawdown: 41.51%
- OOS total return: -6.24% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.35 (worst trade -9.499%, avg losing trade -2.832%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 46 | PASS |
| `min_oos_trades_total` | 120 | 307 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.043 | FAIL |
| `min_oos_sortino` | 1.0 | 0.018 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4351 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 41.51 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.35 | PASS |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 46 | -0.343 | -9.75 |
| 2 | 2020-08-17 -> 2021-08-17 | 46 | -0.203 | -9.26 |
| 3 | 2021-08-17 -> 2022-08-17 | 46 | 2.152 | 43.38 |
| 4 | 2022-08-17 -> 2023-08-17 | 53 | -2.061 | -25.52 |
| 5 | 2023-08-17 -> 2024-08-17 | 56 | 1.297 | 20.54 |
| 6 | 2024-08-17 -> 2025-08-17 | 60 | -0.645 | -11.06 |


## WIDE051 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=89, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1131, min trades/window: 168
- OOS Sharpe: 0.036 (buy&hold: 0.956, delta: -0.921)
- OOS Sortino: 0.023
- OOS win rate: 0.4293 (566 discrete trades)
- OOS max drawdown: 69.99%
- OOS total return: -25.84% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 4.17 (worst trade -8.258%, avg losing trade -1.982%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 168 | PASS |
| `min_oos_trades_total` | 120 | 1131 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.036 | FAIL |
| `min_oos_sortino` | 1.0 | 0.023 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4293 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 69.99 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.17 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 178 | 1.051 | 49.37 |
| 2 | 2020-08-17 -> 2021-08-17 | 168 | -1.081 | -43.5 |
| 3 | 2021-08-17 -> 2022-08-17 | 176 | 0.951 | 31.43 |
| 4 | 2022-08-17 -> 2023-08-17 | 177 | 0.592 | 12.45 |
| 5 | 2023-08-17 -> 2024-08-17 | 200 | -0.432 | -13.61 |
| 6 | 2024-08-17 -> 2025-08-17 | 232 | -1.437 | -31.18 |


## WIDE052 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=89, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 285, min trades/window: 30
- OOS Sharpe: 0.053 (buy&hold: 0.956, delta: -0.903)
- OOS Sortino: 0.026
- OOS win rate: 0.3916 (143 discrete trades)
- OOS max drawdown: 55.76%
- OOS total return: -20.03% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.37 (worst trade -11.091%, avg losing trade -3.292%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 30 | PASS |
| `min_oos_trades_total` | 120 | 285 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.053 | FAIL |
| `min_oos_sortino` | 1.0 | 0.026 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3916 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 55.76 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.37 | PASS |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 46 | -0.094 | -15.45 |
| 2 | 2020-08-17 -> 2021-08-17 | 32 | -0.213 | -13.87 |
| 3 | 2021-08-17 -> 2022-08-17 | 30 | 1.495 | 57.34 |
| 4 | 2022-08-17 -> 2023-08-17 | 59 | 0.491 | 9.31 |
| 5 | 2023-08-17 -> 2024-08-17 | 54 | -0.039 | -3.54 |
| 6 | 2024-08-17 -> 2025-08-17 | 64 | -1.796 | -33.81 |


## WIDE053 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=89, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 586, min trades/window: 92
- OOS Sharpe: 0.134 (buy&hold: 0.956, delta: -0.823)
- OOS Sortino: 0.064
- OOS win rate: 0.4334 (293 discrete trades)
- OOS max drawdown: 30.72%
- OOS total return: 3.12% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 3.49 (worst trade -7.456%, avg losing trade -2.135%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 92 | PASS |
| `min_oos_trades_total` | 120 | 586 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.134 | FAIL |
| `min_oos_sortino` | 1.0 | 0.064 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4334 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 30.72 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.49 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 96 | 0.636 | 16.1 |
| 2 | 2020-08-17 -> 2021-08-17 | 92 | 0.037 | -3.04 |
| 3 | 2021-08-17 -> 2022-08-17 | 92 | 0.932 | 20.11 |
| 4 | 2022-08-17 -> 2023-08-17 | 100 | -0.062 | -2.54 |
| 5 | 2023-08-17 -> 2024-08-17 | 100 | 0.257 | 2.91 |
| 6 | 2024-08-17 -> 2025-08-17 | 106 | -1.826 | -23.96 |


## WIDE054 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=89, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 110, min trades/window: 14
- OOS Sharpe: -0.807 (buy&hold: 0.956, delta: -1.763)
- OOS Sortino: -0.195
- OOS win rate: 0.2727 (55 discrete trades)
- OOS max drawdown: 76.8%
- OOS total return: -73.49% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 5.39 (worst trade -25.837%, avg losing trade -4.794%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 14 | FAIL |
| `min_oos_trades_total` | 120 | 110 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.807 | FAIL |
| `min_oos_sortino` | 1.0 | -0.195 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.2727 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 76.8 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.39 | FAIL |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 18 | -0.973 | -35.95 |
| 2 | 2020-08-17 -> 2021-08-17 | 14 | -1.163 | -33.46 |
| 3 | 2021-08-17 -> 2022-08-17 | 16 | 0.677 | 13.74 |
| 4 | 2022-08-17 -> 2023-08-17 | 16 | -0.9 | -7.69 |
| 5 | 2023-08-17 -> 2024-08-17 | 32 | -1.503 | -24.41 |
| 6 | 2024-08-17 -> 2025-08-17 | 14 | -2.326 | -21.63 |


## WIDE055 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=89, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 301, min trades/window: 44
- OOS Sharpe: 0.106 (buy&hold: 0.956, delta: -0.85)
- OOS Sortino: 0.043
- OOS win rate: 0.457 (151 discrete trades)
- OOS max drawdown: 44.38%
- OOS total return: 0.91% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.23 (worst trade -9.499%, avg losing trade -2.943%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 44 | PASS |
| `min_oos_trades_total` | 120 | 301 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.106 | FAIL |
| `min_oos_sortino` | 1.0 | 0.043 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.457 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 44.38 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.23 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 44 | -0.167 | -5.72 |
| 2 | 2020-08-17 -> 2021-08-17 | 48 | -0.503 | -17.72 |
| 3 | 2021-08-17 -> 2022-08-17 | 44 | 1.897 | 35.95 |
| 4 | 2022-08-17 -> 2023-08-17 | 51 | -1.227 | -16.27 |
| 5 | 2023-08-17 -> 2024-08-17 | 56 | 1.585 | 25.79 |
| 6 | 2024-08-17 -> 2025-08-17 | 58 | -0.513 | -9.15 |


## WIDE056 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=144, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 871, min trades/window: 126
- OOS Sharpe: 0.041 (buy&hold: 0.956, delta: -0.915)
- OOS Sortino: 0.023
- OOS win rate: 0.4381 (436 discrete trades)
- OOS max drawdown: 65.58%
- OOS total return: -20.97% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 4.13 (worst trade -8.258%, avg losing trade -2.002%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 126 | PASS |
| `min_oos_trades_total` | 120 | 871 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.041 | FAIL |
| `min_oos_sortino` | 1.0 | 0.023 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4381 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 65.58 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.13 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 138 | 0.805 | 31.13 |
| 2 | 2020-08-17 -> 2021-08-17 | 126 | -0.597 | -26.67 |
| 3 | 2021-08-17 -> 2022-08-17 | 142 | 0.794 | 22.67 |
| 4 | 2022-08-17 -> 2023-08-17 | 141 | -0.214 | -7.12 |
| 5 | 2023-08-17 -> 2024-08-17 | 150 | 0.124 | 0.05 |
| 6 | 2024-08-17 -> 2025-08-17 | 174 | -1.439 | -27.91 |


## WIDE057 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=144, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 249, min trades/window: 28
- OOS Sharpe: 0.056 (buy&hold: 0.956, delta: -0.9)
- OOS Sortino: 0.026
- OOS win rate: 0.4 (125 discrete trades)
- OOS max drawdown: 46.05%
- OOS total return: -17.81% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 2.99 (worst trade -9.62%, avg losing trade -3.221%)
- Max consecutive losing trades: 12

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 28 | PASS |
| `min_oos_trades_total` | 120 | 249 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.056 | FAIL |
| `min_oos_sortino` | 1.0 | 0.026 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 46.05 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.99 | PASS |
| `max_consecutive_losing_trades` | 11 | 12 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 38 | 0.064 | -8.01 |
| 2 | 2020-08-17 -> 2021-08-17 | 30 | -0.054 | -7.76 |
| 3 | 2021-08-17 -> 2022-08-17 | 28 | 1.451 | 55.13 |
| 4 | 2022-08-17 -> 2023-08-17 | 53 | -0.427 | -11.08 |
| 5 | 2023-08-17 -> 2024-08-17 | 46 | 0.144 | 0.73 |
| 6 | 2024-08-17 -> 2025-08-17 | 54 | -1.692 | -30.29 |


## WIDE058 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=144, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 485, min trades/window: 74
- OOS Sharpe: 0.164 (buy&hold: 0.956, delta: -0.793)
- OOS Sortino: 0.072
- OOS win rate: 0.4321 (243 discrete trades)
- OOS max drawdown: 40.3%
- OOS total return: 7.85% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 3.33 (worst trade -7.137%, avg losing trade -2.143%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 74 | PASS |
| `min_oos_trades_total` | 120 | 485 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.164 | FAIL |
| `min_oos_sortino` | 1.0 | 0.072 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4321 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 40.3 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.33 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 78 | 0.243 | 3.12 |
| 2 | 2020-08-17 -> 2021-08-17 | 74 | 1.318 | 38.69 |
| 3 | 2021-08-17 -> 2022-08-17 | 78 | 0.414 | 6.8 |
| 4 | 2022-08-17 -> 2023-08-17 | 85 | -1.556 | -22.99 |
| 5 | 2023-08-17 -> 2024-08-17 | 84 | 0.454 | 6.04 |
| 6 | 2024-08-17 -> 2025-08-17 | 86 | -1.058 | -13.54 |


## WIDE059 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=144, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 98, min trades/window: 12
- OOS Sharpe: -0.639 (buy&hold: 0.956, delta: -1.595)
- OOS Sortino: -0.142
- OOS win rate: 0.3061 (49 discrete trades)
- OOS max drawdown: 68.07%
- OOS total return: -63.51% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 5.47 (worst trade -25.837%, avg losing trade -4.727%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 12 | FAIL |
| `min_oos_trades_total` | 120 | 98 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.639 | FAIL |
| `min_oos_sortino` | 1.0 | -0.142 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3061 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 68.07 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.47 | FAIL |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 16 | -0.915 | -33.42 |
| 2 | 2020-08-17 -> 2021-08-17 | 12 | -0.832 | -22.13 |
| 3 | 2021-08-17 -> 2022-08-17 | 14 | 0.856 | 18.37 |
| 4 | 2022-08-17 -> 2023-08-17 | 14 | -0.762 | -6.57 |
| 5 | 2023-08-17 -> 2024-08-17 | 30 | -1.423 | -22.55 |
| 6 | 2024-08-17 -> 2025-08-17 | 12 | -2.028 | -17.83 |


## WIDE060 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=144, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 267, min trades/window: 38
- OOS Sharpe: -0.138 (buy&hold: 0.956, delta: -1.094)
- OOS Sortino: -0.057
- OOS win rate: 0.3955 (134 discrete trades)
- OOS max drawdown: 41.98%
- OOS total return: -23.94% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.37 (worst trade -9.499%, avg losing trade -2.818%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 38 | PASS |
| `min_oos_trades_total` | 120 | 267 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.138 | FAIL |
| `min_oos_sortino` | 1.0 | -0.057 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3955 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 41.98 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.37 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 38 | -0.586 | -11.45 |
| 2 | 2020-08-17 -> 2021-08-17 | 42 | -0.439 | -15.61 |
| 3 | 2021-08-17 -> 2022-08-17 | 38 | 1.377 | 28.29 |
| 4 | 2022-08-17 -> 2023-08-17 | 45 | -0.744 | -11.9 |
| 5 | 2023-08-17 -> 2024-08-17 | 52 | 1.172 | 18.87 |
| 6 | 2024-08-17 -> 2025-08-17 | 52 | -1.746 | -24.24 |


## WIDE061 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=200, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 729, min trades/window: 115
- OOS Sharpe: 0.053 (buy&hold: 0.956, delta: -0.904)
- OOS Sortino: 0.027
- OOS win rate: 0.4219 (365 discrete trades)
- OOS max drawdown: 69.38%
- OOS total return: -16.55% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 3.51 (worst trade -7.261%, avg losing trade -2.067%)
- Max consecutive losing trades: 13

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 115 | PASS |
| `min_oos_trades_total` | 120 | 729 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.053 | FAIL |
| `min_oos_sortino` | 1.0 | 0.027 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4219 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 69.38 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.51 | PASS |
| `max_consecutive_losing_trades` | 11 | 13 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 120 | 0.667 | 22.49 |
| 2 | 2020-08-17 -> 2021-08-17 | 120 | -1.136 | -37.04 |
| 3 | 2021-08-17 -> 2022-08-17 | 118 | 0.883 | 24.72 |
| 4 | 2022-08-17 -> 2023-08-17 | 115 | 0.252 | 3.13 |
| 5 | 2023-08-17 -> 2024-08-17 | 118 | 0.406 | 6.93 |
| 6 | 2024-08-17 -> 2025-08-17 | 138 | -1.126 | -21.32 |


## WIDE062 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=200, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 221, min trades/window: 26
- OOS Sharpe: 0.125 (buy&hold: 0.956, delta: -0.832)
- OOS Sortino: 0.053
- OOS win rate: 0.4054 (111 discrete trades)
- OOS max drawdown: 43.64%
- OOS total return: -5.11% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 2.83 (worst trade -9.499%, avg losing trade -3.355%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 26 | PASS |
| `min_oos_trades_total` | 120 | 221 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.125 | FAIL |
| `min_oos_sortino` | 1.0 | 0.053 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4054 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 43.64 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.83 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 36 | 0.175 | -2.93 |
| 2 | 2020-08-17 -> 2021-08-17 | 26 | 0.322 | 5.3 |
| 3 | 2021-08-17 -> 2022-08-17 | 26 | 1.339 | 46.66 |
| 4 | 2022-08-17 -> 2023-08-17 | 47 | -0.142 | -5.2 |
| 5 | 2023-08-17 -> 2024-08-17 | 38 | -0.137 | -4.72 |
| 6 | 2024-08-17 -> 2025-08-17 | 48 | -1.802 | -29.92 |


## WIDE063 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=200, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 433, min trades/window: 64
- OOS Sharpe: 0.105 (buy&hold: 0.956, delta: -0.852)
- OOS Sortino: 0.042
- OOS win rate: 0.4286 (217 discrete trades)
- OOS max drawdown: 42.0%
- OOS total return: 0.75% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 2.99 (worst trade -6.632%, avg losing trade -2.216%)
- Max consecutive losing trades: 14

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 64 | PASS |
| `min_oos_trades_total` | 120 | 433 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.105 | FAIL |
| `min_oos_sortino` | 1.0 | 0.042 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4286 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 42.0 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.99 | PASS |
| `max_consecutive_losing_trades` | 11 | 14 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 74 | 0.08 | -1.38 |
| 2 | 2020-08-17 -> 2021-08-17 | 64 | 0.265 | 3.56 |
| 3 | 2021-08-17 -> 2022-08-17 | 68 | 0.627 | 10.93 |
| 4 | 2022-08-17 -> 2023-08-17 | 77 | -1.056 | -15.03 |
| 5 | 2023-08-17 -> 2024-08-17 | 74 | 0.915 | 13.83 |
| 6 | 2024-08-17 -> 2025-08-17 | 76 | -0.593 | -8.06 |


## WIDE064 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=200, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 88, min trades/window: 10
- OOS Sharpe: -0.638 (buy&hold: 0.956, delta: -1.595)
- OOS Sortino: -0.132
- OOS win rate: 0.2955 (44 discrete trades)
- OOS max drawdown: 66.26%
- OOS total return: -61.45% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 5.18 (worst trade -25.837%, avg losing trade -4.988%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 10 | FAIL |
| `min_oos_trades_total` | 120 | 88 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.638 | FAIL |
| `min_oos_sortino` | 1.0 | -0.132 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.2955 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 66.26 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.18 | FAIL |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 16 | -0.915 | -33.42 |
| 2 | 2020-08-17 -> 2021-08-17 | 10 | -1.026 | -21.67 |
| 3 | 2021-08-17 -> 2022-08-17 | 12 | 0.786 | 15.98 |
| 4 | 2022-08-17 -> 2023-08-17 | 12 | -0.426 | -3.76 |
| 5 | 2023-08-17 -> 2024-08-17 | 26 | -1.247 | -19.4 |
| 6 | 2024-08-17 -> 2025-08-17 | 12 | -2.028 | -17.83 |


## WIDE065 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=200, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 237, min trades/window: 34
- OOS Sharpe: -0.139 (buy&hold: 0.956, delta: -1.096)
- OOS Sortino: -0.051
- OOS win rate: 0.4034 (119 discrete trades)
- OOS max drawdown: 35.83%
- OOS total return: -21.11% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.26 (worst trade -9.499%, avg losing trade -2.916%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 34 | PASS |
| `min_oos_trades_total` | 120 | 237 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.139 | FAIL |
| `min_oos_sortino` | 1.0 | -0.051 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4034 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 35.83 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.26 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 34 | -0.462 | -8.71 |
| 2 | 2020-08-17 -> 2021-08-17 | 40 | -0.132 | -6.75 |
| 3 | 2021-08-17 -> 2022-08-17 | 36 | 1.057 | 16.39 |
| 4 | 2022-08-17 -> 2023-08-17 | 43 | -0.703 | -10.85 |
| 5 | 2023-08-17 -> 2024-08-17 | 40 | 0.352 | 4.12 |
| 6 | 2024-08-17 -> 2025-08-17 | 44 | -1.077 | -14.22 |


## WIDE066 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=300, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 585, min trades/window: 87
- OOS Sharpe: 0.084 (buy&hold: 0.956, delta: -0.873)
- OOS Sortino: 0.038
- OOS win rate: 0.4198 (293 discrete trades)
- OOS max drawdown: 63.56%
- OOS total return: -9.72% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.3 (worst trade -7.261%, avg losing trade -2.197%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 87 | PASS |
| `min_oos_trades_total` | 120 | 585 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.084 | FAIL |
| `min_oos_sortino` | 1.0 | 0.038 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4198 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 63.56 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.3 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 92 | 1.015 | 43.19 |
| 2 | 2020-08-17 -> 2021-08-17 | 100 | -1.252 | -36.68 |
| 3 | 2021-08-17 -> 2022-08-17 | 92 | 0.788 | 19.63 |
| 4 | 2022-08-17 -> 2023-08-17 | 87 | 0.349 | 4.91 |
| 5 | 2023-08-17 -> 2024-08-17 | 96 | -0.047 | -3.19 |
| 6 | 2024-08-17 -> 2025-08-17 | 118 | -1.019 | -18.05 |


## WIDE067 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=300, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 197, min trades/window: 22
- OOS Sharpe: 0.235 (buy&hold: 0.956, delta: -0.721)
- OOS Sortino: 0.094
- OOS win rate: 0.4242 (99 discrete trades)
- OOS max drawdown: 39.92%
- OOS total return: 16.7% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 2.82 (worst trade -9.499%, avg losing trade -3.372%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 22 | PASS |
| `min_oos_trades_total` | 120 | 197 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.235 | FAIL |
| `min_oos_sortino` | 1.0 | 0.094 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4242 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 39.92 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.82 | PASS |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 34 | 0.277 | 1.89 |
| 2 | 2020-08-17 -> 2021-08-17 | 22 | 0.65 | 16.89 |
| 3 | 2021-08-17 -> 2022-08-17 | 24 | 1.486 | 48.14 |
| 4 | 2022-08-17 -> 2023-08-17 | 39 | -0.167 | -5.21 |
| 5 | 2023-08-17 -> 2024-08-17 | 32 | -0.097 | -3.66 |
| 6 | 2024-08-17 -> 2025-08-17 | 46 | -1.686 | -27.57 |


## WIDE068 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=300, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 351, min trades/window: 52
- OOS Sharpe: -0.409 (buy&hold: 0.956, delta: -1.366)
- OOS Sortino: -0.147
- OOS win rate: 0.392 (176 discrete trades)
- OOS max drawdown: 55.75%
- OOS total return: -42.13% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 2.75 (worst trade -6.632%, avg losing trade -2.416%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 52 | PASS |
| `min_oos_trades_total` | 120 | 351 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.409 | FAIL |
| `min_oos_sortino` | 1.0 | -0.147 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.392 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 55.75 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.75 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 58 | 0.337 | 5.81 |
| 2 | 2020-08-17 -> 2021-08-17 | 52 | -0.296 | -8.52 |
| 3 | 2021-08-17 -> 2022-08-17 | 56 | -0.182 | -4.36 |
| 4 | 2022-08-17 -> 2023-08-17 | 57 | -1.471 | -17.13 |
| 5 | 2023-08-17 -> 2024-08-17 | 62 | -0.695 | -10.36 |
| 6 | 2024-08-17 -> 2025-08-17 | 66 | -1.306 | -15.85 |


## WIDE069 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=300, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 80, min trades/window: 8
- OOS Sharpe: -0.57 (buy&hold: 0.956, delta: -1.527)
- OOS Sortino: -0.111
- OOS win rate: 0.3 (40 discrete trades)
- OOS max drawdown: 62.5%
- OOS total return: -57.15% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 5.09 (worst trade -25.837%, avg losing trade -5.08%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 8 | FAIL |
| `min_oos_trades_total` | 120 | 80 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.57 | FAIL |
| `min_oos_sortino` | 1.0 | -0.111 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 62.5 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.09 | FAIL |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 16 | -0.915 | -33.42 |
| 2 | 2020-08-17 -> 2021-08-17 | 8 | -0.72 | -14.91 |
| 3 | 2021-08-17 -> 2022-08-17 | 12 | 0.786 | 15.98 |
| 4 | 2022-08-17 -> 2023-08-17 | 12 | -0.664 | -5.73 |
| 5 | 2023-08-17 -> 2024-08-17 | 20 | -1.047 | -15.8 |
| 6 | 2024-08-17 -> 2025-08-17 | 12 | -2.028 | -17.83 |


## WIDE070 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=300, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 205, min trades/window: 26
- OOS Sharpe: -0.425 (buy&hold: 0.956, delta: -1.381)
- OOS Sortino: -0.135
- OOS win rate: 0.3786 (103 discrete trades)
- OOS max drawdown: 43.23%
- OOS total return: -37.75% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.14 (worst trade -9.499%, avg losing trade -3.024%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 26 | PASS |
| `min_oos_trades_total` | 120 | 205 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.425 | FAIL |
| `min_oos_sortino` | 1.0 | -0.135 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3786 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 43.23 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.14 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 30 | -0.617 | -10.7 |
| 2 | 2020-08-17 -> 2021-08-17 | 32 | -1.039 | -24.04 |
| 3 | 2021-08-17 -> 2022-08-17 | 26 | 1.278 | 17.99 |
| 4 | 2022-08-17 -> 2023-08-17 | 35 | -1.697 | -17.17 |
| 5 | 2023-08-17 -> 2024-08-17 | 38 | 0.25 | 2.47 |
| 6 | 2024-08-17 -> 2025-08-17 | 44 | -0.596 | -8.36 |


## WIDE071 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=20, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1931, min trades/window: 256
- OOS Sharpe: -1.044 (buy&hold: 0.956, delta: -2.0)
- OOS Sortino: -0.871
- OOS win rate: 0.397 (1000 discrete trades)
- OOS max drawdown: 98.22%
- OOS total return: -95.39% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.7 (worst trade -9.169%, avg losing trade -1.95%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 256 | PASS |
| `min_oos_trades_total` | 120 | 1931 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.044 | FAIL |
| `min_oos_sortino` | 1.0 | -0.871 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.397 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 98.22 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.7 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 256 | 0.773 | 30.44 |
| 2 | 2020-08-17 -> 2021-08-17 | 311 | -2.69 | -77.94 |
| 3 | 2021-08-17 -> 2022-08-17 | 316 | -0.298 | -20.93 |
| 4 | 2022-08-17 -> 2023-08-17 | 329 | -1.182 | -34.61 |
| 5 | 2023-08-17 -> 2024-08-17 | 324 | -0.704 | -23.75 |
| 6 | 2024-08-17 -> 2025-08-17 | 395 | -2.823 | -59.4 |


## WIDE072 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=20, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 213, min trades/window: 22
- OOS Sharpe: 0.109 (buy&hold: 0.956, delta: -0.847)
- OOS Sortino: 0.045
- OOS win rate: 0.4112 (107 discrete trades)
- OOS max drawdown: 50.99%
- OOS total return: -3.91% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.39 (worst trade -12.074%, avg losing trade -3.56%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 22 | PASS |
| `min_oos_trades_total` | 120 | 213 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.109 | FAIL |
| `min_oos_sortino` | 1.0 | 0.045 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4112 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 50.99 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.39 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 32 | 0.47 | 11.39 |
| 2 | 2020-08-17 -> 2021-08-17 | 22 | -0.444 | -16.42 |
| 3 | 2021-08-17 -> 2022-08-17 | 28 | 1.47 | 44.05 |
| 4 | 2022-08-17 -> 2023-08-17 | 49 | -0.603 | -12.19 |
| 5 | 2023-08-17 -> 2024-08-17 | 48 | -0.1 | -3.94 |
| 6 | 2024-08-17 -> 2025-08-17 | 34 | -0.821 | -15.05 |


## WIDE073 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=20, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 664, min trades/window: 94
- OOS Sharpe: -0.387 (buy&hold: 0.956, delta: -1.343)
- OOS Sortino: -0.202
- OOS win rate: 0.3994 (333 discrete trades)
- OOS max drawdown: 66.9%
- OOS total return: -48.38% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 4.29 (worst trade -8.93%, avg losing trade -2.081%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 94 | PASS |
| `min_oos_trades_total` | 120 | 664 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.387 | FAIL |
| `min_oos_sortino` | 1.0 | -0.202 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3994 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 66.9 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.29 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 94 | 0.072 | -2.23 |
| 2 | 2020-08-17 -> 2021-08-17 | 102 | -0.359 | -12.05 |
| 3 | 2021-08-17 -> 2022-08-17 | 111 | 0.488 | 9.18 |
| 4 | 2022-08-17 -> 2023-08-17 | 118 | -1.092 | -17.27 |
| 5 | 2023-08-17 -> 2024-08-17 | 112 | 0.352 | 4.6 |
| 6 | 2024-08-17 -> 2025-08-17 | 127 | -2.853 | -36.46 |


## WIDE074 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=20, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 54, min trades/window: 4
- OOS Sharpe: -0.099 (buy&hold: 0.956, delta: -1.056)
- OOS Sortino: -0.023
- OOS win rate: 0.4074 (27 discrete trades)
- OOS max drawdown: 38.47%
- OOS total return: -16.23% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 2.48 (worst trade -11.028%, avg losing trade -4.453%)
- Max consecutive losing trades: 4

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 4 | FAIL |
| `min_oos_trades_total` | 120 | 54 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.099 | FAIL |
| `min_oos_sortino` | 1.0 | -0.023 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4074 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 38.47 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.48 | PASS |
| `max_consecutive_losing_trades` | 11 | 4 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 12 | 0.674 | 15.26 |
| 2 | 2020-08-17 -> 2021-08-17 | 4 | -0.809 | -12.84 |
| 3 | 2021-08-17 -> 2022-08-17 | 12 | -0.582 | -13.37 |
| 4 | 2022-08-17 -> 2023-08-17 | 8 | 1.781 | 15.7 |
| 5 | 2023-08-17 -> 2024-08-17 | 14 | -1.192 | -15.48 |
| 6 | 2024-08-17 -> 2025-08-17 | 4 | -0.262 | -1.57 |


## WIDE075 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=20, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 269, min trades/window: 36
- OOS Sharpe: -0.04 (buy&hold: 0.956, delta: -0.997)
- OOS Sortino: -0.016
- OOS win rate: 0.4222 (135 discrete trades)
- OOS max drawdown: 57.3%
- OOS total return: -13.74% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.4 (worst trade -9.499%, avg losing trade -2.796%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 36 | PASS |
| `min_oos_trades_total` | 120 | 269 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.04 | FAIL |
| `min_oos_sortino` | 1.0 | -0.016 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4222 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 57.3 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.4 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 38 | -1.563 | -28.86 |
| 2 | 2020-08-17 -> 2021-08-17 | 44 | -1.389 | -32.1 |
| 3 | 2021-08-17 -> 2022-08-17 | 36 | 3.11 | 73.73 |
| 4 | 2022-08-17 -> 2023-08-17 | 53 | 1.061 | 15.98 |
| 5 | 2023-08-17 -> 2024-08-17 | 46 | 0.814 | 11.61 |
| 6 | 2024-08-17 -> 2025-08-17 | 52 | -1.513 | -20.59 |


## WIDE076 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=34, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1571, min trades/window: 229
- OOS Sharpe: -0.68 (buy&hold: 0.956, delta: -1.636)
- OOS Sortino: -0.495
- OOS win rate: 0.4154 (792 discrete trades)
- OOS max drawdown: 93.9%
- OOS total return: -85.99% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.64 (worst trade -9.169%, avg losing trade -1.975%)
- Max consecutive losing trades: 14

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 229 | PASS |
| `min_oos_trades_total` | 120 | 1571 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.68 | FAIL |
| `min_oos_sortino` | 1.0 | -0.495 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4154 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 93.9 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.64 | PASS |
| `max_consecutive_losing_trades` | 11 | 14 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 229 | 0.713 | 26.08 |
| 2 | 2020-08-17 -> 2021-08-17 | 242 | -2.098 | -66.36 |
| 3 | 2021-08-17 -> 2022-08-17 | 270 | 0.129 | -3.09 |
| 4 | 2022-08-17 -> 2023-08-17 | 264 | -0.776 | -22.51 |
| 5 | 2023-08-17 -> 2024-08-17 | 256 | -0.702 | -20.94 |
| 6 | 2024-08-17 -> 2025-08-17 | 310 | -2.074 | -44.38 |


## WIDE077 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=34, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 187, min trades/window: 20
- OOS Sharpe: 0.233 (buy&hold: 0.956, delta: -0.723)
- OOS Sortino: 0.087
- OOS win rate: 0.4255 (94 discrete trades)
- OOS max drawdown: 50.99%
- OOS total return: 17.51% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.42 (worst trade -12.074%, avg losing trade -3.528%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 20 | PASS |
| `min_oos_trades_total` | 120 | 187 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.233 | FAIL |
| `min_oos_sortino` | 1.0 | 0.087 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4255 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 50.99 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.42 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 30 | 0.472 | 11.49 |
| 2 | 2020-08-17 -> 2021-08-17 | 20 | -0.272 | -11.94 |
| 3 | 2021-08-17 -> 2022-08-17 | 24 | 1.797 | 56.7 |
| 4 | 2022-08-17 -> 2023-08-17 | 45 | -0.212 | -5.31 |
| 5 | 2023-08-17 -> 2024-08-17 | 42 | -0.166 | -3.97 |
| 6 | 2024-08-17 -> 2025-08-17 | 26 | -1.128 | -16.0 |


## WIDE078 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=34, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 604, min trades/window: 90
- OOS Sharpe: -0.322 (buy&hold: 0.956, delta: -1.279)
- OOS Sortino: -0.163
- OOS win rate: 0.396 (303 discrete trades)
- OOS max drawdown: 63.94%
- OOS total return: -42.38% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.74 (worst trade -7.456%, avg losing trade -1.993%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 90 | PASS |
| `min_oos_trades_total` | 120 | 604 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.322 | FAIL |
| `min_oos_sortino` | 1.0 | -0.163 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.396 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 63.94 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.74 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 90 | 0.446 | 9.47 |
| 2 | 2020-08-17 -> 2021-08-17 | 92 | -0.131 | -5.87 |
| 3 | 2021-08-17 -> 2022-08-17 | 97 | 0.173 | 1.28 |
| 4 | 2022-08-17 -> 2023-08-17 | 106 | -1.199 | -18.34 |
| 5 | 2023-08-17 -> 2024-08-17 | 104 | 0.44 | 6.04 |
| 6 | 2024-08-17 -> 2025-08-17 | 115 | -3.114 | -36.24 |


## WIDE079 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=34, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 52, min trades/window: 4
- OOS Sharpe: -0.097 (buy&hold: 0.956, delta: -1.054)
- OOS Sortino: -0.022
- OOS win rate: 0.4231 (26 discrete trades)
- OOS max drawdown: 38.47%
- OOS total return: -15.99% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 2.33 (worst trade -11.028%, avg losing trade -4.743%)
- Max consecutive losing trades: 4

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 4 | FAIL |
| `min_oos_trades_total` | 120 | 52 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.097 | FAIL |
| `min_oos_sortino` | 1.0 | -0.022 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4231 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 38.47 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.33 | PASS |
| `max_consecutive_losing_trades` | 11 | 4 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 12 | 0.674 | 15.26 |
| 2 | 2020-08-17 -> 2021-08-17 | 4 | -0.809 | -12.84 |
| 3 | 2021-08-17 -> 2022-08-17 | 12 | -0.582 | -13.37 |
| 4 | 2022-08-17 -> 2023-08-17 | 8 | 1.781 | 15.7 |
| 5 | 2023-08-17 -> 2024-08-17 | 12 | -1.198 | -15.24 |
| 6 | 2024-08-17 -> 2025-08-17 | 4 | -0.262 | -1.57 |


## WIDE080 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=34, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 249, min trades/window: 32
- OOS Sharpe: 0.253 (buy&hold: 0.956, delta: -0.703)
- OOS Sortino: 0.109
- OOS win rate: 0.432 (125 discrete trades)
- OOS max drawdown: 39.98%
- OOS total return: 20.24% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.51 (worst trade -9.499%, avg losing trade -2.706%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 32 | PASS |
| `min_oos_trades_total` | 120 | 249 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.253 | FAIL |
| `min_oos_sortino` | 1.0 | 0.109 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.432 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 39.98 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.51 | PASS |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 36 | -0.319 | -11.34 |
| 2 | 2020-08-17 -> 2021-08-17 | 38 | -0.935 | -23.42 |
| 3 | 2021-08-17 -> 2022-08-17 | 32 | 3.304 | 75.03 |
| 4 | 2022-08-17 -> 2023-08-17 | 49 | 1.441 | 22.72 |
| 5 | 2023-08-17 -> 2024-08-17 | 44 | 1.021 | 14.91 |
| 6 | 2024-08-17 -> 2025-08-17 | 50 | -2.277 | -28.24 |


## WIDE081 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=55, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1371, min trades/window: 202
- OOS Sharpe: -0.546 (buy&hold: 0.956, delta: -1.502)
- OOS Sortino: -0.368
- OOS win rate: 0.4105 (687 discrete trades)
- OOS max drawdown: 90.1%
- OOS total return: -78.28% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.04 (worst trade -7.784%, avg losing trade -1.925%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 202 | PASS |
| `min_oos_trades_total` | 120 | 1371 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.546 | FAIL |
| `min_oos_sortino` | 1.0 | -0.368 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4105 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 90.1 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.04 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 202 | 0.798 | 30.9 |
| 2 | 2020-08-17 -> 2021-08-17 | 202 | -1.73 | -55.99 |
| 3 | 2021-08-17 -> 2022-08-17 | 234 | -0.041 | -8.16 |
| 4 | 2022-08-17 -> 2023-08-17 | 225 | -0.576 | -17.0 |
| 5 | 2023-08-17 -> 2024-08-17 | 226 | -0.384 | -12.46 |
| 6 | 2024-08-17 -> 2025-08-17 | 282 | -2.142 | -43.49 |


## WIDE082 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=55, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 175, min trades/window: 20
- OOS Sharpe: 0.213 (buy&hold: 0.956, delta: -0.743)
- OOS Sortino: 0.076
- OOS win rate: 0.4205 (88 discrete trades)
- OOS max drawdown: 48.57%
- OOS total return: 14.04% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.44 (worst trade -12.074%, avg losing trade -3.51%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 20 | PASS |
| `min_oos_trades_total` | 120 | 175 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.213 | FAIL |
| `min_oos_sortino` | 1.0 | 0.076 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4205 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 48.57 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.44 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 28 | 0.33 | 5.46 |
| 2 | 2020-08-17 -> 2021-08-17 | 20 | -0.272 | -11.94 |
| 3 | 2021-08-17 -> 2022-08-17 | 20 | 1.869 | 58.74 |
| 4 | 2022-08-17 -> 2023-08-17 | 41 | -0.339 | -7.36 |
| 5 | 2023-08-17 -> 2024-08-17 | 40 | 0.043 | -0.58 |
| 6 | 2024-08-17 -> 2025-08-17 | 26 | -1.128 | -16.0 |


## WIDE083 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=55, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 583, min trades/window: 88
- OOS Sharpe: -0.483 (buy&hold: 0.956, delta: -1.439)
- OOS Sortino: -0.226
- OOS win rate: 0.3801 (292 discrete trades)
- OOS max drawdown: 64.9%
- OOS total return: -51.14% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.75 (worst trade -7.456%, avg losing trade -1.987%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 88 | PASS |
| `min_oos_trades_total` | 120 | 583 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.483 | FAIL |
| `min_oos_sortino` | 1.0 | -0.226 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3801 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 64.9 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.75 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 88 | 0.005 | -3.92 |
| 2 | 2020-08-17 -> 2021-08-17 | 88 | -0.555 | -14.91 |
| 3 | 2021-08-17 -> 2022-08-17 | 95 | 0.673 | 11.68 |
| 4 | 2022-08-17 -> 2023-08-17 | 100 | -1.45 | -21.12 |
| 5 | 2023-08-17 -> 2024-08-17 | 102 | 0.215 | 2.2 |
| 6 | 2024-08-17 -> 2025-08-17 | 110 | -2.844 | -33.61 |


## WIDE084 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=55, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 50, min trades/window: 4
- OOS Sharpe: -0.086 (buy&hold: 0.956, delta: -1.043)
- OOS Sortino: -0.019
- OOS win rate: 0.44 (25 discrete trades)
- OOS max drawdown: 37.73%
- OOS total return: -14.98% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 2.2 (worst trade -11.028%, avg losing trade -5.014%)
- Max consecutive losing trades: 4

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 4 | FAIL |
| `min_oos_trades_total` | 120 | 50 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.086 | FAIL |
| `min_oos_sortino` | 1.0 | -0.019 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.44 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 37.73 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.2 | PASS |
| `max_consecutive_losing_trades` | 11 | 4 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 10 | 0.728 | 16.66 |
| 2 | 2020-08-17 -> 2021-08-17 | 4 | -0.809 | -12.84 |
| 3 | 2021-08-17 -> 2022-08-17 | 12 | -0.582 | -13.37 |
| 4 | 2022-08-17 -> 2023-08-17 | 8 | 1.781 | 15.7 |
| 5 | 2023-08-17 -> 2024-08-17 | 12 | -1.198 | -15.24 |
| 6 | 2024-08-17 -> 2025-08-17 | 4 | -0.262 | -1.57 |


## WIDE085 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=55, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 247, min trades/window: 32
- OOS Sharpe: -0.075 (buy&hold: 0.956, delta: -1.032)
- OOS Sortino: -0.03
- OOS win rate: 0.3952 (124 discrete trades)
- OOS max drawdown: 39.04%
- OOS total return: -17.63% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.49 (worst trade -9.499%, avg losing trade -2.72%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 32 | PASS |
| `min_oos_trades_total` | 120 | 247 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.075 | FAIL |
| `min_oos_sortino` | 1.0 | -0.03 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3952 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 39.04 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.49 | PASS |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 36 | -0.267 | -9.96 |
| 2 | 2020-08-17 -> 2021-08-17 | 38 | -0.935 | -23.42 |
| 3 | 2021-08-17 -> 2022-08-17 | 32 | 2.518 | 49.45 |
| 4 | 2022-08-17 -> 2023-08-17 | 47 | -0.139 | -2.48 |
| 5 | 2023-08-17 -> 2024-08-17 | 44 | 1.051 | 15.25 |
| 6 | 2024-08-17 -> 2025-08-17 | 50 | -2.276 | -28.88 |


## WIDE086 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=89, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1097, min trades/window: 164
- OOS Sharpe: -0.124 (buy&hold: 0.956, delta: -1.08)
- OOS Sortino: -0.075
- OOS win rate: 0.4189 (549 discrete trades)
- OOS max drawdown: 73.86%
- OOS total return: -44.03% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 4.01 (worst trade -7.784%, avg losing trade -1.943%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 164 | PASS |
| `min_oos_trades_total` | 120 | 1097 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.124 | FAIL |
| `min_oos_sortino` | 1.0 | -0.075 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4189 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 73.86 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.01 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 170 | 0.882 | 35.48 |
| 2 | 2020-08-17 -> 2021-08-17 | 164 | -1.475 | -48.5 |
| 3 | 2021-08-17 -> 2022-08-17 | 184 | 0.459 | 10.38 |
| 4 | 2022-08-17 -> 2023-08-17 | 175 | 0.059 | -1.67 |
| 5 | 2023-08-17 -> 2024-08-17 | 186 | -0.04 | -3.98 |
| 6 | 2024-08-17 -> 2025-08-17 | 218 | -1.026 | -23.04 |


## WIDE087 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=89, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 167, min trades/window: 20
- OOS Sharpe: 0.296 (buy&hold: 0.956, delta: -0.66)
- OOS Sortino: 0.104
- OOS win rate: 0.4286 (84 discrete trades)
- OOS max drawdown: 48.57%
- OOS total return: 29.4% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.55 (worst trade -12.074%, avg losing trade -3.405%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 20 | PASS |
| `min_oos_trades_total` | 120 | 167 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.296 | FAIL |
| `min_oos_sortino` | 1.0 | 0.104 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4286 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 48.57 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.55 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 28 | 0.33 | 5.46 |
| 2 | 2020-08-17 -> 2021-08-17 | 20 | -0.272 | -11.94 |
| 3 | 2021-08-17 -> 2022-08-17 | 20 | 1.869 | 58.7 |
| 4 | 2022-08-17 -> 2023-08-17 | 41 | -0.366 | -7.56 |
| 5 | 2023-08-17 -> 2024-08-17 | 36 | 0.322 | 3.91 |
| 6 | 2024-08-17 -> 2025-08-17 | 22 | -0.58 | -8.6 |


## WIDE088 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=89, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 538, min trades/window: 80
- OOS Sharpe: -0.428 (buy&hold: 0.956, delta: -1.385)
- OOS Sortino: -0.184
- OOS win rate: 0.3866 (269 discrete trades)
- OOS max drawdown: 60.49%
- OOS total return: -47.55% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.67 (worst trade -7.456%, avg losing trade -2.031%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 80 | PASS |
| `min_oos_trades_total` | 120 | 538 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.428 | FAIL |
| `min_oos_sortino` | 1.0 | -0.184 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3866 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 60.49 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.67 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 82 | 0.128 | -0.33 |
| 2 | 2020-08-17 -> 2021-08-17 | 80 | -0.842 | -21.45 |
| 3 | 2021-08-17 -> 2022-08-17 | 82 | 0.707 | 12.08 |
| 4 | 2022-08-17 -> 2023-08-17 | 94 | -0.85 | -13.59 |
| 5 | 2023-08-17 -> 2024-08-17 | 98 | 0.728 | 10.66 |
| 6 | 2024-08-17 -> 2025-08-17 | 102 | -3.518 | -37.49 |


## WIDE089 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=89, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 48, min trades/window: 4
- OOS Sharpe: -0.002 (buy&hold: 0.956, delta: -0.959)
- OOS Sortino: -0.001
- OOS win rate: 0.4583 (24 discrete trades)
- OOS max drawdown: 37.73%
- OOS total return: -7.62% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 2.31 (worst trade -11.028%, avg losing trade -4.779%)
- Max consecutive losing trades: 4

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 4 | FAIL |
| `min_oos_trades_total` | 120 | 48 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.002 | FAIL |
| `min_oos_sortino` | 1.0 | -0.001 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4583 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 37.73 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.31 | PASS |
| `max_consecutive_losing_trades` | 11 | 4 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 10 | 0.728 | 16.66 |
| 2 | 2020-08-17 -> 2021-08-17 | 4 | -0.809 | -12.84 |
| 3 | 2021-08-17 -> 2022-08-17 | 12 | -0.582 | -13.37 |
| 4 | 2022-08-17 -> 2023-08-17 | 8 | 1.781 | 15.7 |
| 5 | 2023-08-17 -> 2024-08-17 | 10 | -0.607 | -7.9 |
| 6 | 2024-08-17 -> 2025-08-17 | 4 | -0.262 | -1.57 |


## WIDE090 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=89, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 239, min trades/window: 28
- OOS Sharpe: -0.005 (buy&hold: 0.956, delta: -0.962)
- OOS Sortino: -0.002
- OOS win rate: 0.4083 (120 discrete trades)
- OOS max drawdown: 41.04%
- OOS total return: -10.92% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.41 (worst trade -9.499%, avg losing trade -2.789%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 28 | PASS |
| `min_oos_trades_total` | 120 | 239 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.005 | FAIL |
| `min_oos_sortino` | 1.0 | -0.002 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4083 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 41.04 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.41 | PASS |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 36 | -0.267 | -9.96 |
| 2 | 2020-08-17 -> 2021-08-17 | 38 | -1.017 | -25.93 |
| 3 | 2021-08-17 -> 2022-08-17 | 28 | 3.004 | 59.67 |
| 4 | 2022-08-17 -> 2023-08-17 | 45 | 0.513 | 5.68 |
| 5 | 2023-08-17 -> 2024-08-17 | 44 | 0.656 | 9.1 |
| 6 | 2024-08-17 -> 2025-08-17 | 48 | -2.174 | -27.45 |


## WIDE091 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=144, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 837, min trades/window: 120
- OOS Sharpe: 0.081 (buy&hold: 0.956, delta: -0.876)
- OOS Sortino: 0.042
- OOS win rate: 0.4344 (419 discrete trades)
- OOS max drawdown: 61.71%
- OOS total return: -12.4% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.69 (worst trade -7.261%, avg losing trade -1.967%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 120 | PASS |
| `min_oos_trades_total` | 120 | 837 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.081 | FAIL |
| `min_oos_sortino` | 1.0 | 0.042 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4344 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 61.71 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.69 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 130 | 0.924 | 36.76 |
| 2 | 2020-08-17 -> 2021-08-17 | 120 | -0.719 | -26.68 |
| 3 | 2021-08-17 -> 2022-08-17 | 144 | 0.611 | 15.57 |
| 4 | 2022-08-17 -> 2023-08-17 | 139 | -0.663 | -16.1 |
| 5 | 2023-08-17 -> 2024-08-17 | 140 | 0.385 | 6.48 |
| 6 | 2024-08-17 -> 2025-08-17 | 164 | -0.728 | -15.4 |


## WIDE092 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=144, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 149, min trades/window: 18
- OOS Sharpe: 0.362 (buy&hold: 0.956, delta: -0.594)
- OOS Sortino: 0.122
- OOS win rate: 0.44 (75 discrete trades)
- OOS max drawdown: 42.3%
- OOS total return: 42.22% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.7 (worst trade -12.074%, avg losing trade -3.265%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 18 | FAIL |
| `min_oos_trades_total` | 120 | 149 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.362 | FAIL |
| `min_oos_sortino` | 1.0 | 0.122 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.44 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 42.3 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.7 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 24 | 0.371 | 7.15 |
| 2 | 2020-08-17 -> 2021-08-17 | 18 | -0.132 | -7.08 |
| 3 | 2021-08-17 -> 2022-08-17 | 18 | 1.7 | 53.93 |
| 4 | 2022-08-17 -> 2023-08-17 | 39 | -0.297 | -6.44 |
| 5 | 2023-08-17 -> 2024-08-17 | 30 | 0.472 | 5.94 |
| 6 | 2024-08-17 -> 2025-08-17 | 20 | -0.42 | -6.37 |


## WIDE093 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=144, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 451, min trades/window: 64
- OOS Sharpe: -0.192 (buy&hold: 0.956, delta: -1.148)
- OOS Sortino: -0.074
- OOS win rate: 0.4027 (226 discrete trades)
- OOS max drawdown: 54.36%
- OOS total return: -29.34% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 3.44 (worst trade -7.137%, avg losing trade -2.075%)
- Max consecutive losing trades: 13

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 64 | PASS |
| `min_oos_trades_total` | 120 | 451 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.192 | FAIL |
| `min_oos_sortino` | 1.0 | -0.074 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4027 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 54.36 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.44 | PASS |
| `max_consecutive_losing_trades` | 11 | 13 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 72 | 0.127 | -0.04 |
| 2 | 2020-08-17 -> 2021-08-17 | 66 | 0.435 | 8.19 |
| 3 | 2021-08-17 -> 2022-08-17 | 64 | 0.466 | 7.67 |
| 4 | 2022-08-17 -> 2023-08-17 | 83 | -1.648 | -22.83 |
| 5 | 2023-08-17 -> 2024-08-17 | 84 | 0.836 | 11.96 |
| 6 | 2024-08-17 -> 2025-08-17 | 82 | -2.892 | -29.77 |


## WIDE094 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=144, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 48, min trades/window: 4
- OOS Sharpe: -0.002 (buy&hold: 0.956, delta: -0.959)
- OOS Sortino: -0.001
- OOS win rate: 0.4583 (24 discrete trades)
- OOS max drawdown: 37.73%
- OOS total return: -7.62% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 2.31 (worst trade -11.028%, avg losing trade -4.779%)
- Max consecutive losing trades: 4

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 4 | FAIL |
| `min_oos_trades_total` | 120 | 48 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.002 | FAIL |
| `min_oos_sortino` | 1.0 | -0.001 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4583 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 37.73 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.31 | PASS |
| `max_consecutive_losing_trades` | 11 | 4 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 10 | 0.728 | 16.66 |
| 2 | 2020-08-17 -> 2021-08-17 | 4 | -0.809 | -12.84 |
| 3 | 2021-08-17 -> 2022-08-17 | 12 | -0.582 | -13.37 |
| 4 | 2022-08-17 -> 2023-08-17 | 8 | 1.781 | 15.7 |
| 5 | 2023-08-17 -> 2024-08-17 | 10 | -0.607 | -7.9 |
| 6 | 2024-08-17 -> 2025-08-17 | 4 | -0.262 | -1.57 |


## WIDE095 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=144, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 223, min trades/window: 26
- OOS Sharpe: -0.043 (buy&hold: 0.956, delta: -0.999)
- OOS Sortino: -0.016
- OOS win rate: 0.3929 (112 discrete trades)
- OOS max drawdown: 34.28%
- OOS total return: -14.44% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.46 (worst trade -9.499%, avg losing trade -2.747%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 26 | PASS |
| `min_oos_trades_total` | 120 | 223 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.043 | FAIL |
| `min_oos_sortino` | 1.0 | -0.016 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3929 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 34.28 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.46 | PASS |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 30 | -0.054 | -3.9 |
| 2 | 2020-08-17 -> 2021-08-17 | 34 | -0.731 | -19.82 |
| 3 | 2021-08-17 -> 2022-08-17 | 26 | 1.96 | 39.82 |
| 4 | 2022-08-17 -> 2023-08-17 | 41 | 0.59 | 7.46 |
| 5 | 2023-08-17 -> 2024-08-17 | 44 | 0.656 | 9.22 |
| 6 | 2024-08-17 -> 2025-08-17 | 48 | -2.688 | -32.33 |


## WIDE096 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=200, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 709, min trades/window: 110
- OOS Sharpe: 0.059 (buy&hold: 0.956, delta: -0.897)
- OOS Sortino: 0.028
- OOS win rate: 0.4254 (355 discrete trades)
- OOS max drawdown: 68.37%
- OOS total return: -13.75% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.45 (worst trade -7.261%, avg losing trade -2.106%)
- Max consecutive losing trades: 12

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 110 | PASS |
| `min_oos_trades_total` | 120 | 709 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.059 | FAIL |
| `min_oos_sortino` | 1.0 | 0.028 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4254 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 68.37 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.45 | PASS |
| `max_consecutive_losing_trades` | 11 | 12 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 118 | 0.71 | 24.17 |
| 2 | 2020-08-17 -> 2021-08-17 | 114 | -1.502 | -40.05 |
| 3 | 2021-08-17 -> 2022-08-17 | 122 | 0.703 | 18.27 |
| 4 | 2022-08-17 -> 2023-08-17 | 115 | -0.121 | -4.51 |
| 5 | 2023-08-17 -> 2024-08-17 | 110 | 0.789 | 16.29 |
| 6 | 2024-08-17 -> 2025-08-17 | 130 | -0.578 | -11.77 |


## WIDE097 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=200, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 133, min trades/window: 16
- OOS Sharpe: 0.41 (buy&hold: 0.956, delta: -0.546)
- OOS Sortino: 0.129
- OOS win rate: 0.4478 (67 discrete trades)
- OOS max drawdown: 37.01%
- OOS total return: 51.06% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 83%
- Worst/avg loss ratio: 3.6 (worst trade -12.074%, avg losing trade -3.35%)
- Max consecutive losing trades: 5

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 16 | FAIL |
| `min_oos_trades_total` | 120 | 133 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.833 | PASS |
| `min_oos_sharpe` | 1.0 | 0.41 | FAIL |
| `min_oos_sortino` | 1.0 | 0.129 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4478 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 37.01 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.6 | PASS |
| `max_consecutive_losing_trades` | 11 | 5 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 24 | 0.371 | 7.15 |
| 2 | 2020-08-17 -> 2021-08-17 | 16 | 0.248 | 3.12 |
| 3 | 2021-08-17 -> 2022-08-17 | 16 | 1.415 | 39.6 |
| 4 | 2022-08-17 -> 2023-08-17 | 33 | 0.032 | -0.92 |
| 5 | 2023-08-17 -> 2024-08-17 | 26 | 0.604 | 7.75 |
| 6 | 2024-08-17 -> 2025-08-17 | 18 | -0.683 | -8.26 |


## WIDE098 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=200, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 405, min trades/window: 58
- OOS Sharpe: -0.217 (buy&hold: 0.956, delta: -1.173)
- OOS Sortino: -0.08
- OOS win rate: 0.399 (203 discrete trades)
- OOS max drawdown: 50.21%
- OOS total return: -28.93% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.17 (worst trade -6.581%, avg losing trade -2.079%)
- Max consecutive losing trades: 14

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 58 | PASS |
| `min_oos_trades_total` | 120 | 405 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.217 | FAIL |
| `min_oos_sortino` | 1.0 | -0.08 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.399 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 50.21 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.17 | PASS |
| `max_consecutive_losing_trades` | 11 | 14 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 68 | 0.137 | 0.27 |
| 2 | 2020-08-17 -> 2021-08-17 | 58 | -0.208 | -7.12 |
| 3 | 2021-08-17 -> 2022-08-17 | 58 | 0.402 | 5.57 |
| 4 | 2022-08-17 -> 2023-08-17 | 77 | -1.0 | -13.29 |
| 5 | 2023-08-17 -> 2024-08-17 | 70 | 0.969 | 13.43 |
| 6 | 2024-08-17 -> 2025-08-17 | 74 | -2.475 | -26.51 |


## WIDE099 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=200, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 44, min trades/window: 2
- OOS Sharpe: 0.096 (buy&hold: 0.956, delta: -0.86)
- OOS Sortino: 0.021
- OOS win rate: 0.4545 (22 discrete trades)
- OOS max drawdown: 31.18%
- OOS total return: 2.09% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 2.08 (worst trade -8.837%, avg losing trade -4.259%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 2 | FAIL |
| `min_oos_trades_total` | 120 | 44 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.096 | FAIL |
| `min_oos_sortino` | 1.0 | 0.021 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4545 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 31.18 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.08 | PASS |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 10 | 0.728 | 16.66 |
| 2 | 2020-08-17 -> 2021-08-17 | 2 | -0.162 | -1.7 |
| 3 | 2021-08-17 -> 2022-08-17 | 10 | -0.718 | -15.12 |
| 4 | 2022-08-17 -> 2023-08-17 | 8 | 1.781 | 15.7 |
| 5 | 2023-08-17 -> 2024-08-17 | 10 | -0.607 | -7.9 |
| 6 | 2024-08-17 -> 2025-08-17 | 4 | -0.262 | -1.57 |


## WIDE100 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=200, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 197, min trades/window: 24
- OOS Sharpe: 0.117 (buy&hold: 0.956, delta: -0.84)
- OOS Sortino: 0.043
- OOS win rate: 0.4141 (99 discrete trades)
- OOS max drawdown: 31.17%
- OOS total return: 3.28% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 3.42 (worst trade -9.499%, avg losing trade -2.781%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 24 | PASS |
| `min_oos_trades_total` | 120 | 197 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.117 | FAIL |
| `min_oos_sortino` | 1.0 | 0.043 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4141 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 31.17 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.42 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 26 | 0.049 | -1.45 |
| 2 | 2020-08-17 -> 2021-08-17 | 30 | -0.452 | -12.07 |
| 3 | 2021-08-17 -> 2022-08-17 | 24 | 2.573 | 44.9 |
| 4 | 2022-08-17 -> 2023-08-17 | 39 | 0.551 | 6.97 |
| 5 | 2023-08-17 -> 2024-08-17 | 34 | 0.48 | 5.52 |
| 6 | 2024-08-17 -> 2025-08-17 | 44 | -2.181 | -27.12 |


## WIDE101 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=300, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 583, min trades/window: 89
- OOS Sharpe: 0.031 (buy&hold: 0.956, delta: -0.925)
- OOS Sortino: 0.013
- OOS win rate: 0.4144 (292 discrete trades)
- OOS max drawdown: 62.04%
- OOS total return: -15.59% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.33 (worst trade -7.261%, avg losing trade -2.182%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 89 | PASS |
| `min_oos_trades_total` | 120 | 583 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.031 | FAIL |
| `min_oos_sortino` | 1.0 | 0.013 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4144 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 62.04 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.33 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 92 | 1.035 | 42.46 |
| 2 | 2020-08-17 -> 2021-08-17 | 96 | -1.441 | -35.16 |
| 3 | 2021-08-17 -> 2022-08-17 | 96 | 0.697 | 16.89 |
| 4 | 2022-08-17 -> 2023-08-17 | 89 | -0.285 | -6.9 |
| 5 | 2023-08-17 -> 2024-08-17 | 96 | -0.053 | -3.19 |
| 6 | 2024-08-17 -> 2025-08-17 | 114 | -0.74 | -13.26 |


## WIDE102 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=300, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 121, min trades/window: 14
- OOS Sharpe: 0.438 (buy&hold: 0.956, delta: -0.519)
- OOS Sortino: 0.132
- OOS win rate: 0.459 (61 discrete trades)
- OOS max drawdown: 37.01%
- OOS total return: 55.93% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 83%
- Worst/avg loss ratio: 3.66 (worst trade -12.074%, avg losing trade -3.302%)
- Max consecutive losing trades: 4

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 14 | FAIL |
| `min_oos_trades_total` | 120 | 121 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.833 | PASS |
| `min_oos_sharpe` | 1.0 | 0.438 | FAIL |
| `min_oos_sortino` | 1.0 | 0.132 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.459 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 37.01 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.66 | PASS |
| `max_consecutive_losing_trades` | 11 | 4 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 22 | 0.477 | 11.45 |
| 2 | 2020-08-17 -> 2021-08-17 | 14 | 0.521 | 9.9 |
| 3 | 2021-08-17 -> 2022-08-17 | 14 | 1.198 | 31.05 |
| 4 | 2022-08-17 -> 2023-08-17 | 31 | 0.022 | -1.04 |
| 5 | 2023-08-17 -> 2024-08-17 | 22 | 0.588 | 6.99 |
| 6 | 2024-08-17 -> 2025-08-17 | 18 | -0.683 | -8.26 |


## WIDE103 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=300, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 331, min trades/window: 48
- OOS Sharpe: -0.327 (buy&hold: 0.956, delta: -1.284)
- OOS Sortino: -0.115
- OOS win rate: 0.3976 (166 discrete trades)
- OOS max drawdown: 49.3%
- OOS total return: -33.96% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 2.97 (worst trade -6.581%, avg losing trade -2.216%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 48 | PASS |
| `min_oos_trades_total` | 120 | 331 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.327 | FAIL |
| `min_oos_sortino` | 1.0 | -0.115 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3976 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 49.3 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.97 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 52 | 0.405 | 7.73 |
| 2 | 2020-08-17 -> 2021-08-17 | 48 | -1.006 | -18.57 |
| 3 | 2021-08-17 -> 2022-08-17 | 48 | 0.654 | 8.74 |
| 4 | 2022-08-17 -> 2023-08-17 | 57 | -0.868 | -9.96 |
| 5 | 2023-08-17 -> 2024-08-17 | 58 | -0.465 | -6.69 |
| 6 | 2024-08-17 -> 2025-08-17 | 68 | -1.614 | -17.59 |


## WIDE104 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=300, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 40, min trades/window: 2
- OOS Sharpe: 0.107 (buy&hold: 0.956, delta: -0.85)
- OOS Sortino: 0.022
- OOS win rate: 0.45 (20 discrete trades)
- OOS max drawdown: 31.18%
- OOS total return: 3.09% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 1.99 (worst trade -8.837%, avg losing trade -4.447%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 2 | FAIL |
| `min_oos_trades_total` | 120 | 40 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.107 | FAIL |
| `min_oos_sortino` | 1.0 | 0.022 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.45 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 31.18 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 1.99 | PASS |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 10 | 0.728 | 16.66 |
| 2 | 2020-08-17 -> 2021-08-17 | 2 | -0.162 | -1.7 |
| 3 | 2021-08-17 -> 2022-08-17 | 10 | -0.718 | -15.12 |
| 4 | 2022-08-17 -> 2023-08-17 | 8 | 1.781 | 15.7 |
| 5 | 2023-08-17 -> 2024-08-17 | 6 | -0.574 | -7.01 |
| 6 | 2024-08-17 -> 2025-08-17 | 4 | -0.262 | -1.57 |


## WIDE105 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=300, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 175, min trades/window: 20
- OOS Sharpe: -0.187 (buy&hold: 0.956, delta: -1.144)
- OOS Sortino: -0.061
- OOS win rate: 0.3864 (88 discrete trades)
- OOS max drawdown: 40.45%
- OOS total return: -22.67% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.2 (worst trade -9.499%, avg losing trade -2.965%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 20 | PASS |
| `min_oos_trades_total` | 120 | 175 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.187 | FAIL |
| `min_oos_sortino` | 1.0 | -0.061 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3864 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 40.45 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.2 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 24 | 0.377 | 6.5 |
| 2 | 2020-08-17 -> 2021-08-17 | 24 | -0.863 | -16.85 |
| 3 | 2021-08-17 -> 2022-08-17 | 20 | 2.683 | 40.92 |
| 4 | 2022-08-17 -> 2023-08-17 | 31 | -1.075 | -11.16 |
| 5 | 2023-08-17 -> 2024-08-17 | 32 | -0.395 | -5.61 |
| 6 | 2024-08-17 -> 2025-08-17 | 44 | -2.232 | -26.1 |


## WIDE106 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=20, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1910, min trades/window: 257
- OOS Sharpe: -1.052 (buy&hold: 0.956, delta: -2.009)
- OOS Sortino: -0.853
- OOS win rate: 0.4084 (982 discrete trades)
- OOS max drawdown: 97.37%
- OOS total return: -94.8% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.69 (worst trade -9.169%, avg losing trade -1.954%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 257 | PASS |
| `min_oos_trades_total` | 120 | 1910 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.052 | FAIL |
| `min_oos_sortino` | 1.0 | -0.853 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4084 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 97.37 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.69 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 257 | 0.157 | -4.17 |
| 2 | 2020-08-17 -> 2021-08-17 | 296 | -2.467 | -73.54 |
| 3 | 2021-08-17 -> 2022-08-17 | 317 | -0.305 | -19.53 |
| 4 | 2022-08-17 -> 2023-08-17 | 321 | -0.832 | -25.07 |
| 5 | 2023-08-17 -> 2024-08-17 | 330 | -0.652 | -22.13 |
| 6 | 2024-08-17 -> 2025-08-17 | 389 | -2.634 | -56.35 |


## WIDE107 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=20, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 124, min trades/window: 14
- OOS Sharpe: -0.499 (buy&hold: 0.956, delta: -1.455)
- OOS Sortino: -0.134
- OOS win rate: 0.3226 (62 discrete trades)
- OOS max drawdown: 71.48%
- OOS total return: -54.61% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.0 (worst trade -12.074%, avg losing trade -4.031%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 14 | FAIL |
| `min_oos_trades_total` | 120 | 124 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.499 | FAIL |
| `min_oos_sortino` | 1.0 | -0.134 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3226 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 71.48 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.0 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 24 | -0.092 | -10.02 |
| 2 | 2020-08-17 -> 2021-08-17 | 16 | -2.832 | -41.63 |
| 3 | 2021-08-17 -> 2022-08-17 | 14 | 0.676 | 12.53 |
| 4 | 2022-08-17 -> 2023-08-17 | 22 | -0.779 | -12.46 |
| 5 | 2023-08-17 -> 2024-08-17 | 34 | 0.159 | 1.28 |
| 6 | 2024-08-17 -> 2025-08-17 | 14 | -1.186 | -13.38 |


## WIDE108 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=20, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 608, min trades/window: 88
- OOS Sharpe: -0.706 (buy&hold: 0.956, delta: -1.663)
- OOS Sortino: -0.327
- OOS win rate: 0.3738 (305 discrete trades)
- OOS max drawdown: 69.8%
- OOS total return: -64.15% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 3.73 (worst trade -7.784%, avg losing trade -2.085%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 88 | PASS |
| `min_oos_trades_total` | 120 | 608 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.706 | FAIL |
| `min_oos_sortino` | 1.0 | -0.327 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3738 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 69.8 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.73 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 88 | -0.309 | -11.7 |
| 2 | 2020-08-17 -> 2021-08-17 | 96 | -1.768 | -38.55 |
| 3 | 2021-08-17 -> 2022-08-17 | 97 | -0.415 | -10.41 |
| 4 | 2022-08-17 -> 2023-08-17 | 104 | -0.295 | -6.13 |
| 5 | 2023-08-17 -> 2024-08-17 | 106 | 0.042 | -0.66 |
| 6 | 2024-08-17 -> 2025-08-17 | 117 | -1.489 | -20.92 |


## WIDE109 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=20, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 30, min trades/window: 0
- OOS Sharpe: 0.289 (buy&hold: 0.956, delta: -0.667)
- OOS Sortino: 0.053
- OOS win rate: 0.4667 (15 discrete trades)
- OOS max drawdown: 18.73%
- OOS total return: 17.01% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 1.96 (worst trade -8.062%, avg losing trade -4.112%)
- Max consecutive losing trades: 3

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 0 | FAIL |
| `min_oos_trades_total` | 120 | 30 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.289 | FAIL |
| `min_oos_sortino` | 1.0 | 0.053 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4667 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 18.73 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 1.96 | PASS |
| `max_consecutive_losing_trades` | 11 | 3 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 8 | 0.973 | 20.86 |
| 2 | 2020-08-17 -> 2021-08-17 | 0 | 0.0 | 0.0 |
| 3 | 2021-08-17 -> 2022-08-17 | 4 | -0.526 | -5.12 |
| 4 | 2022-08-17 -> 2023-08-17 | 4 | 2.199 | 16.71 |
| 5 | 2023-08-17 -> 2024-08-17 | 12 | -1.726 | -17.13 |
| 6 | 2024-08-17 -> 2025-08-17 | 2 | 1.261 | 5.5 |


## WIDE110 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=20, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 209, min trades/window: 24
- OOS Sharpe: -0.346 (buy&hold: 0.956, delta: -1.303)
- OOS Sortino: -0.122
- OOS win rate: 0.3429 (105 discrete trades)
- OOS max drawdown: 43.75%
- OOS total return: -35.27% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.52 (worst trade -9.499%, avg losing trade -2.702%)
- Max consecutive losing trades: 15

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 24 | PASS |
| `min_oos_trades_total` | 120 | 209 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.346 | FAIL |
| `min_oos_sortino` | 1.0 | -0.122 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3429 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 43.75 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.52 | PASS |
| `max_consecutive_losing_trades` | 11 | 15 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 28 | -0.05 | -4.41 |
| 2 | 2020-08-17 -> 2021-08-17 | 34 | -0.599 | -12.69 |
| 3 | 2021-08-17 -> 2022-08-17 | 24 | 1.351 | 20.21 |
| 4 | 2022-08-17 -> 2023-08-17 | 43 | -0.607 | -7.05 |
| 5 | 2023-08-17 -> 2024-08-17 | 36 | 0.402 | 4.42 |
| 6 | 2024-08-17 -> 2025-08-17 | 44 | -3.087 | -33.52 |


## WIDE111 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=34, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1542, min trades/window: 225
- OOS Sharpe: -0.811 (buy&hold: 0.956, delta: -1.767)
- OOS Sortino: -0.563
- OOS win rate: 0.4206 (775 discrete trades)
- OOS max drawdown: 93.61%
- OOS total return: -88.18% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.63 (worst trade -9.169%, avg losing trade -1.98%)
- Max consecutive losing trades: 13

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 225 | PASS |
| `min_oos_trades_total` | 120 | 1542 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.811 | FAIL |
| `min_oos_sortino` | 1.0 | -0.563 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4206 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 93.61 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.63 | PASS |
| `max_consecutive_losing_trades` | 11 | 13 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 225 | 0.198 | -1.8 |
| 2 | 2020-08-17 -> 2021-08-17 | 233 | -1.934 | -61.51 |
| 3 | 2021-08-17 -> 2022-08-17 | 269 | 0.122 | -2.59 |
| 4 | 2022-08-17 -> 2023-08-17 | 247 | -0.321 | -10.82 |
| 5 | 2023-08-17 -> 2024-08-17 | 264 | -1.233 | -31.26 |
| 6 | 2024-08-17 -> 2025-08-17 | 304 | -2.461 | -47.65 |


## WIDE112 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=34, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 110, min trades/window: 10
- OOS Sharpe: -0.447 (buy&hold: 0.956, delta: -1.403)
- OOS Sortino: -0.107
- OOS win rate: 0.3273 (55 discrete trades)
- OOS max drawdown: 68.8%
- OOS total return: -50.41% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 2.96 (worst trade -12.074%, avg losing trade -4.081%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 10 | FAIL |
| `min_oos_trades_total` | 120 | 110 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.447 | FAIL |
| `min_oos_sortino` | 1.0 | -0.107 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3273 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 68.8 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.96 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 22 | -0.099 | -10.13 |
| 2 | 2020-08-17 -> 2021-08-17 | 14 | -2.565 | -38.49 |
| 3 | 2021-08-17 -> 2022-08-17 | 14 | 0.676 | 12.53 |
| 4 | 2022-08-17 -> 2023-08-17 | 20 | -0.584 | -9.66 |
| 5 | 2023-08-17 -> 2024-08-17 | 30 | -0.404 | -6.64 |
| 6 | 2024-08-17 -> 2025-08-17 | 10 | -0.554 | -5.47 |


## WIDE113 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=34, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 556, min trades/window: 83
- OOS Sharpe: -0.623 (buy&hold: 0.956, delta: -1.58)
- OOS Sortino: -0.287
- OOS win rate: 0.3763 (279 discrete trades)
- OOS max drawdown: 67.6%
- OOS total return: -59.72% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 3.72 (worst trade -7.784%, avg losing trade -2.093%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 83 | PASS |
| `min_oos_trades_total` | 120 | 556 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.623 | FAIL |
| `min_oos_sortino` | 1.0 | -0.287 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3763 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 67.6 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.72 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 86 | -0.019 | -4.04 |
| 2 | 2020-08-17 -> 2021-08-17 | 88 | -1.619 | -34.81 |
| 3 | 2021-08-17 -> 2022-08-17 | 83 | -0.201 | -7.06 |
| 4 | 2022-08-17 -> 2023-08-17 | 96 | -0.403 | -7.44 |
| 5 | 2023-08-17 -> 2024-08-17 | 96 | 0.165 | 1.38 |
| 6 | 2024-08-17 -> 2025-08-17 | 107 | -2.059 | -26.18 |


## WIDE114 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=34, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 28, min trades/window: 0
- OOS Sharpe: 0.294 (buy&hold: 0.956, delta: -0.662)
- OOS Sortino: 0.051
- OOS win rate: 0.5 (14 discrete trades)
- OOS max drawdown: 18.5%
- OOS total return: 17.33% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 1.72 (worst trade -8.062%, avg losing trade -4.686%)
- Max consecutive losing trades: 3

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 0 | FAIL |
| `min_oos_trades_total` | 120 | 28 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.294 | FAIL |
| `min_oos_sortino` | 1.0 | 0.051 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 18.5 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 1.72 | PASS |
| `max_consecutive_losing_trades` | 11 | 3 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 8 | 0.973 | 20.86 |
| 2 | 2020-08-17 -> 2021-08-17 | 0 | 0.0 | 0.0 |
| 3 | 2021-08-17 -> 2022-08-17 | 4 | -0.526 | -5.12 |
| 4 | 2022-08-17 -> 2023-08-17 | 4 | 2.199 | 16.71 |
| 5 | 2023-08-17 -> 2024-08-17 | 10 | -1.76 | -16.9 |
| 6 | 2024-08-17 -> 2025-08-17 | 2 | 1.261 | 5.5 |


## WIDE115 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=34, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 195, min trades/window: 20
- OOS Sharpe: -0.215 (buy&hold: 0.956, delta: -1.171)
- OOS Sortino: -0.074
- OOS win rate: 0.3571 (98 discrete trades)
- OOS max drawdown: 36.4%
- OOS total return: -25.53% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.54 (worst trade -9.499%, avg losing trade -2.683%)
- Max consecutive losing trades: 13

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 20 | PASS |
| `min_oos_trades_total` | 120 | 195 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.215 | FAIL |
| `min_oos_sortino` | 1.0 | -0.074 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3571 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 36.4 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.54 | PASS |
| `max_consecutive_losing_trades` | 11 | 13 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 28 | -0.061 | -4.71 |
| 2 | 2020-08-17 -> 2021-08-17 | 30 | -0.635 | -13.21 |
| 3 | 2021-08-17 -> 2022-08-17 | 20 | 2.153 | 31.87 |
| 4 | 2022-08-17 -> 2023-08-17 | 41 | -0.403 | -4.89 |
| 5 | 2023-08-17 -> 2024-08-17 | 36 | 0.402 | 4.42 |
| 6 | 2024-08-17 -> 2025-08-17 | 40 | -3.101 | -31.25 |


## WIDE116 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=55, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1329, min trades/window: 192
- OOS Sharpe: -0.638 (buy&hold: 0.956, delta: -1.594)
- OOS Sortino: -0.409
- OOS win rate: 0.4129 (666 discrete trades)
- OOS max drawdown: 88.54%
- OOS total return: -79.89% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.12 (worst trade -7.784%, avg losing trade -1.891%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 192 | PASS |
| `min_oos_trades_total` | 120 | 1329 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.638 | FAIL |
| `min_oos_sortino` | 1.0 | -0.409 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4129 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 88.54 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.12 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 196 | 0.266 | 1.82 |
| 2 | 2020-08-17 -> 2021-08-17 | 192 | -1.504 | -48.47 |
| 3 | 2021-08-17 -> 2022-08-17 | 226 | -0.076 | -8.21 |
| 4 | 2022-08-17 -> 2023-08-17 | 211 | -0.005 | -2.99 |
| 5 | 2023-08-17 -> 2024-08-17 | 230 | -0.791 | -20.67 |
| 6 | 2024-08-17 -> 2025-08-17 | 274 | -2.475 | -45.73 |


## WIDE117 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=55, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 104, min trades/window: 10
- OOS Sharpe: -0.349 (buy&hold: 0.956, delta: -1.305)
- OOS Sortino: -0.081
- OOS win rate: 0.3462 (52 discrete trades)
- OOS max drawdown: 64.69%
- OOS total return: -43.51% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 2.96 (worst trade -12.074%, avg losing trade -4.078%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 10 | FAIL |
| `min_oos_trades_total` | 120 | 104 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.349 | FAIL |
| `min_oos_sortino` | 1.0 | -0.081 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3462 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 64.69 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.96 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 20 | 0.015 | -6.11 |
| 2 | 2020-08-17 -> 2021-08-17 | 14 | -2.565 | -38.49 |
| 3 | 2021-08-17 -> 2022-08-17 | 12 | 0.944 | 18.68 |
| 4 | 2022-08-17 -> 2023-08-17 | 20 | -0.584 | -9.66 |
| 5 | 2023-08-17 -> 2024-08-17 | 28 | -0.184 | -3.49 |
| 6 | 2024-08-17 -> 2025-08-17 | 10 | -0.554 | -5.47 |


## WIDE118 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=55, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 531, min trades/window: 79
- OOS Sharpe: -0.807 (buy&hold: 0.956, delta: -1.764)
- OOS Sortino: -0.337
- OOS win rate: 0.3571 (266 discrete trades)
- OOS max drawdown: 69.37%
- OOS total return: -65.06% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 3.79 (worst trade -7.784%, avg losing trade -2.056%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 79 | PASS |
| `min_oos_trades_total` | 120 | 531 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.807 | FAIL |
| `min_oos_sortino` | 1.0 | -0.337 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3571 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 69.37 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.79 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 80 | -0.102 | -5.72 |
| 2 | 2020-08-17 -> 2021-08-17 | 86 | -1.823 | -37.08 |
| 3 | 2021-08-17 -> 2022-08-17 | 79 | -0.145 | -4.29 |
| 4 | 2022-08-17 -> 2023-08-17 | 90 | -0.58 | -9.79 |
| 5 | 2023-08-17 -> 2024-08-17 | 92 | -0.411 | -7.05 |
| 6 | 2024-08-17 -> 2025-08-17 | 104 | -2.13 | -26.61 |


## WIDE119 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=55, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 28, min trades/window: 0
- OOS Sharpe: 0.294 (buy&hold: 0.956, delta: -0.662)
- OOS Sortino: 0.051
- OOS win rate: 0.5 (14 discrete trades)
- OOS max drawdown: 18.5%
- OOS total return: 17.33% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 1.72 (worst trade -8.062%, avg losing trade -4.686%)
- Max consecutive losing trades: 3

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 0 | FAIL |
| `min_oos_trades_total` | 120 | 28 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.294 | FAIL |
| `min_oos_sortino` | 1.0 | 0.051 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 18.5 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 1.72 | PASS |
| `max_consecutive_losing_trades` | 11 | 3 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 8 | 0.973 | 20.86 |
| 2 | 2020-08-17 -> 2021-08-17 | 0 | 0.0 | 0.0 |
| 3 | 2021-08-17 -> 2022-08-17 | 4 | -0.526 | -5.12 |
| 4 | 2022-08-17 -> 2023-08-17 | 4 | 2.199 | 16.71 |
| 5 | 2023-08-17 -> 2024-08-17 | 10 | -1.76 | -16.9 |
| 6 | 2024-08-17 -> 2025-08-17 | 2 | 1.261 | 5.5 |


## WIDE120 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=55, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 193, min trades/window: 20
- OOS Sharpe: -0.171 (buy&hold: 0.956, delta: -1.127)
- OOS Sortino: -0.058
- OOS win rate: 0.3608 (97 discrete trades)
- OOS max drawdown: 35.54%
- OOS total return: -22.29% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.53 (worst trade -9.499%, avg losing trade -2.69%)
- Max consecutive losing trades: 13

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 20 | PASS |
| `min_oos_trades_total` | 120 | 193 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.171 | FAIL |
| `min_oos_sortino` | 1.0 | -0.058 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3608 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 35.54 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.53 | PASS |
| `max_consecutive_losing_trades` | 11 | 13 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 28 | -0.061 | -4.71 |
| 2 | 2020-08-17 -> 2021-08-17 | 30 | -0.635 | -13.21 |
| 3 | 2021-08-17 -> 2022-08-17 | 20 | 2.677 | 42.64 |
| 4 | 2022-08-17 -> 2023-08-17 | 41 | -0.928 | -10.43 |
| 5 | 2023-08-17 -> 2024-08-17 | 34 | 0.683 | 7.94 |
| 6 | 2024-08-17 -> 2025-08-17 | 40 | -3.057 | -31.86 |


## WIDE121 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=89, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1084, min trades/window: 160
- OOS Sharpe: -0.256 (buy&hold: 0.956, delta: -1.212)
- OOS Sortino: -0.147
- OOS win rate: 0.4199 (543 discrete trades)
- OOS max drawdown: 73.35%
- OOS total return: -54.06% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 4.07 (worst trade -7.784%, avg losing trade -1.914%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 160 | PASS |
| `min_oos_trades_total` | 120 | 1084 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.256 | FAIL |
| `min_oos_sortino` | 1.0 | -0.147 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4199 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 73.35 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.07 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 168 | 0.395 | 8.21 |
| 2 | 2020-08-17 -> 2021-08-17 | 160 | -1.217 | -40.41 |
| 3 | 2021-08-17 -> 2022-08-17 | 175 | 0.507 | 11.6 |
| 4 | 2022-08-17 -> 2023-08-17 | 171 | 0.137 | 0.55 |
| 5 | 2023-08-17 -> 2024-08-17 | 190 | -0.226 | -8.1 |
| 6 | 2024-08-17 -> 2025-08-17 | 220 | -1.605 | -30.91 |


## WIDE122 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=89, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 100, min trades/window: 10
- OOS Sharpe: -0.288 (buy&hold: 0.956, delta: -1.244)
- OOS Sortino: -0.064
- OOS win rate: 0.36 (50 discrete trades)
- OOS max drawdown: 64.69%
- OOS total return: -38.74% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 2.95 (worst trade -12.074%, avg losing trade -4.094%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 10 | FAIL |
| `min_oos_trades_total` | 120 | 100 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.288 | FAIL |
| `min_oos_sortino` | 1.0 | -0.064 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.36 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 64.69 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.95 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 20 | 0.015 | -6.11 |
| 2 | 2020-08-17 -> 2021-08-17 | 14 | -2.565 | -38.49 |
| 3 | 2021-08-17 -> 2022-08-17 | 12 | 0.944 | 18.68 |
| 4 | 2022-08-17 -> 2023-08-17 | 18 | -0.441 | -7.26 |
| 5 | 2023-08-17 -> 2024-08-17 | 26 | 0.21 | 1.95 |
| 6 | 2024-08-17 -> 2025-08-17 | 10 | -0.554 | -5.47 |


## WIDE123 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=89, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 498, min trades/window: 72
- OOS Sharpe: -0.752 (buy&hold: 0.956, delta: -1.708)
- OOS Sortino: -0.292
- OOS win rate: 0.3614 (249 discrete trades)
- OOS max drawdown: 64.38%
- OOS total return: -61.69% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.78 (worst trade -7.784%, avg losing trade -2.061%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 72 | PASS |
| `min_oos_trades_total` | 120 | 498 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.752 | FAIL |
| `min_oos_sortino` | 1.0 | -0.292 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3614 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 64.38 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.78 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 76 | -0.246 | -8.97 |
| 2 | 2020-08-17 -> 2021-08-17 | 78 | -1.874 | -36.81 |
| 3 | 2021-08-17 -> 2022-08-17 | 72 | 0.048 | -0.77 |
| 4 | 2022-08-17 -> 2023-08-17 | 88 | -0.492 | -8.29 |
| 5 | 2023-08-17 -> 2024-08-17 | 88 | 0.366 | 4.46 |
| 6 | 2024-08-17 -> 2025-08-17 | 96 | -2.582 | -29.95 |


## WIDE124 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=89, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 26, min trades/window: 0
- OOS Sharpe: 0.424 (buy&hold: 0.956, delta: -0.532)
- OOS Sortino: 0.074
- OOS win rate: 0.5385 (13 discrete trades)
- OOS max drawdown: 11.44%
- OOS total return: 27.5% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 1.68 (worst trade -6.906%, avg losing trade -4.123%)
- Max consecutive losing trades: 2

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 0 | FAIL |
| `min_oos_trades_total` | 120 | 26 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.424 | FAIL |
| `min_oos_sortino` | 1.0 | 0.074 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5385 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 11.44 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 1.68 | PASS |
| `max_consecutive_losing_trades` | 11 | 2 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 8 | 0.973 | 20.86 |
| 2 | 2020-08-17 -> 2021-08-17 | 0 | 0.0 | 0.0 |
| 3 | 2021-08-17 -> 2022-08-17 | 4 | -0.526 | -5.12 |
| 4 | 2022-08-17 -> 2023-08-17 | 4 | 2.199 | 16.71 |
| 5 | 2023-08-17 -> 2024-08-17 | 8 | -1.063 | -9.7 |
| 6 | 2024-08-17 -> 2025-08-17 | 2 | 1.261 | 5.5 |


## WIDE125 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=89, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 185, min trades/window: 20
- OOS Sharpe: -0.117 (buy&hold: 0.956, delta: -1.074)
- OOS Sortino: -0.038
- OOS win rate: 0.3763 (93 discrete trades)
- OOS max drawdown: 30.88%
- OOS total return: -18.98% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.43 (worst trade -9.499%, avg losing trade -2.77%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 20 | PASS |
| `min_oos_trades_total` | 120 | 185 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.117 | FAIL |
| `min_oos_sortino` | 1.0 | -0.038 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3763 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 30.88 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.43 | PASS |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 28 | -0.061 | -4.71 |
| 2 | 2020-08-17 -> 2021-08-17 | 30 | -1.143 | -24.7 |
| 3 | 2021-08-17 -> 2022-08-17 | 20 | 3.179 | 53.62 |
| 4 | 2022-08-17 -> 2023-08-17 | 37 | -0.355 | -4.2 |
| 5 | 2023-08-17 -> 2024-08-17 | 34 | 0.214 | 1.94 |
| 6 | 2024-08-17 -> 2025-08-17 | 36 | -2.284 | -24.74 |


## WIDE126 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=144, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 837, min trades/window: 120
- OOS Sharpe: -0.011 (buy&hold: 0.956, delta: -0.968)
- OOS Sortino: -0.006
- OOS win rate: 0.4391 (419 discrete trades)
- OOS max drawdown: 61.23%
- OOS total return: -23.73% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.72 (worst trade -7.261%, avg losing trade -1.95%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 120 | PASS |
| `min_oos_trades_total` | 120 | 837 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.011 | FAIL |
| `min_oos_sortino` | 1.0 | -0.006 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4391 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 61.23 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.72 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 128 | 0.718 | 24.56 |
| 2 | 2020-08-17 -> 2021-08-17 | 120 | -0.621 | -22.19 |
| 3 | 2021-08-17 -> 2022-08-17 | 142 | 0.593 | 13.85 |
| 4 | 2022-08-17 -> 2023-08-17 | 131 | -0.352 | -8.99 |
| 5 | 2023-08-17 -> 2024-08-17 | 146 | 0.255 | 3.29 |
| 6 | 2024-08-17 -> 2025-08-17 | 170 | -1.505 | -26.47 |


## WIDE127 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=144, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 94, min trades/window: 10
- OOS Sharpe: -0.26 (buy&hold: 0.956, delta: -1.216)
- OOS Sortino: -0.057
- OOS win rate: 0.3404 (47 discrete trades)
- OOS max drawdown: 61.82%
- OOS total return: -35.94% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.17 (worst trade -12.074%, avg losing trade -3.811%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 10 | FAIL |
| `min_oos_trades_total` | 120 | 94 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.26 | FAIL |
| `min_oos_sortino` | 1.0 | -0.057 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3404 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 61.82 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.17 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 18 | 0.159 | -0.69 |
| 2 | 2020-08-17 -> 2021-08-17 | 12 | -2.188 | -32.67 |
| 3 | 2021-08-17 -> 2022-08-17 | 12 | 0.582 | 10.83 |
| 4 | 2022-08-17 -> 2023-08-17 | 18 | -0.441 | -7.26 |
| 5 | 2023-08-17 -> 2024-08-17 | 24 | -0.044 | -1.41 |
| 6 | 2024-08-17 -> 2025-08-17 | 10 | -0.554 | -5.47 |


## WIDE128 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=144, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 419, min trades/window: 60
- OOS Sharpe: -0.158 (buy&hold: 0.956, delta: -1.114)
- OOS Sortino: -0.059
- OOS win rate: 0.3905 (210 discrete trades)
- OOS max drawdown: 45.2%
- OOS total return: -23.91% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 3.59 (worst trade -7.137%, avg losing trade -1.987%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 60 | PASS |
| `min_oos_trades_total` | 120 | 419 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.158 | FAIL |
| `min_oos_sortino` | 1.0 | -0.059 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3905 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 45.2 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.59 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 68 | 0.08 | -0.92 |
| 2 | 2020-08-17 -> 2021-08-17 | 60 | 0.251 | 3.17 |
| 3 | 2021-08-17 -> 2022-08-17 | 60 | 0.485 | 7.18 |
| 4 | 2022-08-17 -> 2023-08-17 | 77 | -1.36 | -18.4 |
| 5 | 2023-08-17 -> 2024-08-17 | 76 | 1.063 | 15.92 |
| 6 | 2024-08-17 -> 2025-08-17 | 78 | -2.365 | -26.57 |


## WIDE129 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=144, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 26, min trades/window: 0
- OOS Sharpe: 0.424 (buy&hold: 0.956, delta: -0.532)
- OOS Sortino: 0.074
- OOS win rate: 0.5385 (13 discrete trades)
- OOS max drawdown: 11.44%
- OOS total return: 27.5% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 1.68 (worst trade -6.906%, avg losing trade -4.123%)
- Max consecutive losing trades: 2

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 0 | FAIL |
| `min_oos_trades_total` | 120 | 26 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.424 | FAIL |
| `min_oos_sortino` | 1.0 | 0.074 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5385 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 11.44 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 1.68 | PASS |
| `max_consecutive_losing_trades` | 11 | 2 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 8 | 0.973 | 20.86 |
| 2 | 2020-08-17 -> 2021-08-17 | 0 | 0.0 | 0.0 |
| 3 | 2021-08-17 -> 2022-08-17 | 4 | -0.526 | -5.12 |
| 4 | 2022-08-17 -> 2023-08-17 | 4 | 2.199 | 16.71 |
| 5 | 2023-08-17 -> 2024-08-17 | 8 | -1.063 | -9.7 |
| 6 | 2024-08-17 -> 2025-08-17 | 2 | 1.261 | 5.5 |


## WIDE130 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=144, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 175, min trades/window: 18
- OOS Sharpe: -0.389 (buy&hold: 0.956, delta: -1.345)
- OOS Sortino: -0.12
- OOS win rate: 0.3295 (88 discrete trades)
- OOS max drawdown: 39.01%
- OOS total return: -38.3% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.37 (worst trade -9.499%, avg losing trade -2.822%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 18 | FAIL |
| `min_oos_trades_total` | 120 | 175 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.389 | FAIL |
| `min_oos_sortino` | 1.0 | -0.12 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3295 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 39.01 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.37 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 24 | -0.29 | -9.01 |
| 2 | 2020-08-17 -> 2021-08-17 | 30 | -1.079 | -23.91 |
| 3 | 2021-08-17 -> 2022-08-17 | 18 | 1.759 | 30.99 |
| 4 | 2022-08-17 -> 2023-08-17 | 33 | -1.088 | -11.22 |
| 5 | 2023-08-17 -> 2024-08-17 | 34 | 0.214 | 1.94 |
| 6 | 2024-08-17 -> 2025-08-17 | 36 | -2.447 | -24.83 |


## WIDE131 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=200, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 713, min trades/window: 109
- OOS Sharpe: -0.015 (buy&hold: 0.956, delta: -0.972)
- OOS Sortino: -0.007
- OOS win rate: 0.4342 (357 discrete trades)
- OOS max drawdown: 64.19%
- OOS total return: -22.36% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 3.47 (worst trade -7.261%, avg losing trade -2.09%)
- Max consecutive losing trades: 12

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 109 | PASS |
| `min_oos_trades_total` | 120 | 713 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.015 | FAIL |
| `min_oos_sortino` | 1.0 | -0.007 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4342 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 64.19 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.47 | PASS |
| `max_consecutive_losing_trades` | 11 | 12 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 118 | 0.533 | 14.87 |
| 2 | 2020-08-17 -> 2021-08-17 | 114 | -1.41 | -36.43 |
| 3 | 2021-08-17 -> 2022-08-17 | 122 | 0.617 | 14.05 |
| 4 | 2022-08-17 -> 2023-08-17 | 109 | 0.292 | 3.83 |
| 5 | 2023-08-17 -> 2024-08-17 | 114 | 0.687 | 13.45 |
| 6 | 2024-08-17 -> 2025-08-17 | 136 | -1.214 | -20.85 |


## WIDE132 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=200, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 86, min trades/window: 10
- OOS Sharpe: -0.154 (buy&hold: 0.956, delta: -1.11)
- OOS Sortino: -0.031
- OOS win rate: 0.3721 (43 discrete trades)
- OOS max drawdown: 57.59%
- OOS total return: -25.45% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.11 (worst trade -12.074%, avg losing trade -3.88%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 10 | FAIL |
| `min_oos_trades_total` | 120 | 86 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.154 | FAIL |
| `min_oos_sortino` | 1.0 | -0.031 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3721 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 57.59 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.11 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 18 | 0.159 | -0.69 |
| 2 | 2020-08-17 -> 2021-08-17 | 10 | -2.226 | -26.3 |
| 3 | 2021-08-17 -> 2022-08-17 | 10 | 0.706 | 12.49 |
| 4 | 2022-08-17 -> 2023-08-17 | 16 | -0.342 | -5.88 |
| 5 | 2023-08-17 -> 2024-08-17 | 22 | 0.204 | 1.77 |
| 6 | 2024-08-17 -> 2025-08-17 | 10 | -0.554 | -5.47 |


## WIDE133 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=200, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 377, min trades/window: 52
- OOS Sharpe: -0.271 (buy&hold: 0.956, delta: -1.228)
- OOS Sortino: -0.097
- OOS win rate: 0.3757 (189 discrete trades)
- OOS max drawdown: 44.22%
- OOS total return: -30.77% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.16 (worst trade -6.235%, avg losing trade -1.976%)
- Max consecutive losing trades: 12

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 52 | PASS |
| `min_oos_trades_total` | 120 | 377 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.271 | FAIL |
| `min_oos_sortino` | 1.0 | -0.097 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3757 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 44.22 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.16 | PASS |
| `max_consecutive_losing_trades` | 11 | 12 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 64 | 0.032 | -2.01 |
| 2 | 2020-08-17 -> 2021-08-17 | 52 | -0.577 | -13.43 |
| 3 | 2021-08-17 -> 2022-08-17 | 54 | 0.425 | 5.56 |
| 4 | 2022-08-17 -> 2023-08-17 | 71 | -0.946 | -11.53 |
| 5 | 2023-08-17 -> 2024-08-17 | 66 | 0.995 | 14.1 |
| 6 | 2024-08-17 -> 2025-08-17 | 70 | -2.184 | -23.4 |


## WIDE134 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=200, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 24, min trades/window: 0
- OOS Sharpe: 0.4 (buy&hold: 0.956, delta: -0.556)
- OOS Sortino: 0.065
- OOS win rate: 0.5 (12 discrete trades)
- OOS max drawdown: 11.44%
- OOS total return: 24.92% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 1.68 (worst trade -6.906%, avg losing trade -4.123%)
- Max consecutive losing trades: 2

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 0 | FAIL |
| `min_oos_trades_total` | 120 | 24 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.4 | FAIL |
| `min_oos_sortino` | 1.0 | 0.065 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 11.44 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 1.68 | PASS |
| `max_consecutive_losing_trades` | 11 | 2 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 8 | 0.973 | 20.86 |
| 2 | 2020-08-17 -> 2021-08-17 | 0 | 0.0 | 0.0 |
| 3 | 2021-08-17 -> 2022-08-17 | 2 | -1.01 | -7.04 |
| 4 | 2022-08-17 -> 2023-08-17 | 4 | 2.199 | 16.71 |
| 5 | 2023-08-17 -> 2024-08-17 | 8 | -1.063 | -9.7 |
| 6 | 2024-08-17 -> 2025-08-17 | 2 | 1.261 | 5.5 |


## WIDE135 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=200, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 159, min trades/window: 18
- OOS Sharpe: -0.175 (buy&hold: 0.956, delta: -1.131)
- OOS Sortino: -0.052
- OOS win rate: 0.35 (80 discrete trades)
- OOS max drawdown: 27.72%
- OOS total return: -21.2% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.4 (worst trade -9.499%, avg losing trade -2.793%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 18 | FAIL |
| `min_oos_trades_total` | 120 | 159 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.175 | FAIL |
| `min_oos_sortino` | 1.0 | -0.052 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.35 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 27.72 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.4 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 24 | -0.29 | -9.01 |
| 2 | 2020-08-17 -> 2021-08-17 | 26 | -0.686 | -14.31 |
| 3 | 2021-08-17 -> 2022-08-17 | 18 | 2.212 | 31.69 |
| 4 | 2022-08-17 -> 2023-08-17 | 31 | -0.998 | -10.25 |
| 5 | 2023-08-17 -> 2024-08-17 | 30 | 0.363 | 3.77 |
| 6 | 2024-08-17 -> 2025-08-17 | 30 | -1.664 | -17.58 |


## WIDE136 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=300, cooldown_bars=0, expansion_mult=1.0, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 579, min trades/window: 79
- OOS Sharpe: -0.028 (buy&hold: 0.956, delta: -0.984)
- OOS Sortino: -0.011
- OOS win rate: 0.4172 (290 discrete trades)
- OOS max drawdown: 60.71%
- OOS total return: -21.72% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.39 (worst trade -7.261%, avg losing trade -2.14%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 79 | PASS |
| `min_oos_trades_total` | 120 | 579 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.028 | FAIL |
| `min_oos_sortino` | 1.0 | -0.011 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4172 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 60.71 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.39 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 90 | 0.957 | 37.32 |
| 2 | 2020-08-17 -> 2021-08-17 | 94 | -1.321 | -32.1 |
| 3 | 2021-08-17 -> 2022-08-17 | 94 | 0.685 | 14.87 |
| 4 | 2022-08-17 -> 2023-08-17 | 79 | 0.272 | 3.24 |
| 5 | 2023-08-17 -> 2024-08-17 | 104 | -0.351 | -8.67 |
| 6 | 2024-08-17 -> 2025-08-17 | 118 | -1.448 | -22.48 |


## WIDE137 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=300, cooldown_bars=0, expansion_mult=1.5, sl_mult=2.5, time_exit_bars=168, tp_mult=5.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 76, min trades/window: 8
- OOS Sharpe: -0.065 (buy&hold: 0.956, delta: -1.022)
- OOS Sortino: -0.012
- OOS win rate: 0.3947 (38 discrete trades)
- OOS max drawdown: 55.07%
- OOS total return: -16.74% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.03 (worst trade -12.074%, avg losing trade -3.983%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 8 | FAIL |
| `min_oos_trades_total` | 120 | 76 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.065 | FAIL |
| `min_oos_sortino` | 1.0 | -0.012 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3947 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 55.07 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.03 | PASS |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 16 | 0.269 | 3.3 |
| 2 | 2020-08-17 -> 2021-08-17 | 8 | -2.321 | -21.93 |
| 3 | 2021-08-17 -> 2022-08-17 | 10 | 0.706 | 12.49 |
| 4 | 2022-08-17 -> 2023-08-17 | 14 | -0.129 | -2.84 |
| 5 | 2023-08-17 -> 2024-08-17 | 18 | 0.05 | -0.08 |
| 6 | 2024-08-17 -> 2025-08-17 | 10 | -0.554 | -5.47 |


## WIDE138 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=300, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=720, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 309, min trades/window: 42
- OOS Sharpe: -0.399 (buy&hold: 0.956, delta: -1.355)
- OOS Sortino: -0.136
- OOS win rate: 0.3677 (155 discrete trades)
- OOS max drawdown: 50.31%
- OOS total return: -36.67% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.01 (worst trade -6.235%, avg losing trade -2.07%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 42 | PASS |
| `min_oos_trades_total` | 120 | 309 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.399 | FAIL |
| `min_oos_sortino` | 1.0 | -0.136 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3677 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 50.31 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.01 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 48 | 0.713 | 15.9 |
| 2 | 2020-08-17 -> 2021-08-17 | 42 | -1.479 | -25.15 |
| 3 | 2021-08-17 -> 2022-08-17 | 44 | 0.564 | 6.81 |
| 4 | 2022-08-17 -> 2023-08-17 | 51 | -1.3 | -12.47 |
| 5 | 2023-08-17 -> 2024-08-17 | 58 | -0.189 | -3.33 |
| 6 | 2024-08-17 -> 2025-08-17 | 66 | -1.799 | -19.23 |


## WIDE139 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=300, cooldown_bars=72, expansion_mult=1.8, sl_mult=3.0, time_exit_bars=72, tp_mult=6.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 20, min trades/window: 0
- OOS Sharpe: 0.42 (buy&hold: 0.956, delta: -0.536)
- OOS Sortino: 0.061
- OOS win rate: 0.5 (10 discrete trades)
- OOS max drawdown: 10.74%
- OOS total return: 26.14% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 1.53 (worst trade -6.906%, avg losing trade -4.509%)
- Max consecutive losing trades: 2

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 0 | FAIL |
| `min_oos_trades_total` | 120 | 20 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.42 | FAIL |
| `min_oos_sortino` | 1.0 | 0.061 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 10.74 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 1.53 | PASS |
| `max_consecutive_losing_trades` | 11 | 2 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 8 | 0.973 | 20.86 |
| 2 | 2020-08-17 -> 2021-08-17 | 0 | 0.0 | 0.0 |
| 3 | 2021-08-17 -> 2022-08-17 | 2 | -1.01 | -7.04 |
| 4 | 2022-08-17 -> 2023-08-17 | 4 | 2.199 | 16.71 |
| 5 | 2023-08-17 -> 2024-08-17 | 4 | -1.102 | -8.82 |
| 6 | 2024-08-17 -> 2025-08-17 | 2 | 1.261 | 5.5 |


## WIDE140 | A_broad_sweep | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=28, channel_period=300, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 141, min trades/window: 16
- OOS Sharpe: -0.126 (buy&hold: 0.956, delta: -1.082)
- OOS Sortino: -0.035
- OOS win rate: 0.3521 (71 discrete trades)
- OOS max drawdown: 27.72%
- OOS total return: -16.18% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.28 (worst trade -9.499%, avg losing trade -2.895%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 16 | FAIL |
| `min_oos_trades_total` | 120 | 141 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.126 | FAIL |
| `min_oos_sortino` | 1.0 | -0.035 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3521 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 27.72 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.28 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 22 | -0.185 | -6.71 |
| 2 | 2020-08-17 -> 2021-08-17 | 20 | -0.372 | -7.36 |
| 3 | 2021-08-17 -> 2022-08-17 | 16 | 2.108 | 28.08 |
| 4 | 2022-08-17 -> 2023-08-17 | 25 | -0.981 | -9.29 |
| 5 | 2023-08-17 -> 2024-08-17 | 28 | 0.121 | 0.74 |
| 6 | 2024-08-17 -> 2025-08-17 | 30 | -1.692 | -17.14 |


## FREQ01 | B_freq_isolation_BC1 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=100, cooldown_bars=0, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=168, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 803, min trades/window: 110
- OOS Sharpe: 0.298 (buy&hold: 0.956, delta: -0.658)
- OOS Sortino: 0.193
- OOS win rate: 0.3623 (403 discrete trades)
- OOS max drawdown: 59.29%
- OOS total return: 29.08% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 4.36 (worst trade -9.744%, avg losing trade -2.235%)
- Max consecutive losing trades: 14

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 110 | PASS |
| `min_oos_trades_total` | 120 | 803 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.298 | FAIL |
| `min_oos_sortino` | 1.0 | 0.193 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3623 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 59.29 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.36 | PASS |
| `max_consecutive_losing_trades` | 11 | 14 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 143 | -0.018 | -12.71 |
| 2 | 2020-08-17 -> 2021-08-17 | 110 | 0.254 | 1.49 |
| 3 | 2021-08-17 -> 2022-08-17 | 124 | 1.525 | 66.79 |
| 4 | 2022-08-17 -> 2023-08-17 | 137 | 0.459 | 9.12 |
| 5 | 2023-08-17 -> 2024-08-17 | 139 | -0.741 | -21.41 |
| 6 | 2024-08-17 -> 2025-08-17 | 150 | 0.198 | 1.87 |


## FREQ02 | B_freq_isolation_BC1 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=100, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=168, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 557, min trades/window: 82
- OOS Sharpe: 0.289 (buy&hold: 0.956, delta: -0.667)
- OOS Sortino: 0.141
- OOS win rate: 0.3907 (279 discrete trades)
- OOS max drawdown: 40.12%
- OOS total return: 27.55% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.68 (worst trade -9.744%, avg losing trade -2.082%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 82 | PASS |
| `min_oos_trades_total` | 120 | 557 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.289 | FAIL |
| `min_oos_sortino` | 1.0 | 0.141 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3907 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 40.12 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.68 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 94 | -0.217 | -11.15 |
| 2 | 2020-08-17 -> 2021-08-17 | 82 | 1.58 | 52.25 |
| 3 | 2021-08-17 -> 2022-08-17 | 88 | 1.004 | 23.7 |
| 4 | 2022-08-17 -> 2023-08-17 | 95 | -0.673 | -11.9 |
| 5 | 2023-08-17 -> 2024-08-17 | 96 | -0.246 | -5.4 |
| 6 | 2024-08-17 -> 2025-08-17 | 102 | -0.488 | -8.54 |


## FREQ03 | B_freq_isolation_BC1 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=100, cooldown_bars=168, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=168, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 371, min trades/window: 60
- OOS Sharpe: -0.605 (buy&hold: 0.956, delta: -1.562)
- OOS Sortino: -0.215
- OOS win rate: 0.3441 (186 discrete trades)
- OOS max drawdown: 53.87%
- OOS total return: -51.87% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.3 (worst trade -9.744%, avg losing trade -2.266%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 60 | PASS |
| `min_oos_trades_total` | 120 | 371 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.605 | FAIL |
| `min_oos_sortino` | 1.0 | -0.215 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3441 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 53.87 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.3 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 60 | -1.766 | -33.0 |
| 2 | 2020-08-17 -> 2021-08-17 | 60 | 0.741 | 16.01 |
| 3 | 2021-08-17 -> 2022-08-17 | 60 | -0.668 | -11.86 |
| 4 | 2022-08-17 -> 2023-08-17 | 63 | -1.301 | -17.08 |
| 5 | 2023-08-17 -> 2024-08-17 | 62 | -0.38 | -5.97 |
| 6 | 2024-08-17 -> 2025-08-17 | 66 | -0.741 | -9.9 |


## FREQ04 | B_freq_isolation_BC1 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=100, cooldown_bars=336, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=168, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 239, min trades/window: 38
- OOS Sharpe: -0.327 (buy&hold: 0.956, delta: -1.283)
- OOS Sortino: -0.092
- OOS win rate: 0.3417 (120 discrete trades)
- OOS max drawdown: 37.2%
- OOS total return: -34.66% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 3.66 (worst trade -8.258%, avg losing trade -2.255%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 38 | PASS |
| `min_oos_trades_total` | 120 | 239 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.327 | FAIL |
| `min_oos_sortino` | 1.0 | -0.092 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3417 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 37.2 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.66 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 38 | -1.873 | -23.35 |
| 2 | 2020-08-17 -> 2021-08-17 | 40 | -0.129 | -7.36 |
| 3 | 2021-08-17 -> 2022-08-17 | 40 | 0.761 | 15.69 |
| 4 | 2022-08-17 -> 2023-08-17 | 39 | -0.35 | -3.9 |
| 5 | 2023-08-17 -> 2024-08-17 | 40 | -0.838 | -8.29 |
| 6 | 2024-08-17 -> 2025-08-17 | 42 | -1.061 | -9.76 |


## FREQ05 | B_freq_isolation_BC1 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=100, cooldown_bars=720, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=168, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 132, min trades/window: 22
- OOS Sharpe: 0.011 (buy&hold: 0.956, delta: -0.945)
- OOS Sortino: 0.002
- OOS win rate: 0.3636 (66 discrete trades)
- OOS max drawdown: 23.56%
- OOS total return: -4.33% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 3.38 (worst trade -7.466%, avg losing trade -2.212%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 22 | PASS |
| `min_oos_trades_total` | 120 | 132 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.011 | FAIL |
| `min_oos_sortino` | 1.0 | 0.002 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3636 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 23.56 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.38 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 22 | 0.035 | -0.55 |
| 2 | 2020-08-17 -> 2021-08-17 | 22 | 0.466 | 8.81 |
| 3 | 2021-08-17 -> 2022-08-17 | 22 | 0.191 | 1.33 |
| 4 | 2022-08-17 -> 2023-08-17 | 22 | -1.45 | -9.43 |
| 5 | 2023-08-17 -> 2024-08-17 | 22 | 0.197 | 1.51 |
| 6 | 2024-08-17 -> 2025-08-17 | 22 | -1.13 | -5.1 |


## FREQ06 | B_freq_isolation_BC2 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=100, cooldown_bars=0, expansion_mult=1.3, sl_mult=1.5, time_exit_bars=168, tp_mult=2.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 521, min trades/window: 70
- OOS Sharpe: 0.123 (buy&hold: 0.956, delta: -0.833)
- OOS Sortino: 0.054
- OOS win rate: 0.433 (261 discrete trades)
- OOS max drawdown: 69.9%
- OOS total return: -3.21% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 5.02 (worst trade -12.074%, avg losing trade -2.404%)
- Max consecutive losing trades: 14

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 70 | PASS |
| `min_oos_trades_total` | 120 | 521 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.123 | FAIL |
| `min_oos_sortino` | 1.0 | 0.054 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.433 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 69.9 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.02 | FAIL |
| `max_consecutive_losing_trades` | 11 | 14 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 78 | 0.618 | 19.32 |
| 2 | 2020-08-17 -> 2021-08-17 | 72 | -1.983 | -49.18 |
| 3 | 2021-08-17 -> 2022-08-17 | 70 | 0.893 | 23.85 |
| 4 | 2022-08-17 -> 2023-08-17 | 99 | 1.424 | 32.23 |
| 5 | 2023-08-17 -> 2024-08-17 | 100 | 0.592 | 10.78 |
| 6 | 2024-08-17 -> 2025-08-17 | 102 | -0.627 | -12.01 |


## FREQ07 | B_freq_isolation_BC2 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=100, cooldown_bars=72, expansion_mult=1.3, sl_mult=1.5, time_exit_bars=168, tp_mult=2.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 373, min trades/window: 52
- OOS Sharpe: -0.536 (buy&hold: 0.956, delta: -1.492)
- OOS Sortino: -0.175
- OOS win rate: 0.4332 (187 discrete trades)
- OOS max drawdown: 60.14%
- OOS total return: -48.39% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.52 (worst trade -8.258%, avg losing trade -2.346%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 52 | PASS |
| `min_oos_trades_total` | 120 | 373 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.536 | FAIL |
| `min_oos_sortino` | 1.0 | -0.175 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4332 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 60.14 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.52 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 56 | 0.404 | 7.4 |
| 2 | 2020-08-17 -> 2021-08-17 | 60 | -1.878 | -37.26 |
| 3 | 2021-08-17 -> 2022-08-17 | 52 | 0.731 | 11.07 |
| 4 | 2022-08-17 -> 2023-08-17 | 67 | -0.409 | -5.41 |
| 5 | 2023-08-17 -> 2024-08-17 | 72 | -0.292 | -4.37 |
| 6 | 2024-08-17 -> 2025-08-17 | 66 | -2.171 | -23.77 |


## FREQ08 | B_freq_isolation_BC2 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=100, cooldown_bars=168, expansion_mult=1.3, sl_mult=1.5, time_exit_bars=168, tp_mult=2.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 297, min trades/window: 42
- OOS Sharpe: -0.882 (buy&hold: 0.956, delta: -1.838)
- OOS Sortino: -0.24
- OOS win rate: 0.4027 (149 discrete trades)
- OOS max drawdown: 58.34%
- OOS total return: -57.75% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 3.49 (worst trade -8.258%, avg losing trade -2.368%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 42 | PASS |
| `min_oos_trades_total` | 120 | 297 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.882 | FAIL |
| `min_oos_sortino` | 1.0 | -0.24 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4027 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 58.34 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.49 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 44 | -1.345 | -18.63 |
| 2 | 2020-08-17 -> 2021-08-17 | 52 | -1.157 | -26.52 |
| 3 | 2021-08-17 -> 2022-08-17 | 42 | 0.857 | 12.3 |
| 4 | 2022-08-17 -> 2023-08-17 | 47 | -0.839 | -7.31 |
| 5 | 2023-08-17 -> 2024-08-17 | 54 | -0.735 | -8.03 |
| 6 | 2024-08-17 -> 2025-08-17 | 58 | -2.414 | -26.17 |


## FREQ09 | B_freq_isolation_BC2 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=100, cooldown_bars=336, expansion_mult=1.3, sl_mult=1.5, time_exit_bars=168, tp_mult=2.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 211, min trades/window: 32
- OOS Sharpe: -0.727 (buy&hold: 0.956, delta: -1.683)
- OOS Sortino: -0.193
- OOS win rate: 0.3774 (106 discrete trades)
- OOS max drawdown: 51.24%
- OOS total return: -48.85% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 2.97 (worst trade -7.137%, avg losing trade -2.402%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 32 | PASS |
| `min_oos_trades_total` | 120 | 211 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.727 | FAIL |
| `min_oos_sortino` | 1.0 | -0.193 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3774 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 51.24 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.97 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 34 | -0.061 | -3.44 |
| 2 | 2020-08-17 -> 2021-08-17 | 32 | -1.255 | -19.84 |
| 3 | 2021-08-17 -> 2022-08-17 | 34 | -0.376 | -6.06 |
| 4 | 2022-08-17 -> 2023-08-17 | 37 | -1.203 | -11.61 |
| 5 | 2023-08-17 -> 2024-08-17 | 36 | -1.139 | -8.77 |
| 6 | 2024-08-17 -> 2025-08-17 | 38 | -1.418 | -12.76 |


## FREQ10 | B_freq_isolation_BC2 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=100, cooldown_bars=720, expansion_mult=1.3, sl_mult=1.5, time_exit_bars=168, tp_mult=2.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 118, min trades/window: 18
- OOS Sharpe: -0.332 (buy&hold: 0.956, delta: -1.288)
- OOS Sortino: -0.051
- OOS win rate: 0.4407 (59 discrete trades)
- OOS max drawdown: 31.06%
- OOS total return: -20.27% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.28 (worst trade -8.258%, avg losing trade -2.52%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 18 | FAIL |
| `min_oos_trades_total` | 120 | 118 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.332 | FAIL |
| `min_oos_sortino` | 1.0 | -0.051 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4407 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 31.06 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.28 | PASS |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 20 | -0.56 | -6.85 |
| 2 | 2020-08-17 -> 2021-08-17 | 20 | -0.445 | -8.2 |
| 3 | 2021-08-17 -> 2022-08-17 | 18 | 0.106 | 0.54 |
| 4 | 2022-08-17 -> 2023-08-17 | 20 | -0.654 | -3.4 |
| 5 | 2023-08-17 -> 2024-08-17 | 20 | 0.062 | 0.19 |
| 6 | 2024-08-17 -> 2025-08-17 | 20 | -0.505 | -4.18 |


## FREQ11 | B_freq_isolation_BC3 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=100, cooldown_bars=0, expansion_mult=1.5, sl_mult=1.5, time_exit_bars=72, tp_mult=3.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 293, min trades/window: 32
- OOS Sharpe: 0.019 (buy&hold: 0.956, delta: -0.937)
- OOS Sortino: 0.007
- OOS win rate: 0.381 (147 discrete trades)
- OOS max drawdown: 56.21%
- OOS total return: -14.66% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 4.46 (worst trade -12.074%, avg losing trade -2.71%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 32 | PASS |
| `min_oos_trades_total` | 120 | 293 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.019 | FAIL |
| `min_oos_sortino` | 1.0 | 0.007 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.381 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 56.21 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.46 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 48 | -0.049 | -8.72 |
| 2 | 2020-08-17 -> 2021-08-17 | 36 | -1.175 | -31.51 |
| 3 | 2021-08-17 -> 2022-08-17 | 32 | 1.53 | 39.6 |
| 4 | 2022-08-17 -> 2023-08-17 | 61 | 1.361 | 26.92 |
| 5 | 2023-08-17 -> 2024-08-17 | 56 | 0.155 | 1.18 |
| 6 | 2024-08-17 -> 2025-08-17 | 60 | -1.692 | -23.86 |


## FREQ12 | B_freq_isolation_BC3 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=100, cooldown_bars=72, expansion_mult=1.5, sl_mult=1.5, time_exit_bars=72, tp_mult=3.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 235, min trades/window: 28
- OOS Sharpe: -0.277 (buy&hold: 0.956, delta: -1.233)
- OOS Sortino: -0.083
- OOS win rate: 0.3729 (118 discrete trades)
- OOS max drawdown: 50.59%
- OOS total return: -32.6% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 4.7 (worst trade -12.074%, avg losing trade -2.566%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 28 | PASS |
| `min_oos_trades_total` | 120 | 235 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.277 | FAIL |
| `min_oos_sortino` | 1.0 | -0.083 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3729 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 50.59 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.7 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 34 | 0.693 | 15.22 |
| 2 | 2020-08-17 -> 2021-08-17 | 36 | -1.668 | -37.39 |
| 3 | 2021-08-17 -> 2022-08-17 | 28 | 1.361 | 22.03 |
| 4 | 2022-08-17 -> 2023-08-17 | 45 | -0.783 | -9.05 |
| 5 | 2023-08-17 -> 2024-08-17 | 48 | 0.651 | 8.04 |
| 6 | 2024-08-17 -> 2025-08-17 | 44 | -2.244 | -22.08 |


## FREQ13 | B_freq_isolation_BC3 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=100, cooldown_bars=168, expansion_mult=1.5, sl_mult=1.5, time_exit_bars=72, tp_mult=3.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 197, min trades/window: 24
- OOS Sharpe: -0.408 (buy&hold: 0.956, delta: -1.365)
- OOS Sortino: -0.11
- OOS win rate: 0.3636 (99 discrete trades)
- OOS max drawdown: 41.26%
- OOS total return: -35.18% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.46 (worst trade -8.258%, avg losing trade -2.385%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 24 | PASS |
| `min_oos_trades_total` | 120 | 197 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.408 | FAIL |
| `min_oos_sortino` | 1.0 | -0.11 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3636 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 41.26 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.46 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 28 | -0.446 | -7.41 |
| 2 | 2020-08-17 -> 2021-08-17 | 30 | -0.907 | -21.8 |
| 3 | 2021-08-17 -> 2022-08-17 | 24 | 2.223 | 34.99 |
| 4 | 2022-08-17 -> 2023-08-17 | 39 | -1.502 | -14.89 |
| 5 | 2023-08-17 -> 2024-08-17 | 36 | 0.24 | 2.08 |
| 6 | 2024-08-17 -> 2025-08-17 | 40 | -2.382 | -23.67 |


## FREQ14 | B_freq_isolation_BC3 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=100, cooldown_bars=336, expansion_mult=1.5, sl_mult=1.5, time_exit_bars=72, tp_mult=3.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 153, min trades/window: 22
- OOS Sharpe: 0.082 (buy&hold: 0.956, delta: -0.875)
- OOS Sortino: 0.021
- OOS win rate: 0.4286 (77 discrete trades)
- OOS max drawdown: 28.75%
- OOS total return: 1.17% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.57 (worst trade -8.258%, avg losing trade -2.316%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 22 | PASS |
| `min_oos_trades_total` | 120 | 153 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.082 | FAIL |
| `min_oos_sortino` | 1.0 | 0.021 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4286 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 28.75 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.57 | PASS |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 22 | -0.547 | -6.05 |
| 2 | 2020-08-17 -> 2021-08-17 | 26 | -0.412 | -11.36 |
| 3 | 2021-08-17 -> 2022-08-17 | 22 | 2.068 | 31.93 |
| 4 | 2022-08-17 -> 2023-08-17 | 27 | -0.729 | -7.07 |
| 5 | 2023-08-17 -> 2024-08-17 | 28 | 1.174 | 12.16 |
| 6 | 2024-08-17 -> 2025-08-17 | 28 | -1.507 | -11.64 |


## FREQ15 | B_freq_isolation_BC3 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=100, cooldown_bars=720, expansion_mult=1.5, sl_mult=1.5, time_exit_bars=72, tp_mult=3.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 103, min trades/window: 14
- OOS Sharpe: -0.497 (buy&hold: 0.956, delta: -1.453)
- OOS Sortino: -0.087
- OOS win rate: 0.3654 (52 discrete trades)
- OOS max drawdown: 33.06%
- OOS total return: -31.25% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.28 (worst trade -12.074%, avg losing trade -2.82%)
- Max consecutive losing trades: 5

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 14 | FAIL |
| `min_oos_trades_total` | 120 | 103 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.497 | FAIL |
| `min_oos_sortino` | 1.0 | -0.087 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3654 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 33.06 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.28 | PASS |
| `max_consecutive_losing_trades` | 11 | 5 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 16 | -1.366 | -11.21 |
| 2 | 2020-08-17 -> 2021-08-17 | 18 | -0.975 | -19.84 |
| 3 | 2021-08-17 -> 2022-08-17 | 14 | 1.191 | 11.66 |
| 4 | 2022-08-17 -> 2023-08-17 | 17 | -1.18 | -8.54 |
| 5 | 2023-08-17 -> 2024-08-17 | 18 | 1.11 | 7.35 |
| 6 | 2024-08-17 -> 2025-08-17 | 20 | -1.359 | -11.9 |


## FREQ16 | B_freq_isolation_BC4 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=20, cooldown_bars=0, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1547, min trades/window: 216
- OOS Sharpe: -0.446 (buy&hold: 0.956, delta: -1.402)
- OOS Sortino: -0.343
- OOS win rate: 0.4309 (796 discrete trades)
- OOS max drawdown: 91.77%
- OOS total return: -77.64% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.08 (worst trade -8.258%, avg losing trade -2.022%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 216 | PASS |
| `min_oos_trades_total` | 120 | 1547 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.446 | FAIL |
| `min_oos_sortino` | 1.0 | -0.343 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4309 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 91.77 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.08 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 216 | 0.705 | 26.04 |
| 2 | 2020-08-17 -> 2021-08-17 | 217 | -1.261 | -50.52 |
| 3 | 2021-08-17 -> 2022-08-17 | 251 | 0.274 | 2.78 |
| 4 | 2022-08-17 -> 2023-08-17 | 292 | -0.964 | -28.23 |
| 5 | 2023-08-17 -> 2024-08-17 | 269 | -0.621 | -20.52 |
| 6 | 2024-08-17 -> 2025-08-17 | 302 | -1.566 | -38.85 |


## FREQ17 | B_freq_isolation_BC4 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=20, cooldown_bars=72, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 767, min trades/window: 118
- OOS Sharpe: -0.462 (buy&hold: 0.956, delta: -1.419)
- OOS Sortino: -0.221
- OOS win rate: 0.4714 (384 discrete trades)
- OOS max drawdown: 58.64%
- OOS total return: -52.62% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.62 (worst trade -7.456%, avg losing trade -2.059%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 118 | PASS |
| `min_oos_trades_total` | 120 | 767 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.462 | FAIL |
| `min_oos_sortino` | 1.0 | -0.221 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4714 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 58.64 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.62 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 122 | -0.52 | -17.44 |
| 2 | 2020-08-17 -> 2021-08-17 | 118 | 0.377 | 6.84 |
| 3 | 2021-08-17 -> 2022-08-17 | 125 | 0.273 | 3.7 |
| 4 | 2022-08-17 -> 2023-08-17 | 132 | -1.762 | -25.05 |
| 5 | 2023-08-17 -> 2024-08-17 | 130 | -0.487 | -8.53 |
| 6 | 2024-08-17 -> 2025-08-17 | 140 | -1.805 | -24.44 |


## FREQ18 | B_freq_isolation_BC4 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=20, cooldown_bars=168, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 466, min trades/window: 72
- OOS Sharpe: -1.052 (buy&hold: 0.956, delta: -2.008)
- OOS Sortino: -0.348
- OOS win rate: 0.4506 (233 discrete trades)
- OOS max drawdown: 72.2%
- OOS total return: -65.27% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 3.71 (worst trade -8.258%, avg losing trade -2.225%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 72 | PASS |
| `min_oos_trades_total` | 120 | 466 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.052 | FAIL |
| `min_oos_sortino` | 1.0 | -0.348 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4506 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 72.2 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.71 | PASS |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 72 | -0.284 | -5.53 |
| 2 | 2020-08-17 -> 2021-08-17 | 78 | -0.486 | -12.58 |
| 3 | 2021-08-17 -> 2022-08-17 | 72 | -2.501 | -32.76 |
| 4 | 2022-08-17 -> 2023-08-17 | 82 | -2.63 | -29.02 |
| 5 | 2023-08-17 -> 2024-08-17 | 80 | -0.354 | -5.19 |
| 6 | 2024-08-17 -> 2025-08-17 | 82 | -0.544 | -7.08 |


## FREQ19 | B_freq_isolation_BC4 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=20, cooldown_bars=336, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 268, min trades/window: 42
- OOS Sharpe: -0.908 (buy&hold: 0.956, delta: -1.864)
- OOS Sortino: -0.258
- OOS win rate: 0.403 (134 discrete trades)
- OOS max drawdown: 57.13%
- OOS total return: -48.84% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.8 (worst trade -7.784%, avg losing trade -2.049%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 42 | PASS |
| `min_oos_trades_total` | 120 | 268 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.908 | FAIL |
| `min_oos_sortino` | 1.0 | -0.258 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.403 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 57.13 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.8 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 44 | 0.393 | 4.52 |
| 2 | 2020-08-17 -> 2021-08-17 | 44 | -1.683 | -23.95 |
| 3 | 2021-08-17 -> 2022-08-17 | 42 | 0.884 | 10.58 |
| 4 | 2022-08-17 -> 2023-08-17 | 46 | -1.147 | -9.98 |
| 5 | 2023-08-17 -> 2024-08-17 | 46 | -2.894 | -22.78 |
| 6 | 2024-08-17 -> 2025-08-17 | 46 | -2.021 | -16.28 |


## FREQ20 | B_freq_isolation_BC4 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=20, cooldown_bars=720, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 140, min trades/window: 22
- OOS Sharpe: -0.058 (buy&hold: 0.956, delta: -1.015)
- OOS Sortino: -0.015
- OOS win rate: 0.4429 (70 discrete trades)
- OOS max drawdown: 19.17%
- OOS total return: -4.63% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 2.17 (worst trade -3.872%, avg losing trade -1.787%)
- Max consecutive losing trades: 5

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 22 | PASS |
| `min_oos_trades_total` | 120 | 140 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.058 | FAIL |
| `min_oos_sortino` | 1.0 | -0.015 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4429 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 19.17 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.17 | PASS |
| `max_consecutive_losing_trades` | 11 | 5 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 22 | 0.664 | 7.13 |
| 2 | 2020-08-17 -> 2021-08-17 | 24 | 0.279 | 2.45 |
| 3 | 2021-08-17 -> 2022-08-17 | 24 | -0.174 | -1.5 |
| 4 | 2022-08-17 -> 2023-08-17 | 24 | 0.018 | -0.07 |
| 5 | 2023-08-17 -> 2024-08-17 | 22 | -0.921 | -5.49 |
| 6 | 2024-08-17 -> 2025-08-17 | 24 | -1.363 | -6.59 |


## FREQ21 | B_freq_isolation_BC5 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=200, cooldown_bars=0, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 367, min trades/window: 52
- OOS Sharpe: 0.187 (buy&hold: 0.956, delta: -0.769)
- OOS Sortino: 0.095
- OOS win rate: 0.3804 (184 discrete trades)
- OOS max drawdown: 52.68%
- OOS total return: 6.16% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 3.85 (worst trade -12.074%, avg losing trade -3.134%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 52 | PASS |
| `min_oos_trades_total` | 120 | 367 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.187 | FAIL |
| `min_oos_sortino` | 1.0 | 0.095 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3804 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 52.68 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.85 | PASS |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 58 | 0.652 | 21.72 |
| 2 | 2020-08-17 -> 2021-08-17 | 52 | -0.734 | -26.72 |
| 3 | 2021-08-17 -> 2022-08-17 | 54 | 0.746 | 20.44 |
| 4 | 2022-08-17 -> 2023-08-17 | 65 | 1.003 | 23.55 |
| 5 | 2023-08-17 -> 2024-08-17 | 70 | 0.103 | -0.35 |
| 6 | 2024-08-17 -> 2025-08-17 | 68 | -0.993 | -19.74 |


## FREQ22 | B_freq_isolation_BC5 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=200, cooldown_bars=72, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 281, min trades/window: 42
- OOS Sharpe: -0.051 (buy&hold: 0.956, delta: -1.007)
- OOS Sortino: -0.021
- OOS win rate: 0.3901 (141 discrete trades)
- OOS max drawdown: 41.9%
- OOS total return: -17.84% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.21 (worst trade -9.499%, avg losing trade -2.957%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 42 | PASS |
| `min_oos_trades_total` | 120 | 281 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.051 | FAIL |
| `min_oos_sortino` | 1.0 | -0.021 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3901 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 41.9 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.21 | PASS |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 44 | 0.579 | 12.9 |
| 2 | 2020-08-17 -> 2021-08-17 | 44 | -0.443 | -14.83 |
| 3 | 2021-08-17 -> 2022-08-17 | 42 | 0.592 | 10.5 |
| 4 | 2022-08-17 -> 2023-08-17 | 49 | 0.31 | 3.65 |
| 5 | 2023-08-17 -> 2024-08-17 | 52 | -0.094 | -2.9 |
| 6 | 2024-08-17 -> 2025-08-17 | 50 | -1.56 | -23.16 |


## FREQ23 | B_freq_isolation_BC5 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=200, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 235, min trades/window: 34
- OOS Sharpe: -0.215 (buy&hold: 0.956, delta: -1.171)
- OOS Sortino: -0.078
- OOS win rate: 0.3898 (118 discrete trades)
- OOS max drawdown: 36.36%
- OOS total return: -28.3% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.19 (worst trade -9.499%, avg losing trade -2.974%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 34 | PASS |
| `min_oos_trades_total` | 120 | 235 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.215 | FAIL |
| `min_oos_sortino` | 1.0 | -0.078 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3898 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 36.36 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.19 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 34 | -1.113 | -18.43 |
| 2 | 2020-08-17 -> 2021-08-17 | 40 | 0.126 | -0.32 |
| 3 | 2021-08-17 -> 2022-08-17 | 34 | 1.192 | 20.74 |
| 4 | 2022-08-17 -> 2023-08-17 | 41 | -0.099 | -2.22 |
| 5 | 2023-08-17 -> 2024-08-17 | 44 | 0.072 | -0.04 |
| 6 | 2024-08-17 -> 2025-08-17 | 42 | -1.863 | -25.27 |


## FREQ24 | B_freq_isolation_BC5 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=200, cooldown_bars=336, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 181, min trades/window: 26
- OOS Sharpe: 0.079 (buy&hold: 0.956, delta: -0.878)
- OOS Sortino: 0.029
- OOS win rate: 0.4066 (91 discrete trades)
- OOS max drawdown: 32.72%
- OOS total return: -1.14% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.16 (worst trade -9.499%, avg losing trade -3.004%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 26 | PASS |
| `min_oos_trades_total` | 120 | 181 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.079 | FAIL |
| `min_oos_sortino` | 1.0 | 0.029 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4066 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 32.72 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.16 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 26 | 0.6 | 12.58 |
| 2 | 2020-08-17 -> 2021-08-17 | 28 | -0.748 | -18.35 |
| 3 | 2021-08-17 -> 2022-08-17 | 32 | 0.256 | 3.05 |
| 4 | 2022-08-17 -> 2023-08-17 | 29 | -0.63 | -7.42 |
| 5 | 2023-08-17 -> 2024-08-17 | 32 | 1.302 | 18.05 |
| 6 | 2024-08-17 -> 2025-08-17 | 34 | -0.267 | -4.52 |


## FREQ25 | B_freq_isolation_BC5 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=200, cooldown_bars=720, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=336, tp_mult=4.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 109, min trades/window: 16
- OOS Sharpe: -0.209 (buy&hold: 0.956, delta: -1.166)
- OOS Sortino: -0.05
- OOS win rate: 0.4 (55 discrete trades)
- OOS max drawdown: 37.08%
- OOS total return: -19.82% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 2.89 (worst trade -9.499%, avg losing trade -3.282%)
- Max consecutive losing trades: 5

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 16 | FAIL |
| `min_oos_trades_total` | 120 | 109 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.209 | FAIL |
| `min_oos_sortino` | 1.0 | -0.05 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 37.08 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.89 | PASS |
| `max_consecutive_losing_trades` | 11 | 5 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 16 | -1.675 | -22.79 |
| 2 | 2020-08-17 -> 2021-08-17 | 18 | 0.103 | 0.11 |
| 3 | 2021-08-17 -> 2022-08-17 | 18 | 0.807 | 10.13 |
| 4 | 2022-08-17 -> 2023-08-17 | 19 | -0.279 | -3.18 |
| 5 | 2023-08-17 -> 2024-08-17 | 20 | 0.384 | 3.65 |
| 6 | 2024-08-17 -> 2025-08-17 | 18 | -0.622 | -6.14 |


## FREQ26 | B_freq_isolation_BC6 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=300, cooldown_bars=0, expansion_mult=1.8, sl_mult=2.5, time_exit_bars=336, tp_mult=5.0, vol_ma_period=150`
- OOS windows: 6, total OOS trades: 60, min trades/window: 4
- OOS Sharpe: 0.297 (buy&hold: 0.956, delta: -0.66)
- OOS Sortino: 0.064
- OOS win rate: 0.5 (30 discrete trades)
- OOS max drawdown: 53.02%
- OOS total return: 27.35% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 1.96 (worst trade -12.074%, avg losing trade -6.165%)
- Max consecutive losing trades: 4

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 4 | FAIL |
| `min_oos_trades_total` | 120 | 60 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.297 | FAIL |
| `min_oos_sortino` | 1.0 | 0.064 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 53.02 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 1.96 | PASS |
| `max_consecutive_losing_trades` | 11 | 4 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 12 | 0.897 | 29.58 |
| 2 | 2020-08-17 -> 2021-08-17 | 10 | -0.293 | -6.31 |
| 3 | 2021-08-17 -> 2022-08-17 | 16 | -0.279 | -10.08 |
| 4 | 2022-08-17 -> 2023-08-17 | 10 | 1.003 | 14.42 |
| 5 | 2023-08-17 -> 2024-08-17 | 8 | 0.588 | 5.79 |
| 6 | 2024-08-17 -> 2025-08-17 | 4 | -0.382 | -3.62 |


## FREQ27 | B_freq_isolation_BC6 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=300, cooldown_bars=72, expansion_mult=1.8, sl_mult=2.5, time_exit_bars=336, tp_mult=5.0, vol_ma_period=150`
- OOS windows: 6, total OOS trades: 50, min trades/window: 4
- OOS Sharpe: 0.626 (buy&hold: 0.956, delta: -0.33)
- OOS Sortino: 0.131
- OOS win rate: 0.56 (25 discrete trades)
- OOS max drawdown: 30.31%
- OOS total return: 60.87% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 83%
- Worst/avg loss ratio: 2.15 (worst trade -12.074%, avg losing trade -5.613%)
- Max consecutive losing trades: 4

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 4 | FAIL |
| `min_oos_trades_total` | 120 | 50 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.833 | PASS |
| `min_oos_sharpe` | 1.0 | 0.626 | FAIL |
| `min_oos_sortino` | 1.0 | 0.131 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.56 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 30.31 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.15 | PASS |
| `max_consecutive_losing_trades` | 11 | 4 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 12 | 1.761 | 46.05 |
| 2 | 2020-08-17 -> 2021-08-17 | 10 | -0.049 | -2.26 |
| 3 | 2021-08-17 -> 2022-08-17 | 10 | 0.192 | 1.76 |
| 4 | 2022-08-17 -> 2023-08-17 | 6 | 0.58 | 4.15 |
| 5 | 2023-08-17 -> 2024-08-17 | 8 | 0.588 | 5.79 |
| 6 | 2024-08-17 -> 2025-08-17 | 4 | 0.127 | 0.51 |


## FREQ28 | B_freq_isolation_BC6 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=300, cooldown_bars=168, expansion_mult=1.8, sl_mult=2.5, time_exit_bars=336, tp_mult=5.0, vol_ma_period=150`
- OOS windows: 6, total OOS trades: 50, min trades/window: 4
- OOS Sharpe: 0.626 (buy&hold: 0.956, delta: -0.33)
- OOS Sortino: 0.131
- OOS win rate: 0.56 (25 discrete trades)
- OOS max drawdown: 30.31%
- OOS total return: 60.87% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 83%
- Worst/avg loss ratio: 2.15 (worst trade -12.074%, avg losing trade -5.613%)
- Max consecutive losing trades: 4

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 4 | FAIL |
| `min_oos_trades_total` | 120 | 50 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.833 | PASS |
| `min_oos_sharpe` | 1.0 | 0.626 | FAIL |
| `min_oos_sortino` | 1.0 | 0.131 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.56 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 30.31 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.15 | PASS |
| `max_consecutive_losing_trades` | 11 | 4 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 12 | 1.761 | 46.05 |
| 2 | 2020-08-17 -> 2021-08-17 | 10 | -0.049 | -2.26 |
| 3 | 2021-08-17 -> 2022-08-17 | 10 | 0.192 | 1.76 |
| 4 | 2022-08-17 -> 2023-08-17 | 6 | 0.58 | 4.15 |
| 5 | 2023-08-17 -> 2024-08-17 | 8 | 0.588 | 5.79 |
| 6 | 2024-08-17 -> 2025-08-17 | 4 | 0.127 | 0.51 |


## FREQ29 | B_freq_isolation_BC6 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=300, cooldown_bars=336, expansion_mult=1.8, sl_mult=2.5, time_exit_bars=336, tp_mult=5.0, vol_ma_period=150`
- OOS windows: 6, total OOS trades: 50, min trades/window: 4
- OOS Sharpe: 0.626 (buy&hold: 0.956, delta: -0.33)
- OOS Sortino: 0.131
- OOS win rate: 0.56 (25 discrete trades)
- OOS max drawdown: 30.31%
- OOS total return: 60.87% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 83%
- Worst/avg loss ratio: 2.15 (worst trade -12.074%, avg losing trade -5.613%)
- Max consecutive losing trades: 4

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 4 | FAIL |
| `min_oos_trades_total` | 120 | 50 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.833 | PASS |
| `min_oos_sharpe` | 1.0 | 0.626 | FAIL |
| `min_oos_sortino` | 1.0 | 0.131 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.56 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 30.31 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.15 | PASS |
| `max_consecutive_losing_trades` | 11 | 4 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 12 | 1.761 | 46.05 |
| 2 | 2020-08-17 -> 2021-08-17 | 10 | -0.049 | -2.26 |
| 3 | 2021-08-17 -> 2022-08-17 | 10 | 0.192 | 1.76 |
| 4 | 2022-08-17 -> 2023-08-17 | 6 | 0.58 | 4.15 |
| 5 | 2023-08-17 -> 2024-08-17 | 8 | 0.588 | 5.79 |
| 6 | 2024-08-17 -> 2025-08-17 | 4 | 0.127 | 0.51 |


## FREQ30 | B_freq_isolation_BC6 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=21, channel_period=300, cooldown_bars=720, expansion_mult=1.8, sl_mult=2.5, time_exit_bars=336, tp_mult=5.0, vol_ma_period=150`
- OOS windows: 6, total OOS trades: 44, min trades/window: 4
- OOS Sharpe: 0.612 (buy&hold: 0.956, delta: -0.344)
- OOS Sortino: 0.134
- OOS win rate: 0.5455 (22 discrete trades)
- OOS max drawdown: 21.0%
- OOS total return: 55.32% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 83%
- Worst/avg loss ratio: 1.7 (worst trade -8.42%, avg losing trade -4.967%)
- Max consecutive losing trades: 3

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 4 | FAIL |
| `min_oos_trades_total` | 120 | 44 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.833 | PASS |
| `min_oos_sharpe` | 1.0 | 0.612 | FAIL |
| `min_oos_sortino` | 1.0 | 0.134 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5455 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 21.0 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 1.7 | PASS |
| `max_consecutive_losing_trades` | 11 | 3 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 10 | 1.476 | 35.17 |
| 2 | 2020-08-17 -> 2021-08-17 | 8 | 0.76 | 10.8 |
| 3 | 2021-08-17 -> 2022-08-17 | 10 | 0.192 | 1.76 |
| 4 | 2022-08-17 -> 2023-08-17 | 6 | 0.58 | 4.15 |
| 5 | 2023-08-17 -> 2024-08-17 | 6 | -0.253 | -2.64 |
| 6 | 2024-08-17 -> 2025-08-17 | 4 | 0.127 | 0.51 |


## FREQ31 | B_freq_isolation_BC7 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=55, cooldown_bars=0, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=168, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 872, min trades/window: 119
- OOS Sharpe: -0.354 (buy&hold: 0.956, delta: -1.311)
- OOS Sortino: -0.282
- OOS win rate: 0.3929 (448 discrete trades)
- OOS max drawdown: 89.13%
- OOS total return: -76.54% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.58 (worst trade -13.531%, avg losing trade -2.951%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 119 | PASS |
| `min_oos_trades_total` | 120 | 872 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.354 | FAIL |
| `min_oos_sortino` | 1.0 | -0.282 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3929 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 89.13 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.58 | PASS |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 132 | 0.212 | -4.44 |
| 2 | 2020-08-17 -> 2021-08-17 | 119 | -1.125 | -49.96 |
| 3 | 2021-08-17 -> 2022-08-17 | 126 | 0.383 | 7.43 |
| 4 | 2022-08-17 -> 2023-08-17 | 164 | -0.652 | -23.95 |
| 5 | 2023-08-17 -> 2024-08-17 | 163 | -0.3 | -13.69 |
| 6 | 2024-08-17 -> 2025-08-17 | 168 | -1.068 | -30.43 |


## FREQ32 | B_freq_isolation_BC7 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=55, cooldown_bars=72, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=168, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 591, min trades/window: 87
- OOS Sharpe: -0.521 (buy&hold: 0.956, delta: -1.477)
- OOS Sortino: -0.297
- OOS win rate: 0.4189 (296 discrete trades)
- OOS max drawdown: 80.77%
- OOS total return: -64.96% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.01 (worst trade -11.563%, avg losing trade -2.885%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 87 | PASS |
| `min_oos_trades_total` | 120 | 591 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.521 | FAIL |
| `min_oos_sortino` | 1.0 | -0.297 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4189 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 80.77 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.01 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 96 | 0.722 | 20.51 |
| 2 | 2020-08-17 -> 2021-08-17 | 92 | -1.364 | -44.31 |
| 3 | 2021-08-17 -> 2022-08-17 | 87 | 0.021 | -2.81 |
| 4 | 2022-08-17 -> 2023-08-17 | 102 | -1.071 | -18.95 |
| 5 | 2023-08-17 -> 2024-08-17 | 108 | -1.112 | -21.95 |
| 6 | 2024-08-17 -> 2025-08-17 | 106 | -0.78 | -15.09 |


## FREQ33 | B_freq_isolation_BC7 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=55, cooldown_bars=168, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=168, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 379, min trades/window: 58
- OOS Sharpe: -0.864 (buy&hold: 0.956, delta: -1.821)
- OOS Sortino: -0.379
- OOS win rate: 0.3947 (190 discrete trades)
- OOS max drawdown: 75.73%
- OOS total return: -71.44% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.48 (worst trade -13.531%, avg losing trade -3.021%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 58 | PASS |
| `min_oos_trades_total` | 120 | 379 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.864 | FAIL |
| `min_oos_sortino` | 1.0 | -0.379 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3947 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 75.73 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.48 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 60 | -1.365 | -29.89 |
| 2 | 2020-08-17 -> 2021-08-17 | 62 | -1.143 | -34.29 |
| 3 | 2021-08-17 -> 2022-08-17 | 58 | -1.23 | -22.61 |
| 4 | 2022-08-17 -> 2023-08-17 | 69 | -1.395 | -20.2 |
| 5 | 2023-08-17 -> 2024-08-17 | 66 | 0.432 | 5.97 |
| 6 | 2024-08-17 -> 2025-08-17 | 64 | -0.242 | -5.29 |


## FREQ34 | B_freq_isolation_BC7 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=55, cooldown_bars=336, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=168, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 240, min trades/window: 38
- OOS Sharpe: -0.732 (buy&hold: 0.956, delta: -1.689)
- OOS Sortino: -0.267
- OOS win rate: 0.3667 (120 discrete trades)
- OOS max drawdown: 61.27%
- OOS total return: -54.51% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 3.45 (worst trade -9.62%, avg losing trade -2.791%)
- Max consecutive losing trades: 16

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 38 | PASS |
| `min_oos_trades_total` | 120 | 240 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.732 | FAIL |
| `min_oos_sortino` | 1.0 | -0.267 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3667 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 61.27 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.45 | PASS |
| `max_consecutive_losing_trades` | 11 | 16 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 38 | -0.73 | -11.85 |
| 2 | 2020-08-17 -> 2021-08-17 | 38 | -0.197 | -8.01 |
| 3 | 2021-08-17 -> 2022-08-17 | 38 | -0.546 | -9.01 |
| 4 | 2022-08-17 -> 2023-08-17 | 40 | -1.357 | -16.22 |
| 5 | 2023-08-17 -> 2024-08-17 | 42 | -2.923 | -30.71 |
| 6 | 2024-08-17 -> 2025-08-17 | 44 | 0.589 | 6.19 |


## FREQ35 | B_freq_isolation_BC7 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=7, channel_period=55, cooldown_bars=720, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=168, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 131, min trades/window: 21
- OOS Sharpe: -0.429 (buy&hold: 0.956, delta: -1.385)
- OOS Sortino: -0.114
- OOS win rate: 0.4242 (66 discrete trades)
- OOS max drawdown: 39.05%
- OOS total return: -30.95% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.6 (worst trade -11.563%, avg losing trade -3.208%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 21 | PASS |
| `min_oos_trades_total` | 120 | 131 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.429 | FAIL |
| `min_oos_sortino` | 1.0 | -0.114 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4242 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 39.05 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.6 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 22 | 0.092 | 0.37 |
| 2 | 2020-08-17 -> 2021-08-17 | 22 | -1.101 | -21.58 |
| 3 | 2021-08-17 -> 2022-08-17 | 21 | 0.05 | -0.23 |
| 4 | 2022-08-17 -> 2023-08-17 | 22 | -0.738 | -6.47 |
| 5 | 2023-08-17 -> 2024-08-17 | 22 | 0.354 | 2.82 |
| 6 | 2024-08-17 -> 2025-08-17 | 22 | -1.231 | -8.56 |


## FREQ36 | B_freq_isolation_BC8 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=89, cooldown_bars=0, expansion_mult=1.0, sl_mult=2.0, time_exit_bars=168, tp_mult=3.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 879, min trades/window: 125
- OOS Sharpe: -0.179 (buy&hold: 0.956, delta: -1.135)
- OOS Sortino: -0.132
- OOS win rate: 0.3982 (442 discrete trades)
- OOS max drawdown: 77.67%
- OOS total return: -58.67% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.66 (worst trade -9.499%, avg losing trade -2.599%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 125 | PASS |
| `min_oos_trades_total` | 120 | 879 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.179 | FAIL |
| `min_oos_sortino` | 1.0 | -0.132 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3982 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 77.67 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.66 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 125 | 0.232 | -1.45 |
| 2 | 2020-08-17 -> 2021-08-17 | 128 | -0.855 | -41.35 |
| 3 | 2021-08-17 -> 2022-08-17 | 145 | 0.766 | 26.14 |
| 4 | 2022-08-17 -> 2023-08-17 | 141 | 0.428 | 8.47 |
| 5 | 2023-08-17 -> 2024-08-17 | 154 | -0.295 | -12.11 |
| 6 | 2024-08-17 -> 2025-08-17 | 186 | -1.768 | -40.54 |


## FREQ37 | B_freq_isolation_BC8 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=89, cooldown_bars=72, expansion_mult=1.0, sl_mult=2.0, time_exit_bars=168, tp_mult=3.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 591, min trades/window: 88
- OOS Sharpe: -0.253 (buy&hold: 0.956, delta: -1.21)
- OOS Sortino: -0.131
- OOS win rate: 0.4561 (296 discrete trades)
- OOS max drawdown: 55.44%
- OOS total return: -41.27% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 3.59 (worst trade -9.499%, avg losing trade -2.645%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 88 | PASS |
| `min_oos_trades_total` | 120 | 591 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.253 | FAIL |
| `min_oos_sortino` | 1.0 | -0.131 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4561 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 55.44 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.59 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 88 | 0.662 | 17.03 |
| 2 | 2020-08-17 -> 2021-08-17 | 96 | -0.686 | -24.76 |
| 3 | 2021-08-17 -> 2022-08-17 | 97 | 0.005 | -2.47 |
| 4 | 2022-08-17 -> 2023-08-17 | 96 | 0.058 | -0.45 |
| 5 | 2023-08-17 -> 2024-08-17 | 104 | 0.602 | 9.46 |
| 6 | 2024-08-17 -> 2025-08-17 | 110 | -2.78 | -37.24 |


## FREQ38 | B_freq_isolation_BC8 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=89, cooldown_bars=168, expansion_mult=1.0, sl_mult=2.0, time_exit_bars=168, tp_mult=3.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 388, min trades/window: 59
- OOS Sharpe: -0.421 (buy&hold: 0.956, delta: -1.378)
- OOS Sortino: -0.173
- OOS win rate: 0.441 (195 discrete trades)
- OOS max drawdown: 46.62%
- OOS total return: -40.48% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.44 (worst trade -8.733%, avg losing trade -2.539%)
- Max consecutive losing trades: 4

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 59 | PASS |
| `min_oos_trades_total` | 120 | 388 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.421 | FAIL |
| `min_oos_sortino` | 1.0 | -0.173 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.441 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 46.62 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.44 | PASS |
| `max_consecutive_losing_trades` | 11 | 4 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 62 | 0.066 | -0.46 |
| 2 | 2020-08-17 -> 2021-08-17 | 66 | 0.096 | -0.68 |
| 3 | 2021-08-17 -> 2022-08-17 | 59 | -0.215 | -5.23 |
| 4 | 2022-08-17 -> 2023-08-17 | 65 | -1.211 | -14.83 |
| 5 | 2023-08-17 -> 2024-08-17 | 68 | -0.635 | -8.28 |
| 6 | 2024-08-17 -> 2025-08-17 | 68 | -1.49 | -18.68 |


## FREQ39 | B_freq_isolation_BC8 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=89, cooldown_bars=336, expansion_mult=1.0, sl_mult=2.0, time_exit_bars=168, tp_mult=3.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 245, min trades/window: 38
- OOS Sharpe: -0.373 (buy&hold: 0.956, delta: -1.329)
- OOS Sortino: -0.114
- OOS win rate: 0.4309 (123 discrete trades)
- OOS max drawdown: 39.18%
- OOS total return: -32.63% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.21 (worst trade -8.258%, avg losing trade -2.576%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 38 | PASS |
| `min_oos_trades_total` | 120 | 245 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.373 | FAIL |
| `min_oos_sortino` | 1.0 | -0.114 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4309 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 39.18 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.21 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 38 | -0.801 | -12.13 |
| 2 | 2020-08-17 -> 2021-08-17 | 42 | 0.03 | -1.67 |
| 3 | 2021-08-17 -> 2022-08-17 | 40 | 0.491 | 6.96 |
| 4 | 2022-08-17 -> 2023-08-17 | 39 | -1.665 | -15.77 |
| 5 | 2023-08-17 -> 2024-08-17 | 42 | -0.485 | -6.16 |
| 6 | 2024-08-17 -> 2025-08-17 | 44 | -0.724 | -7.76 |


## FREQ40 | B_freq_isolation_BC8 | 805b89d2

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate. Unchanged from the parent atr_volatility family -- only parameter ranges and the new cooldown_bars entry throttle are new.
- Params: `atr_period=14, channel_period=89, cooldown_bars=720, expansion_mult=1.0, sl_mult=2.0, time_exit_bars=168, tp_mult=3.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 132, min trades/window: 22
- OOS Sharpe: -0.053 (buy&hold: 0.956, delta: -1.01)
- OOS Sortino: -0.016
- OOS win rate: 0.4242 (66 discrete trades)
- OOS max drawdown: 36.02%
- OOS total return: -9.06% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.02 (worst trade -8.733%, avg losing trade -2.89%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 22 | PASS |
| `min_oos_trades_total` | 120 | 132 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.053 | FAIL |
| `min_oos_sortino` | 1.0 | -0.016 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4242 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 36.02 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.02 | PASS |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 22 | 1.249 | 31.51 |
| 2 | 2020-08-17 -> 2021-08-17 | 22 | -1.62 | -19.07 |
| 3 | 2021-08-17 -> 2022-08-17 | 22 | -1.061 | -11.27 |
| 4 | 2022-08-17 -> 2023-08-17 | 22 | 0.014 | -0.26 |
| 5 | 2023-08-17 -> 2024-08-17 | 22 | 1.374 | 13.19 |
| 6 | 2024-08-17 -> 2025-08-17 | 22 | -1.891 | -14.7 |


---

## 2026-08-05 — Deep-dive closed: 0/180 PASS, frequency-isolation findings

**Verdict: 0/180 PASS.** No looser than the parent screen's 0/100 -- the
wider parameter range and the explicit frequency throttle did not surface
a passing variant. Reporting honestly per the pre-registration rule.

**Universal failures (180/180):** `min_oos_sharpe`, `min_oos_sortino`,
`max_oos_drawdown_pct`. `min_windows_positive_sharpe_frac` failed on
174/180, `min_oos_win_rate` on 169/180. The trade-count floors
(`min_oos_trades_per_window`, `min_oos_trades_total`) failed on only
43/180 and 33/180 respectively -- not the dominant constraint, but no
longer negligible the way it was in the parent screen (3/100), because
Block B deliberately pushes cooldown_bars up to 720 and some Block A
points land on very long channels -- see the near-miss caveat below.

**Does trade frequency explain the parent screen's 90%+ drawdowns?
Partly, and it's a real, quantified effect:**

- Across all 180 variants: corr(total OOS trades, Sharpe) = **-0.365**,
  corr(total OOS trades, max drawdown%) = **+0.73**. Averaged by trade-count
  bucket: 0-100 trades -> Sharpe +0.10 / dd 36.7%; 100-300 -> -0.19 / 46.0%;
  300-600 -> -0.17 / 56.7%; 600-1000 -> -0.18 / 67.4%; 1000+ -> **-0.53 /
  88.6%**. Drawdown scales almost linearly with trade count -- exactly the
  compounding/cost-bleed mechanism this deep-dive set out to test.

**But: does throttling frequency on a fixed signal convert it into a
passing edge? No, in 7 of 8 matched base combos.** Block B holds every
signal parameter fixed and varies only `cooldown_bars` (0/72/168/336/720)
-- the cleanest test available, since the throttle cannot change what
counts as a breakout, only how often the strategy may act on one.

| Base combo | Sharpe @ cooldown=0 | Sharpe @ 72 | @ 168 | @ 336 | @ 720 | Monotonic improvement? |
|---|---|---|---|---|---|---|
| BC1 (ATV15-like) | +0.298 | +0.289 | -0.605 | -0.327 | +0.011 | No -- dips hard mid-range, never re-clears the cooldown=0 starting point |
| BC2 (ATV17-like) | +0.123 | -0.536 | -0.882 | -0.727 | -0.332 | No -- monotonically worse until the last point, stays negative throughout |
| BC3 (ATV19-like) | +0.019 | -0.277 | -0.408 | +0.082 | -0.497 | No -- non-monotonic noise around zero |
| BC4 (ATV01-like, worst in parent) | -0.446 | -0.462 | -1.052 | -0.908 | -0.058 | No -- stays negative at every level |
| BC5 (new, channel=200) | +0.187 | -0.051 | -0.215 | +0.079 | -0.209 | No -- non-monotonic, never beats cooldown=0 |
| BC6 (new, channel=300, strict filter) | +0.297 | +0.626 | +0.626 | +0.626 | +0.612 | **Yes**, but see caveat below |
| BC7 (short ATR period) | -0.354 | -0.521 | -0.864 | -0.732 | -0.429 | No -- stays negative throughout |
| BC8 (no vol filter) | -0.179 | -0.253 | -0.421 | -0.373 | -0.053 | No -- stays negative throughout |

Drawdown, by contrast, falls with cooldown in essentially every base combo
(e.g. BC4: 91.8% -> 58.6% -> 72.2% -> 57.1% -> **19.2%**) -- the mechanical
cost/compounding effect is real and consistent. Risk-adjusted return
mostly is not rescued by it. **Conclusion: transaction-cost bleed explains
the shape of the drawdown blowout, but for 7 of 8 signal configurations
tested, the underlying edge is too weak (often negative) for reducing
trade frequency to convert it into a passing strategy.** Throttling a
mediocre signal produces a less-active mediocre signal, not a good one.

**BC6 is the one apparent exception, with a caveat that matters more than
the headline number.** FREQ27/28/29 (cooldown 72/168/336, all three
produced byte-identical results: Sharpe +0.626, Sortino +0.131, drawdown
30.3%, win rate 56%, 50 trades, 5/6 windows positive) is the best result
in the entire 280-variant program (parent's 100 + this deep-dive's 180)
-- and still fails `min_oos_sharpe` (0.626 vs 1.0), `min_oos_sortino`
(0.131 vs 1.0, badly -- downside deviation is proportionally much larger
than overall volatility here), `max_oos_drawdown_pct` (30.3% vs 10.0%),
and its per-window trade count (min 4/window) fails
`min_oos_trades_per_window` outright. The identical numbers across three
cooldown levels are themselves informative: channel_period=300 already
trades so rarely that 72/168/336-bar cooldowns never bound -- the
improvement over cooldown=0 came from removing ~10 trades once, not from
a graduated frequency/quality tradeoff. This is signal-parameter quality
(a very long lookback + a strict volatility filter), not evidence that
the cooldown throttle itself is doing useful work.

**A separate near-miss cluster on drawdown is a small-sample artifact, not
a finding.** WIDE124/129/134/139 cluster at Sharpe +0.40-0.42 and drawdown
10.7-11.4% -- tantalizingly close to the 10% ceiling. All four have
`oos_trades_per_window_min = 0`: at least one of the six OOS windows
produced zero trades. A strategy that only sometimes trades over a 12-month
window is not a strategy with a small, stable drawdown -- it's a strategy
whose apparent Sharpe is being computed on 20-26 trades total, unevenly
distributed, exactly the tiny-sample noise `min_oos_trades_per_window`
exists to catch. All four correctly KILL on that condition independent of
their headline numbers.

**Net assessment:** the wider parameter range (channel_period up to 300,
atr_period 7-28, expansion_mult up to 2.2) did surface a materially better
single result than the parent's 20-point sweep (BC6's +0.626 vs ATV15's
+0.298 Sharpe), consistent with the parent grid having been cut off before
the signal-quality/frequency tradeoff peaked. But "materially better than
the parent's best" is not the same as "clears the gate" -- BC6 is still a
clear, multi-condition KILL, and the frequency-isolation experiment shows
that for 7 of 8 tested signal configurations, no amount of throttling
turns a negative-edge breakout rule into a positive one. Cost bleed is a
real amplifier of the drawdown problem; it is not the whole problem.
