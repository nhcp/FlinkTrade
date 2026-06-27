# Addendum to Research Decision #005 — Research Platform Scope

**Date:** 2026-06-27
**Context:** After Decision #005 was finalized, the question of whether to build
trade-journal / analytics / reporting tooling was reopened and discussed further.
This addendum records that discussion and the resulting scope decision. It does
not change the core decision in #005 (no new discretionary strategy batch at
this time) — it clarifies what "engineering and documentation work" actually
includes.

---

## What was reconsidered

The original proposal (Trade Journal, Analytics Dashboard, Strategy Comparison,
Automatic Reports) had been trimmed down earlier in the process to just minimal
trade logging, on the grounds that building a full research platform was
premature before a confirmed trading edge existed.

On reflection, the "never build this" framing was too strong. The more accurate
position is: **don't build the full platform as a single upfront project; build
it in dependency order, gated by actual need rather than by calendar sequence.**

---

## Reframing risk, named explicitly

Part of the case for revisiting this was reframing the work as "operational
tooling for a long-term system" rather than "research tooling for finding edge."
That distinction is real, but it's also the kind of reframe that can let a
deferred feature quietly return under a new justification without the
underlying evidence having changed.

Test applied: if C-13 fails its 90-day evaluation and no replacement strategy
exists, would a dashboard and weekly auto-report still be worth having for a
system with no live strategy? If not, the feature is still research tooling
regardless of label, and should remain gated on results, not built in parallel
with them.

---

## Resulting scope decision

**Build now, as part of ongoing engineering work (not a new research batch):**
* Trade Journal — flat per-trade record schema (see Phase A1/A2 split:
  universal fields now, per-strategy indicator fields incrementally).
* Strategy versioning (`strategy_version` tagging, historical trades labeled
  `legacy`/`v0`).
* Strategy Comparison — query-based, tabular, no UI required. This is cheap:
  it is arithmetic over data already being collected, not a new build.

**Defer, with explicit trigger conditions — not "later" by default:**
* Analytics Dashboard — build only once the Trade Journal holds enough trades
  that manual inspection (spreadsheet, direct query) stops being sufficient
  for spotting the kind of issues currently visible by eye on the Strategy Lab
  page (e.g. identifying which strategy is the problem). Suggested trigger:
  trade count high enough that ad-hoc querying becomes the bottleneck — to be
  judged at the time, not pre-committed to a specific number now.
* Automatic Reports — build only after the Dashboard exists and is in regular
  use; a report only has value once there's something worth seeing weekly that
  isn't visible by glancing at the comparison table.

**Still not building, per prior agreement (unchanged):**
* Event sourcing
* Grafana / BI tools
* Microservices for analytics
* Multi-page React dashboards
* Enterprise-style reporting

---

## Relationship to Decision #005

This addendum does not authorize a new discretionary strategy-research batch.
It only clarifies the scope of the engineering/documentation work referenced in
Decision #005's "Consequence" section. The Revisit Triggers and Criteria for a
Future YES in Decision #005 remain unchanged.

See `ROADMAP_RESEARCH_PLATFORM.md` for the ordered build sequence and trigger
conditions in full.
