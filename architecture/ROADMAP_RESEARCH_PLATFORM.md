# Roadmap: Research Platform (Trade Journal → Reporting)

**Status:** Active plan. Build in order. Do not start a phase until its
trigger condition is met — phases are gated by need, not by "the previous
phase is done so it's this one's turn."

See `DECISION_005_ADDENDUM.md` for the reasoning behind this scope and ordering.

---

## Phase 0 — Prerequisite

`ARCHITECTURE_AS_BUILT.md` complete and verified against the real repo (in
progress as of this roadmap's creation). Trade Journal schema decisions should
be made with an accurate picture of the current system, not before one exists.

**Trigger to proceed:** Architecture doc's `[ ]` checklist items resolved.

---

## Phase 1 — Trade Journal

Flat, per-trade record. One row per completed trade. No event sourcing.

**Phase 1a — universal fields (cheap, schema-only, ~1 day):**
```
trade_id
strategy_name
strategy_version
market
direction
entry_time / entry_price
exit_time / exit_price
exit_reason
holding_period
gross_pnl / fees / net_pnl
```

**Phase 1b — per-strategy instrumentation (incremental, as each strategy
already computes the value):**
```
MAE / MFE
ATR_entry / RSI_entry / ADX_entry / EMA_distance (only where the strategy
  already computes these — do not force strategies into a shared indicator
  set they don't use)
regime
notes
```

Historical trades (pre-instrumentation) get `strategy_version = "legacy"`.
Do not attempt to reconstruct exact historical versions.

**Trigger to proceed to Phase 2:** Phase 1a + 1b implemented and at least one
full strategy lifecycle (e.g. C-13) logging correctly end-to-end.

---

## Phase 2 — Strategy Versioning

Every live strategy tags its trades with an explicit version string going
forward (e.g. `C13_v1.0`, `RSI_v2`). Version bumps happen whenever strategy
logic or parameters change.

**Trigger to proceed to Phase 3:** Versioning live on all active strategies.

---

## Phase 3 — Strategy Comparison

Query-based. Tabular. No charts, no new UI page beyond a simple table.

Per strategy/version, compute from Trade Journal data already collected:
* Profit factor
* Expectancy
* Win rate
* Average MAE / MFE
* Average holding period
* Sharpe (where sample size is sufficient to be meaningful)

This is arithmetic over existing data, not a new system — treat it as cheap
regardless of when it's built.

**Trigger to proceed to Phase 4:** None required — Phase 3 can be built
immediately after Phase 1/2 since it has no independent cost. Phase 4 has its
own separate trigger below.

---

## Phase 4 — Analytics Dashboard

**Do not build by default.** This phase requires an explicit trigger, decided
at the time based on actual friction, not pre-committed to a trade-count
number now:

**Trigger:** Manual inspection (spreadsheet export, direct SQL query against
the Trade Journal) has become the actual bottleneck for spotting strategy
problems or patterns — i.e. the kind of thing currently visible by eye on the
Strategy Lab dashboard (e.g. "Sentiment Contrarian is the problem") stops
being obvious without aggregation tooling.

**Reframing check before building:** If C-13 has failed its evaluation and no
replacement strategy exists, would this dashboard still be worth building for
a system with no live strategy? If the answer is no, this is research tooling
still waiting on a confirmed edge — re-defer rather than build.

If triggered, scope to: equity curves, drawdown chart, MAE/MFE histograms,
win rate over time. No more than this without a new explicit decision.

---

## Phase 5 — Automatic Reports

**Do not build by default.** Requires Phase 4 to exist and be in active,
regular use first — a report only has value once there's a dashboard worth
summarizing on a cadence.

**Trigger:** Dashboard exists, is checked regularly, and manually compiling
the weekly summary has itself become repetitive enough to be worth automating.

---

## Explicitly not building (any phase, until separately revisited)

* Event sourcing
* Grafana or other BI tooling
* Microservices for analytics
* Multi-page React dashboards
* Enterprise-style reporting

---

## Revisiting this roadmap

This roadmap can be revised, but changes to it (especially loosening Phase 4/5
triggers) should be made as an explicit decision with stated reasoning — not as
an incremental scope creep where "we're already building Phase 3, might as
well start Phase 4."
