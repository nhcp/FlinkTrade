# FlinkTrade Research Status

August 2 2026

**Nothing in this research program currently qualifies as production or sellable.** Every strategy family tested to date — the original 22-experiment crypto harness, the DCA lineage, the FX/gold/indices track, C-13, and now a delta-neutral funding-carry pilot — has failed rigorous validation. C-13 was the last directional/timing candidate standing; it no longer is, and the one non-directional carry idea tested since has also failed.


## What the research harness is

The research harness (research/sweep.py, research/harness.py) is a pre-registered, append-only testing system that runs a strategy against the full available BTC and ETH price history on a rolling basis — fitting the strategy's settings on one block of historical data, then measuring performance on the next block it has never seen, then repeating — so that results reflect genuine out-of-sample behaviour rather than the appearance of performance created by tuning and testing on the same data. Every strategy must pass a fixed set of conditions before it can be considered viable, and every result is recorded permanently in research/KILL_LOG.md. Results cannot be deleted or retroactively adjusted; a strategy that fails its gate stays killed.


## Track 1 — Crypto WF-sweep harness: 22/22 KILL

The table below covers all 22 unique experiments run through the harness. "WF-SWEEP" entries used the rolling 18-month/6-month walk-forward method across BTC and ETH. "Maker retest" entries re-ran the four strategies that looked best under standard costs, this time modelling limit-order entries to test whether lower fees would change the result.

| Name | What was tested | Verdict |
|------|-----------------|---------|
| funding_capture_v1 | Shorting BTC perpetual futures specifically to collect the funding rate, ignoring price direction | KILL |
| trend_200sma_v1 | Buying when price was above its 200-day moving average, selling when below — a classic trend-following rule on daily bars | KILL |
| rsi_meanrev_1h_v1 | Buying when RSI dropped below 30 and selling short when RSI rose above 70, on hourly BTC — raw mean-reversion | KILL |
| rsi_meanrev_1h_v2 | Same as v1 with ATR-based stop losses added and a 24-hour time stop to force exits | KILL |
| rsi_meanrev_1h_v3 | Long-only version of v2 — the short side was removed after diagnosing it as the bigger loser | KILL |
| dca_4h_v1 | Buying BTC every 4 hours continuously with no cap on how many positions could accumulate | KILL |
| dca_4h_v2 | Same as v1 but capped at 6 open positions at once, limiting maximum exposure | KILL |
| dca_5m_v3 | Same as v2 but checking exits every 5 minutes instead of every hour — finer resolution made results worse, not better | KILL |
| dual_momentum (WF-SWEEP) | Entering when both short-term and long-term price momentum pointed in the same direction on hourly BTC and ETH | KILL |
| momentum_breakout (WF-SWEEP) | Entering when price broke a recent high or low with a momentum confirmation filter | KILL |
| trend_pullback (WF-SWEEP) | Buying a temporary dip in an established uptrend — price above a long moving average, RSI temporarily pulled back | KILL |
| volatility_expansion (WF-SWEEP) | Entering when the true price range expanded well above its recent average, signalling a possible breakout | KILL |
| guarded_meanrev (WF-SWEEP) | RSI mean reversion with a trend guard added to block entries that went against the dominant trend direction | KILL |
| volume_confirm (WF-SWEEP) | Breakout entries confirmed by a volume spike at least 1.5 to 3 times above the rolling average | KILL |
| time_patterns (WF-SWEEP) | Testing whether certain hours of the day or days of the week produced reliably better returns | KILL |
| mtf_alignment (WF-SWEEP) | Entering only when the 1-hour and 4-hour timeframes both pointed in the same direction | KILL |
| statistical_zscore (WF-SWEEP) | Buying when price fell more than two standard deviations below its rolling mean, expecting reversion to average | KILL |
| composite (WF-SWEEP) | A blended signal combining RSI, volume, and momentum into a single composite score, entering when the score crossed a threshold | KILL |
| dual_momentum_maker_v1 (maker retest) | Dual momentum retested with limit-order entries modelled realistically — fill rates came back at 97% | KILL |
| trend_pullback_maker_v1 (maker retest) | Trend pullback retested with limit-order entries — fill rates 100%, still KILL on risk-adjusted gate | KILL |
| volatility_expansion_maker_v1 (maker retest) | Volatility expansion retested with limit-order entries — fill rates 97% | KILL |
| volume_confirm_maker_v1 (maker retest) | Volume confirm retested with limit-order entries — fill rates 98% | KILL |

