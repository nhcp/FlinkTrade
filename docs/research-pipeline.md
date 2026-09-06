# Research Pipeline

**Rule: no Strategy Lab slot without a passed harness gate.** A strategy or
strategy variant may only be wired into `app/strategy_lab.py` and given a
live paper slot after it has cleared the gate below, in this harness, on
pre-registered parameters. `KILL_LOG.md` (repo root) is the append-only
record of every variant screened, pass or kill — entries are never edited
or removed after being written.

This document and the manifest below are being created fresh in this repo
(2026-07-31). No prior harness, `KILL_LOG`, or research-pipeline doc exists
anywhere accessible from this codebase — see the DCA improvement program
conversation that produced this file for the full account of what was
searched and not found.

---

## Harness

`research/dca_harness/` — basket lot-mode backtest engine, 5m resolution.

- `fetch_binance_5m.py` — caches 5m BTCUSDT OHLCV from Binance's public
  klines endpoint to `data/research/dca/btc_5m.csv` (gitignored, local
  cache only). This is a substitute data source: the 5m/deep history this
  program was originally scoped against lives in a separate local research
  setup (`rule-lab-fx`) that was deliberately never deployed to this repo.
  Binance was the source used historically for this kind of work.
- `indicators.py` — point-in-time-correct EMA/RSI/ATR/vol/distance-from-high
  features, resampled to 1H/1D and attached to the 5m grid via
  `merge_asof(direction="backward")` keyed on each higher-timeframe candle's
  **close** time, so no indicator ever leaks a still-forming candle into an
  earlier 5m bar.
- `engine.py` — faithful reimplementation of the live rule
  (`app/strategy_lab.py:_run_dca_tick`, `$500`/4h, basket-average
  `+2%`/`-1.5%` exit, `$150` skip-new-entry safety gate, `$200` global
  `drawdown_protection` circuit breaker, `0.145%`/side taker cost) with
  every swept mechanic expressed as a `VariantConfig` field — no
  variant-specific code paths.
- `validate.py` — runs the unmodified-rule config (D5) over the exact live
  window (2026-06-14 → 2026-07-31) and diffs it against the real 28-basket
  dataset pulled from `data/strategy_lab/state.db` in this conversation.
  This is the integration test that has to pass before any other result in
  this program is trusted.
- `variants.py` — the 7 families + D5 + D2 defined below, as data, fixed at
  pre-registration time.
- `run_screen.py` — runs every sweep point through the gate over full cached
  history, outputs the results table appended to `KILL_LOG.md`.

## Evidence basis — thin-sample vs engine-validated

Two different kinds of claim appear in this program. They are not the same
strength of evidence and must not be conflated when read back later:

- **Thin-sample, provisional** — everything in Task 1 of the design
  conversation (loss-basket vs win-basket characterization) is derived from
  **28 real live S5 baskets**, June 14 – July 31 2026. Real trades, not
  fabricated, but a small sample. Used to *prioritize* which mechanics to
  screen, not as proof any of them work.
- **Engine-validated** — anything produced by `run_screen.py` against the
  full Binance-cached history, after `validate.py` confirms the engine
  reproduces the real 28-basket live history to an acceptable tolerance.
  This is the only evidence tier a Strategy Lab promotion can be based on.

Do not promote a variant on thin-sample reasoning alone.

---

## Gate (applies identically to every variant, including D5/D2)

| Condition | Value |
|---|---|
| h1 net PnL | > 0 (first half of the full backtest window) |
| h2 net PnL | > 0 (second half) |
| Sharpe − Sharpe(buy&hold) | ≥ 0, same window |
| Win rate (basket-level) | ≥ 0.50 |
| Costs | 0.145%/side taker (0.29% round-trip) — maker cost reported as an informational column only, not gating |
| Resolution | 5m bar closes, entries and exit checks alike |
| History | Full Binance-cached BTCUSDT 5m history (2017-08-17 → present) |
| **Frequency floor (hard gate, not just reported)** | **≥ 10 closed baskets / month, both halves** |

A variant that fails the frequency floor is KILLed regardless of its other
metrics — this codebase has direct precedent (`docs/roadmap.md`, June 20
2026 ATR gate investigation) for a filter that looked correct on paper and
crushed live trade frequency to near-zero because nobody gated on it
directly.

No parameter in any variant below may be changed after `run_screen.py` has
been run once results are visible. A variant that fails can be re-proposed
as a *new*, differently-parameterized entry in a future pre-registration —
never edited in place.

---

## Manifest — 7 swept families + 2 bookends

Ordered by priority. F1 is priority one: it targets the actual mechanism
found in code during this program (`app/strategy_lab.py:1259-1272` — the
exit check is `total_unrealized / total_invested`, evaluated fresh on every
new lot, with **no cap on lot count anywhere in `_run_dca_tick`**. Every new
$500 entry during a decline is bought near the current, lower price, which
*dilutes* the aggregate loss % rather than compounding it — so continuing to
DCA into a decline actively pushes the -1.5% trigger further away instead of
triggering it sooner. In the 28-basket sample, the one catastrophic basket
(20 lots, -$242, 47% worse than the next-worst loss) is a direct instance of
this: it grew past where its own % stop could reach and was only stopped by
the unrelated $200 global `drawdown_protection` backstop.)

### F1 — Basket-growth cap (priority 1)
Hypothesis: capping how large a single basket can grow — by lot count or by
invested capital — closes the dilution mechanism directly, independent of
where the -1.5%/+2% thresholds sit.

| Point | max_lots | max_notional_usd |
|---|---|---|
| F1a | 4 | — |
| F1b | 6 | — |
| F1c | 8 | — |
| F1d | 12 | — |
| F1e | — | $2,000 |
| F1f | — | $3,000 |
| F1g | — | $4,000 |

On cap breach: force-close the basket at market (`cap_force_exit`), same
cost model as any other exit.

### F2 — Mid-basket entry-drift gate
Hypothesis: entry-drift during a basket's own accumulation window was the
strongest real correlate of basket outcome found in the 28-basket sample
(r=+0.42; 82% precision predicting loss when drift < 0). Testing it as a
live, incrementally-checked gate rather than a static pre-entry filter.

| Point | drift_gate_pct (skip next buy if drift below this) |
|---|---|
| F2a | -0.25% |
| F2b | -0.50% |
| F2c | -0.75% |
| F2d | -1.00% |

### F3 — ATR-scaled loss limit
Hypothesis: the fixed -1.5% ignores a real ~5x range in realized volatility
across baskets in the thin sample (0.24%–1.17% ATR at basket open).

`loss_limit = clamp(1.0%, 3.0%, mult × atr14_1h_pct)`

| Point | mult |
|---|---|
| F3a | 1.5 |
| F3b | 2.0 |
| F3c | 2.5 |
| F3d | 3.0 |

### F4 — Time-based basket exit
Hypothesis: the catastrophic basket ran 80.1h; win baskets averaged 49.5h.
A hard time cap would have cut the worst basket well before -$242.

| Point | time_exit_hours |
|---|---|
| F4a | 24 |
| F4b | 48 |
| F4c | 72 |
| F4d | 96 |

### F5 — Taper / vol-scaled sizing
Hypothesis: soften the F1 mechanism instead of hard-capping it — shrink
each new lot's size as a basket grows, or scale lot size inversely with
current volatility so $-risk stays roughly constant instead of $-notional.

| Point | taper_decay | vol_scale |
|---|---|---|
| F5a | 0.9 | off |
| F5b | 0.8 | off |
| F5c | 0.7 | off |
| F5d | off | on |

### F6 — Faster trend entry gate
Hypothesis: EMA200/1H (the live filter, deployed 2026-07-08) is an ~8-day
constant — too slow to react within a single DCA cycle. Test faster EMA
pairs on the same 1H timeframe. (Note: this cannot be judged against the
thin 28-basket sample — most of it predates the 2026-07-08 filter deploy —
only against the full engine-validated run.)

| Point | ema_fast | ema_slow |
|---|---|---|
| F6a | 9 | 21 |
| F6b | 12 | 26 |
| F6c | 20 | 50 |

### F7 — Cooldown after a loss basket
Hypothesis: tests whether losses cluster (regime persistence) — cheap to
falsify if they're actually close to i.i.d.

| Point | cooldown_slots (scheduled 4h entries skipped after a loss/drawdown_protection close) |
|---|---|
| F7a | 1 |
| F7b | 2 |
| F7c | 3 |

### Bookends (outside the 7 families, not counted toward the swept total)

- **D5 — Control (mandatory).** Unmodified live rule, all baseline toggles
  on, no variant mechanic active. Every other variant's pass/fail is only
  meaningful relative to this baseline, and the live forward result (+$296,
  55% WR as of the design conversation) mixes regime luck with the EMA200
  filter — the screen needs its own internal baseline over the same
  engine/period, not just "beat zero." Doubles as the input to `validate.py`.
- **D2 — No loss-limit + weekly force-exit (optional, include only because
  cheap).** `disable_loss_limit=True`, `weekly_force_exit=True` (Sunday
  00:00 UTC). Sidesteps the F1 dilution mechanism entirely instead of
  patching around it — deliberately contradicts the "keep exits
  threshold-based" framing of the rest of this manifest.

---

## Known open items at pre-registration time

1. Binance 5m history depth is whatever `fetch_binance_5m.py` actually
   retrieves (BTCUSDT spot listed 2017-08-17) — not independently verified
   against the `rule-lab-fx` source this program originally referenced.
2. F6 has no thin-sample support one way or the other — flagged, not hidden.
3. `validate.py` tolerance for "reproduces the real 28-basket history" is
   not numerically defined yet — set before results are read, in
   `validate.py` itself, and reported honestly if the engine doesn't match.

## Validation result (post pre-registration — added honestly, not edited into the pre-reg section above)

`validate.py` run 2026-07-31 against the live window (2026-06-14 →
2026-07-31): D5 simulated 22 baskets (WR 40.9%, net pnl -$379) vs 28 real
baskets (WR 50.0%, gross pnl +$201.54). A first run showed a worse gap (22
vs 28, WR 36.4%) caused by a real engine bug — `last_entry_ts` was being
advanced on every gated skip, which does not match
`app/strategy_lab.py:1252` (the live code only updates `last_dca_time` on
an actual successful buy, so a gated tick retries next tick, not after
another full 4h). Fixed in `engine.py`.

The remaining gap is explained, not mysterious: Kraken Futures
`PI_XBTUSD` (live, perpetual) and Binance `BTCUSDT` (this harness's data
source, spot) diverge by a median 0.12%, mean 0.13%, max 0.86% at the 268
real entry timestamps checked directly — large enough, against a
-1.5%/+2% trigger, to flip which side fires first and cascade into a
different basket trajectory from there. This is a genuine data-source
limitation of using Binance as a stand-in (a deliberate, explicit choice —
see the evidence-basis section above), not a bug.

**Consequence for how to read `run_screen.py` output:** results are valid
for **relative ranking of variants against each other and against D5**,
since every variant runs on the same Binance-proxied price path and
inherits the same bias. They are **not** validated for predicting exact
live dollar outcomes on Kraken. Do not report a screen-passing variant's
absolute PnL as an expected live number — report it as "outperformed the
control on the same data," and re-validate on Kraken data before any
promotion decision that depends on absolute magnitude.

---

