# KILL_LOG — DCA bidirectional screen

Append-only. Every one of the 100 pre-registered variants gets exactly one
entry here, PASS or KILL, no omissions, in the order run_screen.py runs
them. Never edit or delete a past entry — a revisited variant gets a new
entry with a new name.

This is a separate, new lineage. It does not touch, append to, or replace:
- `/home/deploy/FlinkTrade/KILL_LOG.md` (root) — the live S5 DCA bot's own log.
- `research/KILL_LOG.md` — the general research-program shared log.
- `research/dca_harness/` — the original DCA backtest harness (reused read-only).

See `gate.json` for the pass criteria (calibrated against
`baseline_stats.json`, the live S5 DCA rule's own historical performance)
and `variants.py` for the 100 pre-registered variant definitions.

---

---

## Run — 2026-08-05 — commit 4e8a7d31

100 variants, gate.json walk-forward config: is=24m / oos=12m / step=12m over 2017-08-17 -> 2026-07-31.


## TR01 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=9, regime_period=100, sl_mult=1.5, slow_period=21, time_exit_bars=72, tp_mult=3.0`
- OOS windows: 6, total OOS trades: 1783, min trades/window: 275
- OOS Sharpe: -0.777 (buy&hold: 0.956, delta: -1.733)
- OOS Sortino: -0.629
- OOS win rate: 0.3892 (948 discrete trades)
- OOS max drawdown: 88.25%
- OOS total return: -84.95% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 6.04 (worst trade -11.151%, avg losing trade -1.846%)
- Max consecutive losing trades: 12

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 275 | PASS |
| `min_oos_trades_total` | 120 | 1783 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.777 | FAIL |
| `min_oos_sortino` | 1.0 | -0.629 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3892 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 88.25 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 6.04 | FAIL |
| `max_consecutive_losing_trades` | 11 | 12 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 275 | -0.994 | -36.18 |
| 2 | 2020-08-17 -> 2021-08-17 | 292 | 1.559 | 79.81 |
| 3 | 2021-08-17 -> 2022-08-17 | 334 | -3.036 | -71.33 |
| 4 | 2022-08-17 -> 2023-08-17 | 302 | -2.104 | -43.45 |
| 5 | 2023-08-17 -> 2024-08-17 | 303 | -0.109 | -5.62 |
| 6 | 2024-08-17 -> 2025-08-17 | 277 | -0.517 | -14.28 |


## TR02 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=9, regime_period=100, sl_mult=2.0, slow_period=26, time_exit_bars=72, tp_mult=3.0`
- OOS windows: 6, total OOS trades: 1490, min trades/window: 222
- OOS Sharpe: -0.841 (buy&hold: 0.956, delta: -1.798)
- OOS Sortino: -0.691
- OOS win rate: 0.4243 (799 discrete trades)
- OOS max drawdown: 90.62%
- OOS total return: -86.65% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.14 (worst trade -9.224%, avg losing trade -2.229%)
- Max consecutive losing trades: 14

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 222 | PASS |
| `min_oos_trades_total` | 120 | 1490 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.841 | FAIL |
| `min_oos_sortino` | 1.0 | -0.691 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4243 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 90.62 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.14 | PASS |
| `max_consecutive_losing_trades` | 11 | 14 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 231 | -1.246 | -38.25 |
| 2 | 2020-08-17 -> 2021-08-17 | 250 | 1.588 | 81.97 |
| 3 | 2021-08-17 -> 2022-08-17 | 274 | -2.194 | -60.18 |
| 4 | 2022-08-17 -> 2023-08-17 | 260 | -3.224 | -58.51 |
| 5 | 2023-08-17 -> 2024-08-17 | 253 | 0.164 | 0.76 |
| 6 | 2024-08-17 -> 2025-08-17 | 222 | -1.178 | -28.62 |


## TR03 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=9, regime_period=100, sl_mult=3.0, slow_period=50, time_exit_bars=72, tp_mult=3.0`
- OOS windows: 6, total OOS trades: 1117, min trades/window: 163
- OOS Sharpe: -0.715 (buy&hold: 0.956, delta: -1.672)
- OOS Sortino: -0.575
- OOS win rate: 0.5103 (584 discrete trades)
- OOS max drawdown: 84.99%
- OOS total return: -81.91% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 3.87 (worst trade -11.337%, avg losing trade -2.933%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 163 | PASS |
| `min_oos_trades_total` | 120 | 1117 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.715 | FAIL |
| `min_oos_sortino` | 1.0 | -0.575 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5103 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 84.99 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.87 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 174 | -0.441 | -17.3 |
| 2 | 2020-08-17 -> 2021-08-17 | 163 | 0.753 | 26.04 |
| 3 | 2021-08-17 -> 2022-08-17 | 187 | -2.404 | -61.49 |
| 4 | 2022-08-17 -> 2023-08-17 | 197 | -1.649 | -37.33 |
| 5 | 2023-08-17 -> 2024-08-17 | 209 | -0.453 | -14.61 |
| 6 | 2024-08-17 -> 2025-08-17 | 187 | -0.51 | -15.78 |


## TR04 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=9, regime_period=150, sl_mult=2.0, slow_period=21, time_exit_bars=72, tp_mult=3.0`
- OOS windows: 6, total OOS trades: 1514, min trades/window: 232
- OOS Sharpe: -0.68 (buy&hold: 0.956, delta: -1.637)
- OOS Sortino: -0.565
- OOS win rate: 0.434 (795 discrete trades)
- OOS max drawdown: 88.71%
- OOS total return: -81.92% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 3.81 (worst trade -8.432%, avg losing trade -2.214%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 232 | PASS |
| `min_oos_trades_total` | 120 | 1514 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.68 | FAIL |
| `min_oos_sortino` | 1.0 | -0.565 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.434 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 88.71 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.81 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 232 | -0.484 | -22.32 |
| 2 | 2020-08-17 -> 2021-08-17 | 254 | 1.644 | 86.39 |
| 3 | 2021-08-17 -> 2022-08-17 | 283 | -3.018 | -70.85 |
| 4 | 2022-08-17 -> 2023-08-17 | 255 | -2.126 | -44.56 |
| 5 | 2023-08-17 -> 2024-08-17 | 255 | -0.575 | -17.13 |
| 6 | 2024-08-17 -> 2025-08-17 | 235 | -0.166 | -6.76 |


## TR05 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=9, regime_period=150, sl_mult=3.0, slow_period=26, time_exit_bars=72, tp_mult=4.0`
- OOS windows: 6, total OOS trades: 1181, min trades/window: 179
- OOS Sharpe: -0.573 (buy&hold: 0.956, delta: -1.529)
- OOS Sortino: -0.495
- OOS win rate: 0.4562 (605 discrete trades)
- OOS max drawdown: 84.51%
- OOS total return: -79.76% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.28 (worst trade -12.017%, avg losing trade -2.809%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 179 | PASS |
| `min_oos_trades_total` | 120 | 1181 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.573 | FAIL |
| `min_oos_sortino` | 1.0 | -0.495 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4562 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 84.51 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.28 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 189 | -0.15 | -10.8 |
| 2 | 2020-08-17 -> 2021-08-17 | 189 | 0.751 | 27.7 |
| 3 | 2021-08-17 -> 2022-08-17 | 220 | -1.902 | -58.6 |
| 4 | 2022-08-17 -> 2023-08-17 | 204 | -1.846 | -42.49 |
| 5 | 2023-08-17 -> 2024-08-17 | 200 | -0.735 | -21.68 |
| 6 | 2024-08-17 -> 2025-08-17 | 179 | -0.04 | -4.69 |


## TR06 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=9, regime_period=200, sl_mult=1.5, slow_period=50, time_exit_bars=72, tp_mult=4.0`
- OOS windows: 6, total OOS trades: 1240, min trades/window: 185
- OOS Sharpe: -0.818 (buy&hold: 0.956, delta: -1.775)
- OOS Sortino: -0.619
- OOS win rate: 0.339 (643 discrete trades)
- OOS max drawdown: 86.15%
- OOS total return: -81.83% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.14 (worst trade -7.553%, avg losing trade -1.826%)
- Max consecutive losing trades: 20

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 185 | PASS |
| `min_oos_trades_total` | 120 | 1240 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.818 | FAIL |
| `min_oos_sortino` | 1.0 | -0.619 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.339 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 86.15 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.14 | PASS |
| `max_consecutive_losing_trades` | 11 | 20 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 188 | -0.704 | -21.34 |
| 2 | 2020-08-17 -> 2021-08-17 | 185 | 1.219 | 50.4 |
| 3 | 2021-08-17 -> 2022-08-17 | 224 | -1.83 | -47.71 |
| 4 | 2022-08-17 -> 2023-08-17 | 227 | -1.801 | -36.25 |
| 5 | 2023-08-17 -> 2024-08-17 | 204 | -1.134 | -27.37 |
| 6 | 2024-08-17 -> 2025-08-17 | 212 | -1.839 | -36.57 |


## TR07 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=9, regime_period=200, sl_mult=3.0, slow_period=21, time_exit_bars=72, tp_mult=4.0`
- OOS windows: 6, total OOS trades: 1249, min trades/window: 184
- OOS Sharpe: -0.709 (buy&hold: 0.956, delta: -1.666)
- OOS Sortino: -0.61
- OOS win rate: 0.4583 (635 discrete trades)
- OOS max drawdown: 89.32%
- OOS total return: -86.6% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 3.06 (worst trade -8.684%, avg losing trade -2.836%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 184 | PASS |
| `min_oos_trades_total` | 120 | 1249 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.709 | FAIL |
| `min_oos_sortino` | 1.0 | -0.61 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4583 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 89.32 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.06 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 184 | -0.71 | -31.89 |
| 2 | 2020-08-17 -> 2021-08-17 | 206 | 1.059 | 50.84 |
| 3 | 2021-08-17 -> 2022-08-17 | 235 | -3.092 | -74.26 |
| 4 | 2022-08-17 -> 2023-08-17 | 210 | -0.702 | -20.81 |
| 5 | 2023-08-17 -> 2024-08-17 | 212 | -0.935 | -26.47 |
| 6 | 2024-08-17 -> 2025-08-17 | 202 | -0.378 | -12.98 |


## TR08 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=12, regime_period=100, sl_mult=1.5, slow_period=26, time_exit_bars=72, tp_mult=5.0`
- OOS windows: 6, total OOS trades: 1542, min trades/window: 237
- OOS Sharpe: -0.779 (buy&hold: 0.956, delta: -1.735)
- OOS Sortino: -0.691
- OOS win rate: 0.3162 (816 discrete trades)
- OOS max drawdown: 91.96%
- OOS total return: -87.67% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 5.1 (worst trade -9.224%, avg losing trade -1.808%)
- Max consecutive losing trades: 17

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 237 | PASS |
| `min_oos_trades_total` | 120 | 1542 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.779 | FAIL |
| `min_oos_sortino` | 1.0 | -0.691 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3162 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 91.96 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.1 | FAIL |
| `max_consecutive_losing_trades` | 11 | 17 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 255 | -0.404 | -20.31 |
| 2 | 2020-08-17 -> 2021-08-17 | 237 | 1.055 | 48.2 |
| 3 | 2021-08-17 -> 2022-08-17 | 256 | -1.11 | -41.82 |
| 4 | 2022-08-17 -> 2023-08-17 | 275 | -1.891 | -43.35 |
| 5 | 2023-08-17 -> 2024-08-17 | 252 | -1.206 | -33.15 |
| 6 | 2024-08-17 -> 2025-08-17 | 267 | -2.576 | -52.62 |


## TR09 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=12, regime_period=100, sl_mult=2.0, slow_period=50, time_exit_bars=72, tp_mult=5.0`
- OOS windows: 6, total OOS trades: 1253, min trades/window: 179
- OOS Sharpe: -0.609 (buy&hold: 0.956, delta: -1.566)
- OOS Sortino: -0.549
- OOS win rate: 0.3726 (671 discrete trades)
- OOS max drawdown: 89.25%
- OOS total return: -81.09% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.49 (worst trade -7.704%, avg losing trade -2.206%)
- Max consecutive losing trades: 15

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 179 | PASS |
| `min_oos_trades_total` | 120 | 1253 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.609 | FAIL |
| `min_oos_sortino` | 1.0 | -0.549 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3726 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 89.25 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.49 | PASS |
| `max_consecutive_losing_trades` | 11 | 15 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 179 | 0.263 | 3.27 |
| 2 | 2020-08-17 -> 2021-08-17 | 197 | 0.986 | 43.56 |
| 3 | 2021-08-17 -> 2022-08-17 | 206 | -0.495 | -24.23 |
| 4 | 2022-08-17 -> 2023-08-17 | 241 | -1.707 | -39.88 |
| 5 | 2023-08-17 -> 2024-08-17 | 212 | -1.615 | -40.38 |
| 6 | 2024-08-17 -> 2025-08-17 | 218 | -2.57 | -53.04 |


## TR10 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=12, regime_period=150, sl_mult=1.5, slow_period=21, time_exit_bars=72, tp_mult=5.0`
- OOS windows: 6, total OOS trades: 1513, min trades/window: 234
- OOS Sharpe: -0.466 (buy&hold: 0.956, delta: -1.423)
- OOS Sortino: -0.411
- OOS win rate: 0.3237 (797 discrete trades)
- OOS max drawdown: 89.23%
- OOS total return: -76.95% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 6.72 (worst trade -12.003%, avg losing trade -1.785%)
- Max consecutive losing trades: 17

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 234 | PASS |
| `min_oos_trades_total` | 120 | 1513 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.466 | FAIL |
| `min_oos_sortino` | 1.0 | -0.411 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3237 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 89.23 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 6.72 | FAIL |
| `max_consecutive_losing_trades` | 11 | 17 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 241 | -0.083 | -11.85 |
| 2 | 2020-08-17 -> 2021-08-17 | 234 | 1.859 | 125.72 |
| 3 | 2021-08-17 -> 2022-08-17 | 270 | -1.915 | -58.31 |
| 4 | 2022-08-17 -> 2023-08-17 | 277 | -2.437 | -50.05 |
| 5 | 2023-08-17 -> 2024-08-17 | 237 | -0.673 | -21.02 |
| 6 | 2024-08-17 -> 2025-08-17 | 254 | -1.134 | -29.56 |


## TR11 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=12, regime_period=150, sl_mult=2.0, slow_period=26, time_exit_bars=168, tp_mult=3.0`
- OOS windows: 6, total OOS trades: 1285, min trades/window: 202
- OOS Sharpe: -0.4 (buy&hold: 0.956, delta: -1.356)
- OOS Sortino: -0.333
- OOS win rate: 0.4423 (676 discrete trades)
- OOS max drawdown: 77.55%
- OOS total return: -65.58% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 3.6 (worst trade -8.432%, avg losing trade -2.345%)
- Max consecutive losing trades: 14

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 202 | PASS |
| `min_oos_trades_total` | 120 | 1285 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.4 | FAIL |
| `min_oos_sortino` | 1.0 | -0.333 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4423 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 77.55 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.6 | PASS |
| `max_consecutive_losing_trades` | 11 | 14 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 202 | -0.546 | -20.03 |
| 2 | 2020-08-17 -> 2021-08-17 | 213 | 0.937 | 34.94 |
| 3 | 2021-08-17 -> 2022-08-17 | 227 | -0.049 | -8.33 |
| 4 | 2022-08-17 -> 2023-08-17 | 209 | -1.597 | -37.18 |
| 5 | 2023-08-17 -> 2024-08-17 | 216 | 0.247 | 3.1 |
| 6 | 2024-08-17 -> 2025-08-17 | 218 | -2.316 | -46.27 |


## TR12 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=12, regime_period=150, sl_mult=3.0, slow_period=50, time_exit_bars=168, tp_mult=3.0`
- OOS windows: 6, total OOS trades: 881, min trades/window: 131
- OOS Sharpe: -0.318 (buy&hold: 0.956, delta: -1.275)
- OOS Sortino: -0.253
- OOS win rate: 0.5218 (458 discrete trades)
- OOS max drawdown: 80.06%
- OOS total return: -58.64% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 3.38 (worst trade -11.172%, avg losing trade -3.306%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 131 | PASS |
| `min_oos_trades_total` | 120 | 881 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.318 | FAIL |
| `min_oos_sortino` | 1.0 | -0.253 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5218 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 80.06 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.38 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 131 | -0.339 | -14.42 |
| 2 | 2020-08-17 -> 2021-08-17 | 136 | 2.122 | 110.31 |
| 3 | 2021-08-17 -> 2022-08-17 | 153 | -0.602 | -24.7 |
| 4 | 2022-08-17 -> 2023-08-17 | 160 | -2.182 | -44.33 |
| 5 | 2023-08-17 -> 2024-08-17 | 152 | -1.148 | -28.38 |
| 6 | 2024-08-17 -> 2025-08-17 | 149 | -0.886 | -23.46 |


## TR13 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=12, regime_period=200, sl_mult=2.0, slow_period=21, time_exit_bars=168, tp_mult=3.0`
- OOS windows: 6, total OOS trades: 1321, min trades/window: 207
- OOS Sharpe: -0.771 (buy&hold: 0.956, delta: -1.727)
- OOS Sortino: -0.616
- OOS win rate: 0.4342 (691 discrete trades)
- OOS max drawdown: 85.23%
- OOS total return: -84.49% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.89 (worst trade -12.003%, avg losing trade -2.456%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 207 | PASS |
| `min_oos_trades_total` | 120 | 1321 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.771 | FAIL |
| `min_oos_sortino` | 1.0 | -0.616 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4342 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 85.23 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.89 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 207 | -1.336 | -41.94 |
| 2 | 2020-08-17 -> 2021-08-17 | 223 | 0.988 | 40.0 |
| 3 | 2021-08-17 -> 2022-08-17 | 249 | -2.38 | -61.77 |
| 4 | 2022-08-17 -> 2023-08-17 | 208 | -1.576 | -36.52 |
| 5 | 2023-08-17 -> 2024-08-17 | 217 | 0.283 | 4.04 |
| 6 | 2024-08-17 -> 2025-08-17 | 217 | -0.986 | -24.44 |


## TR14 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=12, regime_period=200, sl_mult=3.0, slow_period=26, time_exit_bars=168, tp_mult=3.0`
- OOS windows: 6, total OOS trades: 1035, min trades/window: 159
- OOS Sharpe: -0.248 (buy&hold: 0.956, delta: -1.204)
- OOS Sortino: -0.209
- OOS win rate: 0.5226 (530 discrete trades)
- OOS max drawdown: 77.17%
- OOS total return: -56.61% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 2.7 (worst trade -8.79%, avg losing trade -3.255%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 159 | PASS |
| `min_oos_trades_total` | 120 | 1035 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.248 | FAIL |
| `min_oos_sortino` | 1.0 | -0.209 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5226 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 77.17 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.7 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 165 | -0.965 | -31.83 |
| 2 | 2020-08-17 -> 2021-08-17 | 168 | 2.336 | 154.18 |
| 3 | 2021-08-17 -> 2022-08-17 | 192 | -1.72 | -52.04 |
| 4 | 2022-08-17 -> 2023-08-17 | 165 | -0.897 | -25.07 |
| 5 | 2023-08-17 -> 2024-08-17 | 186 | -0.371 | -11.85 |
| 6 | 2024-08-17 -> 2025-08-17 | 159 | -0.715 | -20.95 |


## TR15 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=20, regime_period=100, sl_mult=1.5, slow_period=50, time_exit_bars=168, tp_mult=4.0`
- OOS windows: 6, total OOS trades: 1313, min trades/window: 184
- OOS Sharpe: -0.879 (buy&hold: 0.956, delta: -1.836)
- OOS Sortino: -0.737
- OOS win rate: 0.324 (682 discrete trades)
- OOS max drawdown: 92.83%
- OOS total return: -88.01% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.29 (worst trade -8.398%, avg losing trade -1.96%)
- Max consecutive losing trades: 15

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 184 | PASS |
| `min_oos_trades_total` | 120 | 1313 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.879 | FAIL |
| `min_oos_sortino` | 1.0 | -0.737 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.324 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 92.83 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.29 | PASS |
| `max_consecutive_losing_trades` | 11 | 15 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 184 | 0.856 | 26.95 |
| 2 | 2020-08-17 -> 2021-08-17 | 205 | -0.556 | -29.91 |
| 3 | 2021-08-17 -> 2022-08-17 | 251 | -1.202 | -41.07 |
| 4 | 2022-08-17 -> 2023-08-17 | 209 | -1.855 | -39.57 |
| 5 | 2023-08-17 -> 2024-08-17 | 211 | -1.605 | -37.38 |
| 6 | 2024-08-17 -> 2025-08-17 | 253 | -1.738 | -39.56 |


## TR16 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=20, regime_period=100, sl_mult=3.0, slow_period=21, time_exit_bars=168, tp_mult=4.0`
- OOS windows: 6, total OOS trades: 963, min trades/window: 136
- OOS Sharpe: -0.169 (buy&hold: 0.956, delta: -1.126)
- OOS Sortino: -0.153
- OOS win rate: 0.4751 (503 discrete trades)
- OOS max drawdown: 76.33%
- OOS total return: -56.11% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.62 (worst trade -12.017%, avg losing trade -3.322%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 136 | PASS |
| `min_oos_trades_total` | 120 | 963 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.169 | FAIL |
| `min_oos_sortino` | 1.0 | -0.153 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4751 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 76.33 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.62 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 136 | 0.392 | 8.13 |
| 2 | 2020-08-17 -> 2021-08-17 | 160 | 0.613 | 19.96 |
| 3 | 2021-08-17 -> 2022-08-17 | 172 | -0.559 | -27.4 |
| 4 | 2022-08-17 -> 2023-08-17 | 171 | -2.051 | -48.41 |
| 5 | 2023-08-17 -> 2024-08-17 | 167 | -0.213 | -9.83 |
| 6 | 2024-08-17 -> 2025-08-17 | 157 | 0.161 | 0.19 |


## TR17 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=20, regime_period=150, sl_mult=1.5, slow_period=26, time_exit_bars=168, tp_mult=4.0`
- OOS windows: 6, total OOS trades: 1234, min trades/window: 185
- OOS Sharpe: -0.756 (buy&hold: 0.956, delta: -1.712)
- OOS Sortino: -0.603
- OOS win rate: 0.3281 (643 discrete trades)
- OOS max drawdown: 85.7%
- OOS total return: -81.59% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 4.48 (worst trade -8.509%, avg losing trade -1.901%)
- Max consecutive losing trades: 13

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 185 | PASS |
| `min_oos_trades_total` | 120 | 1234 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.756 | FAIL |
| `min_oos_sortino` | 1.0 | -0.603 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3281 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 85.7 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.48 | PASS |
| `max_consecutive_losing_trades` | 11 | 13 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 198 | -0.203 | -10.86 |
| 2 | 2020-08-17 -> 2021-08-17 | 185 | -0.305 | -18.51 |
| 3 | 2021-08-17 -> 2022-08-17 | 209 | -0.606 | -23.95 |
| 4 | 2022-08-17 -> 2023-08-17 | 233 | -1.317 | -30.76 |
| 5 | 2023-08-17 -> 2024-08-17 | 194 | -0.732 | -19.32 |
| 6 | 2024-08-17 -> 2025-08-17 | 215 | -1.964 | -40.33 |


## TR18 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=20, regime_period=150, sl_mult=2.0, slow_period=50, time_exit_bars=168, tp_mult=5.0`
- OOS windows: 6, total OOS trades: 907, min trades/window: 124
- OOS Sharpe: -0.777 (buy&hold: 0.956, delta: -1.734)
- OOS Sortino: -0.658
- OOS win rate: 0.3354 (477 discrete trades)
- OOS max drawdown: 90.16%
- OOS total return: -85.33% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 2.84 (worst trade -6.804%, avg losing trade -2.393%)
- Max consecutive losing trades: 13

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 124 | PASS |
| `min_oos_trades_total` | 120 | 907 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.777 | FAIL |
| `min_oos_sortino` | 1.0 | -0.658 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3354 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 90.16 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 2.84 | PASS |
| `max_consecutive_losing_trades` | 11 | 13 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 132 | 0.682 | 18.27 |
| 2 | 2020-08-17 -> 2021-08-17 | 124 | -0.444 | -26.86 |
| 3 | 2021-08-17 -> 2022-08-17 | 151 | -1.528 | -48.98 |
| 4 | 2022-08-17 -> 2023-08-17 | 154 | -1.334 | -31.59 |
| 5 | 2023-08-17 -> 2024-08-17 | 172 | -2.167 | -45.94 |
| 6 | 2024-08-17 -> 2025-08-17 | 174 | -0.249 | -10.1 |


## TR19 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=20, regime_period=200, sl_mult=1.5, slow_period=21, time_exit_bars=168, tp_mult=5.0`
- OOS windows: 6, total OOS trades: 1208, min trades/window: 187
- OOS Sharpe: -0.752 (buy&hold: 0.956, delta: -1.709)
- OOS Sortino: -0.62
- OOS win rate: 0.2994 (628 discrete trades)
- OOS max drawdown: 85.19%
- OOS total return: -84.83% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.44 (worst trade -8.509%, avg losing trade -1.918%)
- Max consecutive losing trades: 14

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 187 | PASS |
| `min_oos_trades_total` | 120 | 1208 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.752 | FAIL |
| `min_oos_sortino` | 1.0 | -0.62 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.2994 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 85.19 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.44 | PASS |
| `max_consecutive_losing_trades` | 11 | 14 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 188 | -1.292 | -41.06 |
| 2 | 2020-08-17 -> 2021-08-17 | 187 | 0.01 | -10.02 |
| 3 | 2021-08-17 -> 2022-08-17 | 209 | -1.063 | -36.73 |
| 4 | 2022-08-17 -> 2023-08-17 | 219 | -0.54 | -15.86 |
| 5 | 2023-08-17 -> 2024-08-17 | 207 | -0.542 | -17.74 |
| 6 | 2024-08-17 -> 2025-08-17 | 198 | -1.562 | -34.7 |


## TR20 | trend_regime | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when close>EMA(regime_period) AND fast EMA crosses above slow EMA. Short only when close<EMA(regime_period) AND fast EMA crosses below slow EMA. Identical test mirrored for both sides.
- Params: `fast_period=20, regime_period=200, sl_mult=2.0, slow_period=26, time_exit_bars=168, tp_mult=5.0`
- OOS windows: 6, total OOS trades: 1005, min trades/window: 146
- OOS Sharpe: -0.579 (buy&hold: 0.956, delta: -1.536)
- OOS Sortino: -0.486
- OOS win rate: 0.3462 (520 discrete trades)
- OOS max drawdown: 81.31%
- OOS total return: -79.61% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 5.05 (worst trade -12.04%, avg losing trade -2.383%)
- Max consecutive losing trades: 12

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 146 | PASS |
| `min_oos_trades_total` | 120 | 1005 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.579 | FAIL |
| `min_oos_sortino` | 1.0 | -0.486 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3462 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 81.31 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.05 | FAIL |
| `max_consecutive_losing_trades` | 11 | 12 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 156 | -1.21 | -41.14 |
| 2 | 2020-08-17 -> 2021-08-17 | 146 | 0.637 | 20.93 |
| 3 | 2021-08-17 -> 2022-08-17 | 172 | 0.294 | 4.01 |
| 4 | 2022-08-17 -> 2023-08-17 | 177 | -1.713 | -39.27 |
| 5 | 2023-08-17 -> 2024-08-17 | 174 | -1.087 | -28.84 |
| 6 | 2024-08-17 -> 2025-08-17 | 180 | -1.545 | -36.27 |


## ATV01 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=20, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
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


## ATV02 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=20, expansion_mult=1.1, sl_mult=2.0, time_exit_bars=72, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1250, min trades/window: 174
- OOS Sharpe: -0.406 (buy&hold: 0.956, delta: -1.363)
- OOS Sortino: -0.366
- OOS win rate: 0.397 (670 discrete trades)
- OOS max drawdown: 92.43%
- OOS total return: -82.93% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.75 (worst trade -12.116%, avg losing trade -2.551%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 174 | PASS |
| `min_oos_trades_total` | 120 | 1250 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.406 | FAIL |
| `min_oos_sortino` | 1.0 | -0.366 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.397 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 92.43 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.75 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 191 | 0.031 | -13.62 |
| 2 | 2020-08-17 -> 2021-08-17 | 174 | -1.105 | -54.62 |
| 3 | 2021-08-17 -> 2022-08-17 | 202 | 0.229 | -1.1 |
| 4 | 2022-08-17 -> 2023-08-17 | 233 | -0.487 | -20.76 |
| 5 | 2023-08-17 -> 2024-08-17 | 208 | -0.509 | -22.62 |
| 6 | 2024-08-17 -> 2025-08-17 | 242 | -0.794 | -28.2 |


## ATV03 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=20, expansion_mult=1.1, sl_mult=3.0, time_exit_bars=168, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1003, min trades/window: 137
- OOS Sharpe: -0.282 (buy&hold: 0.956, delta: -1.238)
- OOS Sortino: -0.281
- OOS win rate: 0.4296 (561 discrete trades)
- OOS max drawdown: 90.66%
- OOS total return: -80.79% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.33 (worst trade -15.007%, avg losing trade -3.469%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 137 | PASS |
| `min_oos_trades_total` | 120 | 1003 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.282 | FAIL |
| `min_oos_sortino` | 1.0 | -0.281 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4296 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 90.66 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.33 | PASS |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 137 | -0.127 | -24.8 |
| 2 | 2020-08-17 -> 2021-08-17 | 155 | -1.209 | -63.2 |
| 3 | 2021-08-17 -> 2022-08-17 | 172 | 0.674 | 24.63 |
| 4 | 2022-08-17 -> 2023-08-17 | 164 | -0.471 | -23.31 |
| 5 | 2023-08-17 -> 2024-08-17 | 182 | -0.181 | -12.79 |
| 6 | 2024-08-17 -> 2025-08-17 | 193 | -0.314 | -16.73 |


## ATV04 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=20, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 831, min trades/window: 104
- OOS Sharpe: -0.608 (buy&hold: 0.956, delta: -1.565)
- OOS Sortino: -0.359
- OOS win rate: 0.431 (420 discrete trades)
- OOS max drawdown: 88.74%
- OOS total return: -78.59% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.93 (worst trade -12.074%, avg losing trade -2.449%)
- Max consecutive losing trades: 14

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 104 | PASS |
| `min_oos_trades_total` | 120 | 831 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.608 | FAIL |
| `min_oos_sortino` | 1.0 | -0.359 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.431 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 88.74 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.93 | PASS |
| `max_consecutive_losing_trades` | 11 | 14 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 123 | 0.307 | 3.6 |
| 2 | 2020-08-17 -> 2021-08-17 | 104 | -2.948 | -68.02 |
| 3 | 2021-08-17 -> 2022-08-17 | 117 | 1.06 | 36.93 |
| 4 | 2022-08-17 -> 2023-08-17 | 161 | -0.339 | -10.36 |
| 5 | 2023-08-17 -> 2024-08-17 | 147 | -0.727 | -20.0 |
| 6 | 2024-08-17 -> 2025-08-17 | 179 | -1.54 | -34.19 |


## ATV05 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=20, expansion_mult=1.3, sl_mult=3.0, time_exit_bars=72, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 731, min trades/window: 87
- OOS Sharpe: -0.371 (buy&hold: 0.956, delta: -1.328)
- OOS Sortino: -0.266
- OOS win rate: 0.4105 (380 discrete trades)
- OOS max drawdown: 85.95%
- OOS total return: -75.76% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.78 (worst trade -14.691%, avg losing trade -3.074%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 87 | PASS |
| `min_oos_trades_total` | 120 | 731 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.371 | FAIL |
| `min_oos_sortino` | 1.0 | -0.266 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4105 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 85.95 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.78 | PASS |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 119 | -0.001 | -13.59 |
| 2 | 2020-08-17 -> 2021-08-17 | 87 | -0.872 | -42.02 |
| 3 | 2021-08-17 -> 2022-08-17 | 103 | 1.211 | 52.55 |
| 4 | 2022-08-17 -> 2023-08-17 | 139 | -0.981 | -28.66 |
| 5 | 2023-08-17 -> 2024-08-17 | 128 | -0.786 | -26.29 |
| 6 | 2024-08-17 -> 2025-08-17 | 155 | -1.373 | -39.69 |


## ATV06 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=20, expansion_mult=1.5, sl_mult=1.5, time_exit_bars=168, tp_mult=3.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 407, min trades/window: 48
- OOS Sharpe: -0.209 (buy&hold: 0.956, delta: -1.165)
- OOS Sortino: -0.094
- OOS win rate: 0.3575 (207 discrete trades)
- OOS max drawdown: 64.19%
- OOS total return: -44.17% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 4.37 (worst trade -12.074%, avg losing trade -2.765%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 48 | PASS |
| `min_oos_trades_total` | 120 | 407 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.209 | FAIL |
| `min_oos_sortino` | 1.0 | -0.094 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3575 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 64.19 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.37 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 59 | -0.225 | -15.33 |
| 2 | 2020-08-17 -> 2021-08-17 | 52 | -1.618 | -44.19 |
| 3 | 2021-08-17 -> 2022-08-17 | 48 | 1.315 | 37.22 |
| 4 | 2022-08-17 -> 2023-08-17 | 87 | 0.9 | 20.2 |
| 5 | 2023-08-17 -> 2024-08-17 | 81 | 0.404 | 6.68 |
| 6 | 2024-08-17 -> 2025-08-17 | 80 | -2.256 | -32.85 |


## ATV07 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=20, expansion_mult=1.5, sl_mult=3.0, time_exit_bars=72, tp_mult=2.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 389, min trades/window: 44
- OOS Sharpe: -0.269 (buy&hold: 0.956, delta: -1.225)
- OOS Sortino: -0.129
- OOS win rate: 0.4703 (202 discrete trades)
- OOS max drawdown: 75.24%
- OOS total return: -57.37% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 4.07 (worst trade -14.691%, avg losing trade -3.612%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 44 | PASS |
| `min_oos_trades_total` | 120 | 389 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.269 | FAIL |
| `min_oos_sortino` | 1.0 | -0.129 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4703 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 75.24 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.07 | PASS |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 55 | 0.565 | 16.42 |
| 2 | 2020-08-17 -> 2021-08-17 | 49 | -1.68 | -54.35 |
| 3 | 2021-08-17 -> 2022-08-17 | 44 | 0.609 | 15.62 |
| 4 | 2022-08-17 -> 2023-08-17 | 86 | 0.558 | 11.48 |
| 5 | 2023-08-17 -> 2024-08-17 | 77 | -0.794 | -20.09 |
| 6 | 2024-08-17 -> 2025-08-17 | 78 | -1.085 | -22.12 |


## ATV08 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=55, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=72, tp_mult=4.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 930, min trades/window: 130
- OOS Sharpe: -0.215 (buy&hold: 0.956, delta: -1.172)
- OOS Sortino: -0.147
- OOS win rate: 0.3675 (468 discrete trades)
- OOS max drawdown: 79.34%
- OOS total return: -57.64% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.74 (worst trade -8.258%, avg losing trade -2.206%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 130 | PASS |
| `min_oos_trades_total` | 120 | 930 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.215 | FAIL |
| `min_oos_sortino` | 1.0 | -0.147 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3675 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 79.34 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.74 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 130 | 0.904 | 38.76 |
| 2 | 2020-08-17 -> 2021-08-17 | 130 | -0.687 | -30.98 |
| 3 | 2021-08-17 -> 2022-08-17 | 144 | 0.158 | -1.16 |
| 4 | 2022-08-17 -> 2023-08-17 | 158 | 0.089 | -1.48 |
| 5 | 2023-08-17 -> 2024-08-17 | 173 | -1.503 | -36.81 |
| 6 | 2024-08-17 -> 2025-08-17 | 195 | -1.135 | -28.11 |


## ATV09 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=55, expansion_mult=1.1, sl_mult=2.0, time_exit_bars=168, tp_mult=3.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 872, min trades/window: 119
- OOS Sharpe: -0.325 (buy&hold: 0.956, delta: -1.282)
- OOS Sortino: -0.246
- OOS win rate: 0.3928 (443 discrete trades)
- OOS max drawdown: 82.34%
- OOS total return: -70.41% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.55 (worst trade -9.499%, avg losing trade -2.673%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 119 | PASS |
| `min_oos_trades_total` | 120 | 872 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.325 | FAIL |
| `min_oos_sortino` | 1.0 | -0.246 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3928 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 82.34 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.55 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 119 | 0.115 | -6.99 |
| 2 | 2020-08-17 -> 2021-08-17 | 125 | -1.281 | -49.54 |
| 3 | 2021-08-17 -> 2022-08-17 | 138 | 0.465 | 11.34 |
| 4 | 2022-08-17 -> 2023-08-17 | 142 | 0.993 | 28.39 |
| 5 | 2023-08-17 -> 2024-08-17 | 158 | -0.751 | -23.45 |
| 6 | 2024-08-17 -> 2025-08-17 | 190 | -1.9 | -42.37 |


## ATV10 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=55, expansion_mult=1.3, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 585, min trades/window: 76
- OOS Sharpe: 0.02 (buy&hold: 0.956, delta: -0.937)
- OOS Sortino: 0.009
- OOS win rate: 0.4505 (293 discrete trades)
- OOS max drawdown: 68.05%
- OOS total return: -19.95% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 5.02 (worst trade -12.074%, avg losing trade -2.407%)
- Max consecutive losing trades: 14

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 76 | PASS |
| `min_oos_trades_total` | 120 | 585 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.02 | FAIL |
| `min_oos_sortino` | 1.0 | 0.009 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4505 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 68.05 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.02 | FAIL |
| `max_consecutive_losing_trades` | 11 | 14 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 84 | 0.718 | 24.65 |
| 2 | 2020-08-17 -> 2021-08-17 | 76 | -1.743 | -46.95 |
| 3 | 2021-08-17 -> 2022-08-17 | 82 | 0.842 | 22.86 |
| 4 | 2022-08-17 -> 2023-08-17 | 109 | 1.586 | 38.02 |
| 5 | 2023-08-17 -> 2024-08-17 | 120 | -0.436 | -10.77 |
| 6 | 2024-08-17 -> 2025-08-17 | 114 | -1.086 | -19.99 |


## ATV11 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=55, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=168, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 668, min trades/window: 88
- OOS Sharpe: -0.261 (buy&hold: 0.956, delta: -1.217)
- OOS Sortino: -0.141
- OOS win rate: 0.4388 (335 discrete trades)
- OOS max drawdown: 75.84%
- OOS total return: -53.68% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 4.89 (worst trade -12.074%, avg losing trade -2.467%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 88 | PASS |
| `min_oos_trades_total` | 120 | 668 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.261 | FAIL |
| `min_oos_sortino` | 1.0 | -0.141 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4388 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 75.84 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.89 | PASS |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 100 | 0.409 | 8.72 |
| 2 | 2020-08-17 -> 2021-08-17 | 88 | -2.185 | -56.91 |
| 3 | 2021-08-17 -> 2022-08-17 | 91 | 1.398 | 49.01 |
| 4 | 2022-08-17 -> 2023-08-17 | 125 | 0.263 | 3.46 |
| 5 | 2023-08-17 -> 2024-08-17 | 124 | -0.391 | -11.35 |
| 6 | 2024-08-17 -> 2025-08-17 | 140 | -1.355 | -27.65 |


## ATV12 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=55, expansion_mult=1.3, sl_mult=3.0, time_exit_bars=168, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 568, min trades/window: 69
- OOS Sharpe: -0.045 (buy&hold: 0.956, delta: -1.001)
- OOS Sortino: -0.032
- OOS win rate: 0.4192 (291 discrete trades)
- OOS max drawdown: 72.43%
- OOS total return: -44.74% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.11 (worst trade -14.691%, avg losing trade -3.573%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 69 | PASS |
| `min_oos_trades_total` | 120 | 568 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.045 | FAIL |
| `min_oos_sortino` | 1.0 | -0.032 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4192 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 72.43 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.11 | PASS |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 84 | 0.376 | 6.01 |
| 2 | 2020-08-17 -> 2021-08-17 | 69 | -0.068 | -14.62 |
| 3 | 2021-08-17 -> 2022-08-17 | 77 | 1.689 | 81.34 |
| 4 | 2022-08-17 -> 2023-08-17 | 111 | -0.516 | -18.72 |
| 5 | 2023-08-17 -> 2024-08-17 | 107 | -1.029 | -31.11 |
| 6 | 2024-08-17 -> 2025-08-17 | 120 | -1.535 | -39.87 |


## ATV13 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=55, expansion_mult=1.5, sl_mult=2.0, time_exit_bars=72, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 336, min trades/window: 32
- OOS Sharpe: -0.147 (buy&hold: 0.956, delta: -1.104)
- OOS Sortino: -0.055
- OOS win rate: 0.432 (169 discrete trades)
- OOS max drawdown: 65.12%
- OOS total return: -34.69% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 4.18 (worst trade -12.074%, avg losing trade -2.89%)
- Max consecutive losing trades: 13

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 32 | PASS |
| `min_oos_trades_total` | 120 | 336 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.147 | FAIL |
| `min_oos_sortino` | 1.0 | -0.055 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.432 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 65.12 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.18 | PASS |
| `max_consecutive_losing_trades` | 11 | 13 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 55 | -0.001 | -7.68 |
| 2 | 2020-08-17 -> 2021-08-17 | 42 | -1.727 | -42.43 |
| 3 | 2021-08-17 -> 2022-08-17 | 32 | 2.476 | 69.52 |
| 4 | 2022-08-17 -> 2023-08-17 | 71 | 0.427 | 6.33 |
| 5 | 2023-08-17 -> 2024-08-17 | 64 | 0.313 | 4.33 |
| 6 | 2024-08-17 -> 2025-08-17 | 72 | -2.387 | -34.65 |


## ATV14 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=55, expansion_mult=1.5, sl_mult=3.0, time_exit_bars=168, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 334, min trades/window: 32
- OOS Sharpe: -0.14 (buy&hold: 0.956, delta: -1.097)
- OOS Sortino: -0.061
- OOS win rate: 0.4643 (168 discrete trades)
- OOS max drawdown: 67.55%
- OOS total return: -41.52% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 4.27 (worst trade -14.691%, avg losing trade -3.442%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 32 | PASS |
| `min_oos_trades_total` | 120 | 334 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.14 | FAIL |
| `min_oos_sortino` | 1.0 | -0.061 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4643 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 67.55 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.27 | PASS |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 50 | 0.522 | 14.15 |
| 2 | 2020-08-17 -> 2021-08-17 | 42 | -0.446 | -23.22 |
| 3 | 2021-08-17 -> 2022-08-17 | 32 | 1.481 | 43.66 |
| 4 | 2022-08-17 -> 2023-08-17 | 68 | 0.073 | -0.7 |
| 5 | 2023-08-17 -> 2024-08-17 | 70 | -1.12 | -22.01 |
| 6 | 2024-08-17 -> 2025-08-17 | 72 | -2.569 | -40.03 |


## ATV15 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=100, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=168, tp_mult=4.0, vol_ma_period=50`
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


## ATV16 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=100, expansion_mult=1.1, sl_mult=3.0, time_exit_bars=72, tp_mult=3.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 683, min trades/window: 96
- OOS Sharpe: 0.045 (buy&hold: 0.956, delta: -0.911)
- OOS Sortino: 0.032
- OOS win rate: 0.4331 (344 discrete trades)
- OOS max drawdown: 66.91%
- OOS total return: -33.13% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 4.54 (worst trade -14.178%, avg losing trade -3.121%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 96 | PASS |
| `min_oos_trades_total` | 120 | 683 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.045 | FAIL |
| `min_oos_sortino` | 1.0 | 0.032 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4331 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 66.91 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.54 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 111 | -0.044 | -16.42 |
| 2 | 2020-08-17 -> 2021-08-17 | 96 | -0.052 | -15.89 |
| 3 | 2021-08-17 -> 2022-08-17 | 104 | 0.739 | 25.04 |
| 4 | 2022-08-17 -> 2023-08-17 | 121 | -0.142 | -8.08 |
| 5 | 2023-08-17 -> 2024-08-17 | 116 | 0.6 | 14.33 |
| 6 | 2024-08-17 -> 2025-08-17 | 135 | -1.014 | -27.61 |


## ATV17 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=100, expansion_mult=1.3, sl_mult=1.5, time_exit_bars=168, tp_mult=2.0, vol_ma_period=100`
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


## ATV18 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=100, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=168, tp_mult=4.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 484, min trades/window: 66
- OOS Sharpe: -0.078 (buy&hold: 0.956, delta: -1.035)
- OOS Sortino: -0.044
- OOS win rate: 0.358 (243 discrete trades)
- OOS max drawdown: 67.19%
- OOS total return: -38.37% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 3.99 (worst trade -12.074%, avg losing trade -3.026%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 66 | PASS |
| `min_oos_trades_total` | 120 | 484 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.078 | FAIL |
| `min_oos_sortino` | 1.0 | -0.044 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.358 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 67.19 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.99 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 72 | 0.395 | 7.91 |
| 2 | 2020-08-17 -> 2021-08-17 | 66 | -1.426 | -44.41 |
| 3 | 2021-08-17 -> 2022-08-17 | 70 | 0.756 | 21.98 |
| 4 | 2022-08-17 -> 2023-08-17 | 85 | 1.271 | 34.0 |
| 5 | 2023-08-17 -> 2024-08-17 | 95 | -0.393 | -12.62 |
| 6 | 2024-08-17 -> 2025-08-17 | 96 | -1.377 | -28.08 |


## ATV19 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=100, expansion_mult=1.5, sl_mult=1.5, time_exit_bars=72, tp_mult=3.0, vol_ma_period=100`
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


## ATV20 | atr_volatility | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a channel_period-bar-high breakout while ATR% is expanding (> expansion_mult x its own rolling mean). Short only on the mirrored channel_period-bar-low breakdown under the identical volatility gate.
- Params: `atr_period=14, channel_period=100, expansion_mult=1.5, sl_mult=2.0, time_exit_bars=168, tp_mult=2.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 299, min trades/window: 32
- OOS Sharpe: -0.021 (buy&hold: 0.956, delta: -0.977)
- OOS Sortino: -0.008
- OOS win rate: 0.4467 (150 discrete trades)
- OOS max drawdown: 60.94%
- OOS total return: -20.27% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 3.94 (worst trade -12.074%, avg losing trade -3.067%)
- Max consecutive losing trades: 5

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 32 | PASS |
| `min_oos_trades_total` | 120 | 299 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.021 | FAIL |
| `min_oos_sortino` | 1.0 | -0.008 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4467 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 60.94 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 3.94 | PASS |
| `max_consecutive_losing_trades` | 11 | 5 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 48 | 0.189 | -0.02 |
| 2 | 2020-08-17 -> 2021-08-17 | 38 | -1.429 | -37.31 |
| 3 | 2021-08-17 -> 2022-08-17 | 32 | 0.645 | 13.89 |
| 4 | 2022-08-17 -> 2023-08-17 | 61 | 1.86 | 40.98 |
| 5 | 2023-08-17 -> 2024-08-17 | 56 | 0.276 | 3.38 |
| 6 | 2024-08-17 -> 2025-08-17 | 64 | -1.608 | -23.37 |


## MEX01 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=70, roc_period=5, rsi_period=14, sl_mult=1.5, time_exit_bars=48, tp_mult=2.0`
- OOS windows: 6, total OOS trades: 1763, min trades/window: 262
- OOS Sharpe: -2.361 (buy&hold: 0.956, delta: -3.318)
- OOS Sortino: -1.294
- OOS win rate: 0.4773 (882 discrete trades)
- OOS max drawdown: 99.43%
- OOS total return: -99.4% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 8.84 (worst trade -21.698%, avg losing trade -2.454%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 262 | PASS |
| `min_oos_trades_total` | 120 | 1763 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -2.361 | FAIL |
| `min_oos_sortino` | 1.0 | -1.294 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4773 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 99.43 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 8.84 | FAIL |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 330 | -2.141 | -66.61 |
| 2 | 2020-08-17 -> 2021-08-17 | 298 | -1.378 | -49.93 |
| 3 | 2021-08-17 -> 2022-08-17 | 296 | -3.09 | -63.99 |
| 4 | 2022-08-17 -> 2023-08-17 | 281 | -3.424 | -60.12 |
| 5 | 2023-08-17 -> 2024-08-17 | 296 | -3.693 | -62.29 |
| 6 | 2024-08-17 -> 2025-08-17 | 262 | -1.752 | -33.29 |


## MEX02 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=70, roc_period=5, rsi_period=14, sl_mult=2.0, time_exit_bars=96, tp_mult=3.0`
- OOS windows: 6, total OOS trades: 1621, min trades/window: 246
- OOS Sharpe: -1.87 (buy&hold: 0.956, delta: -2.827)
- OOS Sortino: -1.07
- OOS win rate: 0.5216 (811 discrete trades)
- OOS max drawdown: 98.79%
- OOS total return: -98.66% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 7.96 (worst trade -21.698%, avg losing trade -2.727%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 246 | PASS |
| `min_oos_trades_total` | 120 | 1621 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.87 | FAIL |
| `min_oos_sortino` | 1.0 | -1.07 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5216 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 98.79 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 7.96 | FAIL |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 310 | -2.093 | -67.41 |
| 2 | 2020-08-17 -> 2021-08-17 | 276 | -0.623 | -31.27 |
| 3 | 2021-08-17 -> 2022-08-17 | 272 | -2.312 | -56.19 |
| 4 | 2022-08-17 -> 2023-08-17 | 251 | -3.403 | -62.23 |
| 5 | 2023-08-17 -> 2024-08-17 | 266 | -2.657 | -53.71 |
| 6 | 2024-08-17 -> 2025-08-17 | 246 | -0.987 | -21.86 |


## MEX03 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=70, roc_period=5, rsi_period=21, sl_mult=2.0, time_exit_bars=96, tp_mult=2.0`
- OOS windows: 6, total OOS trades: 863, min trades/window: 126
- OOS Sharpe: -1.786 (buy&hold: 0.956, delta: -2.742)
- OOS Sortino: -0.846
- OOS win rate: 0.4606 (432 discrete trades)
- OOS max drawdown: 97.0%
- OOS total return: -96.77% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 7.2 (worst trade -21.698%, avg losing trade -3.013%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 126 | PASS |
| `min_oos_trades_total` | 120 | 863 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.786 | FAIL |
| `min_oos_sortino` | 1.0 | -0.846 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4606 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 97.0 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 7.2 | FAIL |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 150 | -2.131 | -59.94 |
| 2 | 2020-08-17 -> 2021-08-17 | 136 | -0.783 | -30.41 |
| 3 | 2021-08-17 -> 2022-08-17 | 144 | -3.102 | -61.49 |
| 4 | 2022-08-17 -> 2023-08-17 | 151 | -2.043 | -40.47 |
| 5 | 2023-08-17 -> 2024-08-17 | 156 | -2.028 | -38.41 |
| 6 | 2024-08-17 -> 2025-08-17 | 126 | -0.946 | -17.95 |


## MEX04 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=70, roc_period=10, rsi_period=14, sl_mult=2.0, time_exit_bars=48, tp_mult=3.0`
- OOS windows: 6, total OOS trades: 1521, min trades/window: 232
- OOS Sharpe: -1.999 (buy&hold: 0.956, delta: -2.956)
- OOS Sortino: -1.148
- OOS win rate: 0.5138 (761 discrete trades)
- OOS max drawdown: 98.7%
- OOS total return: -98.57% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 8.07 (worst trade -21.698%, avg losing trade -2.69%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 232 | PASS |
| `min_oos_trades_total` | 120 | 1521 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.999 | FAIL |
| `min_oos_sortino` | 1.0 | -1.148 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5138 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 98.7 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 8.07 | FAIL |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 282 | -1.914 | -59.21 |
| 2 | 2020-08-17 -> 2021-08-17 | 256 | -1.452 | -50.25 |
| 3 | 2021-08-17 -> 2022-08-17 | 252 | -2.578 | -59.02 |
| 4 | 2022-08-17 -> 2023-08-17 | 243 | -2.606 | -51.3 |
| 5 | 2023-08-17 -> 2024-08-17 | 256 | -2.913 | -54.15 |
| 6 | 2024-08-17 -> 2025-08-17 | 232 | -1.092 | -23.23 |


## MEX05 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=70, roc_period=10, rsi_period=21, sl_mult=2.0, time_exit_bars=48, tp_mult=2.0`
- OOS windows: 6, total OOS trades: 799, min trades/window: 112
- OOS Sharpe: -1.912 (buy&hold: 0.956, delta: -2.869)
- OOS Sortino: -0.884
- OOS win rate: 0.43 (400 discrete trades)
- OOS max drawdown: 96.82%
- OOS total return: -96.54% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 7.75 (worst trade -21.698%, avg losing trade -2.8%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 112 | PASS |
| `min_oos_trades_total` | 120 | 799 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.912 | FAIL |
| `min_oos_sortino` | 1.0 | -0.884 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.43 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 96.82 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 7.75 | FAIL |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 164 | -2.14 | -59.72 |
| 2 | 2020-08-17 -> 2021-08-17 | 112 | -0.879 | -27.35 |
| 3 | 2021-08-17 -> 2022-08-17 | 126 | -2.583 | -53.06 |
| 4 | 2022-08-17 -> 2023-08-17 | 141 | -2.146 | -39.81 |
| 5 | 2023-08-17 -> 2024-08-17 | 134 | -2.801 | -44.76 |
| 6 | 2024-08-17 -> 2025-08-17 | 122 | -1.449 | -24.24 |


## MEX06 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=70, roc_period=14, rsi_period=14, sl_mult=2.0, time_exit_bars=48, tp_mult=2.0`
- OOS windows: 6, total OOS trades: 1535, min trades/window: 238
- OOS Sharpe: -1.816 (buy&hold: 0.956, delta: -2.772)
- OOS Sortino: -1.031
- OOS win rate: 0.526 (768 discrete trades)
- OOS max drawdown: 98.17%
- OOS total return: -98.11% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 8.21 (worst trade -21.698%, avg losing trade -2.643%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 238 | PASS |
| `min_oos_trades_total` | 120 | 1535 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.816 | FAIL |
| `min_oos_sortino` | 1.0 | -1.031 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.526 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 98.17 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 8.21 | FAIL |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 284 | -1.477 | -54.1 |
| 2 | 2020-08-17 -> 2021-08-17 | 274 | -1.687 | -55.88 |
| 3 | 2021-08-17 -> 2022-08-17 | 240 | -1.929 | -48.24 |
| 4 | 2022-08-17 -> 2023-08-17 | 243 | -1.951 | -42.08 |
| 5 | 2023-08-17 -> 2024-08-17 | 256 | -2.816 | -51.35 |
| 6 | 2024-08-17 -> 2025-08-17 | 238 | -1.972 | -36.14 |


## MEX07 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=70, roc_period=14, rsi_period=21, sl_mult=1.5, time_exit_bars=96, tp_mult=3.0`
- OOS windows: 6, total OOS trades: 847, min trades/window: 120
- OOS Sharpe: -1.602 (buy&hold: 0.956, delta: -2.558)
- OOS Sortino: -0.773
- OOS win rate: 0.3844 (424 discrete trades)
- OOS max drawdown: 95.78%
- OOS total return: -95.44% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 8.7 (worst trade -21.698%, avg losing trade -2.495%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 120 | PASS |
| `min_oos_trades_total` | 120 | 847 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.602 | FAIL |
| `min_oos_sortino` | 1.0 | -0.773 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3844 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 95.78 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 8.7 | FAIL |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 174 | -1.392 | -51.62 |
| 2 | 2020-08-17 -> 2021-08-17 | 126 | -1.373 | -40.03 |
| 3 | 2021-08-17 -> 2022-08-17 | 134 | -1.715 | -40.86 |
| 4 | 2022-08-17 -> 2023-08-17 | 145 | -1.602 | -32.18 |
| 5 | 2023-08-17 -> 2024-08-17 | 148 | -2.532 | -42.21 |
| 6 | 2024-08-17 -> 2025-08-17 | 120 | -2.048 | -32.17 |


## MEX08 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=75, roc_period=5, rsi_period=14, sl_mult=1.5, time_exit_bars=96, tp_mult=2.0`
- OOS windows: 6, total OOS trades: 837, min trades/window: 118
- OOS Sharpe: -2.123 (buy&hold: 0.956, delta: -3.079)
- OOS Sortino: -0.813
- OOS win rate: 0.432 (419 discrete trades)
- OOS max drawdown: 96.36%
- OOS total return: -96.15% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 8.56 (worst trade -21.698%, avg losing trade -2.535%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 118 | PASS |
| `min_oos_trades_total` | 120 | 837 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -2.123 | FAIL |
| `min_oos_sortino` | 1.0 | -0.813 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.432 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 96.36 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 8.56 | FAIL |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 154 | -2.903 | -62.12 |
| 2 | 2020-08-17 -> 2021-08-17 | 124 | -1.225 | -35.11 |
| 3 | 2021-08-17 -> 2022-08-17 | 138 | -2.7 | -44.84 |
| 4 | 2022-08-17 -> 2023-08-17 | 147 | -1.889 | -34.42 |
| 5 | 2023-08-17 -> 2024-08-17 | 156 | -2.912 | -43.44 |
| 6 | 2024-08-17 -> 2025-08-17 | 118 | -1.543 | -23.5 |


## MEX09 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=75, roc_period=5, rsi_period=21, sl_mult=1.5, time_exit_bars=48, tp_mult=3.0`
- OOS windows: 6, total OOS trades: 394, min trades/window: 38
- OOS Sharpe: -1.728 (buy&hold: 0.956, delta: -2.685)
- OOS Sortino: -0.515
- OOS win rate: 0.3503 (197 discrete trades)
- OOS max drawdown: 89.48%
- OOS total return: -88.09% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 7.93 (worst trade -21.698%, avg losing trade -2.735%)
- Max consecutive losing trades: 13

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 38 | PASS |
| `min_oos_trades_total` | 120 | 394 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.728 | FAIL |
| `min_oos_sortino` | 1.0 | -0.515 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3503 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 89.48 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 7.93 | FAIL |
| `max_consecutive_losing_trades` | 11 | 13 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 74 | -2.516 | -53.77 |
| 2 | 2020-08-17 -> 2021-08-17 | 38 | -0.713 | -12.22 |
| 3 | 2021-08-17 -> 2022-08-17 | 60 | -2.011 | -32.92 |
| 4 | 2022-08-17 -> 2023-08-17 | 88 | -1.736 | -29.92 |
| 5 | 2023-08-17 -> 2024-08-17 | 72 | -2.491 | -32.2 |
| 6 | 2024-08-17 -> 2025-08-17 | 62 | -0.529 | -7.9 |


## MEX10 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=75, roc_period=10, rsi_period=14, sl_mult=1.5, time_exit_bars=48, tp_mult=2.0`
- OOS windows: 6, total OOS trades: 743, min trades/window: 100
- OOS Sharpe: -2.171 (buy&hold: 0.956, delta: -3.128)
- OOS Sortino: -0.791
- OOS win rate: 0.4167 (372 discrete trades)
- OOS max drawdown: 95.73%
- OOS total return: -95.5% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 8.98 (worst trade -21.698%, avg losing trade -2.416%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 100 | PASS |
| `min_oos_trades_total` | 120 | 743 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -2.171 | FAIL |
| `min_oos_sortino` | 1.0 | -0.791 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4167 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 95.73 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 8.98 | FAIL |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 164 | -3.32 | -66.84 |
| 2 | 2020-08-17 -> 2021-08-17 | 100 | -1.694 | -37.26 |
| 3 | 2021-08-17 -> 2022-08-17 | 120 | -2.096 | -38.5 |
| 4 | 2022-08-17 -> 2023-08-17 | 129 | -1.22 | -23.85 |
| 5 | 2023-08-17 -> 2024-08-17 | 122 | -2.78 | -37.59 |
| 6 | 2024-08-17 -> 2025-08-17 | 108 | -1.919 | -26.06 |


## MEX11 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=75, roc_period=10, rsi_period=21, sl_mult=1.5, time_exit_bars=48, tp_mult=2.0`
- OOS windows: 6, total OOS trades: 350, min trades/window: 36
- OOS Sharpe: -1.577 (buy&hold: 0.956, delta: -2.534)
- OOS Sortino: -0.435
- OOS win rate: 0.3714 (175 discrete trades)
- OOS max drawdown: 85.53%
- OOS total return: -84.53% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 7.9 (worst trade -21.698%, avg losing trade -2.748%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 36 | PASS |
| `min_oos_trades_total` | 120 | 350 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.577 | FAIL |
| `min_oos_sortino` | 1.0 | -0.435 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3714 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 85.53 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 7.9 | FAIL |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 70 | -2.243 | -47.66 |
| 2 | 2020-08-17 -> 2021-08-17 | 36 | -1.106 | -15.59 |
| 3 | 2021-08-17 -> 2022-08-17 | 66 | -1.747 | -33.7 |
| 4 | 2022-08-17 -> 2023-08-17 | 66 | -1.449 | -24.56 |
| 5 | 2023-08-17 -> 2024-08-17 | 66 | -1.384 | -18.43 |
| 6 | 2024-08-17 -> 2025-08-17 | 46 | -1.388 | -14.17 |


## MEX12 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=75, roc_period=10, rsi_period=21, sl_mult=2.0, time_exit_bars=96, tp_mult=3.0`
- OOS windows: 6, total OOS trades: 338, min trades/window: 34
- OOS Sharpe: -1.447 (buy&hold: 0.956, delta: -2.403)
- OOS Sortino: -0.464
- OOS win rate: 0.4142 (169 discrete trades)
- OOS max drawdown: 86.18%
- OOS total return: -85.33% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 6.51 (worst trade -21.698%, avg losing trade -3.332%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 34 | PASS |
| `min_oos_trades_total` | 120 | 338 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.447 | FAIL |
| `min_oos_sortino` | 1.0 | -0.464 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4142 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 86.18 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 6.51 | FAIL |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 70 | -3.078 | -60.89 |
| 2 | 2020-08-17 -> 2021-08-17 | 34 | -1.083 | -17.2 |
| 3 | 2021-08-17 -> 2022-08-17 | 64 | -1.25 | -29.34 |
| 4 | 2022-08-17 -> 2023-08-17 | 66 | -1.08 | -20.1 |
| 5 | 2023-08-17 -> 2024-08-17 | 62 | -0.448 | -8.62 |
| 6 | 2024-08-17 -> 2025-08-17 | 42 | -0.977 | -12.2 |


## MEX13 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=75, roc_period=14, rsi_period=14, sl_mult=2.0, time_exit_bars=96, tp_mult=2.0`
- OOS windows: 6, total OOS trades: 695, min trades/window: 96
- OOS Sharpe: -1.398 (buy&hold: 0.956, delta: -2.354)
- OOS Sortino: -0.545
- OOS win rate: 0.4684 (348 discrete trades)
- OOS max drawdown: 90.87%
- OOS total return: -90.38% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 8.19 (worst trade -21.698%, avg losing trade -2.649%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 96 | PASS |
| `min_oos_trades_total` | 120 | 695 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.398 | FAIL |
| `min_oos_sortino` | 1.0 | -0.545 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4684 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 90.87 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 8.19 | FAIL |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 142 | -1.591 | -51.24 |
| 2 | 2020-08-17 -> 2021-08-17 | 96 | -1.289 | -33.94 |
| 3 | 2021-08-17 -> 2022-08-17 | 110 | -0.922 | -21.18 |
| 4 | 2022-08-17 -> 2023-08-17 | 119 | -1.012 | -20.63 |
| 5 | 2023-08-17 -> 2024-08-17 | 122 | -2.761 | -37.56 |
| 6 | 2024-08-17 -> 2025-08-17 | 106 | -1.612 | -23.54 |


## MEX14 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=75, roc_period=14, rsi_period=21, sl_mult=2.0, time_exit_bars=48, tp_mult=3.0`
- OOS windows: 6, total OOS trades: 326, min trades/window: 40
- OOS Sharpe: -0.699 (buy&hold: 0.956, delta: -1.656)
- OOS Sortino: -0.225
- OOS win rate: 0.4294 (163 discrete trades)
- OOS max drawdown: 70.07%
- OOS total return: -66.87% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 7.53 (worst trade -21.698%, avg losing trade -2.883%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 40 | PASS |
| `min_oos_trades_total` | 120 | 326 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.699 | FAIL |
| `min_oos_sortino` | 1.0 | -0.225 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4294 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 70.07 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 7.53 | FAIL |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 62 | -1.24 | -43.36 |
| 2 | 2020-08-17 -> 2021-08-17 | 40 | -0.201 | -5.17 |
| 3 | 2021-08-17 -> 2022-08-17 | 46 | -0.46 | -10.33 |
| 4 | 2022-08-17 -> 2023-08-17 | 66 | -0.891 | -17.18 |
| 5 | 2023-08-17 -> 2024-08-17 | 62 | -0.539 | -9.81 |
| 6 | 2024-08-17 -> 2025-08-17 | 50 | -0.577 | -7.92 |


## MEX15 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=80, roc_period=5, rsi_period=14, sl_mult=2.0, time_exit_bars=48, tp_mult=2.0`
- OOS windows: 6, total OOS trades: 288, min trades/window: 28
- OOS Sharpe: -1.776 (buy&hold: 0.956, delta: -2.732)
- OOS Sortino: -0.385
- OOS win rate: 0.4306 (144 discrete trades)
- OOS max drawdown: 85.21%
- OOS total return: -83.88% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 6.67 (worst trade -21.698%, avg losing trade -3.254%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 28 | PASS |
| `min_oos_trades_total` | 120 | 288 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.776 | FAIL |
| `min_oos_sortino` | 1.0 | -0.385 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4306 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 85.21 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 6.67 | FAIL |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 62 | -3.084 | -57.97 |
| 2 | 2020-08-17 -> 2021-08-17 | 28 | -1.174 | -16.59 |
| 3 | 2021-08-17 -> 2022-08-17 | 44 | -0.779 | -11.58 |
| 4 | 2022-08-17 -> 2023-08-17 | 66 | -2.222 | -31.7 |
| 5 | 2023-08-17 -> 2024-08-17 | 50 | -1.616 | -15.44 |
| 6 | 2024-08-17 -> 2025-08-17 | 38 | -1.076 | -9.96 |


## MEX16 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=80, roc_period=5, rsi_period=21, sl_mult=2.0, time_exit_bars=48, tp_mult=2.0`
- OOS windows: 6, total OOS trades: 118, min trades/window: 10
- OOS Sharpe: -1.434 (buy&hold: 0.956, delta: -2.391)
- OOS Sortino: -0.194
- OOS win rate: 0.3051 (59 discrete trades)
- OOS max drawdown: 69.91%
- OOS total return: -67.84% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 6.06 (worst trade -21.698%, avg losing trade -3.581%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 10 | FAIL |
| `min_oos_trades_total` | 120 | 118 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.434 | FAIL |
| `min_oos_sortino` | 1.0 | -0.194 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3051 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 69.91 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 6.06 | FAIL |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 30 | -2.611 | -45.73 |
| 2 | 2020-08-17 -> 2021-08-17 | 12 | -0.564 | -6.4 |
| 3 | 2021-08-17 -> 2022-08-17 | 16 | -1.696 | -13.82 |
| 4 | 2022-08-17 -> 2023-08-17 | 36 | -1.48 | -18.63 |
| 5 | 2023-08-17 -> 2024-08-17 | 14 | -1.63 | -11.0 |
| 6 | 2024-08-17 -> 2025-08-17 | 10 | 0.269 | 1.47 |


## MEX17 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=80, roc_period=10, rsi_period=14, sl_mult=1.5, time_exit_bars=96, tp_mult=3.0`
- OOS windows: 6, total OOS trades: 268, min trades/window: 26
- OOS Sharpe: -1.395 (buy&hold: 0.956, delta: -2.352)
- OOS Sortino: -0.293
- OOS win rate: 0.4104 (134 discrete trades)
- OOS max drawdown: 76.19%
- OOS total return: -74.87% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 7.95 (worst trade -21.698%, avg losing trade -2.728%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 26 | PASS |
| `min_oos_trades_total` | 120 | 268 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.395 | FAIL |
| `min_oos_sortino` | 1.0 | -0.293 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4104 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 76.19 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 7.95 | FAIL |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 52 | -3.027 | -54.77 |
| 2 | 2020-08-17 -> 2021-08-17 | 26 | -0.525 | -7.17 |
| 3 | 2021-08-17 -> 2022-08-17 | 56 | -1.172 | -19.62 |
| 4 | 2022-08-17 -> 2023-08-17 | 52 | -1.157 | -15.66 |
| 5 | 2023-08-17 -> 2024-08-17 | 50 | -0.338 | -3.75 |
| 6 | 2024-08-17 -> 2025-08-17 | 32 | -0.929 | -8.28 |


## MEX18 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=80, roc_period=10, rsi_period=21, sl_mult=1.5, time_exit_bars=96, tp_mult=2.0`
- OOS windows: 6, total OOS trades: 90, min trades/window: 6
- OOS Sharpe: -1.34 (buy&hold: 0.956, delta: -2.297)
- OOS Sortino: -0.157
- OOS win rate: 0.2667 (45 discrete trades)
- OOS max drawdown: 64.17%
- OOS total return: -61.73% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 6.24 (worst trade -21.698%, avg losing trade -3.477%)
- Max consecutive losing trades: 18

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 6 | FAIL |
| `min_oos_trades_total` | 120 | 90 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.34 | FAIL |
| `min_oos_sortino` | 1.0 | -0.157 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.2667 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 64.17 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 6.24 | FAIL |
| `max_consecutive_losing_trades` | 11 | 18 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 22 | -2.679 | -45.11 |
| 2 | 2020-08-17 -> 2021-08-17 | 6 | -2.449 | -13.28 |
| 3 | 2021-08-17 -> 2022-08-17 | 12 | -1.22 | -10.42 |
| 4 | 2022-08-17 -> 2023-08-17 | 30 | -0.311 | -4.46 |
| 5 | 2023-08-17 -> 2024-08-17 | 12 | -1.79 | -9.89 |
| 6 | 2024-08-17 -> 2025-08-17 | 8 | 0.769 | 4.25 |


## MEX19 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=80, roc_period=14, rsi_period=14, sl_mult=1.5, time_exit_bars=48, tp_mult=3.0`
- OOS windows: 6, total OOS trades: 256, min trades/window: 30
- OOS Sharpe: -0.864 (buy&hold: 0.956, delta: -1.821)
- OOS Sortino: -0.197
- OOS win rate: 0.4062 (128 discrete trades)
- OOS max drawdown: 68.6%
- OOS total return: -66.2% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 8.02 (worst trade -21.698%, avg losing trade -2.704%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 30 | PASS |
| `min_oos_trades_total` | 120 | 256 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.864 | FAIL |
| `min_oos_sortino` | 1.0 | -0.197 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4062 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 68.6 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 8.02 | FAIL |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 54 | -1.271 | -41.07 |
| 2 | 2020-08-17 -> 2021-08-17 | 30 | -0.792 | -12.23 |
| 3 | 2021-08-17 -> 2022-08-17 | 38 | -0.601 | -8.43 |
| 4 | 2022-08-17 -> 2023-08-17 | 56 | -1.478 | -20.84 |
| 5 | 2023-08-17 -> 2024-08-17 | 46 | -0.661 | -7.04 |
| 6 | 2024-08-17 -> 2025-08-17 | 32 | -0.302 | -3.01 |


## MEX20 | momentum_exhaustion | 4e8a7d31

**Verdict: KILL**

- Direction rule: Short only when RSI>overbought_thresh AND ROC just turned down. Long only when RSI<(100-overbought_thresh) AND ROC just turned up. Symmetric thresholds around 50 for both sides.
- Params: `overbought_thresh=80, roc_period=14, rsi_period=21, sl_mult=1.5, time_exit_bars=48, tp_mult=2.0`
- OOS windows: 6, total OOS trades: 90, min trades/window: 6
- OOS Sharpe: -0.625 (buy&hold: 0.956, delta: -1.582)
- OOS Sortino: -0.078
- OOS win rate: 0.3111 (45 discrete trades)
- OOS max drawdown: 54.12%
- OOS total return: -47.66% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 6.26 (worst trade -21.698%, avg losing trade -3.464%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 6 | FAIL |
| `min_oos_trades_total` | 120 | 90 | FAIL |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.625 | FAIL |
| `min_oos_sortino` | 1.0 | -0.078 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3111 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 54.12 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 6.26 | FAIL |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 22 | -1.158 | -34.77 |
| 2 | 2020-08-17 -> 2021-08-17 | 14 | -0.385 | -4.5 |
| 3 | 2021-08-17 -> 2022-08-17 | 12 | -1.113 | -8.46 |
| 4 | 2022-08-17 -> 2023-08-17 | 26 | -0.962 | -11.28 |
| 5 | 2023-08-17 -> 2024-08-17 | 10 | -0.343 | -1.73 |
| 6 | 2024-08-17 -> 2025-08-17 | 6 | 0.838 | 5.26 |


## VOF01 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=1.5, spike_mult=2.0, time_exit_bars=24, tp_mult=2.0, vol_ma_period=20`
- OOS windows: 6, total OOS trades: 3426, min trades/window: 495
- OOS Sharpe: -1.481 (buy&hold: 0.956, delta: -2.437)
- OOS Sortino: -1.424
- OOS win rate: 0.3948 (1910 discrete trades)
- OOS max drawdown: 99.51%
- OOS total return: -99.15% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 5.74 (worst trade -9.224%, avg losing trade -1.607%)
- Max consecutive losing trades: 15

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 495 | PASS |
| `min_oos_trades_total` | 120 | 3426 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.481 | FAIL |
| `min_oos_sortino` | 1.0 | -1.424 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3948 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 99.51 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.74 | FAIL |
| `max_consecutive_losing_trades` | 11 | 15 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 533 | 0.35 | 3.43 |
| 2 | 2020-08-17 -> 2021-08-17 | 495 | -1.184 | -55.98 |
| 3 | 2021-08-17 -> 2022-08-17 | 552 | -1.452 | -56.25 |
| 4 | 2022-08-17 -> 2023-08-17 | 554 | -2.37 | -55.88 |
| 5 | 2023-08-17 -> 2024-08-17 | 623 | -1.954 | -57.11 |
| 6 | 2024-08-17 -> 2025-08-17 | 669 | -3.845 | -77.35 |


## VOF02 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=1.5, spike_mult=2.0, time_exit_bars=24, tp_mult=4.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 2629, min trades/window: 375
- OOS Sharpe: -0.858 (buy&hold: 0.956, delta: -1.815)
- OOS Sortino: -0.803
- OOS win rate: 0.3849 (1499 discrete trades)
- OOS max drawdown: 98.43%
- OOS total return: -96.14% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 5.66 (worst trade -10.036%, avg losing trade -1.772%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 375 | PASS |
| `min_oos_trades_total` | 120 | 2629 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.858 | FAIL |
| `min_oos_sortino` | 1.0 | -0.803 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3849 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 98.43 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.66 | FAIL |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 429 | 0.75 | 31.82 |
| 2 | 2020-08-17 -> 2021-08-17 | 375 | -1.085 | -56.68 |
| 3 | 2021-08-17 -> 2022-08-17 | 451 | -0.535 | -32.95 |
| 4 | 2022-08-17 -> 2023-08-17 | 433 | -0.599 | -23.97 |
| 5 | 2023-08-17 -> 2024-08-17 | 456 | -1.999 | -58.15 |
| 6 | 2024-08-17 -> 2025-08-17 | 485 | -2.799 | -68.33 |


## VOF03 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=1.5, spike_mult=2.0, time_exit_bars=72, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 2120, min trades/window: 310
- OOS Sharpe: -0.398 (buy&hold: 0.956, delta: -1.355)
- OOS Sortino: -0.429
- OOS win rate: 0.3428 (1266 discrete trades)
- OOS max drawdown: 96.06%
- OOS total return: -88.08% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 7.46 (worst trade -14.332%, avg losing trade -1.922%)
- Max consecutive losing trades: 16

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 310 | PASS |
| `min_oos_trades_total` | 120 | 2120 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.398 | FAIL |
| `min_oos_sortino` | 1.0 | -0.429 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3428 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 96.06 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 7.46 | FAIL |
| `max_consecutive_losing_trades` | 11 | 16 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 310 | 1.357 | 101.61 |
| 2 | 2020-08-17 -> 2021-08-17 | 337 | -0.883 | -54.69 |
| 3 | 2021-08-17 -> 2022-08-17 | 338 | -0.166 | -22.32 |
| 4 | 2022-08-17 -> 2023-08-17 | 330 | 0.057 | -4.91 |
| 5 | 2023-08-17 -> 2024-08-17 | 392 | -1.683 | -54.51 |
| 6 | 2024-08-17 -> 2025-08-17 | 413 | -2.137 | -61.17 |


## VOF04 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=1.5, spike_mult=2.5, time_exit_bars=24, tp_mult=4.0, vol_ma_period=20`
- OOS windows: 6, total OOS trades: 2327, min trades/window: 289
- OOS Sharpe: -0.719 (buy&hold: 0.956, delta: -1.675)
- OOS Sortino: -0.585
- OOS win rate: 0.3794 (1252 discrete trades)
- OOS max drawdown: 94.18%
- OOS total return: -90.53% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 6.9 (worst trade -11.696%, avg losing trade -1.694%)
- Max consecutive losing trades: 16

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 289 | PASS |
| `min_oos_trades_total` | 120 | 2327 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.719 | FAIL |
| `min_oos_sortino` | 1.0 | -0.585 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3794 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 94.18 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 6.9 | FAIL |
| `max_consecutive_losing_trades` | 11 | 16 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 420 | 0.085 | -11.08 |
| 2 | 2020-08-17 -> 2021-08-17 | 289 | -0.025 | -12.37 |
| 3 | 2021-08-17 -> 2022-08-17 | 376 | -0.413 | -23.07 |
| 4 | 2022-08-17 -> 2023-08-17 | 332 | -0.058 | -5.47 |
| 5 | 2023-08-17 -> 2024-08-17 | 440 | -2.009 | -52.39 |
| 6 | 2024-08-17 -> 2025-08-17 | 470 | -2.776 | -64.91 |


## VOF05 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=1.5, spike_mult=2.5, time_exit_bars=72, tp_mult=3.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 1807, min trades/window: 247
- OOS Sharpe: -0.35 (buy&hold: 0.956, delta: -1.306)
- OOS Sortino: -0.325
- OOS win rate: 0.382 (1013 discrete trades)
- OOS max drawdown: 89.34%
- OOS total return: -79.91% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 6.62 (worst trade -13.504%, avg losing trade -2.039%)
- Max consecutive losing trades: 13

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 247 | PASS |
| `min_oos_trades_total` | 120 | 1807 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.35 | FAIL |
| `min_oos_sortino` | 1.0 | -0.325 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.382 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 89.34 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 6.62 | FAIL |
| `max_consecutive_losing_trades` | 11 | 13 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 302 | 0.474 | 11.1 |
| 2 | 2020-08-17 -> 2021-08-17 | 247 | 0.009 | -14.63 |
| 3 | 2021-08-17 -> 2022-08-17 | 304 | -0.458 | -28.26 |
| 4 | 2022-08-17 -> 2023-08-17 | 268 | 0.062 | -2.72 |
| 5 | 2023-08-17 -> 2024-08-17 | 304 | -0.264 | -15.97 |
| 6 | 2024-08-17 -> 2025-08-17 | 382 | -2.754 | -63.87 |


## VOF06 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=1.5, spike_mult=3.0, time_exit_bars=24, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1646, min trades/window: 182
- OOS Sharpe: -0.287 (buy&hold: 0.956, delta: -1.244)
- OOS Sortino: -0.194
- OOS win rate: 0.4136 (880 discrete trades)
- OOS max drawdown: 79.81%
- OOS total return: -64.55% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 5.26 (worst trade -9.224%, avg losing trade -1.755%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 182 | PASS |
| `min_oos_trades_total` | 120 | 1646 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.287 | FAIL |
| `min_oos_sortino` | 1.0 | -0.194 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4136 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 79.81 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.26 | FAIL |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 310 | 0.326 | 3.86 |
| 2 | 2020-08-17 -> 2021-08-17 | 182 | -0.418 | -24.14 |
| 3 | 2021-08-17 -> 2022-08-17 | 256 | 1.038 | 36.02 |
| 4 | 2022-08-17 -> 2023-08-17 | 231 | -0.887 | -20.93 |
| 5 | 2023-08-17 -> 2024-08-17 | 319 | -0.613 | -21.37 |
| 6 | 2024-08-17 -> 2025-08-17 | 348 | -2.003 | -46.8 |


## VOF07 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=1.5, spike_mult=3.0, time_exit_bars=72, tp_mult=3.0, vol_ma_period=20`
- OOS windows: 6, total OOS trades: 1422, min trades/window: 145
- OOS Sharpe: -0.582 (buy&hold: 0.956, delta: -1.539)
- OOS Sortino: -0.413
- OOS win rate: 0.3955 (756 discrete trades)
- OOS max drawdown: 84.68%
- OOS total return: -81.19% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 4.66 (worst trade -9.542%, avg losing trade -2.047%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 145 | PASS |
| `min_oos_trades_total` | 120 | 1422 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.582 | FAIL |
| `min_oos_sortino` | 1.0 | -0.413 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.3955 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 84.68 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.66 | PASS |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 274 | -0.016 | -13.53 |
| 2 | 2020-08-17 -> 2021-08-17 | 145 | -0.337 | -20.42 |
| 3 | 2021-08-17 -> 2022-08-17 | 212 | -0.513 | -21.21 |
| 4 | 2022-08-17 -> 2023-08-17 | 203 | -0.795 | -18.99 |
| 5 | 2023-08-17 -> 2024-08-17 | 273 | -0.219 | -10.54 |
| 6 | 2024-08-17 -> 2025-08-17 | 315 | -2.414 | -52.13 |


## VOF08 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=2.0, spike_mult=2.0, time_exit_bars=24, tp_mult=2.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 2569, min trades/window: 382
- OOS Sharpe: -0.741 (buy&hold: 0.956, delta: -1.697)
- OOS Sortino: -0.711
- OOS win rate: 0.4137 (1455 discrete trades)
- OOS max drawdown: 97.56%
- OOS total return: -94.7% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 5.01 (worst trade -9.487%, avg losing trade -1.893%)
- Max consecutive losing trades: 17

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 382 | PASS |
| `min_oos_trades_total` | 120 | 2569 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.741 | FAIL |
| `min_oos_sortino` | 1.0 | -0.711 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4137 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 97.56 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.01 | FAIL |
| `max_consecutive_losing_trades` | 11 | 17 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 411 | 0.355 | 2.69 |
| 2 | 2020-08-17 -> 2021-08-17 | 382 | -0.979 | -53.64 |
| 3 | 2021-08-17 -> 2022-08-17 | 442 | -0.151 | -19.73 |
| 4 | 2022-08-17 -> 2023-08-17 | 420 | -1.151 | -37.52 |
| 5 | 2023-08-17 -> 2024-08-17 | 436 | -1.559 | -50.48 |
| 6 | 2024-08-17 -> 2025-08-17 | 478 | -1.902 | -55.14 |


## VOF09 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=2.0, spike_mult=2.0, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 2234, min trades/window: 301
- OOS Sharpe: -0.475 (buy&hold: 0.956, delta: -1.431)
- OOS Sortino: -0.501
- OOS win rate: 0.4304 (1315 discrete trades)
- OOS max drawdown: 96.8%
- OOS total return: -90.37% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.63 (worst trade -10.059%, avg losing trade -2.173%)
- Max consecutive losing trades: 14

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 301 | PASS |
| `min_oos_trades_total` | 120 | 2234 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.475 | FAIL |
| `min_oos_sortino` | 1.0 | -0.501 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4304 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 96.8 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.63 | PASS |
| `max_consecutive_losing_trades` | 11 | 14 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 301 | 1.397 | 106.85 |
| 2 | 2020-08-17 -> 2021-08-17 | 354 | -1.346 | -66.08 |
| 3 | 2021-08-17 -> 2022-08-17 | 390 | -0.772 | -44.69 |
| 4 | 2022-08-17 -> 2023-08-17 | 362 | -0.226 | -13.99 |
| 5 | 2023-08-17 -> 2024-08-17 | 388 | -0.557 | -27.16 |
| 6 | 2024-08-17 -> 2025-08-17 | 439 | -2.15 | -60.38 |


## VOF10 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=2.0, spike_mult=2.5, time_exit_bars=24, tp_mult=2.0, vol_ma_period=20`
- OOS windows: 6, total OOS trades: 2345, min trades/window: 297
- OOS Sharpe: -0.912 (buy&hold: 0.956, delta: -1.869)
- OOS Sortino: -0.715
- OOS win rate: 0.4375 (1257 discrete trades)
- OOS max drawdown: 94.81%
- OOS total return: -93.48% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 6.14 (worst trade -11.696%, avg losing trade -1.906%)
- Max consecutive losing trades: 18

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 297 | PASS |
| `min_oos_trades_total` | 120 | 2345 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.912 | FAIL |
| `min_oos_sortino` | 1.0 | -0.715 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4375 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 94.81 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 6.14 | FAIL |
| `max_consecutive_losing_trades` | 11 | 18 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 421 | -0.266 | -27.12 |
| 2 | 2020-08-17 -> 2021-08-17 | 297 | 0.775 | 28.4 |
| 3 | 2021-08-17 -> 2022-08-17 | 388 | -1.39 | -48.63 |
| 4 | 2022-08-17 -> 2023-08-17 | 335 | -1.476 | -33.93 |
| 5 | 2023-08-17 -> 2024-08-17 | 431 | -1.602 | -44.53 |
| 6 | 2024-08-17 -> 2025-08-17 | 473 | -2.839 | -62.97 |


## VOF11 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=2.0, spike_mult=2.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=20`
- OOS windows: 6, total OOS trades: 2010, min trades/window: 267
- OOS Sharpe: -0.631 (buy&hold: 0.956, delta: -1.588)
- OOS Sortino: -0.539
- OOS win rate: 0.4641 (1099 discrete trades)
- OOS max drawdown: 92.21%
- OOS total return: -88.86% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 5.08 (worst trade -11.696%, avg losing trade -2.3%)
- Max consecutive losing trades: 13

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 267 | PASS |
| `min_oos_trades_total` | 120 | 2010 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.631 | FAIL |
| `min_oos_sortino` | 1.0 | -0.539 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4641 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 92.21 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.08 | FAIL |
| `max_consecutive_losing_trades` | 11 | 13 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 327 | 0.023 | -15.13 |
| 2 | 2020-08-17 -> 2021-08-17 | 267 | 0.416 | 8.63 |
| 3 | 2021-08-17 -> 2022-08-17 | 332 | -1.49 | -53.47 |
| 4 | 2022-08-17 -> 2023-08-17 | 298 | -1.147 | -29.22 |
| 5 | 2023-08-17 -> 2024-08-17 | 365 | -0.715 | -26.8 |
| 6 | 2024-08-17 -> 2025-08-17 | 421 | -1.869 | -49.87 |


## VOF12 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=2.0, spike_mult=2.5, time_exit_bars=72, tp_mult=4.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 1521, min trades/window: 228
- OOS Sharpe: -0.465 (buy&hold: 0.956, delta: -1.422)
- OOS Sortino: -0.45
- OOS win rate: 0.397 (854 discrete trades)
- OOS max drawdown: 93.66%
- OOS total return: -87.91% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 8.11 (worst trade -20.391%, avg losing trade -2.514%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 228 | PASS |
| `min_oos_trades_total` | 120 | 1521 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.465 | FAIL |
| `min_oos_sortino` | 1.0 | -0.45 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.397 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 93.66 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 8.11 | FAIL |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 244 | 0.081 | -14.26 |
| 2 | 2020-08-17 -> 2021-08-17 | 228 | -0.546 | -40.18 |
| 3 | 2021-08-17 -> 2022-08-17 | 251 | -0.664 | -38.43 |
| 4 | 2022-08-17 -> 2023-08-17 | 235 | 0.667 | 17.8 |
| 5 | 2023-08-17 -> 2024-08-17 | 254 | -0.661 | -29.06 |
| 6 | 2024-08-17 -> 2025-08-17 | 309 | -1.85 | -54.19 |


## VOF13 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=2.0, spike_mult=3.0, time_exit_bars=24, tp_mult=4.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1515, min trades/window: 184
- OOS Sharpe: -0.436 (buy&hold: 0.956, delta: -1.393)
- OOS Sortino: -0.302
- OOS win rate: 0.4296 (810 discrete trades)
- OOS max drawdown: 87.89%
- OOS total return: -76.18% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 4.64 (worst trade -9.224%, avg losing trade -1.988%)
- Max consecutive losing trades: 12

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 184 | PASS |
| `min_oos_trades_total` | 120 | 1515 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.436 | FAIL |
| `min_oos_sortino` | 1.0 | -0.302 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4296 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 87.89 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.64 | PASS |
| `max_consecutive_losing_trades` | 11 | 12 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 291 | 0.523 | 14.72 |
| 2 | 2020-08-17 -> 2021-08-17 | 184 | -1.027 | -41.54 |
| 3 | 2021-08-17 -> 2022-08-17 | 224 | 0.198 | 0.32 |
| 4 | 2022-08-17 -> 2023-08-17 | 212 | 0.05 | -1.67 |
| 5 | 2023-08-17 -> 2024-08-17 | 293 | -0.307 | -14.64 |
| 6 | 2024-08-17 -> 2025-08-17 | 311 | -2.553 | -57.83 |


## VOF14 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=2.0, spike_mult=3.0, time_exit_bars=72, tp_mult=4.0, vol_ma_period=20`
- OOS windows: 6, total OOS trades: 1260, min trades/window: 142
- OOS Sharpe: -0.388 (buy&hold: 0.956, delta: -1.345)
- OOS Sortino: -0.309
- OOS win rate: 0.4071 (678 discrete trades)
- OOS max drawdown: 87.6%
- OOS total return: -75.62% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.0 (worst trade -9.499%, avg losing trade -2.375%)
- Max consecutive losing trades: 12

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 142 | PASS |
| `min_oos_trades_total` | 120 | 1260 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.388 | FAIL |
| `min_oos_sortino` | 1.0 | -0.309 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4071 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 87.6 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.0 | PASS |
| `max_consecutive_losing_trades` | 11 | 12 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 231 | 0.968 | 47.37 |
| 2 | 2020-08-17 -> 2021-08-17 | 142 | -0.51 | -27.75 |
| 3 | 2021-08-17 -> 2022-08-17 | 190 | -1.195 | -42.1 |
| 4 | 2022-08-17 -> 2023-08-17 | 187 | -0.896 | -22.46 |
| 5 | 2023-08-17 -> 2024-08-17 | 241 | -0.321 | -15.14 |
| 6 | 2024-08-17 -> 2025-08-17 | 269 | -1.344 | -39.9 |


## VOF15 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=3.0, spike_mult=2.0, time_exit_bars=24, tp_mult=3.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 2242, min trades/window: 329
- OOS Sharpe: -0.916 (buy&hold: 0.956, delta: -1.873)
- OOS Sortino: -0.9
- OOS win rate: 0.4164 (1256 discrete trades)
- OOS max drawdown: 98.74%
- OOS total return: -97.16% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 5.12 (worst trade -10.955%, avg losing trade -2.138%)
- Max consecutive losing trades: 14

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 329 | PASS |
| `min_oos_trades_total` | 120 | 2242 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.916 | FAIL |
| `min_oos_sortino` | 1.0 | -0.9 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4164 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 98.74 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.12 | FAIL |
| `max_consecutive_losing_trades` | 11 | 14 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 369 | 0.559 | 16.78 |
| 2 | 2020-08-17 -> 2021-08-17 | 329 | -0.605 | -44.18 |
| 3 | 2021-08-17 -> 2022-08-17 | 390 | -1.096 | -51.51 |
| 4 | 2022-08-17 -> 2023-08-17 | 372 | -1.138 | -38.4 |
| 5 | 2023-08-17 -> 2024-08-17 | 375 | -1.943 | -58.93 |
| 6 | 2024-08-17 -> 2025-08-17 | 407 | -2.458 | -64.51 |


## VOF16 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=3.0, spike_mult=2.0, time_exit_bars=72, tp_mult=3.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1572, min trades/window: 229
- OOS Sharpe: -0.558 (buy&hold: 0.956, delta: -1.515)
- OOS Sortino: -0.623
- OOS win rate: 0.4034 (937 discrete trades)
- OOS max drawdown: 97.0%
- OOS total return: -94.29% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 5.18 (worst trade -14.178%, avg losing trade -2.735%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 229 | PASS |
| `min_oos_trades_total` | 120 | 1572 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.558 | FAIL |
| `min_oos_sortino` | 1.0 | -0.623 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4034 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 97.0 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.18 | FAIL |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 229 | 0.814 | 38.03 |
| 2 | 2020-08-17 -> 2021-08-17 | 259 | -1.416 | -72.8 |
| 3 | 2021-08-17 -> 2022-08-17 | 258 | -0.43 | -36.25 |
| 4 | 2022-08-17 -> 2023-08-17 | 264 | -0.788 | -32.78 |
| 5 | 2023-08-17 -> 2024-08-17 | 278 | -1.006 | -42.47 |
| 6 | 2024-08-17 -> 2025-08-17 | 284 | -0.927 | -38.25 |


## VOF17 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=3.0, spike_mult=2.5, time_exit_bars=24, tp_mult=3.0, vol_ma_period=20`
- OOS windows: 6, total OOS trades: 2101, min trades/window: 281
- OOS Sharpe: -0.783 (buy&hold: 0.956, delta: -1.74)
- OOS Sortino: -0.66
- OOS win rate: 0.4344 (1128 discrete trades)
- OOS max drawdown: 94.23%
- OOS total return: -93.14% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 5.58 (worst trade -11.696%, avg losing trade -2.094%)
- Max consecutive losing trades: 16

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 281 | PASS |
| `min_oos_trades_total` | 120 | 2101 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.783 | FAIL |
| `min_oos_sortino` | 1.0 | -0.66 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4344 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 94.23 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.58 | FAIL |
| `max_consecutive_losing_trades` | 11 | 16 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 384 | -0.469 | -36.74 |
| 2 | 2020-08-17 -> 2021-08-17 | 281 | -0.049 | -15.2 |
| 3 | 2021-08-17 -> 2022-08-17 | 335 | -0.746 | -35.01 |
| 4 | 2022-08-17 -> 2023-08-17 | 308 | -0.626 | -20.17 |
| 5 | 2023-08-17 -> 2024-08-17 | 386 | -1.486 | -45.67 |
| 6 | 2024-08-17 -> 2025-08-17 | 407 | -1.989 | -54.64 |


## VOF18 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=3.0, spike_mult=2.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=100`
- OOS windows: 6, total OOS trades: 1507, min trades/window: 221
- OOS Sharpe: -0.533 (buy&hold: 0.956, delta: -1.49)
- OOS Sortino: -0.506
- OOS win rate: 0.4763 (844 discrete trades)
- OOS max drawdown: 95.8%
- OOS total return: -90.28% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.83 (worst trade -14.178%, avg losing trade -2.933%)
- Max consecutive losing trades: 10

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 221 | PASS |
| `min_oos_trades_total` | 120 | 1507 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.533 | FAIL |
| `min_oos_sortino` | 1.0 | -0.506 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4763 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 95.8 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.83 | PASS |
| `max_consecutive_losing_trades` | 11 | 10 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 241 | -0.034 | -20.3 |
| 2 | 2020-08-17 -> 2021-08-17 | 221 | -1.342 | -64.61 |
| 3 | 2021-08-17 -> 2022-08-17 | 245 | 0.287 | 1.35 |
| 4 | 2022-08-17 -> 2023-08-17 | 240 | -1.104 | -33.33 |
| 5 | 2023-08-17 -> 2024-08-17 | 267 | -0.396 | -21.02 |
| 6 | 2024-08-17 -> 2025-08-17 | 293 | -0.953 | -35.43 |


## VOF19 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=3.0, spike_mult=3.0, time_exit_bars=24, tp_mult=2.0, vol_ma_period=50`
- OOS windows: 6, total OOS trades: 1533, min trades/window: 180
- OOS Sharpe: -0.481 (buy&hold: 0.956, delta: -1.438)
- OOS Sortino: -0.328
- OOS win rate: 0.4833 (809 discrete trades)
- OOS max drawdown: 86.27%
- OOS total return: -78.51% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 6.72 (worst trade -15.007%, avg losing trade -2.234%)
- Max consecutive losing trades: 12

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 180 | PASS |
| `min_oos_trades_total` | 120 | 1533 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.481 | FAIL |
| `min_oos_sortino` | 1.0 | -0.328 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4833 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 86.27 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 6.72 | FAIL |
| `max_consecutive_losing_trades` | 11 | 12 | FAIL |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 287 | -0.271 | -24.42 |
| 2 | 2020-08-17 -> 2021-08-17 | 180 | -0.279 | -20.1 |
| 3 | 2021-08-17 -> 2022-08-17 | 242 | 0.181 | -0.24 |
| 4 | 2022-08-17 -> 2023-08-17 | 209 | -1.33 | -28.31 |
| 5 | 2023-08-17 -> 2024-08-17 | 294 | -0.602 | -22.33 |
| 6 | 2024-08-17 -> 2025-08-17 | 321 | -1.283 | -35.95 |


## VOF20 | volume_orderflow | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only on a volume-spike bar (volume > spike_mult x rolling average) that closes green. Short only on a volume-spike bar that closes red. Identical spike threshold both sides.
- Params: `sl_mult=3.0, spike_mult=3.0, time_exit_bars=72, tp_mult=2.0, vol_ma_period=20`
- OOS windows: 6, total OOS trades: 1289, min trades/window: 138
- OOS Sharpe: -0.358 (buy&hold: 0.956, delta: -1.315)
- OOS Sortino: -0.261
- OOS win rate: 0.5292 (686 discrete trades)
- OOS max drawdown: 84.74%
- OOS total return: -73.65% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 4.79 (worst trade -13.605%, avg losing trade -2.841%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 138 | PASS |
| `min_oos_trades_total` | 120 | 1289 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.358 | FAIL |
| `min_oos_sortino` | 1.0 | -0.261 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5292 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 84.74 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 4.79 | PASS |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 247 | 0.322 | 1.76 |
| 2 | 2020-08-17 -> 2021-08-17 | 138 | -0.583 | -31.39 |
| 3 | 2021-08-17 -> 2022-08-17 | 193 | -0.787 | -30.67 |
| 4 | 2022-08-17 -> 2023-08-17 | 184 | -0.857 | -21.47 |
| 5 | 2023-08-17 -> 2024-08-17 | 247 | -0.727 | -24.57 |
| 6 | 2024-08-17 -> 2025-08-17 | 280 | -0.106 | -8.1 |


## MLC01 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.55, horizon=6, lookback_bars=480, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 3587, min trades/window: 559
- OOS Sharpe: -2.409 (buy&hold: 0.956, delta: -3.365)
- OOS Sortino: -2.41
- OOS win rate: 0.5287 (1914 discrete trades)
- OOS max drawdown: 99.99%
- OOS total return: -99.99% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 11.59 (worst trade -23.841%, avg losing trade -2.056%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 559 | PASS |
| `min_oos_trades_total` | 120 | 3587 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -2.409 | FAIL |
| `min_oos_sortino` | 1.0 | -2.41 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5287 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 99.99 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 11.59 | FAIL |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 577 | -2.631 | -85.24 |
| 2 | 2020-08-17 -> 2021-08-17 | 559 | -1.512 | -75.75 |
| 3 | 2021-08-17 -> 2022-08-17 | 568 | -1.188 | -57.82 |
| 4 | 2022-08-17 -> 2023-08-17 | 673 | -3.686 | -77.87 |
| 5 | 2023-08-17 -> 2024-08-17 | 646 | -3.557 | -80.59 |
| 6 | 2024-08-17 -> 2025-08-17 | 564 | -3.645 | -78.46 |


## MLC02 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.55, horizon=6, lookback_bars=720, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 3624, min trades/window: 514
- OOS Sharpe: -2.412 (buy&hold: 0.956, delta: -3.369)
- OOS Sortino: -2.234
- OOS win rate: 0.5299 (1889 discrete trades)
- OOS max drawdown: 99.97%
- OOS total return: -99.97% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 12.01 (worst trade -22.301%, avg losing trade -1.857%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 514 | PASS |
| `min_oos_trades_total` | 120 | 3624 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -2.412 | FAIL |
| `min_oos_sortino` | 1.0 | -2.234 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5299 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 99.97 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 12.01 | FAIL |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 577 | -2.278 | -80.54 |
| 2 | 2020-08-17 -> 2021-08-17 | 640 | -1.374 | -69.46 |
| 3 | 2021-08-17 -> 2022-08-17 | 514 | -2.487 | -76.61 |
| 4 | 2022-08-17 -> 2023-08-17 | 667 | -4.599 | -82.74 |
| 5 | 2023-08-17 -> 2024-08-17 | 643 | -3.086 | -74.52 |
| 6 | 2024-08-17 -> 2025-08-17 | 583 | -2.159 | -57.83 |


## MLC03 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.55, horizon=12, lookback_bars=480, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 2185, min trades/window: 304
- OOS Sharpe: -1.521 (buy&hold: 0.956, delta: -2.477)
- OOS Sortino: -1.625
- OOS win rate: 0.4755 (1226 discrete trades)
- OOS max drawdown: 99.86%
- OOS total return: -99.85% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 15.1 (worst trade -37.868%, avg losing trade -2.508%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 304 | PASS |
| `min_oos_trades_total` | 120 | 2185 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.521 | FAIL |
| `min_oos_sortino` | 1.0 | -1.625 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4755 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 99.86 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 15.1 | FAIL |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 304 | -2.772 | -89.37 |
| 2 | 2020-08-17 -> 2021-08-17 | 311 | -0.633 | -56.13 |
| 3 | 2021-08-17 -> 2022-08-17 | 389 | -0.255 | -29.85 |
| 4 | 2022-08-17 -> 2023-08-17 | 371 | -2.957 | -73.07 |
| 5 | 2023-08-17 -> 2024-08-17 | 428 | -1.529 | -55.69 |
| 6 | 2024-08-17 -> 2025-08-17 | 382 | -1.932 | -60.35 |


## MLC04 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.55, horizon=12, lookback_bars=1440, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 1868, min trades/window: 214
- OOS Sharpe: -0.601 (buy&hold: 0.956, delta: -1.557)
- OOS Sortino: -0.575
- OOS win rate: 0.5443 (970 discrete trades)
- OOS max drawdown: 96.24%
- OOS total return: -93.43% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 9.07 (worst trade -22.629%, avg losing trade -2.494%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 214 | PASS |
| `min_oos_trades_total` | 120 | 1868 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.601 | FAIL |
| `min_oos_sortino` | 1.0 | -0.575 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5443 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 96.24 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 9.07 | FAIL |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 340 | -0.755 | -48.09 |
| 2 | 2020-08-17 -> 2021-08-17 | 214 | 1.131 | 76.73 |
| 3 | 2021-08-17 -> 2022-08-17 | 292 | -0.483 | -30.66 |
| 4 | 2022-08-17 -> 2023-08-17 | 323 | -3.471 | -71.36 |
| 5 | 2023-08-17 -> 2024-08-17 | 373 | -1.426 | -51.53 |
| 6 | 2024-08-17 -> 2025-08-17 | 326 | -0.606 | -25.65 |


## MLC05 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.55, horizon=24, lookback_bars=720, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 1193, min trades/window: 164
- OOS Sharpe: 0.028 (buy&hold: 0.956, delta: -0.928)
- OOS Sortino: 0.031
- OOS win rate: 0.5501 (698 discrete trades)
- OOS max drawdown: 92.21%
- OOS total return: -61.75% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 7.39 (worst trade -25.025%, avg losing trade -3.385%)
- Max consecutive losing trades: 6

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 164 | PASS |
| `min_oos_trades_total` | 120 | 1193 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.028 | FAIL |
| `min_oos_sortino` | 1.0 | 0.031 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5501 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 92.21 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 7.39 | FAIL |
| `max_consecutive_losing_trades` | 11 | 6 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 164 | -0.272 | -36.37 |
| 2 | 2020-08-17 -> 2021-08-17 | 174 | 2.137 | 302.6 |
| 3 | 2021-08-17 -> 2022-08-17 | 197 | -1.434 | -66.21 |
| 4 | 2022-08-17 -> 2023-08-17 | 228 | -0.905 | -36.5 |
| 5 | 2023-08-17 -> 2024-08-17 | 228 | -0.812 | -38.67 |
| 6 | 2024-08-17 -> 2025-08-17 | 202 | 0.508 | 13.47 |


## MLC06 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.55, horizon=48, lookback_bars=480, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 495, min trades/window: 42
- OOS Sharpe: -0.224 (buy&hold: 0.956, delta: -1.18)
- OOS Sortino: -0.265
- OOS win rate: 0.4519 (343 discrete trades)
- OOS max drawdown: 94.13%
- OOS total return: -86.35% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 6.75 (worst trade -31.977%, avg losing trade -4.739%)
- Max consecutive losing trades: 5

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 42 | PASS |
| `min_oos_trades_total` | 120 | 495 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.224 | FAIL |
| `min_oos_sortino` | 1.0 | -0.265 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4519 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 94.13 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 6.75 | FAIL |
| `max_consecutive_losing_trades` | 11 | 5 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 76 | 0.381 | 1.0 |
| 2 | 2020-08-17 -> 2021-08-17 | 42 | 0.793 | 36.59 |
| 3 | 2021-08-17 -> 2022-08-17 | 107 | -0.782 | -52.07 |
| 4 | 2022-08-17 -> 2023-08-17 | 99 | -1.603 | -56.35 |
| 5 | 2023-08-17 -> 2024-08-17 | 88 | -0.301 | -22.95 |
| 6 | 2024-08-17 -> 2025-08-17 | 83 | -0.855 | -38.63 |


## MLC07 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.55, horizon=48, lookback_bars=720, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 566, min trades/window: 72
- OOS Sharpe: 0.183 (buy&hold: 0.956, delta: -0.773)
- OOS Sortino: 0.215
- OOS win rate: 0.4674 (353 discrete trades)
- OOS max drawdown: 71.67%
- OOS total return: -36.19% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 7.59 (worst trade -31.119%, avg losing trade -4.102%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 72 | PASS |
| `min_oos_trades_total` | 120 | 566 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.183 | FAIL |
| `min_oos_sortino` | 1.0 | 0.215 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4674 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 71.67 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 7.59 | FAIL |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 72 | -0.005 | -23.87 |
| 2 | 2020-08-17 -> 2021-08-17 | 88 | 0.747 | 31.76 |
| 3 | 2021-08-17 -> 2022-08-17 | 88 | 0.489 | 11.38 |
| 4 | 2022-08-17 -> 2023-08-17 | 132 | -1.13 | -44.59 |
| 5 | 2023-08-17 -> 2024-08-17 | 89 | -0.149 | -16.96 |
| 6 | 2024-08-17 -> 2025-08-17 | 97 | 0.708 | 24.13 |


## MLC08 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.6, horizon=6, lookback_bars=480, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 3069, min trades/window: 443
- OOS Sharpe: -2.444 (buy&hold: 0.956, delta: -3.4)
- OOS Sortino: -1.862
- OOS win rate: 0.5366 (1556 discrete trades)
- OOS max drawdown: 99.91%
- OOS total return: -99.91% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 10.77 (worst trade -19.393%, avg losing trade -1.8%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 443 | PASS |
| `min_oos_trades_total` | 120 | 3069 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -2.444 | FAIL |
| `min_oos_sortino` | 1.0 | -1.862 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5366 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 99.91 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 10.77 | FAIL |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 493 | -1.872 | -66.99 |
| 2 | 2020-08-17 -> 2021-08-17 | 552 | -1.667 | -68.11 |
| 3 | 2021-08-17 -> 2022-08-17 | 443 | -3.041 | -77.1 |
| 4 | 2022-08-17 -> 2023-08-17 | 519 | -4.173 | -75.77 |
| 5 | 2023-08-17 -> 2024-08-17 | 577 | -2.929 | -66.91 |
| 6 | 2024-08-17 -> 2025-08-17 | 485 | -2.182 | -51.77 |


## MLC09 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.6, horizon=6, lookback_bars=1440, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 1519, min trades/window: 140
- OOS Sharpe: -1.795 (buy&hold: 0.956, delta: -2.751)
- OOS Sortino: -0.832
- OOS win rate: 0.502 (761 discrete trades)
- OOS max drawdown: 98.09%
- OOS total return: -98.08% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 11.57 (worst trade -20.778%, avg losing trade -1.795%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 140 | PASS |
| `min_oos_trades_total` | 120 | 1519 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.795 | FAIL |
| `min_oos_sortino` | 1.0 | -0.832 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.502 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 98.09 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 11.57 | FAIL |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 218 | -1.014 | -41.63 |
| 2 | 2020-08-17 -> 2021-08-17 | 355 | -2.002 | -65.28 |
| 3 | 2021-08-17 -> 2022-08-17 | 140 | -2.076 | -46.18 |
| 4 | 2022-08-17 -> 2023-08-17 | 247 | -3.163 | -51.13 |
| 5 | 2023-08-17 -> 2024-08-17 | 352 | -2.348 | -52.75 |
| 6 | 2024-08-17 -> 2025-08-17 | 207 | -1.16 | -23.65 |


## MLC10 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.6, horizon=12, lookback_bars=720, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 1978, min trades/window: 299
- OOS Sharpe: -1.011 (buy&hold: 0.956, delta: -1.967)
- OOS Sortino: -0.824
- OOS win rate: 0.5322 (1009 discrete trades)
- OOS max drawdown: 97.36%
- OOS total return: -97.09% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 11.86 (worst trade -26.817%, avg losing trade -2.261%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 299 | PASS |
| `min_oos_trades_total` | 120 | 1978 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.011 | FAIL |
| `min_oos_sortino` | 1.0 | -0.824 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5322 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 97.36 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 11.86 | FAIL |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 306 | -1.605 | -67.83 |
| 2 | 2020-08-17 -> 2021-08-17 | 334 | -0.074 | -22.73 |
| 3 | 2021-08-17 -> 2022-08-17 | 318 | -0.787 | -39.46 |
| 4 | 2022-08-17 -> 2023-08-17 | 299 | -2.77 | -57.29 |
| 5 | 2023-08-17 -> 2024-08-17 | 375 | -1.274 | -42.27 |
| 6 | 2024-08-17 -> 2025-08-17 | 346 | -0.594 | -21.47 |


## MLC11 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.6, horizon=24, lookback_bars=480, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 1416, min trades/window: 203
- OOS Sharpe: -0.894 (buy&hold: 0.956, delta: -1.851)
- OOS Sortino: -0.959
- OOS win rate: 0.5013 (778 discrete trades)
- OOS max drawdown: 98.77%
- OOS total return: -98.48% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 7.95 (worst trade -26.822%, avg losing trade -3.374%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 203 | PASS |
| `min_oos_trades_total` | 120 | 1416 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.894 | FAIL |
| `min_oos_sortino` | 1.0 | -0.959 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5013 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 98.77 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 7.95 | FAIL |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 203 | -0.262 | -35.24 |
| 2 | 2020-08-17 -> 2021-08-17 | 217 | 0.279 | -9.61 |
| 3 | 2021-08-17 -> 2022-08-17 | 220 | 0.137 | -9.37 |
| 4 | 2022-08-17 -> 2023-08-17 | 256 | -2.354 | -65.78 |
| 5 | 2023-08-17 -> 2024-08-17 | 278 | -3.17 | -78.48 |
| 6 | 2024-08-17 -> 2025-08-17 | 242 | -2.024 | -60.98 |


## MLC12 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.6, horizon=24, lookback_bars=720, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 1357, min trades/window: 206
- OOS Sharpe: -0.18 (buy&hold: 0.956, delta: -1.136)
- OOS Sortino: -0.181
- OOS win rate: 0.5333 (720 discrete trades)
- OOS max drawdown: 89.26%
- OOS total return: -77.78% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 7.5 (worst trade -22.44%, avg losing trade -2.991%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 206 | PASS |
| `min_oos_trades_total` | 120 | 1357 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.18 | FAIL |
| `min_oos_sortino` | 1.0 | -0.181 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5333 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 89.26 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 7.5 | FAIL |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 211 | -0.429 | -40.73 |
| 2 | 2020-08-17 -> 2021-08-17 | 206 | 1.359 | 110.01 |
| 3 | 2021-08-17 -> 2022-08-17 | 206 | 0.005 | -13.58 |
| 4 | 2022-08-17 -> 2023-08-17 | 240 | -1.247 | -42.58 |
| 5 | 2023-08-17 -> 2024-08-17 | 261 | -1.163 | -45.08 |
| 6 | 2024-08-17 -> 2025-08-17 | 233 | -0.912 | -34.48 |


## MLC13 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.6, horizon=48, lookback_bars=480, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 695, min trades/window: 86
- OOS Sharpe: -0.444 (buy&hold: 0.956, delta: -1.401)
- OOS Sortino: -0.505
- OOS win rate: 0.4988 (403 discrete trades)
- OOS max drawdown: 95.34%
- OOS total return: -93.43% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 5.42 (worst trade -27.059%, avg losing trade -4.996%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 86 | PASS |
| `min_oos_trades_total` | 120 | 695 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.444 | FAIL |
| `min_oos_sortino` | 1.0 | -0.505 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4988 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 95.34 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.42 | FAIL |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 109 | -0.608 | -50.45 |
| 2 | 2020-08-17 -> 2021-08-17 | 86 | 0.311 | -8.06 |
| 3 | 2021-08-17 -> 2022-08-17 | 123 | -0.625 | -45.14 |
| 4 | 2022-08-17 -> 2023-08-17 | 133 | -1.921 | -60.35 |
| 5 | 2023-08-17 -> 2024-08-17 | 125 | -0.76 | -37.36 |
| 6 | 2024-08-17 -> 2025-08-17 | 119 | 0.349 | 5.83 |


## MLC14 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.6, horizon=48, lookback_bars=1440, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 688, min trades/window: 79
- OOS Sharpe: -0.151 (buy&hold: 0.956, delta: -1.108)
- OOS Sortino: -0.153
- OOS win rate: 0.4958 (361 discrete trades)
- OOS max drawdown: 92.89%
- OOS total return: -75.47% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 5.41 (worst trade -24.433%, avg losing trade -4.512%)
- Max consecutive losing trades: 9

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 79 | PASS |
| `min_oos_trades_total` | 120 | 688 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.151 | FAIL |
| `min_oos_sortino` | 1.0 | -0.153 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4958 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 92.89 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 5.41 | FAIL |
| `max_consecutive_losing_trades` | 11 | 9 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 101 | -0.587 | -43.47 |
| 2 | 2020-08-17 -> 2021-08-17 | 79 | 1.377 | 116.36 |
| 3 | 2021-08-17 -> 2022-08-17 | 128 | -0.554 | -38.12 |
| 4 | 2022-08-17 -> 2023-08-17 | 153 | -1.701 | -49.71 |
| 5 | 2023-08-17 -> 2024-08-17 | 107 | -0.902 | -38.89 |
| 6 | 2024-08-17 -> 2025-08-17 | 120 | 0.33 | 5.45 |


## MLC15 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.65, horizon=6, lookback_bars=720, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 1392, min trades/window: 162
- OOS Sharpe: -1.514 (buy&hold: 0.956, delta: -2.47)
- OOS Sortino: -0.692
- OOS win rate: 0.5165 (699 discrete trades)
- OOS max drawdown: 94.89%
- OOS total return: -94.32% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 8.18 (worst trade -13.94%, avg losing trade -1.705%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 162 | PASS |
| `min_oos_trades_total` | 120 | 1392 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.514 | FAIL |
| `min_oos_sortino` | 1.0 | -0.692 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5165 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 94.89 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 8.18 | FAIL |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 211 | -0.473 | -20.31 |
| 2 | 2020-08-17 -> 2021-08-17 | 298 | 0.186 | -0.23 |
| 3 | 2021-08-17 -> 2022-08-17 | 162 | -3.546 | -66.72 |
| 4 | 2022-08-17 -> 2023-08-17 | 243 | -3.994 | -58.9 |
| 5 | 2023-08-17 -> 2024-08-17 | 265 | -0.703 | -17.93 |
| 6 | 2024-08-17 -> 2025-08-17 | 213 | -2.245 | -36.34 |


## MLC16 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.65, horizon=12, lookback_bars=480, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 1864, min trades/window: 286
- OOS Sharpe: -1.308 (buy&hold: 0.956, delta: -2.264)
- OOS Sortino: -0.948
- OOS win rate: 0.5216 (949 discrete trades)
- OOS max drawdown: 98.23%
- OOS total return: -98.18% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 0%
- Worst/avg loss ratio: 10.06 (worst trade -22.388%, avg losing trade -2.226%)
- Max consecutive losing trades: 7

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 286 | PASS |
| `min_oos_trades_total` | 120 | 1864 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.0 | FAIL |
| `min_oos_sharpe` | 1.0 | -1.308 | FAIL |
| `min_oos_sortino` | 1.0 | -0.948 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5216 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 98.23 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 10.06 | FAIL |
| `max_consecutive_losing_trades` | 11 | 7 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 320 | -2.639 | -80.6 |
| 2 | 2020-08-17 -> 2021-08-17 | 318 | -1.11 | -55.5 |
| 3 | 2021-08-17 -> 2022-08-17 | 290 | -0.047 | -11.79 |
| 4 | 2022-08-17 -> 2023-08-17 | 292 | -1.974 | -44.05 |
| 5 | 2023-08-17 -> 2024-08-17 | 358 | -0.885 | -31.63 |
| 6 | 2024-08-17 -> 2025-08-17 | 286 | -1.458 | -37.58 |


## MLC17 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.65, horizon=12, lookback_bars=720, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 1390, min trades/window: 194
- OOS Sharpe: -0.943 (buy&hold: 0.956, delta: -1.899)
- OOS Sortino: -0.569
- OOS win rate: 0.5378 (701 discrete trades)
- OOS max drawdown: 94.06%
- OOS total return: -92.84% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 17%
- Worst/avg loss ratio: 9.99 (worst trade -22.937%, avg losing trade -2.297%)
- Max consecutive losing trades: 8

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 194 | PASS |
| `min_oos_trades_total` | 120 | 1390 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.167 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.943 | FAIL |
| `min_oos_sortino` | 1.0 | -0.569 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5378 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 94.06 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 9.99 | FAIL |
| `max_consecutive_losing_trades` | 11 | 8 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 217 | -1.211 | -54.0 |
| 2 | 2020-08-17 -> 2021-08-17 | 245 | -0.583 | -36.02 |
| 3 | 2021-08-17 -> 2022-08-17 | 217 | -1.268 | -43.15 |
| 4 | 2022-08-17 -> 2023-08-17 | 224 | -2.235 | -41.54 |
| 5 | 2023-08-17 -> 2024-08-17 | 293 | -1.43 | -36.41 |
| 6 | 2024-08-17 -> 2025-08-17 | 194 | 0.703 | 15.08 |


## MLC18 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.65, horizon=24, lookback_bars=480, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 1411, min trades/window: 203
- OOS Sharpe: -0.741 (buy&hold: 0.956, delta: -1.697)
- OOS Sortino: -0.701
- OOS win rate: 0.5282 (746 discrete trades)
- OOS max drawdown: 96.27%
- OOS total return: -96.09% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 33%
- Worst/avg loss ratio: 9.89 (worst trade -31.557%, avg losing trade -3.192%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 203 | PASS |
| `min_oos_trades_total` | 120 | 1411 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.333 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.741 | FAIL |
| `min_oos_sortino` | 1.0 | -0.701 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5282 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 96.27 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 9.89 | FAIL |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 203 | -1.353 | -65.32 |
| 2 | 2020-08-17 -> 2021-08-17 | 252 | 0.085 | -20.32 |
| 3 | 2021-08-17 -> 2022-08-17 | 206 | 0.42 | 8.7 |
| 4 | 2022-08-17 -> 2023-08-17 | 243 | -2.447 | -64.62 |
| 5 | 2023-08-17 -> 2024-08-17 | 271 | -1.256 | -46.56 |
| 6 | 2024-08-17 -> 2025-08-17 | 236 | -0.858 | -31.08 |


## MLC19 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.65, horizon=24, lookback_bars=1440, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 825, min trades/window: 101
- OOS Sharpe: -0.06 (buy&hold: 0.956, delta: -1.017)
- OOS Sortino: -0.038
- OOS win rate: 0.5694 (418 discrete trades)
- OOS max drawdown: 85.05%
- OOS total return: -45.27% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 67%
- Worst/avg loss ratio: 7.02 (worst trade -22.315%, avg losing trade -3.18%)
- Max consecutive losing trades: 5

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 101 | PASS |
| `min_oos_trades_total` | 120 | 825 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.667 | FAIL |
| `min_oos_sharpe` | 1.0 | -0.06 | FAIL |
| `min_oos_sortino` | 1.0 | -0.038 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.5694 | PASS |
| `max_oos_drawdown_pct` | 10.0 | 85.05 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 7.02 | FAIL |
| `max_consecutive_losing_trades` | 11 | 5 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 131 | 0.197 | -2.49 |
| 2 | 2020-08-17 -> 2021-08-17 | 163 | 0.412 | 7.12 |
| 3 | 2021-08-17 -> 2022-08-17 | 101 | 0.04 | -3.17 |
| 4 | 2022-08-17 -> 2023-08-17 | 178 | -1.765 | -40.63 |
| 5 | 2023-08-17 -> 2024-08-17 | 140 | -1.141 | -33.34 |
| 6 | 2024-08-17 -> 2025-08-17 | 112 | 1.318 | 36.72 |


## MLC20 | ml_classifier | 4e8a7d31

**Verdict: KILL**

- Direction rule: Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. Short only when P(up) <= (1 - confidence_threshold). Identical threshold, mirrored around 0.5, for both sides.
- Params: `confidence_threshold=0.65, horizon=48, lookback_bars=720, retrain_every=168, rsi_period=14`
- OOS windows: 6, total OOS trades: 751, min trades/window: 100
- OOS Sharpe: 0.053 (buy&hold: 0.956, delta: -0.903)
- OOS Sortino: 0.055
- OOS win rate: 0.4924 (396 discrete trades)
- OOS max drawdown: 75.96%
- OOS total return: -51.72% (buy&hold: 1038.13%)
- Windows with positive Sharpe: 50%
- Worst/avg loss ratio: 6.91 (worst trade -25.194%, avg losing trade -3.647%)
- Max consecutive losing trades: 11

| Condition | Threshold | Actual | Result |
|---|---|---|---|
| `min_oos_trades_per_window` | 20 | 100 | PASS |
| `min_oos_trades_total` | 120 | 751 | PASS |
| `min_windows_positive_sharpe_frac` | 0.67 | 0.5 | FAIL |
| `min_oos_sharpe` | 1.0 | 0.053 | FAIL |
| `min_oos_sortino` | 1.0 | 0.055 | FAIL |
| `min_oos_win_rate` | 0.5 | 0.4924 | FAIL |
| `max_oos_drawdown_pct` | 10.0 | 75.96 | FAIL |
| `max_worst_to_avg_loss_ratio` | 5.0 | 6.91 | FAIL |
| `max_consecutive_losing_trades` | 11 | 11 | PASS |

Per-window OOS detail:

| Window | OOS period | Trades | Sharpe | Return% |
|---|---|---|---|---|
| 1 | 2019-08-17 -> 2020-08-17 | 124 | -0.49 | -41.34 |
| 2 | 2020-08-17 -> 2021-08-17 | 100 | 0.882 | 46.43 |
| 3 | 2021-08-17 -> 2022-08-17 | 123 | 0.991 | 49.3 |
| 4 | 2022-08-17 -> 2023-08-17 | 148 | -1.337 | -43.32 |
| 5 | 2023-08-17 -> 2024-08-17 | 124 | 0.001 | -8.75 |
| 6 | 2024-08-17 -> 2025-08-17 | 132 | -0.62 | -27.19 |