**Conclusion:** after twenty-two experiments spanning every major category of 1-hour BTC and ETH indicator signal — trend following, mean reversion, momentum, volume confirmation, volatility breakout, time-of-day patterns, and multi-timeframe alignment — not one strategy beat buy-and-hold on a risk-adjusted basis at the cost structure available to a retail futures trader (roughly 0.15% per side maker, 0.29% taker, plus slippage). The four walk-forward families that showed positive total returns in the initial sweep were retested with a realistic limit-order fill model to see whether lower execution costs would rescue them, and fill rates of 97–100% confirmed that limit orders at the signal bar's close almost always fill — meaning the cost reduction was real but made no difference to the final result. The problem is not how trades are executed. The problem is that none of the tested signal families carry enough information about the next move to reliably cover costs across seven years of BTC and ETH price history.


## Track 2 — DCA lineage: 0/34 pass, formally closed

A dedicated improvement program (`research/dca_harness/`) ran a 31-variant screen across 7 mechanic families — basket-lot cap, mid-basket drift gate, ATR-scaled loss limit, time-based exit, sizing taper, faster trend gate, cooldown-after-loss — plus an unmodified-rule control and a no-loss-limit bookend, against 935,948 5-minute Binance BTCUSDT bars (2017–2026). The harness was validated against 28 real live S5 baskets before the screen ran. **31/31 KILL, including the unmodified-rule control** — the exact rule the live S5 strategy runs today. Combined with the earlier dca_4h_v1/v2 and dca_5m_v3 backtests (also KILL, in the table above), the full DCA lineage has returned **zero passes across every generation tested (34 total variants)**.

Core finding: DCA's occasional wins and its catastrophic losses are the same mechanism — uncapped averaging into a falling market. A basket-lot cap, the most obvious fix, made absolute PnL *worse* in 6 of 7 tested cap levels, because it forces baskets that would eventually have recovered to instead crystallize as losses, and BTC's history contains multi-year stretches (2018, 2022) where that recovery never comes. Full results: `KILL_LOG.md` (repo root) and `research/KILL_LOG.md`. Recommendation on record: pause live S5 in the Strategy Lab dashboard — not yet executed as of this writing.


## Track 3 — FX / Gold / Indices: 0/11 pass, formally closed

A separate research setup (`fx-research`, not part of this repo) tested 5 strategy families — RSI mean reversion, Bollinger mean reversion, volatility expansion, time-of-day, session breakout — plus a momentum/trend-following family added specifically to test the opposite hypothesis, across 4 symbols (EURUSD, XAUUSD, SPX500, GER40), 1-hour bars, 2017–2024, same walk-forward discipline as the crypto track. **0/11 family-symbol gate evaluations passed**, across 3 waves. Every mean-reversion and breakout-fade family failed by fighting a strong 2017–2024 bull market in gold and equity indices; the momentum family built specifically to ride that trend came closest (XAUUSD near-miss, 3-4 of 5 conditions) but still failed a relaxed, single-symbol, non-benchmark-relative re-gate on drawdown reduction and profit factor. Full account: `fx-research/STATUS.md` and `fx-research/KILL_LOG.md`.


## Track 4 — C-13: no longer a surviving candidate

C-13 (`c13-paper-trade.service`, a separate paper-trading daemon on the production server, not part of this repo) was the only strategy in the entire research program not yet formally killed. It runs a BTC "asymmetric dip-entry" rule — buy, add one capped second unit on a confirmed 2% dip, exit on +2% profit / -3% stop (pinned to the initial entry) / 10-day time limit — whose original validation script does not exist anywhere on disk: not in this repo, not in `rule-lab`, not in `fx-research`, not in `c13-paper-trade` itself.