## C-13 dip-entry — birth-certificate backtest reconstruction (2026-08-02)

**Why this exists.** C-13 (`/home/deploy/c13-paper-trade/c13_daemon.py`, a
separate, non-git directory outside this repo — service
`c13-paper-trade.service`) is running live paper trades on a rule whose
original validation script no longer exists anywhere searchable: not in
this repo, not in `rule-lab`, not in `fx-research`, not in
`c13-paper-trade` itself. Only the daemon's own inline comments
("Asymmetric dip-entry on BTC — exact rules from validated birth
certificate. Parameters are fixed. Do not change them.") and its live
SQLite trade log survive. Live paper results so far (7 closed rounds,
2026-06-25 → 2026-08-01): 4W/3L, 57.1% WR, +0.345% cumulative net — thin,
and the strategy has not yet lived through a sustained downtrend. This
section pre-registers a from-scratch reconstruction of that missing
backtest, built only from the parameters the daemon still encodes, before
running it.

**Source of truth for the rule.** Every parameter below is copied verbatim
from `c13_daemon.py`'s "Birth-certificate parameters (DO NOT CHANGE)"
block — nothing here is fitted or chosen by this reconstruction:

| Parameter | Value | Daemon constant |
|---|---|---|
| Addon trigger | close ≤ initial_entry × 0.98 | `ADD_DROP = 0.02` |
| Profit exit | close ≥ avg_entry × 1.02 | `EXIT_PROFIT = 0.02` |
| Stop exit | price ≤ initial_entry × 0.97 (pinned to the **initial** entry, never moved by the addon) | `STOP_LOSS = 0.03` |
| Time exit | force-close on day 10 | `MAX_DAYS = 10` |
| Position cap | 1 addon max, 2 units total, ever | (structural — `addon_fired` is a one-shot flag) |
| Cost | 0.25% round-trip per unit (0.50% on a 2-unit round) | `COST_PER_UNIT = 0.0025` |
| Re-entry gap | no new round opens the same calendar day a round closes; next round opens the following day at that day's close | `daily_close_logic()` |

**Data.** `BTCUSDT`, `1d` bars, `full_history` (2017-01-01 → present) via
`research/data.py:fetch_ohlcv` — same fetcher, same cache convention, same
exchange (Binance spot) the live daemon itself trades against
(`fetch_current_price`/`fetch_daily_close` both hit `api.binance.com`), so
there is no cross-exchange divergence caveat here the way there was for
DCA vs. Kraken.

**The one real ambiguity, disclosed rather than silently resolved.** The
daemon's `daily_close_logic()` — the function whose own comment says it
"replicates run_c13() loop exactly: addon → profit → force (same order)"
— contains no stop check at all. Stop only exists in a separate function,
`intraday_stop_check()`, run every 5 minutes against live ticking price,
which reads as a **live-only addition** layered on top of the original
daily-close rule, not a faithful port of it. This matches Finding #3 in
`KILL_LOG.md` (Direction 2): the live 30s/5m stop check is already
documented as suppressing the addon mechanic relative to a coarser,
daily-close-only shadow simulation (live +2.84% vs. shadow-sim +9.72% over
the same forward window, as of the last measurement). The exact resolution
the original birth-certificate backtest used for its own stop check cannot
be recovered. Rather than guess once and hide the guess, this
reconstruction runs and reports **both** interpretations, same convention
as the informational/conservative split already used in `fx-research`:

- **`close` column (birth-certificate-faithful, optimistic bound).** Stop
  only fires if the day's *close* is at/below the threshold — the coarse,
  daily-resolution reading consistent with `daily_close_logic()`'s own
  structure and with what "too coarse" in Finding #3 is describing.
- **`low` column (live-realistic, conservative bound).** Stop fires if the
  day's *low* touches the threshold, filled at the threshold price — the
  reading consistent with what continuous live monitoring actually
  experiences.

**The gate binds on the `low` column** — the harsher, more realistic
assumption — not the flattering one. `close` is reported for context only,
the same role the optimistic-bound "informational" column plays elsewhere
in this program.

**Check order within a day:** addon → stop → profit → force. Addon and
stop cannot conflict (stop is pinned to the initial entry, unaffected by
whether the addon fired), so this ordering can only matter for same-day
double-triggers between stop/profit/force, a rare edge case; disclosed for
completeness, not because it is expected to move the result.

**Gate (pre-registered, evaluated on the `low` column):**

| Condition | Threshold |
|---|---|
| `total_return_h1` | > 0 |
| `total_return_h2` | > 0 |
| `sharpe_minus_buyhold` | ≥ 0 (vs. BTCUSDT daily buy-and-hold, same full history) |
| `win_rate` | ≥ 0.50 |
| `num_trades` (closed rounds) | ≥ 100 |

H1/H2 split follows the same convention as `harness.py:compute_metrics` —
a daily-resolution return series (0 on non-close days, the realized round's
net P&L recorded on its close date), split at the bar-count midpoint of
the full series, not a calendar midpoint.

**Regime breakdown (descriptive, not gating).** Reported separately:
performance restricted to rounds whose open date falls in calendar 2018,
and separately calendar 2022 — the two sustained-downtrend stretches the
DCA post-mortem (`KILL_LOG.md`, "DCA (S5) lineage closed" entry) names
explicitly as the regime every DCA generation died in, and the regime C-13
has not yet faced live. Not a gate condition — too few rounds in any single
year for a meaningful pass/fail threshold — but the reason this
reconstruction exists at all.

**Known open items at pre-registration time:**

1. The original bar resolution used by the actual birth-certificate
   backtest is inferred, not confirmed, from `daily_close_logic()`'s
   structure and the Finding #3 characterization — see the ambiguity note
   above.
2. `num_trades >= 100` is a floor chosen for this reconstruction, not
   recovered from the original; it is loose enough not to bind spuriously
   against a ~9-year, ~5-10-day-per-round strategy.
3. This is a **fixed-rule replication**, not a parameter search — nothing
   is fitted to this data. The 2%/2%/3%/10-day/2-unit rule is fixed exactly
   as coded in the live daemon.

Code: `research/c13_harness/engine.py`, `research/c13_harness/run_gate.py`.
Gate: `research/gates/c13_dip_entry_v1.json`. Results to be added below this
line, honestly, after running — never edited into the section above.

## Result (post pre-registration — added honestly, not edited into the pre-reg section above)

Run 2026-08-02, commit `375b8f83`, BTCUSDT 1d, 2017-08-17 → 2026-08-02 (3,273
bars). Full per-column table and regime breakdown in `KILL_LOG.md`
(`c13_dip_entry_v1` entry). **VERDICT: KILL** — the reconstruction fails its
own pre-registered gate on the `low` (live-realistic) column, on exactly one
condition: `win_rate >= 0.50` (actual 0.467, 779 rounds). All four other
conditions pass on `low`, and all five pass on `close`.

**The verdict flips entirely on the disclosed stop-resolution ambiguity —
this is the headline finding, not a footnote.** `close` (coarse, birth-
certificate-faithful reading): 677 rounds, 58.2% WR, PASS on all five
conditions. `low` (live-realistic reading): 779 rounds, 46.7% WR, KILL on
win rate. This is the same backtest-resolution-vs-live-execution gap Finding
#3 already documented from 39 days of live C-13 data (shadow-sim +9.72% vs.
live +2.84%) — reproduced here from 9 years of history instead of 39 days,
and it is large enough to change the pass/fail verdict, not just the
magnitude. If the original birth-certificate backtest used close-only stop
checks (the more likely reading of `daily_close_logic()`'s structure — see
the ambiguity note above), **it would have shown a PASS that a live-realistic
resolution does not support.**

**Regime breakdown answers the question this reconstruction was built to
answer.** On the `low` column, both 2018 and 2022 — BTC's two sustained
downtrends, the regime that killed every DCA generation — show win rates
*below* the full-sample 46.7% (2018: 41.7%, 63 stops vs. 33 profits over 96
rounds; 2022: 40.4%, 54 stops vs. 33 profits over 89 rounds). C-13 is not
immune to the regime that killed DCA; it shows the same directional
degradation. What's structurally different is severity, not immunity: a
follow-up breakdown (not in the pre-registered gate, run for context) found
stops that occur *after* the addon has fired average a much smaller loss
than stops before it (`low`: −1.30% post-addon vs. −2.26% pre-addon net;
`close`: all 272 stops occur post-addon, since the close-only addon
threshold is shallower than the close-only stop threshold, so addon always
fires first) — because averaging down pulls the average cost basis toward
the still-falling price, shrinking the *percentage* loss on the blended
position even as the round loses money. This is the mechanism that
differentiates C-13 from DCA's uncapped version: DCA's dilution mechanism
made the exit threshold *harder to reach* the more it averaged down (KILL_LOG
Finding, F1 section); C-13's fixed 2-unit cap and initial-entry-pinned stop
mean averaging down here shrinks the *size* of an eventual loss instead of
delaying or inflating it. That is a real structural difference and it shows
up in the data — it is just not enough, on this reconstruction's realistic
column, to clear a 50% win-rate bar over the full 9-year sample.

**Caveat on the headline return/Sharpe numbers — do not quote them as
expected performance.** `total_return` (+17,279% on `low`, +35,942% on
`close`) reflects full-compounding reinvestment of the entire account into
each sequential round, the same convention `harness.py:compute_metrics` uses
for every other gate in this program — it is not what the live/paper daemon
actually does (fixed 1–2 "units" per round, not scaled to a growing account)
and should not be read as a projected live number. Sharpe is computed on a
daily return series that is zero on every non-close day and a single spike
on each round's close date — a materially different distribution shape than
buy-and-hold's continuously-invested daily series, so `sharpe_minus_buyhold`
here is directionally informative but not as clean a comparison as it is for
an always-in-market strategy. The **directly live-comparable** number is the
simple (non-compounded) sum of round net P&L%, matching `c13_check.py`'s own
`cumulative net` accounting: `low` column sums to +570.4% over 779 rounds
across 9 years (≈0.73%/round average); the live paper daemon's own 7 rounds
sum to +0.345% — consistent in sign and rough per-round magnitude (live
average ≈+0.05%/round on a thin, adverse-run sample), not evidence either
way at this live sample size.

**Bottom line for the "is this structural or accident" question:** the
structural argument survives — C-13's cap-and-pin design genuinely behaves
differently from DCA's uncapped one, even inside 2018 and 2022. But the
reconstructed birth-certificate backtest, evaluated under the same
resolution live actually experiences, does not clear its own pre-registered
win-rate bar over the full available history. Whatever validated C-13
originally most likely did so on the more optimistic (`close`) reading, and
that reading is not the one live is actually running under.

---

## Funding-carry pilot — delta-neutral (long spot / short perp) pre-registration (2026-08-02)

**Why this is a different animal from `funding_capture_v1`.** `research/KILL_LOG.md`
already records one funding-related KILL: `funding_capture_v1`, a
*threshold-timed* short-perp-only rule on Kraken Futures (enter when 24h
rolling annualized funding ≥ 20%, exit < 10%, no spot hedge, "assumes
perfect hedge (no basis P&L)" per its own note) — -15.22% net taker carry,
0/18 positive trades over 1 year. This pilot tests a structurally different
claim: **continuously held, unit-hedged long-spot/short-perp**, no entry
timing, funding collected (or paid) regardless of rate level, rebalanced
only to control notional drift — closer to a real cash-and-carry book than
a threshold signal. Different enough to warrant its own gate, not a rerun
of a killed strategy, but the prior KILL's core cost finding (funding
income is thinner than it looks once realistic costs are applied) is
directly relevant prior evidence and is carried forward here.

