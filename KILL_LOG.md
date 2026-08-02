# KILL_LOG

Append-only. Every variant screened through `research/dca_harness/` gets
exactly one entry here, pass or kill, in the order it was run. Never edit
or delete a past entry — if a variant is revisited, it gets a new entry
with a new name.

See `docs/research-pipeline.md` for the gate definition and the
pre-registered manifest this log is populated from.

---

## 2026-07-31 — DCA improvement screen (7 families + D5 control + D2 bookend)

Run via `research/dca_harness/run_screen.py`, full cached BTCUSDT history
(Binance spot, 2017-09-01 → 2026-07-31, 935,948 5m bars), gate per
`docs/research-pipeline.md`. Engine validated against real live S5 history
first (see that doc's validation section) — a real timing bug was found
and fixed pre-run; the residual gap vs live is explained by Kraken-perp vs
Binance-spot price divergence (median 0.12%), not a code defect. **Results
below are valid for relative ranking of variants against D5 and each
other, not for predicting exact live dollar performance.**

**Verdict: 31/31 KILL. Nothing promoted.**

| name | family | n_baskets | win_rate | total_net_pnl | h1_net_pnl | h2_net_pnl | h1_baskets/mo | h2_baskets/mo | sharpe−buyhold | verdict | kill_reasons |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D5_control | control | 4061 | 0.4388 | -8367.37 | -5826.06 | -2541.31 | 53.34 | 22.64 | -0.723 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F1a_maxlots_4 | F1_basket_cap | 5452 | 0.411 | -12987.64 | -6737.05 | -6250.59 | 64.6 | 37.4 | -0.432 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F1b_maxlots_6 | F1_basket_cap | 4738 | 0.423 | -12588.28 | -7010.74 | -5577.55 | 58.56 | 30.08 | -0.38 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F1c_maxlots_8 | F1_basket_cap | 4471 | 0.4276 | -12613.89 | -6353.66 | -6260.23 | 56.26 | 27.39 | -0.748 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F1d_maxlots_12 | F1_basket_cap | 4232 | 0.4345 | -11797.97 | -6811.94 | -4986.03 | 54.46 | 24.71 | -0.723 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F1e_notional_2000 | F1_basket_cap | 5102 | 0.4145 | -12411.12 | -6252.73 | -6158.4 | 61.7 | 33.75 | -0.192 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F1f_notional_3000 | F1_basket_cap | 4563 | 0.4254 | -11232.82 | -5936.92 | -5295.9 | 57.33 | 28.05 | -1.244 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F1g_notional_4000 | F1_basket_cap | 4358 | 0.4305 | -12723.24 | -6918.84 | -5804.41 | 55.51 | 26.02 | -1.153 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F2a_drift_-0.25 | F2_drift_gate | 4161 | 0.4249 | -7675.63 | -4963.41 | -2712.22 | 54.26 | 23.59 | -0.196 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F2b_drift_-0.50 | F2_drift_gate | 4132 | 0.4288 | -7396.36 | -4865.51 | -2530.85 | 53.98 | 23.33 | -0.323 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F2c_drift_-0.75 | F2_drift_gate | 4108 | 0.4333 | -7938.69 | -5174.62 | -2764.07 | 53.88 | 22.97 | -0.862 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F2d_drift_-1.00 | F2_drift_gate | 4091 | 0.4358 | -8070.28 | -5257.52 | -2812.75 | 53.7 | 22.84 | -1.398 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F3a_atrmult_1.5 | F3_atr_exit | 3778 | 0.4452 | -8210.74 | -4984.36 | -3226.38 | 44.1 | 26.59 | -0.917 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F3b_atrmult_2.0 | F3_atr_exit | 3217 | 0.5002 | -6731.11 | -4223.46 | -2507.65 | 37.81 | 22.38 | -0.483 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0 |
| F3c_atrmult_2.5 | F3_atr_exit | 2915 | 0.5441 | -4884.98 | -1857.12 | -3027.86 | 35.01 | 19.53 | -0.717 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0 |
| F3d_atrmult_3.0 | F3_atr_exit | 2719 | 0.5774 | -5775.99 | -3860.03 | -1915.96 | 33.55 | 17.32 | -1.302 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0 |
| F4a_time_24h | F4_time_exit | 4781 | 0.4175 | -12334.16 | -6697.74 | -5636.42 | 59.01 | 30.44 | -1.152 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F4b_time_48h | F4_time_exit | 4243 | 0.4341 | -11333.94 | -6481.17 | -4852.78 | 54.57 | 24.81 | -0.724 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F4c_time_72h | F4_time_exit | 4132 | 0.4364 | -9936.59 | -5600.45 | -4336.14 | 53.85 | 23.46 | -0.723 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F4d_time_96h | F4_time_exit | 4088 | 0.4386 | -8586.53 | -5886.38 | -2700.15 | 53.51 | 22.97 | -0.724 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F5a_taper_0.9 | F5_sizing | 4076 | 0.4399 | -8625.97 | -6038.19 | -2587.78 | 53.47 | 22.79 | -1.333 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F5b_taper_0.8 | F5_sizing | 4083 | 0.4399 | -8694.61 | -6092.13 | -2602.48 | 53.49 | 22.9 | -0.707 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F5c_taper_0.7 | F5_sizing | 4086 | 0.4398 | -9016.44 | -6091.12 | -2925.32 | 53.51 | 22.94 | -1.1 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F5d_vol_scaled | F5_sizing | 4055 | 0.4377 | -6807.4 | -4753.22 | -2054.18 | 53.38 | 22.49 | -0.325 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F6a_ema9_21 | F6_trend_gate | 3245 | 0.4438 | -4891.87 | -3476.17 | -1415.7 | 41.59 | 19.12 | -1.01 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F6b_ema12_26 | F6_trend_gate | 3322 | 0.4437 | -5211.95 | -3802.85 | -1409.1 | 42.88 | 19.27 | -0.175 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F6c_ema20_50 | F6_trend_gate | 3481 | 0.4487 | -5723.18 | -3871.0 | -1852.17 | 45.84 | 19.29 | -0.25 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F7a_cooldown_1 | F7_cooldown | 2977 | 0.4417 | -7202.38 | -4394.07 | -2808.31 | 36.24 | 19.46 | -1.022 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F7b_cooldown_2 | F7_cooldown | 2573 | 0.4446 | -6661.66 | -3765.32 | -2896.34 | 30.08 | 18.05 | -1.09 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| F7c_cooldown_3 | F7_cooldown | 2287 | 0.4403 | -5238.33 | -2997.92 | -2240.41 | 26.19 | 16.6 | -0.38 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0;wr<0.50 |
| D2_no_loss_limit_weekly_exit | bookend | 1678 | 0.7116 | -8985.32 | -3448.97 | -5536.35 | 19.33 | 12.07 | -0.396 | KILL | h1<=0;h2<=0;sharpe_minus_buyhold<0 |

**Reading these results:**

- **Frequency floor was never the binding constraint** — every variant
  cleared ≥10 baskets/month in both halves by a wide margin (worst case
  12.07/mo). The kill reasons are h1/h2/Sharpe-vs-buyhold, not frequency.
- **F1 (basket-growth cap, the priority-one mechanism from the thin-sample
  analysis) did not help over this window — it made absolute PnL worse in
  6 of 7 points.** Capping a basket removes the "keep averaging down until
  it eventually recovers" behavior that occasionally saves a position; over
  a 9-year history containing multi-year bear stretches (2018, 2022) where
  price never mean-reverted back to a basket's average cost, that behavior
  gets forced to crystallize losses instead of waiting them out. The
  dilution-mechanism finding from the 28-basket live sample was real and
  well-supported *for that sample and that regime*, but doesn't generalize
  cleanly across BTC's full multi-cycle history — a concrete instance of
  the thin-sample/engine-validated distinction this log exists to preserve.
- **F3 (ATR-scaled loss limit) is the only family that moved WR and net
  PnL meaningfully in the right direction** (WR 44%→50–58%, loss cut from
  -$8,367 to as little as -$4,885 at 2.5x) without passing the gate. Widest
  margin of improvement of anything tried. Worth a narrower, more targeted
  follow-up (see below) rather than being discarded with the rest.
- **D2 (no loss-limit + weekly force-exit) had the highest win rate by far
  (71%) but the worst tail** — removing the per-basket stop entirely lets
  losses concentrate into fewer, much larger drawdowns instead of many
  small ones. High WR alone is not evidence of a good rule; this is a
  cautionary result, not a near-miss.
- **The core result — 0/31 pass, including the control — is itself
  informative.** It reproduces, in an independently-built harness on
  independent (Binance, not the original) data, the same "0 passes"
  outcome the pre-existing WF sweep of ~1,970 combos reportedly found. A
  long-only, fixed-cadence, mean-reversion-flavored rule structurally
  cannot beat `sharpe_minus_buyhold >= 0` against BTC's full-history
  buy-and-hold return (Sharpe 0.769 over 2017–2026, dominated by the
  2020–21 and 2023–25 bull runs) no matter how the exit/entry/sizing
  mechanics are reshaped. This corroborates the standing diagnosis that
  the binding constraint is alpha, not costs or fill mechanics — consistent
  with, not contradicting, the account given at the start of this program.

---

## 2026-08-02 — DCA (S5) lineage closed

This screen closes the DCA backtest program: 31/31 KILL here, on top of zero
passes across the earlier dca_4h_v1/v2 and dca_5m_v3 backtests (2026-07-26/27,
logged in `research/KILL_LOG.md`, not this file — see that log's 2026-08-02
closing-summary entry for the full generation-by-generation account and the
note on why this program ended up in a second, separate KILL_LOG).

**Recommendation: pause live S5 in the Strategy Lab dashboard** (`active:
false`, dashboard action, not a code change). The D5 control above is the
exact unmodified rule S5 runs live today, and it KILLs against BTC's
full-history buy-and-hold. S5's live paper track record (best win rate of
the 58 paper strategies) reflects one uncapped basket's recovery inside a
short sample (28 baskets, June 14 – July 31 2026), not a validated edge.
See `docs/roadmap.md` v8.6 (Part 3) for the full writeup.
