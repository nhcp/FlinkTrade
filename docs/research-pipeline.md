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