**Data source.** Kraken Futures' funding-history endpoint (used by
`funding_capture_v1`) only covers about a year (8,908 hourly rows back to
2025-07-27 as checked in this session) — too thin for the multi-cycle,
multi-regime test this pilot needs. Binance's USDT-margined perpetual
funding history goes back to 2019-09-10 (BTCUSDT) / 2019-11-27 (ETHUSDT),
8h intervals throughout, confirmed by direct pagination
(`research/funding_carry/data.py`). Binance is used as the full-history
proxy, spot + perp last-traded + perp **mark price** (`fapi/v1/markPriceKlines`,
available from 2019-12-23), same substitution-with-disclosed-caveat
convention the DCA program used for Kraken vs. Binance. This backtest is
valid for mechanism and relative magnitude, not for predicting exact
Kraken dollar P&L.

**Position mechanics (`research/funding_carry/engine.py`).** Enter once at
the start of the window: long spot qty = long perp qty = $4,000 / spot
price (midpoint of the user's $3k-5k/leg cap). Hold continuously — no
price-based entry/exit timing. Every 8h funding bar: apply the real
historical funding rate to the qty actually held at that timestamp (not a
summed/annualized rate). Rebalance (both legs, back to $4,000 target) only
when either leg's dollar notional drifts >15% from target, charging fees
on the traded delta. Costs: spot 0.25%/side taker (Kraken spot published
retail rate), perp 0.145%/side taker (matches the repo-wide convention
already used in `harness.py`/`CLAUDE.md` cost structure). Exit costs
charged at the end of the window.

**Margin/liquidation — the design decision this pre-registration turns
on.** The perp leg's margin wallet is modelled as **not cross-collateralized
with the spot wallet** (`cross_margin=False`, the gating default) — the
realistic case unless the venue explicitly offers unified/portfolio margin
across spot holdings and futures shorts, which is not the default account
type on Kraken or most venues. Concretely: if perp price rises, the short
leg loses money against its own isolated margin, even though the spot leg
is gaining the offsetting amount in a different, non-fungible wallet.
`cross_margin=True` (spot P&L available in real time to backstop perp
margin) is reported as the optimistic bound only, not gated on — assuming
it by default would hide exactly the operational risk this pilot exists to
test. Liquidation is checked against **mark price** highs, not last-traded
price — the same distinction real exchanges' liquidation engines make, to
avoid triggering on single-order-book wicks. This distinction was not
theoretical during this build: an early version using raw perp last-traded
price flagged a liquidation on 2026-08-02's backtest at BTC 2020-08-02.
Cross-checked against 1-minute perp mark-price klines, spot klines, and
perp last-traded klines independently — all three confirm a real, sharp
event (BTC round-tripped roughly $11.3k → $12.15k → $10.5k within about 30
minutes on 2020-08-02, 04:13-04:42 UTC) — so the mark-price check is used
throughout, not because the event was fake, but because mark price is the
methodologically correct series for a liquidation check and this
particular event happens to confirm on all three series regardless.

**Leverage — explored during build, not results-shopped.** While building
the margin-tracking logic, every leverage level from 1.0x (full notional
posted as margin, no leverage at all) through 5.0x liquidated BTC's
non-cross-margined perp leg at some point in 2019-2026; ETH liquidated
through 2.0x. This was discovered incidentally while validating the
engine, not searched for — disclosed here rather than hidden, and the full
sensitivity curve (leverage 0.05x-5.0x) is reported alongside the gated
result so the reader isn't asked to trust a single cherry-picked point.
**3.0x is pre-registered as the primary gated leverage** — a moderate,
commonly-cited cash-and-carry leverage (nowhere near the 20-125x a retail
futures account can access), chosen because it's a defensible "reasonable"
retail choice, not because it was the most flattering point on the curve.

**Stress tests (`research/funding_carry/stress.py`), as specified in the
pilot brief:**
- **(a) Funding sign-flip persistence** — real historical negative-funding
  streaks (longest and deepest-$-drag), plus a synthetic 14-day sustained
  flip at the historical 1st-percentile 8h rate.
- **(b) 24-48h frozen/no-rebalance window during a crash** — named
  episodes (2020-03-12/13 COVID, 2022-05 Terra/Luna, 2022-11 FTX), both
  directions of move checked, not just the down move the episode is famous
  for.
- **(c) Liquidation-cascade survival** — the named episodes above, plus (this
  is the honest, non-obvious finding the brief's framing didn't anticipate)
  a full-history scan for the worst 24h/48h **upward** mark-price move,
  since a short-perp/long-spot book's isolated perp margin is at risk from
  a melt-up, not a crash. Named "cascade" days are historically down-moves
  and, checked directly, are *favorable* to this position's perp leg, not
  dangerous to it.

**Gate (pre-registered, evaluated at leverage=3.0x, cross_margin=False,
$4,000/leg, full available history per symbol):**

| Condition | Threshold |
|---|---|
| `annualized_yield_pct` (on total capital deployed: spot notional + perp initial margin) | > 15.0 |
| Stress (a) — funding sign-flip | position survives without forced closure |
| Stress (b) — named-episode 24-48h freeze | position survives without forced closure |
| Stress (c) — liquidation-cascade / worst-adverse-move | position survives without liquidation |
| Notional cap | $3,000-$5,000/leg (satisfied by construction at $4,000) |

Any one condition failing is a KILL — this mirrors every other gate in
this program (`c13_dip_entry_v1` KILLed on one of five conditions; this
pilot's framing in the original brief is explicit that a good historical
number with a stress-test failure is still a KILL, not a partial pass.

**Known open items at pre-registration time:**
1. Binance is a data-source proxy for Kraken, same caveat class as the DCA
   program's Binance-vs-Kraken substitution — not independently re-verified
   against Kraken's (thin, ~1yr) funding history in this pilot.
2. Mark-price history starts 2019-12-23, about 3.5 months after BTC's
   funding/perp history starts (2019-09-10) — the engine falls back to
   last-traded perp price for that short early window.
3. The reverse-direction trade (short spot/long perp to collect funding
   when the rate is structurally negative) is out of scope for this pilot —
   it requires a spot margin borrow whose historical cost this backtest
   does not have clean data for. Disclosed, not silently assumed away: see
   the results section for what fraction of history ran negative funding.
4. Spot fee (0.25%/0.16% taker/maker) uses Kraken's published retail
   schedule as a stand-in; no repo-wide constant for spot costs existed
   before this pilot the way `harness.py`'s perp taker/maker constants did.

Code: `research/funding_carry/data.py`, `engine.py`, `stress.py`, `run_gate.py`.
Gate: `research/gates/funding_carry_dn_v1.json`. Results to be added below
this line, honestly, after running — never edited into the section above.

---

## Leveraged-token rebalancing pilot — forced-flow mean-reversion pre-registration (2026-08-21)

**Standing hold, disclosed up front.** `research/STATUS.md` documents this
research program as suspended for new strategy families pending Fix 10 (a
rebuilt ML label pipeline + locked holdout partition, gated on explicit
user approval per `CLAUDE.md`) — confirmed still active this session (cron
`retrain.py` line still commented out, `data/*.pkl` unmodified since June,
`STATUS.md`/`roadmap.md` unchanged since Aug 2). Leveraged-token
rebalancing is a new strategy family under this program's own definition
(same "different hypothesis class" framing Track 5's funding-carry pilot
used). Given a choice between overriding the suspension, pre-registering
without running, or stopping entirely, **pre-registration was written and
committed but the gate was deliberately not run** — Step 3 (backtest) and
Step 4 (verdict) are deferred until Fix 10 clears or explicit
authorization is given to run this specific gate as a further exception.
`research/leveraged_token_rebal/run_gate.py` carries this same notice and
will not silently run past it.

**The mechanism, stated explicitly.** Binance Leveraged Tokens (BLVT)
target a leverage band (~1.5x-3x) on an underlying asset. To hold that
band roughly constant as price moves, the issuer must trade the underlying
(via perp futures) *in the same direction as that day's move* — buy more
after an up-day, sell after a down-day — sized by the day's realized move,
not by any forward-looking view of what happens next. This is a forced,
non-informational flow by construction: the issuer isn't predicting
anything, it's satisfying a NAV constraint. Binance rebalances BLVT NAV on
a daily schedule plus intraday whenever realized leverage drifts outside
the target band, so large-move days force disproportionately large
same-direction trades. **Why price should revert after it:** because the
flow is mechanical rather than information-driven, any price impact it
exerts is a liquidity/impact effect, not a re-pricing of fundamental
value — the hypothesis is that the token's own price (which directly
embeds the NAV path) gets pushed further than the unlevered "fair" move
would justify on an unusually-large-move day, and mean-reverts over the
following bars as that impact fades. This is the same mechanism class
documented in the market-microstructure literature on daily leveraged-ETF
end-of-day rebalancing flow (e.g. Tuzun 2013; Cheng & Madhavan 2009),
applied here to a crypto leveraged token.

**Why this mechanism was picked first, among liquidations / leveraged
tokens / index reconstitution.** Leveraged-token rebalancing is the most
mechanically predictable of the three: it fires on a known schedule
(daily, plus a defined intraday drift-trigger), driven purely by NAV math
that can be reconstructed from public OHLCV data — no order-book,
liquidation-engine, or index-committee data is required. Liquidation
cascades require reconstructing exchange-specific margin/liquidation-price
data (already shown to be the hard, failure-prone part of this repo's own
`funding_carry_dn_v1` pilot); index reconstitution requires index-provider
methodology and effective-date data this repo has no source for. Data
accessibility was checked directly this session, not assumed: Binance's
public klines endpoint returns real, non-zero-volume daily bars for
`BTCUPUSDT`/`BTCDOWNUSDT` from 2020-05-14 through 2023-02-07 (when Binance
discontinued BLVT trading — the symbols' status is now `BREAK`), giving
~2.75 years of real traded leveraged-token price history.

**Instrument: the leveraged token's own traded price, not a synthetic
NAV.** The test is run on `BTCUPUSDT`/`BTCDOWNUSDT`'s actual Binance klines
— not a NAV series reconstructed mathematically from spot BTC returns. A
synthetic NAV built from `NAV_t = NAV_{t-1} * (1 + leverage * r_t)` is a
deterministic function of spot returns with no real trading behind it —
testing reversion on it would just be re-measuring spot's own
autocorrelation dressed up in leverage math, begging the question this
pilot exists to answer. The real traded token price, by contrast, already
has the actual forced-flow-driven order flow baked into it. It was also
judged more likely to carry a detectable signature than spot BTC itself:
the forced flow trades into BTC's own perp market, which is highly liquid
relative to BLVT's AUM, so its price-impact footprint on spot BTC is
likely to be small relative to spot's everyday noise — testing the
leveraged token's own price isolates the mechanism directly instead of
hunting for a faint footprint in a much larger, much noisier market.

**How this differs from already-killed generic mean-reversion.**
`rsi_meanrev_1h_v1/v2/v3`, `statistical_zscore`, and `guarded_meanrev` (all
KILL, Track 1) tested mean reversion on spot BTC/ETH using generic
technical oscillators (RSI, rolling z-score) with no structural story —
"price tends to snap back after moving a lot," full stop. This pilot
differs in three ways at once: a different instrument (the leveraged token
itself, not spot), a trigger built from a rolling percentile of *that
token's own* realized move rather than a generic oscillator level, and a
causal mechanism specific to the instrument (an issuer forced to trade to
hold constant leverage) rather than a claim about price momentum
exhausting itself in general. Whether it's a real, distinct effect or just
generic mean-reversion in a higher-vol wrapper is exactly what the
negative controls below are designed to separate out.

**Entry/exit rule (`research/leveraged_token_rebal/strategy.py`),
mechanical and fixed before running:**
- **Trigger:** `abs(daily return)` on day *t* exceeds its own trailing
  180-day rolling 90th percentile (computed using only information
  through day *t* — no lookahead).
- **Direction — FADE:** short if day *t*'s return was positive, long if
  negative. Applied identically and independently to BTCUP and BTCDOWN,
  no discount for either side (same `no_short_discount` convention as
  `dca_bidirectional_screen`).
- **Sizing:** fixed single unit, one open trade at a time — a new trigger
  while a trade is open is ignored (no pyramiding), the same structural
  constraint used across `dca_bidirectional_screen`'s families to bound
  DCA-style tail risk.
- **Holding period:** fixed 3 bars, then flat. No profit target, no stop —
  kept mechanical rather than tuned.
- Implemented as a `positions(df)` function with exactly `harness.py`'s
  existing contract (decision at bar *t*, harness applies the `.shift(1)`
  lookahead protection and switch-based cost charging unmodified) — no new
  lookahead or cost logic was introduced to support this pilot.

**Cost model — realistic, not zero-cost.** 0.30%/side (0.60% round trip):
wider than this repo's BTCUSDT-spot taker convention (0.25%) and its perp
taker convention (0.145%), because BLVT tokens are materially less liquid
than either. No historical bid/ask spread series is available via klines
(OHLCV only) to calibrate this precisely — disclosed as a conservative
assumption (~0.1% Binance spot taker + ~0.20% spread/impact allowance for
BLVT's thinner books), not a silently-assumed zero cost, flagged in
`known_open_items` in the gate file.

**Walk-forward split.** A 2-window split, not the multi-window rolling
scheme `dca_bidirectional_screen` used (24/12/12 months) — BLVT's real
traded history is only ~2.75 years, too short for more than 1-2
non-degenerate OOS windows under that scheme. IS: 2020-05-14 to
2021-05-13 (no free parameter is fit here — `entry_percentile` (0.90),
`trailing_window_days` (180), and the 3-bar hold are all fixed by
mechanism-driven reasoning, not grid-searched; IS exists only so OOS1's
early bars have real trailing lookback, and as a sanity check the rule
isn't degenerate before being judged on OOS). OOS1: 2021-05-14 to
2022-03-31. OOS2: 2022-04-01 to 2023-02-07 (contiguous with OOS1, so
"stitched OOS" is simply the full 2021-05-14 to 2023-02-07 range). Both
OOS sub-windows must independently show a positive edge — the same
"both halves must pass" discipline as `c13_dip_entry_v1`'s
`total_return_h1`/`total_return_h2` conditions and
`dca_bidirectional_screen`'s `min_windows_positive_sharpe_frac`.

**Negative controls — new to this repo, introduced by this pilot.** No
prior gate in this program required beating a randomized control; the
task this pilot was built from asked for at least two, so this is the
first. Both are computed over 500 iterations against the same stitched-OOS
window as the real result (`research/leveraged_token_rebal/engine.py`):
1. **Shuffled-price control.** Randomly permute the full-history daily
   return series (destroys real temporal order — including any
   correspondence between a big move on day *t* and what happens on
   *t+1..t+3* — while preserving the exact marginal return distribution),
   rebuild a synthetic price path, run the identical rule on it. Tests
   whether any apparent edge comes from the specific temporal sequence the
   mechanism predicts, versus showing up on any return series with this
   distribution's shape (e.g. volatility clustering alone, unrelated to
   real next-period predictability).
2. **Random-entry control.** Same trade count (matched to the real OOS
   count), same fixed 3-bar hold, same no-pyramiding rule — but entries
   land on uniformly random bars with a random coin-flip direction instead
   of "fade the trigger." Tests whether the *specific* timing and
   direction add anything beyond matched-frequency exposure to a volatile
   instrument at random times.

Pass condition for each: real stitched-OOS Sharpe exceeds the 95th
percentile of that control's 500-iteration Sharpe distribution (one-sided,
p<0.05).

**Gate (pre-registered, `pass_mode: all_symbols_all_conditions` —
deliberately the stricter convention `funding_carry_dn_v1` used, not
`c13_dip_entry_v1`'s `any_symbol`, because the point of testing both
BTCUP and BTCDOWN is to check the mechanism replicates symmetrically, not
to keep whichever side happens to work):**

| Condition | Threshold |
|---|---|
| `min_oos_trades_per_window` (each of OOS1, OOS2) | >= 15 |
| `min_oos_trades_total` (stitched OOS) | >= 30 |
| `min_oos_sharpe` (stitched OOS, net of costs) | >= 1.0 |
| `both_oos_windows_positive` | OOS1 total return > 0 AND OOS2 total return > 0 |
| `min_oos_win_rate` | >= 0.50 |
| `beats_shuffled_price_control` | real Sharpe > shuffled-control p95 |
| `beats_random_entry_control` | real Sharpe > random-entry-control p95 |

If either OOS window falls short of `min_oos_trades_per_window` for a
symbol, that symbol's verdict is **INSUFFICIENT_POWER**, not KILL — the
data history here is short enough that a real null result and a
too-thin sample need to stay distinguishable. Otherwise any single failed
condition is KILL, same convention as every other gate in this program.
No condition may be loosened after `run_gate.py` has been run once and
results are visible.

**Known open items at pre-registration time:**
1. BLVT targets a *variable* 1.5x-3x band, rebalanced daily plus
   intraday on drift-trigger — not a fixed 3x product rebalanced once at a
   known time as in the task brief's idealized framing. It is the most
   liquid, longest-history, directly-tradeable-price leveraged crypto
   token with public API data (confirmed this session), but it is an
   imperfect proxy for that idealized mechanism. A true fixed-leverage
   product (e.g. exchange-specific 3L/3S tokens) was not checked for data
   availability in this session and is out of scope for this pilot.
2. `cost_per_side_pct` (0.30%) is a disclosed assumption, not calibrated
   against real historical BLVT bid/ask spread data — klines carry no
   spread information and no such series was located this session.
3. This gate has not been run as of pre-registration — see the standing
   hold above.

Code: `research/leveraged_token_rebal/strategy.py`, `engine.py`,
`run_gate.py`. Gate: `research/gates/leveraged_token_rebal_v1.json`.
Results to be added below this line, honestly, after running — never
edited into the section above.

## Result (post pre-registration — added honestly, not edited into the pre-reg section above)

**Run under an explicit override, 2026-08-21.** The standing hold above
was still active at run time (confirmed: retrain cron disabled, model
files unchanged since June, `STATUS.md`/`roadmap.md` unchanged since Aug
2) — the user explicitly authorized running this specific gate as a
one-off exception, on the grounds that Fix 10 is scoped to the ML
label/retraining pipeline and this strategy is fixed-rule/mechanical with
no ML inputs. That judgment call, and the full rationale, is recorded in
`research/STATUS.md` ("Track 6" / "OVERRIDE LOGGED") and the
`research/KILL_LOG.md` entry — not repeated in full here. One wiring bug
was fixed before the first successful run (`run_gate.py` read a
nonexistent `gate["cost_per_side"]` key instead of the pre-registered
`cost_model.cost_per_side_pct`; the 0.30% value itself was never changed,
and the fix was made after a crash, before any data was seen — not a
results-driven adjustment).

**Result: KILL on both BTCUPUSDT and BTCDOWNUSDT, well-powered (not
INSUFFICIENT_POWER).** Both symbols cleared the trade-count floor
comfortably — 43 and 48 stitched-OOS trades against a 30 minimum, 17-28
per window against a 15 minimum — so this is a real null result, not a
too-thin sample. 4 of 7 pre-registered conditions failed on both symbols:
`min_oos_sharpe` (-0.41 / -0.28 vs. the >=1.0 floor), `both_oos_windows_positive`
(OOS1 was mildly positive on both symbols, +13.0%/+30.2%, but OOS2 — the
2022 bear trend — was sharply negative on both, -67.6%/-71.1%), and
**both negative controls, on both symbols**: the real stitched-OOS Sharpe
sat at the 40th-51st percentile of 500 shuffled-price-control runs and
the 40th-41st percentile of 500 random-entry-control runs — nowhere near
the required 95th percentile (one-sided p-values 0.49-0.60). Win rate
alone cleared its floor (53.5%/56.3% vs. >=0.50) but that only confirms
the familiar negative-skew pattern already documented elsewhere in this
program: frequent small wins, occasional large losses.

**Reading the negative controls is the real finding here.** The point of
adding them was to separate "this looks like reversion" from "this is
generic exposure to a volatile instrument dressed up as a timed signal."
They did their job cleanly: the real rule's performance is statistically
indistinguishable from placing the same number of trades, same holding
period, at *random* times with a *random* direction. The specific
mechanism story — issuer forced-flow overshoot on large-move days,
reverting afterward — is not what's driving anything in this data. Cross-
referenced against the walk-forward split, the pattern that *is* visible
(positive in a choppy/topping stretch, sharply negative in a sustained
trend) is the same "mean-reversion rule fights the trend and loses"
failure mode already documented for `guarded_meanrev`/`statistical_zscore`
(Track 1, spot BTC/ETH) and the FX/gold momentum-fighting failures (Track
3) — not evidence of anything leveraged-token-specific.

**What this does and doesn't rule out.** This kills the fade-the-large-move,
3-bar-hold, 90th-percentile-trigger construction on Binance's real BLVT
token price, 2020-2023. It does not test: a true fixed-leverage product
(this pilot's own disclosed open item — BLVT's variable 1.5x-3x band is a
proxy, not the idealized mechanism); a different holding period or
trigger percentile (no sweep was pre-registered or run — re-parameterizing
after this KILL would need a fresh pre-registration, not an edit to this
one); or the other two forced-flow mechanisms named in the original task
brief (liquidation cascades, index reconstitution), which remain
unexplored. **Liquidation cascades specifically: no collector has ever
been built for this** — confirmed again by the 2026-08-24 recon pass
below ("Liquidation-cascade momentum-following — informal recon" item
4). Do not treat this mechanism as having live infrastructure or an
in-progress data collection window until a collector actually exists.

Full per-window metrics, negative-control distributions, and the
condition-by-condition table: `research/KILL_LOG.md`
(`leveraged_token_rebal_v1` entry, 2026-08-21).

## Volatility risk premium, regime-gated — defined-risk pre-registration (2026-08-21)

**Standing hold, disclosed up front.** `research/STATUS.md` documents this
research program as suspended for new strategy families pending Fix 10 —
confirmed still active this session (cron `retrain.py` line still
commented out, `data/*.pkl` unmodified since June, `STATUS.md`/`roadmap.md`
unchanged since Aug 2). Volatility risk premium harvesting is a new
strategy family under this program's own definition (same "different
hypothesis class" framing Track 5 and Track 6 used). Given a choice
between overriding the suspension, pre-registering without running, or
stopping entirely, **pre-registration was written and committed; whether
the gate is run depends on the same three-way choice put to the user that
Track 6 used** — Step 3 (backtest) and Step 4 (verdict) are deferred until
Fix 10 clears or explicit authorization is given to run this specific gate
as a further one-off exception. `research/vrp_regime_gated/run_gate.py`
carries this same notice and will not silently run past it.

**No prior "naive short-vol" entry exists in this project's own history.**
This session searched every `KILL_LOG.md` on the machine (this repo, its
root-level DCA log, `fx-research`, `research/crypto_mm_mexc`,
`research/dca_bidirectional_screen`), every `STATUS.md`, and `git log
--all --grep` across this repo and `fx-research`, for any prior "short
volatility," "VRP," "DVOL," "straddle," or "option premium" entry. None
exists. `rule-lab/phase3_batch3.py` and `phase4_batch3.py` (a separate,
earlier, informal research workspace — see `architecture/ARCHITECTURE_AS_BUILT.md`)
compute a "VRP proxy" but it is not a short-vol payoff of any kind: it
uses a tenor-mismatched IV-RV gap (24h realized vol vs. 30-day DVOL) purely
as a threshold gate for a directional fade-the-last-return trade on BTC
spot with an ATR stop/target, never tested to a documented pass/fail
verdict, and not something this pilot re-tests. The naive baseline this
pilot is designed against is therefore external, well-documented market
history — XIV/SVXY's 2018-02-05 "Volmageddon" collapse (a constant-leverage,
unhedged short-VIX-futures product that lost ~80-96% of its value in a
single session when realized vol gapped far above what a static position
was priced for) — plus this repo's own structurally closest precedent,
Track 5's `funding_carry_dn_v1`: a *different* continuously-held risk-premium
trade that was "fully hedged in dollar terms" and was still liquidated
outright by the one adverse-move mechanism its hedge didn't cover. Both are
treated as the standing evidence for what a naive version of this family
does wrong; this pilot is designed against both mechanisms explicitly, not
against a re-derivable local KILL entry.

**The mechanism, stated explicitly.** The volatility risk premium is the
well-documented tendency for option-implied volatility to price in more
variance, on average, than subsequently realizes — true of BTC as well
(this pilot's own data: mean DVOL 60.2 vs. a realized-vol series that sits
below it most of the time; see `research/vrp_regime_gated/data.py` output).
The naive way to harvest this — sell vol/variance unconditionally,
continuously, with unhedged or statically-hedged exposure that doesn't
shrink as danger approaches — wins small and often, then loses
catastrophically the one day realized vol gaps far above what was priced
in, because the loss is unbounded in the tail and nothing in the position
adapts as the regime turns. This pilot is built around three independent,
falsifiable countermeasures, each aimed at one specific piece of that
failure mode:

1. **Defined-risk payoff, not unhedged direction.** No BTC options-chain
   (strikes, quotes) data exists anywhere on this machine — confirmed by
   search this session — so a literal short strangle/iron condor cannot be
   backtested fill-by-fill. Instead the pilot replicates the payoff a
   *continuously delta-hedged* short-variance position earns: daily P&L
   proportional to (implied variance locked in at entry − that day's
   realized variance), the standard decomposition of a delta-hedged
   option book's mark-to-market (`research/vrp_regime_gated/strategy.py`
   module docstring has the full derivation). This removes the specific
   mechanism that makes naive short-vol dangerous — an unhedged position's
   loss is driven by a discrete gap through a strike/liquidation level on
   one bad print; a delta-hedged variance position's loss accrues smoothly
   as realized-vs-implied variance, and is capped further by (3).