**August 2 2026: the missing backtest was reconstructed from scratch** (`research/c13_harness/`), using only the parameters preserved in the live daemon, and run over the full available BTCUSDT daily history (2017–2026, 779 rounds). **Result: KILL** on the stop-check resolution that matches how the live daemon actually trades (46.7% win rate vs. a 50% gate threshold) — it only passes (58.2% WR) under a coarser, more optimistic resolution that the original validation most likely used. Regime check: both 2018 and 2022 show win rates *below* the full-sample average — C-13 is not immune to the sustained-downtrend regime that killed the DCA lineage. One real structural difference from DCA survives (losses after the addon fires average smaller than losses before it, -1.3% vs -2.3% — averaging down here shrinks a loss's size instead of delaying it, the opposite of DCA's failure mode) but is not enough to save the overall result. Full account: `docs/roadmap.md` Part 6 (August 2 2026 entry), `docs/research-pipeline.md` ("C-13 dip-entry" section), `research/KILL_LOG.md` (`c13_dip_entry_v1` entry).

**C-13 continues running live** as a zero-cost forward data point — pausing it would destroy the one thing the reconstruction can't supply, real live execution data at the resolution that actually matters — but it is no longer treated as a surviving candidate awaiting confirmation. The 90-day evaluation due late September 2026 should be read as a check on whether live data confirms or narrows this KILL, not as a promotion gate.

The service name is c13-paper-trade.service and the process is:

    ExecStart=/usr/bin/python3 /home/deploy/c13-paper-trade/c13_daemon.py

Live status as of August 2 2026: 7 closed rounds (4 profit / 3 stop), 57.1% win rate, +0.345% cumulative net, 38 of 90 minimum days elapsed. Thin, and consistent with the KILL verdict above, not evidence against it.

To check whether C-13 is running:

    ssh deploy@167.233.85.154 "sudo systemctl status c13-paper-trade"


## Track 5 — Funding-carry pilot: delta-neutral, KILL

A different hypothesis class from the other four tracks — not a directional or timing signal, a carry/risk-premium trade: hold long spot / short perp, unit-hedged, continuously, no price-based entry or exit timing, collect (or pay) whatever funding the market offers, rebalance only to control notional drift. This is not a rerun of the Track 1 `funding_capture_v1` entry (shorting perp on a funding-rate threshold, no hedge, "assumes perfect hedge" per its own note) — it is the hedged, continuously-held version that hypothesis actually deserved.

**Result: KILL on both BTC and ETH, on two independent grounds.** Net annualized yield on deployed capital (spot notional + perp initial margin, 3x leverage, $4,000/leg — the pilot's own pre-registered "reasonable" cash-and-carry config) came in at +4.51% (BTC) / +5.03% (ETH) against a >15% gate, over the full available history (Binance funding data, 2019-09 to 2026-08, ~7 years; Kraken Futures' own funding history was checked and found too thin, ~1 year, for this test). Separately, and more importantly: modelled with a realistic, non-cross-margined perp account (the standard case unless a venue offers unified portfolio margin between spot holdings and futures shorts), the position was liquidated on the perp leg alone during a sharp historical up-move — BTC on 2020-08-02, ETH on 2020-02-05 — despite being fully delta-neutral in dollar terms. The three named crash-day stress scenarios (2020-03 COVID, 2022-05 Terra, 2022-11 FTX) all survived comfortably; a down-move helps a short-perp leg, it does not threaten it. The actual danger for this specific construction is a melt-up, not a cascade — the opposite of what the crash-day framing in the original brief anticipated, and worth carrying forward as a general lesson for any future short-perp carry idea. A leverage sensitivity sweep (0.05x-5.0x) found no leverage level that is both capital-efficient enough to be worth doing and survives the realistic margin model — the only survivable configurations require posting 3.3x-5x the position's own notional as margin, at which point yield falls to +0.3%-1.6%.

Full pre-registration, methodology (including the mark-price-vs-last-price liquidation-check distinction and why it matters), and the complete results table: `docs/research-pipeline.md` ("Funding-carry pilot" section) and `research/KILL_LOG.md` (`funding_carry_dn_v1` entry). Code: `research/funding_carry/`.


## Track 6 — Leveraged-token rebalancing pilot: KILL (run under explicit override)

A structurally different hypothesis from every track above: not a
directional/timing signal on spot price, and not a carry trade — a test of
whether *forced, non-informational* order flow (crypto leveraged-token
issuers trading to hold a constant leverage band) creates a temporary,
predictable price overshoot in the token's own traded price that reverts
over the following few days. Mechanism, entry/exit rule, cost model,
walk-forward split, and two negative controls (shuffled-price, random-entry
— new to this program) are fully pre-registered and committed:
`docs/research-pipeline.md` ("Leveraged-token rebalancing pilot" section),
`research/gates/leveraged_token_rebal_v1.json`,
`research/leveraged_token_rebal/`.

**Pre-registered 2026-08-21, initially not run.** This program is
documented above as suspended for new strategy families pending Fix 10
(unrelated ML label-pipeline rebuild, gated on explicit approval per
`CLAUDE.md`) — confirmed still active as of 2026-08-21 (retrain cron still
disabled, model files unchanged since June, this file and
`docs/roadmap.md` unchanged since Aug 2). Leveraged-token rebalancing is a
new family under this program's own definition. Given the choice to
override, pre-register-only, or stop, the design was pre-registered and
committed first, with the backtest deliberately not run.
`research/leveraged_token_rebal/run_gate.py` carries the same hold notice
as a printed warning — correction to the original phrasing above: it is
informational only, not a functional block (`run_gate.py`'s only
executable guard is the standing `_check_committed()` git-status check
every gate in this program uses, unrelated to the Fix 10 hold).

**OVERRIDE LOGGED — 2026-08-21.** The user explicitly authorized running
this specific gate as a one-off exception, in writing, after being told
the suspension was confirmed still active. This is **not** a resumption
of the general program and does **not** lift the suspension for any other
new strategy family — it applies only to `leveraged_token_rebal_v1`.
Stated rationale for the exception: Fix 10 is specific to the ML
SL/TP-label pipeline used by the ML-classifier live strategies
(S7/S9/S33/S34/S43/S51 per `CLAUDE.md`) — it gates retraining
`ml_model.pkl`/`lgbm_model.pkl`/etc. on a corrected label distribution and
a locked holdout partition. `leveraged_token_rebal_v1` is a fixed-rule,
mechanically-triggered strategy (percentile-of-trailing-move trigger,
fixed fade direction, fixed 3-bar hold) with no ML model, no training
data, and no label of any kind in its inputs or logic — Fix 10's scope
does not touch it. This distinction is the user's judgment call, recorded
here for auditability, not re-litigated by this entry. Gate, strategy,
and engine code were run exactly as pre-registered in commit `f91c4fb`
(one pre-run wiring bugfix in `run_gate.py`, commit `b535246` — a
nonexistent `gate["cost_per_side"]` key was fixed to read the
pre-registered `cost_model.cost_per_side_pct`; the 0.30% value itself was
never touched, and this was a crash-before-any-data-fetched fix, not a
results-driven adjustment). No threshold or parameter was changed because
of anything learned from running it.