2. **Regime filter — harvest only when the premium is unusually rich.**
   Entry requires the trailing-365-day IV-RV gap to be in its own top-40th
   percentile (not merely positive) *and* DVOL to be at or below its own
   90-day trailing average (a disclosed proxy for avoiding an acutely
   backwardated/spiking-vol regime — only a single-tenor DVOL series is
   available, so a true multi-tenor term-structure check is out of scope).
   The naive version harvests indiscriminately; this restricts harvesting
   to the historical subset where the premium has been most reliable.
3. **Mechanical circuit breaker — a defined max loss per trade.** If
   trailing 7-day realized vol measured from any day inside an open trade
   exceeds 1.5x the implied vol locked in at entry, the trade is
   force-closed immediately at its accrued mark-to-market P&L rather than
   held to the full 30-day term. This stands in for a real defined-risk
   spread's short strike — which caps loss mechanically, not at the
   trader's discretion — and its actual efficacy (not just its theoretical
   existence) is checked directly against 5 named historical BTC vol-spike
   episodes and an explicit `max_single_trade_loss_pct` floor in the gate
   below, not assumed.

**Instrument and data.** Deribit's public BTC DVOL index (30-day,
VIX-style, forward-looking implied vol) for the IV leg; BTCUSDT daily spot
close (Binance, this repo's standard source) for realized vol and the
payoff's return leg. DVOL's real published history was confirmed by direct
API probe this session (daily checks from 2018 through 2021: zero rows
every time; 2021-03-24 is the first date with data) — not an arbitrarily
chosen start date. Realized vol is computed on a matched 30-day trailing
window, the same tenor DVOL is itself designed around — a genuine
improvement on `rule-lab`'s earlier informal gap heuristic, which mixed a
24h realized-vol estimate against a 30-day IV level.

**Entry/exit rule (`research/vrp_regime_gated/strategy.py`), mechanical
and fixed before running:**
- **Trigger:** both regime-filter conditions above, using only information
  through decision day *t*'s close (no lookahead).
- **Direction:** always short variance (there is no direction choice —
  unlike `leveraged_token_rebal_v1`'s fade rule, this family only ever
  harvests, never inverts).
- **Sizing:** fixed single unit, one open trade at a time — a new eligible
  day while a trade is open is ignored (no pyramiding), same structural
  constraint used across `dca_bidirectional_screen` and
  `leveraged_token_rebal_v1` to bound tail risk from stacking.
- **Holding period:** 30 days (matches DVOL's own design tenor), unless
  the circuit breaker fires first.
- **Execution:** trade opens on day *t+1* (one-bar lookahead shift, same
  convention as every other gate in this program), locking in
  `IV_entry = DVOL_t`.

**Cost model — realistic, not zero-cost.** 1.0 vol point per side (2.0
round trip), charged through the same vega-normalization as the payoff
itself. No historical Deribit BTC option bid/ask series exists to
calibrate this precisely (DVOL is an index level, not a quote book) —
disclosed as a conservative assumption, not a silently-assumed zero cost,
flagged in `known_open_items` in the gate file.

**Walk-forward split.** A 2-window split, same precedent as
`leveraged_token_rebal_v1` — DVOL's real published history is only ~5.4
years, and this rule's own doubly-gated, 30-day-hold trigger fires only
~28 times across the *entire* history by direct count on the raw
eligibility mask (no P&L was computed to produce this count — pure data
statistics, same "estimate power from the trigger design, not from
results" discipline `leveraged_token_rebal_v1` used). IS: 2021-03-24 to
2022-09-23 (18 months — no free parameter is fit here; `gap_pctile_entry`
(0.60), `dvol_ma_window_days` (90), `hold_days` (30), and
`circuit_breaker_mult` (1.5) are all fixed by mechanism-driven reasoning,
not grid-searched). OOS1: 2022-09-24 to 2024-09-23 (24 months — FTX
collapse through the 2024 recovery/bull). OOS2: 2024-09-24 to 2026-08-21
(~23 months — the most recent regime). Both OOS sub-windows must
independently show a positive edge, same "both halves must pass"
discipline as every prior gate in this program.

**Negative controls, both new to this repo in `leveraged_token_rebal_v1`
and reused here unmodified in spirit:**
1. **Shuffled-price control.** Randomly permute the full-history daily
   log-return series (destroys real temporal order, including volatility
   clustering, while preserving the exact marginal distribution), rebuild
   realized vol and the regime filter from the shuffled path — DVOL held
   fixed exactly as quoted — rerun the identical rule. Tests whether the
   apparent edge depends on the genuine link between today's priced-in
   premium and BTC's real subsequent path, or would appear on any return
   series with this distribution's shape.
2. **Random-entry control.** Same trade count, same 30-day hold, same
   no-pyramiding rule and circuit breaker — but entries land on uniformly
   random eligible days instead of the regime filter. This is, by
   construction, close to "harvest unconditionally" — beating it is the
   direct test that the regime filter's specific selectivity (mechanism
   #2) is doing real work, not just collecting a frequency-matched dose of
   generic short-vol exposure.

Pass condition for each, 500 iterations: real stitched-OOS Sharpe exceeds
the 95th percentile of that control's Sharpe distribution (one-sided,
p<0.05).

**Tail-risk / max-drawdown condition — explicit, per this pilot's task
brief, given this family's known blowup risk.** Three checks, none
optional:
- `max_drawdown_pct` on the stitched-OOS equity curve: must be <= 20%.
- `max_single_trade_loss_pct`: no single trade's return may be worse than
  -25% — the direct empirical test that the circuit breaker (mechanism #3)
  actually caps the tail, not just in theory.
- `named_episode_stress_pass`: for 5 named historical BTC vol-spike
  episodes (2021-05-19 crash, 2022-05 Terra/Luna, 2022-06 Celsius/3AC,
  2022-11 FTX, 2024-08-05 carry unwind), any trade open during that window
  must not have breached the -25% floor; an episode with no trade open at
  the time passes by construction. Same stress-test discipline as
  `funding_carry_dn_v1`'s named-episode checks
  (`research/funding_carry/stress.py`), adapted to this pilot's own
  defined-risk mechanism instead of a margin/liquidation check.

**Gate (pre-registered, `pass_mode: all_conditions` — single-symbol
pilot, BTC only):**

| Condition | Threshold |
|---|---|
| `min_oos_trades_per_window` (each of OOS1, OOS2) | >= 8 |
| `min_oos_trades_total` (stitched OOS) | >= 16 |
| `min_oos_sharpe` (stitched OOS, net of costs) | >= 1.0 |
| `both_oos_windows_positive` | OOS1 total return > 0 AND OOS2 total return > 0 |
| `min_oos_win_rate` | >= 0.50 |
| `beats_shuffled_price_control` | real Sharpe > shuffled-control p95 |
| `beats_random_entry_control` | real Sharpe > random-entry-control p95 |
| `max_drawdown_pct` | <= 20.0 |
| `max_single_trade_loss_pct` | >= -25.0 |
| `named_episode_stress_pass` | true |

If either OOS window falls short of `min_oos_trades_per_window`, verdict is
**INSUFFICIENT_POWER** rather than KILL — this rule's known-thin trigger
count means a real null result and a too-thin sample must stay
distinguishable. Otherwise any single failed condition is KILL. No
condition may be loosened after `run_gate.py` has been run once and
results are visible.

**Known open items at pre-registration time:**
1. No BTC options-chain data exists anywhere on this machine. This pilot's
   variance-swap-style payoff is the standard proxy for a delta-hedged
   short-vol position's P&L, not a fill-by-fill options backtest — it
   cannot capture real strike selection, skew, or discrete bid/ask fills
   on individual option legs.
2. `cost_vol_points_per_side` (1.0) is a disclosed assumption, not
   calibrated against a real historical Deribit BTC option bid/ask series.
3. `dvol_ma_window_days` (90) is a single-tenor proxy for true multi-tenor
   implied-vol term-structure contango — no historical multi-tenor Deribit
   DVOL series was located this session.
4. The doubly-gated regime filter produces a thin OOS sample (~10-12
   trades/window by direct eligibility count) — a real power limitation,
   not a convenience choice.
5. This gate has not been run as of pre-registration — see the standing
   hold above and `run_gate.py`'s docstring.

Code: `research/vrp_regime_gated/data.py`, `strategy.py`, `engine.py`,
`run_gate.py`. Gate: `research/gates/vrp_regime_gated_v1.json`. Results to
be added below this line, honestly, after running — never edited into the
section above.

## Result (post pre-registration — added honestly, not edited into the pre-reg section above)

**Run under an explicit override, 2026-08-21.** The standing hold above
was still active at run time — the user explicitly authorized running
this specific gate as a one-off exception, on the grounds that Fix 10 is
scoped to the ML label/retraining pipeline and this strategy is
fixed-rule/mechanical with no ML inputs. Full rationale:
`research/STATUS.md` ("Track 7" / "OVERRIDE LOGGED").

**Two unit bugs were found and fixed before the reported result below,
disclosed in full rather than silently corrected.** The first run
(commit `ab03a988`) produced an impossible result — every window's
`total_return` at exactly -100.0%, `max_dd` above 100% — left in
`research/KILL_LOG.md` per its append-only convention, annotated
INVALIDATED rather than deleted. Two bugs, both in the payoff/cost
formula, not in any threshold or condition: (1) the realized-variance
leg of the daily accrual was missing the same `/hold_days` prorating the
fixed leg already had, making it ~30x too large; (2) the entry/exit cost
(quoted in vol *points*, e.g. 1.0 meaning one percentage point) was
divided directly by `2*IV_entry` (a decimal, e.g. 0.60) without first
converting to the same decimal scale, inflating the cost charge ~100x.
Both fixes were verified against synthetic data only, then committed,
before this section's real numbers were computed — see commit `5d6375a`.

**Result: KILL — but the defined-risk mechanisms this pilot exists to
test held up; the strategy failed on more ordinary grounds.** This is
the important distinction, and it cuts against the naive-short-vol
blowup-risk story this pilot was built to test:

- **Tail-risk mechanisms #1 and #3 are empirically validated, not just
  theoretical.** `max_single_trade_loss_pct` and `named_episode_stress_pass`
  both **PASS**. The worst single trade in 28 across the full history lost
  -16.79%, well inside the pre-registered -25% ceiling. All 5 named
  historical BTC vol-spike episodes survive: 3 had no trade open at the
  time (nothing for the circuit breaker to do), and the 2 that did —
  2022-05 Terra/Luna and 2022-11 FTX — both show the circuit breaker
  actually firing (`exit_reasons: circuit_breaker`) and capping the loss
  at -17.5% and -3.6% respectively, nowhere near the -25% floor and
  nowhere near XIV's -80%-in-a-day. Whatever else this result says, it
  does not reproduce naive short-vol's defining failure mode.
- **`beats_shuffled_price_control` PASSES**: real stitched-OOS Sharpe
  (0.459) exceeds the shuffled-control's p95 (0.077) — the edge is not an
  artifact of BTC's marginal-return-distribution shape alone.
- **What failed, and why it's a different finding than "the mechanism
  doesn't work":**
  - `min_oos_sharpe` **FAILS** (0.459 vs. the >=1.0 floor) and
    `both_oos_windows_positive` **FAILS** — OOS1 (2022-09-24 to
    2024-09-23, spanning the FTX aftermath through early 2024) was
    mildly negative (-7.1%, Sharpe ~0.00, 50% win rate); OOS2 (2024-09-24
    to 2026-08-21) was strongly positive (+43.9%, Sharpe 1.22, 67% win
    rate). One favorable window is carrying the stitched result.
  - `max_drawdown_pct` **FAILS** (33.8% vs. the <=20% cap) — this is the
    single most informative failure. It happens entirely in OOS1, driven
    by a *cluster of ordinary, capped losing trades* (50% win rate over
    10 trades), not by any one tail event — the worst individual trade in
    that stretch is nowhere near the -25% single-trade ceiling. Capping
    the loss on any one trade (mechanism #3) does not, by construction,
    cap the drawdown from a losing streak of several such trades in a
    row. This is a real, distinct risk dimension from single-event
    blowup risk, and the pre-registered `max_drawdown_pct` condition
    existed precisely to catch it separately — it did its job.
  - `beats_random_entry_control` **FAILS**, and this is the most
    conceptually important result: the random-entry control's own p95
    Sharpe (1.299) is *higher* than the real regime-filtered strategy's
    Sharpe (0.459). Over this specific ~4-year OOS window, being short
    BTC variance at *unconditionally random* times (same trade count,
    same 30-day hold, same circuit breaker) would have looked at least as
    good, if not better, than being selective about *when* to harvest
    based on the richness of the IV-RV gap. This does not mean the
    volatility risk premium wasn't real and harvestable in this sample —
    the random-entry control itself harvesting well is evidence the
    premium was broadly available — it means mechanism #2 (the specific
    regime-filter timing this pilot was built to test) did not earn its
    added complexity over blind timing, in this data, over this period.

**What this does and doesn't rule out.** This kills
`gap_pctile_entry=0.60` / `dvol_ma_window_days=90` / `hold_days=30` /
`circuit_breaker_mult=1.5` specifically, on BTC, 2021-2026. It does not
test: a literal options-chain-based defined-risk structure (this pilot's
own disclosed proxy limitation — no strikes/quotes data exists on this
machine); a different regime-filter threshold or richness percentile (no
sweep was pre-registered or run — re-parameterizing after this KILL needs
a fresh pre-registration, not an edit to this one); a position-sizing
scheme that scales down after a losing trade rather than only capping
each trade individually (which might address the drawdown-clustering
failure directly); or the mechanism on any asset other than BTC. Two
things it plausibly *does* support, worth carrying forward: the specific
"gap richness" regime filter (mechanism #2) may be redundant — a
simpler, less selective timing rule might do just as well, since random
timing wasn't beaten — while the defined-risk payoff and circuit breaker
(mechanisms #1 and #3) look like they generalize as tail-risk
countermeasures independent of the entry-timing question, since they
worked whether or not the specific trades they were attached to were
well-timed.

Full per-window metrics, control distributions, worst-trade figures, and
the named-episode table: `research/KILL_LOG.md` (`vrp_regime_gated_v1`
entry, 2026-08-21, commit `5d6375ad`). The invalidated first run and its
INVALIDATED annotation remain above it in that log, per its append-only
convention.


## Single-asset time-series momentum, weekly — pre-registration (2026-08-21)

**Task-brief premise, checked and not found.** The task brief that
requested this pilot described it as distinct from "the cross-sectional
momentum already tested (commit `2e60ab3`, gate result
`INSUFFICIENT_POWER` at 51/60 OOS weeks)." Checked directly this
session: `git log --all` across the whole FlinkTrade repo has no commit
`2e60ab3`; no cross-sectional momentum test (ranking one symbol against
another) exists anywhere in this repo — every family, including every
"momentum" family, scores each symbol entirely independently
(`pass_mode: all_symbols`, never a cross-symbol comparison); and no
`INSUFFICIENT_POWER` verdict at anything resembling "51/60 weeks" exists
in `KILL_LOG.md` or `STATUS.md`. This was surfaced to the user directly
before any design work began. The user confirmed intent to proceed with
a genuinely new weekly-timeframe single-asset momentum variant rather
than treating the cited commit/result as real.

**The actual prior, and how this pilot differs from it.** `dual_momentum`
(`research/families/dual_momentum.py`) is this repo's only existing
single-asset (time-series) momentum test — per-symbol trend persistence,
not cross-sectional. It requires a SHORT-horizon and a LONG-horizon
`pct_change` to simultaneously agree in sign, on hourly BTC/ETH bars,
with ATR-based SL/TP and a fixed 72-bar time exit. **KILLed** on both
symbols 2026-07-26 (`746a9860`, well-powered: 14 rolling walk-forward
windows, 84 months total OOS coverage, 1,500-1,700 OOS trades/symbol —
`OOS Sharpe - buy&hold Sharpe` around -0.75 to -0.79). Maker-fill retest
also **KILLed**, worse, 2026-07-27 (`266a5524`). This pilot
(`ts_momentum_weekly`) differs in three structural ways, not merely a
re-run with different numbers: (1) **weekly bars, not hourly** — a
completely different noise and cost regime; (2) **a single lookback's
trend-persistence signal, used alone** (trailing-return sign, or a
moving-average-slope variant), not a two-horizon AND-condition; (3) **no
SL/TP or time-based exit** — continuously rebalanced at the signal's own
frequency, the textbook Moskowitz/Ooi/Pedersen TSMOM construction, kept
deliberately un-tuned. Full signal derivation:
`research/ts_momentum_weekly/strategy.py`.

**Standing hold, disclosed up front.** Same suspension as Track 6/7:
`research/STATUS.md` documents the research program as suspended for new
strategy families pending Fix 10 (unrelated ML label-pipeline rebuild,
gated on explicit approval per `CLAUDE.md`) — confirmed still active
this session. Single-asset weekly TSMOM is judged a new strategy family
under this program's own (demonstrated, broad) definition — the same
standard applied to `vrp_regime_gated_v1` and `leveraged_token_rebal_v1`,
both of which are also, in a looser sense, variations on previously
tested hypothesis classes. Given the same three-way choice Track 6/7
used (override / pre-register-only / stop), this design was
pre-registered and committed first; `research/ts_momentum_weekly/run_gate.py`
carries the same standing-hold notice and will not silently run past it.

**Data-length power check, done before any backtest ran (task brief Step
3).** No MEXC funding-rate history applies to this pilot at all — it
uses Binance spot daily klines (2017-08-21 onward, 471 weekly bars after
resampling, confirmed by direct fetch this session), the same data
source and full-history depth every other WF-SWEEP family in this repo
uses. The data-length constraint the task brief anticipated (a ~51-60
week OOS ceiling from a funding-rate history cap) does not transfer to
this pipeline. A **different, real** power constraint was found instead:
directly counting trend-segment trades (contiguous same-sign position
runs) on the raw signal — no P&L, no returns computed at this stage,
same discipline as `vrp_regime_gated_v1`'s eligibility-mask count —
showed that `dual_momentum`'s own 18-month-IS/6-month-OOS rolling
scheme produces as few as 1-13 trades per 6-month OOS window across this
pilot's grid, because a real weekly trend persists for many consecutive
weeks without flipping sign even though the underlying data has hundreds
of bars. A 2-window, ~2.5-year-OOS split (`research/ts_momentum_weekly/engine.py`,
same structural choice as `leveraged_token_rebal_v1`/`vrp_regime_gated_v1`)
was substituted instead. Even with the longer windows, the same
simulation predicts **`INSUFFICIENT_POWER` is the most likely verdict for
roughly 6 of the pilot's 10 grid cells** — every lookback ≥26 weeks at
both signal types, `ma_slope` at 12 weeks, and `ma_slope` at 8 weeks
(BTCUSDT-limited) — while `ret_sign` at 4/8/12 weeks and `ma_slope` at 4
weeks are expected to clear the power floor and return a real `KILL` or
`PASS` verdict. This prediction is recorded in
`research/gates/ts_momentum_weekly_v1.json` (`power_check_at_preregistration`)
before the gate was run, per the task brief's explicit request to report
this upfront rather than discover it mid-run.

**Design summary.** 5 lookbacks (4, 8, 12, 26, 52 weeks — spanning the
standard TSMOM literature range through the classic 12-month anchor) x 2
signal constructions (trailing-return sign; moving-average slope) = 10
variants, each independently walk-forward tested and verdicted against
BOTH BTCUSDT and ETHUSDT (`pass_mode: all_symbols_all_conditions`, same
discipline as `dual_momentum`/`leveraged_token_rebal_v1`) — a screen,
reported as X/10 PASS / Y/10 KILL / Z/10 `INSUFFICIENT_POWER`, same
summary convention as `dca_bidirectional_screen`. Cost model reuses this
repo's established 0.145%/side retail-taker constant unchanged (same
value as `dual_momentum.json`) — deliberately not lowered to make a
lower-turnover weekly strategy's test easier. Gate conditions: both OOS
windows individually positive, `min_oos_sharpe >= 1.0` (this program's
standing absolute floor), `sharpe_minus_buyhold >= 0` (reused directly
from `dual_momentum.json`, this pilot's closest real prior — clearing an
absolute floor is not the same bar as beating BTC/ETH buy-and-hold,
which itself ran a 0.90-0.98 Sharpe over this history), `min_oos_win_rate
>= 0.50`, and two negative controls (500-iteration shuffled-price,
500-iteration matched-trade-count/matched-duration random-entry, both at
one-sided p<0.05) — full definitions and rationale:
`research/gates/ts_momentum_weekly_v1.json`.

**OVERRIDE LOGGED 2026-08-21** (same rationale class as Track 6/7 — a
fixed-rule strategy with no ML model, training data, or label in scope)
and the gate was run the same day.

## Result (post pre-registration — added honestly, not edited into the pre-reg section above)

**Screen result: 0/10 PASS — 4/10 KILL, 6/10 INSUFFICIENT_POWER.** The
power-check prediction made at pre-registration time (see above) matched
the actual outcome exactly, cell for cell: `ma_slope` at 8/12/26/52
weeks and `ret_sign` at 26/52 weeks all came back `INSUFFICIENT_POWER`
(6 of 10 variants); `ret_sign` at 4/8/12 weeks and `ma_slope` at 4 weeks
were adequately powered on both symbols and received a real verdict.

**All 4 adequately-powered variants KILLed.** None passed
`sharpe_minus_buyhold >= 0` on both symbols simultaneously — the closest
was `ret_sign` at 8 weeks (BTCUSDT Sharpe 0.50 vs. buy-and-hold 0.47,
+0.03; ETHUSDT Sharpe 0.68 vs. 0.29, +0.39), still killed because
BTCUSDT's win rate (41.5%) stayed below the 50% floor and, more
decisively, **not one of the 20 (variant x symbol) evaluations in the
entire screen beat the shuffled-price negative control** — every single
cell's real Sharpe fell inside the top 95th percentile of its own
500-iteration shuffled-price distribution, including the nominally
best-looking cells. Only one cell (`ret_sign`, 8 weeks, ETHUSDT) beat
the matched-trade-count random-entry control. This is the cleanest
negative-control result of any family tested in this program to date —
the apparent edge in the strongest cells does not survive being checked
against a synthetic series with the identical marginal return
distribution, meaning it is statistically indistinguishable from noise
generated by this instrument's own volatility, not evidence of genuine
trend persistence.

**What this does and doesn't support.** A materially different
timeframe (weekly vs. `dual_momentum`'s hourly) and a materially simpler
signal (single lookback vs. a two-horizon AND-condition) both changed
nothing — the result lands in the same place as every other momentum
construction tested in this repo. Combined with `dual_momentum`'s
hourly KILL, this now covers single-asset trend-persistence momentum
across roughly two orders of magnitude of rebalancing frequency (weekly
down to hourly) on BTC and ETH, with the same outcome throughout. It
does not test monthly or longer rebalancing (the 52-week `ma_slope`/
`ret_sign` cells were underpowered, not tested to a real verdict), nor
any asset outside BTC/ETH, nor a volatility-targeted or risk-parity
position-sizing overlay on top of the same signal — none of those are
addressed by this result.

Full per-variant, per-symbol metrics: `research/KILL_LOG.md`
(`ts_momentum_weekly_v1` entry, 2026-08-21, commit `5fef6d34`).

## Recon pass — four feasibility checks, MEXC S8 pairs (2026-08-24)

**Not pre-registered gates — do not read any item below as a KILL.**
Everything here is diagnostic/feasibility recon run against `crypto_mm_mexc`'s
current live S8 pairs (`MINA, KAVA, SFP, XYO, GOAT, XPR, PIPPIN, S, NIL` —
see that repo's `src/paper_trade.py` `PAIRS`), explicitly scoped to *not*
build strategy logic or pre-register anything. Same category distinction as
`ETHWUSDT`'s registration-gate rejection in that repo's docs: a "not viable"
or "inconclusive" finding here means the idea didn't clear a feasibility
bar before design work started, not that a registered strategy failed
validation. Nothing here belongs in `research/KILL_LOG.md`.

**1. Token unlock/vesting-cliff selling pressure — explored, partially
viable (weak signal).** Usable aggregator coverage (tokenomist.ai,
CryptoRank, DropsTab, DeFiLlama) varies sharply by token: **NIL and MINA**
have real, currently-tracked vesting schedules and are worth a real look if
this is pursued further — a spot-check of NIL's 2026-06-24 scheduled unlock
against MEXC's own daily klines found that date was the sharpest single-day
drop (-6.4%) in the surrounding two weeks, though on unremarkable volume and
from a single event, so this is suggestive, not confirmatory. **KAVA, SFP,
XYO** are stale — 2018/2019-era ICO/IEO tokens with no active 2026 unlock
events found, plausibly already fully circulating. **GOAT, PIPPIN** are
structurally inapplicable — both are pump.fun-style fair-launch meme coins,
100% unlocked within a day of their 2024 launches, no vesting mechanism
exists to test. **XPR** is inconclusive from a quick check — real project
(Proton/XPR Network payments chain), but no dedicated vesting-schedule page
turned up; would need a direct site check to resolve either way.

**2. Funding-settlement microstructure — explored, not viable.** 7 of 9 S8
pairs have MEXC perp contracts (XYO and XPR do not — no perp market exists
for either, so items 2 and 3 don't apply to them). Compared 10 days of
1-minute price action in ±15/30min windows around every funding settlement
(4h or 8h cycle, pair-dependent) against a random-time baseline of matched
size: no consistent sign or magnitude across pairs, and the random-time
baseline matched or exceeded the settlement-anchored effect on several
pairs (e.g. PIPPIN: settlement t=2.02 vs. random t=3.03) — the textbook
signature of ambient noise, not a settlement-specific pattern. Separately,
**historical open interest cannot be backtested at all** — MEXC's public
futures API only exposes current OI (`holdVol` on the ticker endpoint), no
historical OI series exists publicly. If this is ever revisited, OI can
only be collected forward from whenever collection starts, never
reconstructed after the fact.

**3. Spot-perp basis convergence — explored, not viable via taker-crossing
at visible depth, but flagged as a genuinely open sub-question.** Spot and
perp books are both live for the same 7 perp-eligible pairs. A short live
sample (10 snapshots, 15s apart) showed real, persistent per-pair basis —
not zero-mean noise (e.g. MINA held a consistent ~-15 to -32bps perp
discount; GOAT a consistent ~+13 to +31bps perp premium) — but the
round-trip taker fee floor (~14bps: 5bps spot taker + 2bps perp taker,
doubled for entry+exit) was cleared on only one snapshot, for one pair
(GOAT, by ~5bps), and top-of-book depth was thin and asymmetric enough
(single-digit-to-low-hundreds USDT notional on the thin side in several
snapshots) to undercut even that. **What was not tested:** a maker-both-legs
(0% fee both sides) execution path, and whether the observed basis actually
mean-reverts — the sample only captured static divergence over ~2.5
minutes, not convergence dynamics. A longer live sample would be needed to
close this out either way; it is open, not closed.

**4. Liquidation-cascade momentum-following variant — explored, not
viable: no collector exists.** This is the important correction from this
pass. An exhaustive search — every sibling repo (`FlinkTrade`,
`c13-paper-trade`, `funding-logger`, `fx-research`, `rule-lab`,
`crypto_mm_weex`, `crypto_mm_kcex_weex`), crontab, systemd services, and
running processes on this host — found **no Binance forceOrder WebSocket
collector anywhere**: no file, no service, no cron entry, no process.
Nothing has ever been collecting liquidation-cascade data on this host, so
**there is no 90-day (or any) backtest-unlock date pending** — any prior
reference to one does not correspond to anything real and should not be
treated as live infrastructure. This matches what this doc's own
leveraged-token-rebalancing section already said above ("remain
unexplored") — the difference is this pass confirmed it directly by
searching the filesystem/cron/services rather than inferring it from the
research thread. If this mechanism is wanted, a collector needs to be
built and run forward from whenever that happens — there is no historical
liquidation data sitting anywhere to backtest against today.

**Process note.** Item 1 was initially delegated to a forked sub-agent,
which got stuck after ~9 minutes / ~230K tokens echoing coordinator-style
"waiting on the other items" status text instead of returning its actual
research findings, across three separate completion notifications. It was
abandoned and the research was redone directly in the main session. Worth
remembering if forking sub-agents for parallel recon again: verify a fork's
first real completion actually contains findings before trusting later
notifications from the same agent to eventually deliver them.

## Recon pass — four feasibility checks, all 10 live pairs across MEXC + WEEX (2026-08-24), Batch B

**Not pre-registered gates — do not read any item below as a KILL.**
Same category distinction as Batch A directly above: a "not viable" or
"worth monitoring" finding here means a filter/gate idea didn't clear a
feasibility bar, not that a registered strategy failed validation. This
batch covers items 4/5/9/10 of the same 10-item backlog Batch A drew items
1-4 from, run against `crypto_mm_mexc`'s 8 live pairs (MINA, SFP, XYO,
GOAT, XPR, PIPPIN, S, NIL — KAVA excluded, suspended 2026-08-15; ETHW
excluded, evaluated and rejected, neither is a live pair) plus
`crypto_mm_weex`'s 2 live pairs (NODL, CAPINFRA). Nothing here belongs in
either repo's `KILL_LOG.md`.

**4. Weekend/off-hours liquidity-gap widening — explored, not viable as a
filter.** Compared ask-fill AS@1h and forced-close severity, weekday vs.
weekend and thin-liquidity vs. normal hours (thin hours defined empirically
as the bottom quartile of pooled, per-pair-normalized hourly volume:
00:00/03:00/04:00/20:00/22:00/23:00 UTC), across all 10 pairs. No real
effect found: thin-hour ask-fill AS@1h was actually *better* (+0.0707%)
than normal-hour (-0.0515%) — backwards from the liquidity-gap hypothesis.
The pooled weekend-vs-weekday forced-close gap (-1.13% → -1.48%) doesn't
hold sign consistently pair-to-pair (MINA's own weekday/weekend split runs
the opposite direction) and is driven almost entirely by SFP's thin n=5
weekend sample — every other pair's per-bucket forced-close n is 0-2.
Live history is too short/noisy to support a weekend-suspend or
thin-hour-widen rule today; revisit once weekend forced-close counts clear
n≥20/pair.

**5. Multi-level laddered quoting — explored, feasible but forward-looking
only.** Neither repo places any real order today — both `crypto_mm_mexc`
and `crypto_mm_weex` are pure public-kline paper simulations (no API keys,
no request-signing code, no order-placement endpoint called anywhere in
either `src/` tree). So this is a question about eventual real deployment,
not a current constraint. **MEXC:** comfortable — 500 max open orders per
account (not per-symbol), a batch endpoint up to 20 orders/request; the
current 8-pair scale, laddered at e.g. 4 bid + 4 ask levels (64 resting
orders), is 13% of the account cap. **WEEX:** likely fine at current
2-pair scale but the max-open-orders ceiling isn't published anywhere in
WEEX's docs — a genuine documentation gap, flagged rather than guessed at;
should be pulled directly from `GET /api/v3/exchangeInfo` before anyone
relies on it with real capital.

**9. Volatility-of-volatility pool-wide screen — explored, real signal on
one case, too fragile for a hard gate yet.** Verified the premise rather
than assuming it: MINA's raw AS@1h first breached -0.15% at 2026-08-18
15:00Z, and the rolling-20-fill G4 gate sustained breach from 2026-08-21
10:00Z, deepening to -0.99% by 08-22 — a real regime shift, confirmed
directly from `paper_trade_events.csv`, not inferred from any prior doc (no
prior doc recorded it). A vol-of-vol metric (rolling std of rolling
realized vol) on the same series shows elevation ~36h before the sustained
breach, but with one false-start reset in between, and its dominant spike
actually lands *after* the breach — a lagging confirmation more than a
leading indicator on this single case. Applied pool-wide: GOAT and PIPPIN
have both already posted higher peak vol-of-vol than MINA ever hit
pre-breach, with no G4 failure on either — so a single fixed pool-wide
threshold would false-positive on them today. If pursued further: a
self-relative rule (flag at 1.5-2x a pair's own trailing mean, not a fixed
pool-wide number) fits MINA's case without that false-positive problem.
Status: worth cheap ongoing monitoring/logging, not worth automating into
a gate off one confirmed case.

**10. Cross-pair lead-lag on correlated microcap moves — explored, clean
negative result.** No correlation matrix existed across these 10 pairs
before this pass — built one fresh, pairwise-overlapping windows across all
45 pair combinations (hourly log returns). Only 3 pairs clear |r| > 0.3:
SUSDT-CAPINFRAUSDT (+0.41), MINAUSDT-SUSDT (+0.32), GOATUSDT-SUSDT (+0.30,
borderline) — everything else in the 45-pair matrix is essentially
uncorrelated. Cross-correlation at lags -6h to +6h on all three shows the
peak sitting exactly at lag 0, with neighboring lags flat-to-negative-noise
and no monotonic decay or secondary peak — contemporaneous shared-market
co-movement (SUSDT is the common thread in all three; plausibly a generic
higher-beta pair rather than something structurally linked to the other
two specifically), not one pair's moves preceding another's. No exploitable
lead-lag exists in current data — this is a negative result, not a
"needs more data" placeholder.

**Process note.** This batch ran as a second, parallel Claude Code session
against the same two repos (`crypto_mm_mexc` session handling items
4/5/9/10; a separate session handling items 1/2/3/6 of the same 10-item
backlog, the source of Batch A above). A cross-session message flagged a
possible duplicate-effort mixup mid-run; checked directly against both
sessions' actual item lists and confirmed no overlap — the two sessions
worked disjoint item sets throughout, no duplicate work occurred. Items
4/9/10's data work was delegated to three parallel forked sub-agents
(inheriting full session context, unlike Batch A's item-1 fork which
started cold); all three returned real findings on their first
completion notification, no repeat of Batch A's stuck-fork issue.

---

## Closeout pass — realism gaps, live-P&L bugs, risk infra, website fixes (2026-08-25 to 2026-08-26)

Status update, not a recon pass — everything below is either merged into
this program's live tracking or built-and-tested infrastructure, verified
against actual commits/files/cron on 2026-08-26 (not summarized from memory
of the work). Scope: `crypto_mm_mexc`, `crypto_mm_weex`, and this repo's
`/performance` + `/strategy-lab` pages, which read both.

**Four realism gaps closed in `crypto_mm_mexc`** (commits `359defa`,
`e0e7205`, both 2026-08-25):
1. **Depth-based slippage model** (`src/slippage_model.py`) — real
   order-book-snapshot-derived forced-close slippage, superseding the
   earlier DCA-rate-borrowed estimate (`KILL_LOG.md` 2026-08-20 entry).
2. **Toxic-flow stress test on the original 7 MEXC pairs**
   (MINA/SFP/XYO/GOAT/XPR/PIPPIN/S) — all 7 stay fill-adjusted-P&L-positive
   at synthetic 2σ/3σ/5σ price shocks.
3. **Weekly negative-control cron** — `src/negative_control_check.py`,
   Sunday 09:00 UTC, results appended to `docs/NEGATIVE_CONTROL_WEEKLY.md`
   in `crypto_mm_mexc`. First real run (2026-08-25T19:06:01Z): 8/8 live
   pairs beat both a random-entry and a shuffled-price control. See
   `crypto_mm_mexc/PAPER_TRADE.md`'s "Weekly negative-control re-run"
   section for the full cadence writeup.
4. **Extended depth logging** — `src/depth_logger.py`, hourly via cron, now
   running for both `crypto_mm_mexc` (PIPPIN, NIL) and `crypto_mm_weex`
   (NODL, CAPINFRA). PIPPIN/NIL have accumulated enough snapshots to reach
   "robust" confidence in the adjustment model below; every other live pair
   is still "thin" (2-3 snapshots).

**Fill-probability and depth-slippage wired into live P&L tracking**
(`crypto_mm_mexc/KILL_LOG.md` 2026-08-25T20:05:12Z entry; the same pattern —
`src/adjustment_model.py`, `data/paper_trade_adjustments.csv`,
`ps["totals_adjusted"]` — is mirrored in `crypto_mm_weex`). Raw
`ps["totals"]` is byte-for-byte unchanged; the adjusted figure is
additive, is not the primary number displayed anywhere, and both repos'
run twice / diff-before-after checks confirmed no drift. **Verified
2026-08-26 via `git status` in each repo: `crypto_mm_mexc`'s
`src/slippage_model.py` and `src/depth_logger.py` are committed (`e0e7205`),
but `src/adjustment_model.py` and `data/paper_trade_adjustments.csv` are
still untracked, and `src/paper_trade.py`/`KILL_LOG.md`/`src/dashboard.py`/
`docs/dashboard.html` all carry uncommitted working-tree changes.
`crypto_mm_weex` is further behind: `src/adjustment_model.py`,
`src/slippage_model.py`, and `src/depth_logger.py` are all untracked there
(no realism-gap or adjustment-model commit has ever landed in that repo —
its git log is just the two NODL/CAPINFRA onboarding commits), alongside
the same uncommitted `paper_trade.py`/`KILL_LOG.md` changes.** All of this
is running live via cron regardless of git state. Flagging rather than
assuming it's been handled — these files are load-bearing for the cron jobs
above and for `/performance`'s adjusted-P&L column, and should get a commit
pass in both repos.

**`src/risk_controls.py` built in `crypto_mm_mexc` only** (also
uncommitted — it lives in `crypto_mm_mexc/src/` but reads both repos' data
directly, since pool-wide risk spans both programs the same way
`BUSINESS_DEPLOYMENT_GATE.md` does) — five independently-testable safeguards (pool-wide capital cap,
rolling-HWM drawdown circuit breaker, confidence-scaled position sizing,
correlation-aware combined sizing for confirmed-correlated pairs, and a
per-pair AS@1h hard-stop with a 48h human-review grace window).
**Explicitly preparatory: not imported by `paper_trade.py` or any live loop
in either repo, never writes to live state, reads only.** `--dry-run`
replays it against real paper-trade history (`--status` gives a live
read-only snapshot); no historical pool-cap or drawdown trigger has ever
bound, and no pair has ever reached the AS@1h grace window's 48h threshold —
see `crypto_mm_mexc/PAPER_TRADE.md`'s PIPPIN-specific monitoring section for
the one pair with real precedent worth watching there (longest historical
flagged-episode duration in the pool, 18.0h).

**Two separate naive-sum bugs fixed on this site, one per page:**
- `/performance` (commit `ff5e9a7`): the pooled "Cumulative Net %" headline
  stat was a naive sum of every trade's raw `net_pct` across 10 independent
  pairs / 518 trades (~294%) — corrected to dollar-weighted (total $ P&L /
  total $ deployed), landing at 0.568%. Same fix applied to the equity curve
  and max-drawdown denominator.
- `/strategy-lab` cohort/hold-spread-matrix tables (part of commit
  `4f4d751`): the combined-group Net P&L % was `rows.reduce(sum
  realized_pnl_pct)` across instances — also a naive sum, just across
  cohort instances rather than trades. Replaced with `combinedNetPct()`, an
  equal-weighted mean of each instance's own settled adjusted P&L
  (deliberately *not* the same dollar-weighted methodology as
  `/performance` — see the comment above that function in
  `templates/strategy_lab.html` for why the two pages use different, both
  intentional, methodologies).

**A separate, earlier fill-probability bug fixed on `/performance`**
(commit `37e79ef`): `_apply_trade_adjustments` applied any matching
`paper_trade_adjustments.csv` row to a trade regardless of
`adjustment_type`, so a forward-looking fill-probability estimate (meant
only to inform forced-close EV) could silently overwrite a completed
round-trip's `net_pct_adjusted`, understating headline P&L. Replaced by
`_apply_settlement`: a complete round-trip never looks up an adjustment row
(it settled at its own `net_pct`, zero real slippage); only a forced close
reads a real depth-modeled `slippage` row.

**Pair-name anonymization + Strategy Lab access gate** (commits `4f4d751`,
`062a116`): real ticker symbols were scrubbed from `/performance`
(`app/pair_anonymizer.py`, generic Pair A..J labels/slugs) — this is still
in effect. `/strategy-lab` got the same anonymization briefly, then it was
**reverted** once `strategy_lab_required` (email-allowlist gate, currently
just `nhcp@live.com`) was added on all 22 strategy-lab routes — real ticker
names are back on `/strategy-lab` because that page is admin-only again.
Net current state: `/performance` is public + anonymized; `/strategy-lab`
is allowlist-gated + shows real names. Also closed a data leak where
`/api/risk-status` attached per-strategy-lab P&L/drawdown data for any
logged-in user regardless of route-level gating.

**Mobile-responsiveness fixes** (part of commit `4f4d751`, verified at
375-390px viewports): missing `overflow-x-auto` wrapper on `/strategy-lab`'s
Live Research tables, an overflowing non-wrapping cohort-summary string,
missing mobile breakpoint on `/performance`'s stat-value cards, and tight
tap targets on sortable column headers — all fixed.