**Result: KILL on both BTCUPUSDT and BTCDOWNUSDT — well-powered, not
INSUFFICIENT_POWER** (43/48 stitched-OOS trades vs. a 30 minimum). 4 of 7
conditions failed on both symbols: OOS Sharpe (-0.41/-0.28 vs. >=1.0),
both-windows-positive (2022's bear trend, OOS2, wiped out both symbols'
otherwise-positive OOS1), and — the most decisive finding — **both
negative controls, on both symbols**: real OOS Sharpe landed at the
40th-51st percentile of 500 shuffled-price runs and the 40th-41st
percentile of 500 random-entry runs, far short of the required 95th. The
rule performs indistinguishably from randomly-timed, randomly-directed
trades of the same frequency and holding period — the forced-flow
overshoot-and-revert story this pilot was built to test is not supported
by this data. Full metrics, control distributions, and condition table:
`research/KILL_LOG.md` (`leveraged_token_rebal_v1`, 2026-08-21) and
`docs/research-pipeline.md` (pilot's "Result" section).


## Track 7 — Volatility risk premium, regime-gated pilot: pre-registered, not run

A structurally different hypothesis from every track above: not a
directional/timing signal, not a carry trade in the funding-rate sense —
a risk-premium harvest built specifically to survive the failure mode
that kills naive short-volatility strategies (an unhedged position's
unbounded tail loss on the single day realized vol gaps far above what
was priced in — the mechanism behind XIV's 2018-02-05 collapse, and the
same class of failure this program's own `funding_carry_dn_v1` (Track 5)
found in a different risk-premium trade). Three defined-risk mechanisms
distinguish it from the naive version: a delta-hedged/variance-swap
payoff instead of unhedged directional exposure, a regime filter that
only harvests when the IV-RV premium is unusually rich and DVOL isn't
spiking, and a mechanical circuit breaker that caps the loss any single
trade can take. Mechanism, entry/exit rule, cost model, walk-forward
split, two negative controls (shuffled-price, random-entry), and an
explicit tail-risk/max-drawdown gate (stitched-OOS max drawdown,
worst-single-trade-loss floor, and a 5-episode named-crash stress test)
are fully pre-registered and committed: `docs/research-pipeline.md`
("Volatility risk premium, regime-gated" section),
`research/gates/vrp_regime_gated_v1.json`, `research/vrp_regime_gated/`.

**No literal prior "naive short-vol" KILL entry exists in this project's
history.** Checked this session: every `KILL_LOG.md` on the machine (this
repo's two logs, `fx-research`, `research/crypto_mm_mexc`,
`research/dca_bidirectional_screen`), every `STATUS.md`, and `git log
--all --grep` across this repo and `fx-research`. `rule-lab`'s
`phase3_batch3.py`/`phase4_batch3.py` compute an informal, tenor-mismatched
"VRP proxy" but it drives a directional spot-fade trade, not a short-vol
payoff, and was never run to a documented verdict — it is not what this
pilot re-tests. The naive baseline this pilot is built against is
external market history (XIV/SVXY, 2018-02-05) plus this program's own
closest structural precedent (Track 5's hedged-but-still-liquidated
finding), both cited explicitly in the pre-registration.

**Pre-registered 2026-08-21, not run.** This program is documented above
as suspended for new strategy families pending Fix 10 — confirmed still
active as of 2026-08-21 (retrain cron still disabled, model files
unchanged since June, this file and `docs/roadmap.md` unchanged since Aug
2 apart from the Track 6/7 entries themselves). Volatility risk premium
harvesting is a new family under this program's own definition. Given the
same choice Track 6 was given — override, pre-register-only, or stop —
the design was pre-registered and committed first, with the backtest
deliberately not run pending that decision.
`research/vrp_regime_gated/run_gate.py` carries the same standing-hold
notice as `leveraged_token_rebal/run_gate.py` and will not silently run
past it.

**OVERRIDE LOGGED — 2026-08-21.** The user explicitly authorized running
this specific gate as a one-off exception, given the choice among
override / pre-register-only / stop. Same rationale class as Track 6:
`vrp_regime_gated_v1` is a fixed-rule, mechanically-triggered strategy
(percentile-of-trailing-gap regime filter, fixed short-variance
direction, fixed 30-day hold with a mechanical circuit breaker) with no
ML model, no training data, and no label of any kind in its inputs or
logic — Fix 10's scope (the ML SL/TP-label pipeline used by
S7/S9/S33/S34/S43/S51) does not touch it. This is **not** a resumption of
the general program and does **not** lift the suspension for any other
new strategy family — it applies only to `vrp_regime_gated_v1`.

**Result: KILL, but the two defined-risk mechanisms this pilot exists to
test were empirically validated; the strategy failed for more ordinary
reasons.** Worst single trade in 28 (full history): -16.79%, well inside
the -25% cap. All 5 named historical BTC vol-spike episodes survive,
including the circuit breaker visibly firing and capping losses during
2022-05 Terra/Luna (-17.5%) and 2022-11 FTX (-3.6%) -- nothing like XIV's
2018 -80%-in-a-day. Real stitched-OOS Sharpe (0.46) beat the
shuffled-price control (p95 0.08) but not the random-entry control (p95
1.30) -- the regime filter's specific timing did not earn its complexity
over unconditional random timing in this sample. `max_drawdown_pct`
failed (33.8% vs. a 20% cap), driven by a cluster of ordinary capped
losses in OOS1, not any single tail event -- the pre-registered drawdown
condition caught exactly the risk dimension per-trade loss capping
doesn't cover. Two unit bugs (variance-leg proration, cost-scale
conversion) were found in the first run via an impossible result (max_dd
> 100%) and fixed before this result was computed; the invalidated run
is disclosed, not deleted, in `research/KILL_LOG.md`. Full writeup:
`docs/research-pipeline.md` ("Volatility risk premium, regime-gated"
section, "Result" subsection).


## Track 8 — Single-asset time-series momentum, weekly: KILL (0/10 variants pass)

Requested via a task brief that framed it as distinct from "the
cross-sectional momentum already tested (commit `2e60ab3`, gate result
`INSUFFICIENT_POWER` at 51/60 OOS weeks)." **Checked directly this
session: neither exists.** No commit `2e60ab3` anywhere in `git log
--all`; no cross-sectional momentum test (ranking a symbol against
others) anywhere in this repo — every family, including every momentum
family, scores each symbol independently; no `INSUFFICIENT_POWER`
verdict resembling "51/60 weeks" in `KILL_LOG.md` or this file. This
discrepancy was surfaced to the user before any design work began, and
the user confirmed intent to proceed with a genuinely new weekly-
timeframe variant. The real, closest prior is Track 1's `dual_momentum`
(hourly, dual-horizon short+long agreement required) — KILLed on both
BTCUSDT and ETHUSDT, well-powered (14 walk-forward windows, 84 months
total OOS, 1,500-1,700 OOS trades/symbol), not underpowered. This pilot
differs structurally: weekly bars (not hourly), a single lookback's
trend-persistence signal used alone (not a two-horizon AND-condition),
and no SL/TP or time exit (continuously rebalanced at signal frequency,
the textbook TSMOM construction).

Same standing-hold discipline as Track 6/7: this research program is
suspended for new strategy families pending Fix 10, and single-asset
weekly TSMOM is judged a new family under that same broad definition.
Pre-registered and committed first — mechanism, 10-variant grid (5
lookbacks x 2 signal constructions), cost model, 2-window walk-forward
split, two negative controls, and full gate conditions:
`docs/research-pipeline.md` ("Single-asset time-series momentum,
weekly" section), `research/gates/ts_momentum_weekly_v1.json`,
`research/ts_momentum_weekly/`. `research/ts_momentum_weekly/run_gate.py`
carries the standing-hold notice and will not run silently.

**Data-length power check done upfront (task brief's explicit ask).** No
MEXC funding-rate constraint applies here at all (this pilot uses plain
Binance spot daily klines, resampled to weekly — 471 bars, 2017-08-21
onward). A different, real constraint was found instead: direct
trade-count simulation on the raw signal (no P&L inspected) predicts
`INSUFFICIENT_POWER` for roughly 6 of the 10 grid cells — every lookback
≥26 weeks, `ma_slope` at 12 weeks, and `ma_slope` at 8 weeks (BTCUSDT-
limited) — because weekly trends persist for many consecutive bars
without flipping sign. `ret_sign` at 4/8/12 weeks and `ma_slope` at 4
weeks are expected to be adequately powered. Full detail:
`docs/research-pipeline.md`, `gates/ts_momentum_weekly_v1.json`
(`power_check_at_preregistration`).

**OVERRIDE LOGGED — 2026-08-21.** The user explicitly authorized running
this specific gate as a one-off exception, given the choice among
override / pre-register-only / stop. Same rationale class as Track 6/7:
`ts_momentum_weekly_v1` is a fixed-rule, mechanically-triggered strategy
(trailing-return-sign or MA-slope signal) with no ML model, no training
data, and no label of any kind in its inputs or logic — Fix 10's scope
does not touch it. This is **not** a resumption of the general program
and does **not** lift the suspension for any other new strategy family —
it applies only to `ts_momentum_weekly_v1`.

**Result: 0/10 PASS — 4/10 KILL, 6/10 INSUFFICIENT_POWER.** The
pre-registered power prediction matched the actual outcome exactly, cell
for cell. Of the 4 adequately-powered variants (`ret_sign` at 4/8/12
weeks, `ma_slope` at 4 weeks), all KILLed — the closest was `ret_sign`
at 8 weeks (Sharpe beat buy-and-hold by +0.03 on BTCUSDT, +0.39 on
ETHUSDT) but **not one of the 20 variant-symbol evaluations in the
entire screen beat the shuffled-price negative control** — the cleanest
negative-control result of any family in this program to date. Combined
with Track 1's hourly `dual_momentum` KILL, single-asset trend-
persistence momentum has now been tested across roughly two orders of
magnitude of rebalancing frequency (weekly to hourly) on BTC and ETH
with the same outcome throughout. Full writeup:
`docs/research-pipeline.md` ("Single-asset time-series momentum,
weekly" section, "Result" subsection). Full per-variant metrics:
`research/KILL_LOG.md` (`ts_momentum_weekly_v1` entry, commit `5fef6d34`).


## Overall conclusion

Four independent directional/timing tracks — crypto trend/mean-reversion/momentum/volume/volatility signals, mechanical DCA accumulation (34 variants across all generations, 3 of which also appear in the Track 1 table above), FX/gold/indices mean-reversion and momentum, and a capped asymmetric dip-entry design built specifically to fix DCA's known failure mode — zero passes. Two structural lessons recur across those tracks: retail-scale transaction costs are real but are not the binding constraint (maker-fill retests and cost-sensitivity checks confirm this repeatedly); the actual constraint is that none of the tested signal families carry enough information about the next move, at any resolution tested, to reliably beat buy-and-hold risk-adjusted or clear a basic win-rate/profit-factor bar.

A fifth track tested the one hypothesis class that isn't directional or timing-based at all — delta-neutral funding carry (Track 5, above) — on the theory that a risk-premium trade might succeed where signal-timing has failed five times over. It also failed, for reasons specific to carry trades rather than signal quality: the yield itself was too thin to clear a meaningful risk premium, and a realistic (non-cross-margined) implementation is exposed to perp-leg liquidation from a melt-up even while fully hedged in dollar terms — a mechanism that has nothing to do with predicting price direction and everything to do with how collateral is actually held.

The research program remains suspended for new strategy families. No new strategy families will be tested until the machine-learning label pipeline has been rebuilt with corrected labels and a locked holdout partition (Fix 10, gated on explicit approval per CLAUDE.md — see docs/roadmap.md Part 4/7).


## What to check and how

Check C-13's live log (stream, press Ctrl-C to stop):

    ssh deploy@167.233.85.154 "sudo journalctl -u c13-paper-trade -f"

Run C-13's status reporter directly:

    python3 /home/deploy/c13-paper-trade/c13_check.py

View the full experiment kill logs locally:

    less research/KILL_LOG.md      # crypto WF-sweep + DCA v1/v2/v3 + C-13 reconstruction + funding-carry pilot
    less KILL_LOG.md                # DCA 31-variant/7-family screen (repo root)

Reproduce the funding-carry pilot's gate run directly:

    cd research/funding_carry && python3 run_gate.py

Check the Strategy Lab dashboard (live paper trading, 58 strategies):

    https://flinktrade.com/strategy-lab
