# DECISION_LOG.md

Every major engineering or research decision gets recorded here with the evidence behind it. Entries are append-only — once logged, a decision isn't quietly edited; if it's later reversed, that's a new dated entry referencing the old one, not an edit to history.

---

## Decision #001 — Experiment 001 (EMA Trend, Cross-Market) — CLOSED, FAIL

**Date:** 2026-06-27

**Decision:** EMA(20/50) crossover, daily bars, across BTC/USD, ETH/USD, EUR/USD, XAU/USD — **closed as a clean FAIL** against the pre-committed criteria in `EXPERIMENTS.md` Experiment 001. The family is **discarded as tested**, not patched or re-run.

**Evidence:**

| Market | Expectancy | Max DD | OOS Trades | Bootstrap 95% CI |
|---|---|---|---|---|
| BTC/USD | +4.91%/trade | −49.93% | 21 | [−0.0591, +0.1775] |
| ETH/USD | +3.19%/trade | −34.20% | 14 | [−0.0708, +0.1426] |
| EUR/USD | +0.18%/trade | −4.56% | 12 | [−0.0108, +0.0215] |
| XAU/USD | n/a | n/a | 2 | n/a (insufficient data) |

Criterion results: C1 (expectancy ≥2 markets) PASS · C2 (no market worse than −5%) PASS · C3 (max DD <25% all markets) **FAIL** (BTC, ETH both breach) · C4 (CI lower bound >0 in ≥2 markets) **FAIL** (0/4 markets) · C5 (same markets jointly satisfy C1+C4) **FAIL** (0 markets qualify).

**Why it failed — final, correct interpretation:**

Two independent, structural failure modes, not a near-miss:

1. **Drawdown.** An EMA crossover with no stop-loss rides out full corrections before the signal flips. BTC and ETH both breached the 25% drawdown ceiling by a wide margin (−49.93%, −34.20%). This is intrinsic to the strategy concept on these assets, not a parameter artifact.
2. **Statistical insignificance.** Every market's bootstrap CI crossed zero. Root cause: EMA(20/50) on daily bars generates a signal roughly every 4–8 weeks, producing only 12–21 OOS trades against a 100-trade floor. The sample was too small to distinguish the observed expectancy from noise at 95% confidence.

**Important distinction (recorded deliberately):** this result is evidence that *this configuration is not testable under the current validation constraints* — it is **not** evidence that EMA-style trend-following has no edge in general. Those are different claims, and only the first one is supported by this run.

**Methodological note — sequence bias (the more important lesson from this experiment):**

After the FAIL, the immediate next instinct was to ask "what EMA parameters would pass the trade-count requirement" — i.e., shorten the EMA periods and move to a higher timeframe (e.g. EMA 12/26 on 1H) specifically because that combination would generate enough trades to clear the bar that just rejected EMA(20/50)/daily.

This was identified and rejected as **outcome-driven parameter selection**, even though it could be relabeled as "a new hypothesis" or "a frequency-regime test." The label doesn't change the mechanism: parameters chosen *in direct response to* a failure, for the purpose of fixing that specific failure, contaminate the experiment with hindsight bias — the same trap the "no tuning after seeing results" rule exists to prevent, just one level of abstraction up (timeframe/family selection instead of within-strategy parameter tuning).

**Rule adopted going forward:** any future EMA-frequency-regime comparison (daily vs. 4H vs. 1H, as genuinely separate pre-committed hypotheses) must be specified and locked *before* any run in that comparison set produces a result — never proposed as a reaction to a specific failure. The two allowed moves after a FAIL are:
- **(A)** Run a pre-committed regime comparison that was specified in full before Experiment 001 ran (not the case here — no such comparison was pre-specified), or
- **(B)** Move to a structurally different hypothesis family entirely (breakout, mean reversion, volatility regime, exposure-timing), chosen on its own merits, not as a fix for EMA's failure.

**Outcome:** Experiment 001 is closed. EMA(20/50)/daily is discarded as tested. No EMA variant follows immediately as a reaction to this result. Next experiment selects a new family under rule (B) above.

---

---

## Decision #002 — Experiment 002 (Volatility-Regime-Filtered Breakout) — CLOSED, FAIL

**Date:** 2026-06-27

**Decision:** Volatility-regime-filtered breakout (Low-Vol regime entry + 20-day Donchian breakout, exit on High-Vol transition or 14-day stop), across BTC/USD, ETH/USD, EUR/USD, XAU/USD — **closed as a clean FAIL** against the pre-committed criteria in `EXPERIMENTS.md` Experiment 002 (identical thresholds to Experiment 001, deliberately not adjusted). The family is **discarded as tested**.

**Evidence:**

| Market | Expectancy | Max DD | OOS Trades | Bootstrap 95% CI | Flags |
|---|---|---|---|---|---|
| BTC/USD | −0.09%/trade | −53.03% | 30 | [−0.0435, +0.0470] | LOW-N |
| ETH/USD | +3.36%/trade | −41.20% | 14 | [−0.0502, +0.1110] | LOW-N |
| EUR/USD | −0.27%/trade | −5.67% | 14 | [−0.0098, +0.0036] | LOW-N, pending spread verification |
| XAU/USD | +6.01%/trade | 0.00% | 6 | [+0.0385, +0.0856] | SEVERE LOW-N, pending spread verification |

Criterion results: C1 (expectancy ≥2 markets) PASS (ETH, XAU) · C2 (no market worse than −5%) PASS · C3 (max DD <25% all markets) **FAIL** (BTC, ETH both breach) · C4 (CI lower bound >0 in ≥2 markets) **FAIL** (only XAU, 1/4) · C5 (same markets jointly pass C1+C4) **FAIL** (only XAU jointly qualifies, 1/4).

**Why it failed:**

1. **Drawdown.** BTC (−53.03%) and ETH (−41.20%) both breached the 25% ceiling by a wide margin. The exit logic didn't protect against this in practice: 28/30 BTC trades and 12/14 ETH trades exited via the 14-day time stop rather than the High-Vol regime trigger. The regime filter screened entries correctly but, once in a trade, the 14-day stop was poorly matched to the actual risk — too short to ride out volatility, too long to escape an adverse move.
2. **Statistical insignificance.** BTC and ETH CIs straddle zero. The strategy is structurally low-frequency by design — it requires the joint condition of Low-Vol regime AND a Donchian breakout, which is rare — producing only 14–30 OOS trades against the 100-trade floor, the same structural sample-size problem as Experiment 001, here for a different underlying reason (a rare joint condition rather than a rare crossover event).

**XAU/USD — flagged explicitly as unreliable, not as a near-pass:** all 6 OOS trades were long and profitable with zero drawdown, but this coincides with gold's ~40% bull run over the OOS window. A 6-trade sample with no losing trade during a one-directional bull market is not evidence of edge — it's a sample too small to contain a counterexample. The positive CI lower bound here is a survivorship-of-luck artifact, not a signal. This result also still carries the pending-spread-verification caveat independently.

**EUR/USD:** negative expectancy, CI entirely below zero. All 14 OOS trades hit the time stop — the High-Vol exit never triggered once in this market's OOS window, meaning the regime filter provided no early-exit benefit here at all.

**Causality ambiguity (as specified in advance — Experiment 002 Section 1):** this result does not distinguish between four live possibilities: (a) the breakout signal has no edge regardless of regime context, (b) the regime filter correctly identifies low-vol windows but breakout-within-them has no edge, (c) both components are neutral in combination, or (d) genuine edge exists but the joint-condition sample size (structurally rare by construction) is too small to detect at 95% confidence. Possibility (d) is taken seriously given the structural rarity of the joint condition, but this experiment cannot adjudicate between these four — that ambiguity was accepted in the experiment design rather than resolved with a baseline comparison.

**Outcome:** Experiment 002 is closed. This specific hybrid construction (Low-Vol-filtered Donchian breakout, these parameters) is discarded as tested. No variant of this construction follows immediately as a reaction to this result — per the Decision #001 sequence-bias rule, the next family is chosen on its own merits.

**Batch progress:** 2 of ~5 planned families now closed (both FAIL). Per `PROJECT_STATUS.md`, the batch continues toward its ~5-family target, reassessed no later than C-13's evaluation conclusion (~2026-09-24).

---

## Decision #003 — Power Analysis: Sample Size Requirements Were Underestimated

**Date:** 2026-06-27

**Decision:** the 100-trade minimum sample size used in Experiments 001–003 is **underpowered by roughly 5–10x** for the effect sizes worth caring about. This is a standing methodological finding, applying retroactively to how 001–003's verdicts are interpreted and prospectively to how Experiment 004 onward should be read — it is not itself a strategy result.

**Derivation (effect-size based, not back-fit to observed trade counts):**

To detect a minimum meaningful edge of +1%/trade (net of costs) at 95% confidence, given observed per-trade return dispersion of roughly σ ≈ 5–10% (crypto) to σ ≈ 1–5% (forex/gold) across Experiments 001–003:

N ≈ (σ · z / μ)², with z = 1.96 (95% CI), μ = 1% target edge

Mid-range inputs (σ = 7%, μ = 1%) give N ≈ (7 × 1.96 / 1)² ≈ 188.

**Conclusion: roughly 150–250 trades per market are needed to confirm a ~1%/trade edge at 95% confidence** — not the 100-trade floor used so far. Experiments 001–003 produced 6–36 OOS trades per market, an order of magnitude short of this.

**Why this is being logged now and not earlier:** this calculation was deliberately not done by reverse-engineering a number that would flatter or excuse the 001–003 results (e.g. picking "30–50 trades" because that's roughly what those experiments produced) — that move was explicitly identified and rejected during Experiment 004's family-selection discussion as invalid post-hoc calibration. This figure was derived independently, from effect-size and variance reasoning, and it happens to confirm the *original* 100-trade bar was too lenient, not too strict — the opposite of what a result-flattering adjustment would have produced.

**Correction to how Experiments 001–003 should be read, effective immediately:**

All three verdicts (FAIL, FAIL, FAIL) stand as logged — nothing about Decisions #001 or #002 is being reversed or edited. But going forward, **PASS/FAIL under the current 100-trade framework should be understood as an exploratory signal, not confirmatory statistical proof.** None of the three experiments run so far had sufficient power to confirm or rule out a ~1%/trade edge with real statistical confidence — they could distinguish "no signal at all / strongly negative" (which 001 and 002 essentially showed) from "promising but underpowered" (which 003's all-positive-expectancy, near-miss-CI result more closely resembles), but none could deliver a confirmatory PASS in the rigorous sense the original framework implied.

**Going forward (adopted for Experiment 004 onward):**

- **Mode: Exploratory, not confirmatory**, until/unless a deliberate decision is made to scale OOS windows or trading frequency to reach the 150–250 trade range for a specific promising candidate.
- The existing 100-trade / 95% CI thresholds in `EXPERIMENTS.md` remain unchanged for now — this is a labeling/interpretation correction, not a threshold change. Changing thresholds mid-batch would re-introduce exactly the kind of result-adjacent recalibration this finding was designed to avoid.
- A PASS under the current framework should be read as "promising enough to warrant a properly-powered follow-up test," not as "edge confirmed."
- This interpretation applies retroactively to how 001–003 are described in any future summary, and prospectively to 004 and beyond.

---

*Next entry: Decision #004, once Experiment 004's spec is locked and run.*

---

## Decision #004 — Experiment 004 (RSI Mean Reversion, Trend-Context Filter) — CLOSED, FAIL (structural — spec defect, not a strategy result)

**Date:** 2026-06-27

**Decision:** the RSI(14) mean-reversion strategy as locked in `EXPERIMENTS.md` Experiment 004 — closed as a **definitive FAIL**, but for a fundamentally different reason than Experiments 001–003. This is a **structural specification defect**, not exploratory evidence about mean reversion as a strategy family.

**Result:** zero trades generated across all four markets (BTC/USD, ETH/USD, EUR/USD, XAU/USD). Pre-simulation analysis confirmed this is not a code error: the entry condition (RSI(14) ≤ 30 AND close > SMA(20) for longs; mirrored for shorts) is **mechanically impossible** on daily data. Across thousands of bars in all four markets, the maximum observed value of (close − SMA20) on any day where RSI(14) ≤ 30 was negative — i.e., price was never once above its own 20-day average while RSI was simultaneously oversold, in any market, ever.

**Root cause:** RSI ≤ 30 requires sustained net selling pressure over the RSI lookback window. That same sustained selling is mechanically what drags price below its own medium-term moving average. The two stated conditions are not independent — they describe the same underlying price action from two angles, and as specified, they point in opposite directions. This is not a narrow edge case or a rare-but-possible state; it is a logical contradiction in the spec.

**Where this defect was introduced — owned plainly:** the "corrected" SMA direction was specified in this conversation, after pushback on an earlier draft (which had the filter pointed the other way). That pushback correctly identified a *reasoning* inconsistency — the earlier draft's stated rationale ("avoid catching a falling knife") didn't match its own written rule. But the proposed fix was not checked for mechanical feasibility before being locked, and it turned out to require a state that cannot occur. **This was an error introduced during spec review, not a flaw in the original strategy concept.**

**What remains genuinely untested:** the "inverted" version — RSI(14) ≤ 30 AND close BELOW SMA(20) (mirrored for shorts) — is mechanically coherent and would have generated hundreds of signals across all four markets (BTC: 169 RSI≤30 days, ETH: 160, EUR/USD: 95, XAU/USD: 52, all co-occurring with price below SMA as expected). This is a different hypothesis than what was intended: it's a counter-trend bet that an *existing, established* downtrend is overextended and due to revert — not "buying a dip within an intact uptrend." Both are legitimate, distinct mean-reversion hypotheses; only the second is implementable as a trend-filtered design in the direction originally intended.

**Outcome:** Experiment 004, as specified, is closed as FAIL — not INCONCLUSIVE, since a logical impossibility is a decisive result, not an underpowered one. No exploratory signal can be extracted from zero observations, so the Decision #003 exploratory-mode label does not soften this verdict; it simply doesn't apply to a result with no data behind it at all.

**This is not evidence against mean-reversion as a family.** The actual hypothesis ("oversold conditions within an intact uptrend tend to revert upward") was never tested — it cannot be tested in the form specified, because the trigger condition cannot occur. A genuine test of that idea would need a different mechanism for defining "intact uptrend" that doesn't structurally contradict the RSI oversold condition (e.g., a longer-period trend filter that responds more slowly than RSI(14)/SMA(20), or a different definition of trend context entirely) — this would be a new, separate experiment design, not a re-run of this one.

**Process lesson (the actually important takeaway):** before locking any future spec with multiple co-occurring conditions, run a quick feasibility/co-occurrence check — does the combination of conditions ever actually occur in the data — before writing the full experiment. This catch happened because Claude Code ran that check proactively; it should be a standard step before any experiment is marked LOCKED going forward, not an afterthought caught during execution.

**Batch progress:** 3 of ~5 planned families closed with usable results (001 FAIL, 002 FAIL, 003 FAIL-but-promising-exploratory). Experiment 004 is closed but did not produce a usable test of its intended hypothesis — mean reversion (the family) remains genuinely untested pending a corrected design, separate from this entry.

---

*Next entry: Decision #005.*

---

## Decision #005 — Implementation Audit of Experiments 001–004: All Results Confirmed Correct

**Date:** 2026-06-27

**Decision:** an independent implementation audit was run against all four experiment scripts, checking for coding bugs (lookahead bias, off-by-one errors, incorrect indicator math, cost-model errors, overlapping positions) that could have produced a misleading FAIL. **All four results are confirmed correct.** No bugs found. No verdict changes.

**Why this audit was run:** before treating `synthesis-experiments-001-004.md`'s conclusions as a sound basis for deciding what comes next, it was worth verifying the underlying results were genuinely computed correctly, not just well-reasoned about. This was an audit for correctness, explicitly not a search for parameter changes that would improve any result — the audit prompt stated upfront that confirming all four FAILs as correctly computed would be a successful outcome, not a disappointing one.

**Findings per experiment:**

- **Experiment 001 (EMA Trend):** EMA computation, crossover signal, OOS split, cost model, and bootstrap CI methodology all verified correct. 6 individual trades hand-spot-checked (BTC and EUR/USD) — exact match to 12 decimal places. **CONFIRMED CORRECT.**
- **Experiment 002 (Volatility-Regime Breakout):** realized volatility calculation, percentile ranking, Donchian channel (no lookahead), regime gating, exit logic, and non-overlap across all 78 BTC trades verified. 3 BTC trades spot-checked, no discrepancies. **CONFIRMED CORRECT.**
- **Experiment 003 (ATR Pullback):** ATR calculation, EMA(50), swing-high lookback (manually verified at one bar — exact match), entry/exit priority logic, and non-overlap across 102 BTC trades verified. 3 BTC trades spot-checked bar-by-bar between entry and exit — exit triggered exactly as labeled, no earlier bar should have triggered. **CONFIRMED CORRECT.**
- **Experiment 004 (RSI Mean Reversion):** RSI (Wilder's smoothing), SMA, and entry conditions confirmed to match the locked spec exactly, including the directional correction made during spec review. The zero-signal finding was **independently re-derived with fresh code**, not assumed from the prior session — confirmed again across all four markets and full history: when RSI(14) ≤ 30, price is below SMA(20) in 100% of cases in every market (max observed deviation: −$12 to −$19 depending on market); the mirrored short condition shows the same exclusivity in the opposite direction. **CONFIRMED CORRECT — zero trades is the expected, correct output of this spec, not a bug.**

**Overall conclusion:** the four FAIL verdicts logged in Decisions #001, #002, and #004 (and the near-miss FAIL in the entry that will become Decision for Experiment 003, pending its own dedicated log entry if not already filed) accurately reflect genuine strategy performance or genuine structural impossibility — not implementation defects. `synthesis-experiments-001-004.md`'s conclusions can be treated as resting on verified data, not on results that might later turn out to be coding artifacts.

**What this does and does not mean:** this audit increases confidence that the batch's FAILs are real. It does not change any verdict, and it does not, on its own, point toward what Experiment 005 (or any next step) should be — per the standing sequence-bias rule (Decisions #001–#002), the next move should still be chosen deliberately from the three paths laid out in the synthesis document, not inferred from "the audit came back clean, so now what."

---

*Next entry: Decision #006, once a path forward (A/B/C from the synthesis document) is chosen.*

---

## Decision #006 — Experiment 005 (ATR Pullback, Extended-History Re-Test) — UNRESOLVED, but structurally decisive

**Date:** 2026-06-27

**Decision:** the confirmatory re-test of Experiment 003, using maximum available historical data per market (8.6 to 25.8 years depending on market), **could not reach the 150-trade confirmatory floor in any market.** The verdict is formally UNRESOLVED — but the reason why is itself a hard, decisive structural finding, not an open question.

**Evidence — trade count, before vs. after extending history:**

| Market | History used | Exp 003 OOS trades | Exp 005 OOS trades | Reached 150? |
|---|---|---|---|---|
| BTC/USD | 11.8 yrs (data ceiling) | 26 | 26 | No |
| ETH/USD | 8.6 yrs (data ceiling) | 14 | 21 | No |
| EUR/USD | 22.6 yrs | 12 | 26 | No |
| XAU/USD | 25.8 yrs | 2 | 76 | No |

**Structural conclusion (decisive, not exploratory):** this strategy configuration (ATR pullback, daily bars, EMA(50) filter) generates only 4–10 trades per year per market. Reaching 150 trades would require 15–38 years of OOS data, which doesn't exist for any of these four markets (EUR/USD's full 22.6-year history, the longest available, produced only 26 OOS trades). **No amount of additional daily-bar history will resolve this — the trade frequency itself is the binding constraint, not data availability.** This specific question (does this exact construction have a confirmable edge on daily bars) is now closed: it cannot be answered with more data of the same kind. Any future attempt to confirm this construction would require either a higher-frequency timeframe (a different experiment, not a re-test) or accepting it will remain exploratory-only permanently.

**What the extended data resolved despite the formal UNRESOLVED verdict:**

- **EUR/USD is most likely a genuine zero-edge market for this strategy.** The in-sample estimate (77 trades, 15.8 years) landed at +0.07%/trade — nearly identical to the out-of-sample estimate. Two independently-sized samples converging on the same near-zero number, with the larger sample carrying more statistical weight, is close to a practical null result even without crossing the formal 150-trade confirmatory line.
- **XAU/USD's apparent edge is likely a bull-market artifact, not a persistent strategy edge.** The larger, more powerful in-sample estimate (179 trades, 18 years) showed +0.03%/trade — essentially flat. The smaller out-of-sample estimate showed +0.63%, but that window coincides with gold's 2024–2025 bull run. The larger sample disagreeing with the smaller, more recent one is the same shape of red flag as Experiment 002's earlier XAU survivorship-of-luck finding — this is now the second time XAU/USD has produced a misleadingly strong small-sample result in this batch. **XAU/USD results in this research program should be treated with structural suspicion going forward**, independent of which strategy is being tested.
- **BTC/USD and ETH/USD remain genuinely exploratory** — already near their data ceiling (11.8 and 8.6 years respectively, limited by when reliable price history begins), with results materially unchanged from Experiment 003 (BTC identical, ETH modestly more data but the same MaxDD failure persists on ETH).

**Most reproducible finding in the batch (carries forward):** the exit-type asymmetry first observed in Experiment 003 is now confirmed across a much larger combined sample, both in-sample and out-of-sample, in all four markets: trades that exit via the EMA(50) invalidation signal are consistently negative (−0.46% to −3.29%/trade); trades that exit via the fixed time stop are consistently positive (+2.29% to +14.08%/trade). This pattern held up under far more data than Experiment 003 alone provided, making it the single most reliable empirical finding across the entire 001–005 batch — more reliable than any individual strategy's PASS/FAIL verdict.

**Outcome:** Experiment 003's original signal is formally neither confirmed nor refuted on daily bars — this specific path is exhausted, not abandoned prematurely. EUR/USD and XAU/USD are de facto resolved in practice (flat, and likely-artifact-driven, respectively) even though neither formally crossed the confirmatory threshold. The exit-asymmetry finding is the most valuable transferable result from this entire experiment.

**Batch status:** the original family-survey (~5 families) plus this confirmatory follow-up is now complete as a body of work. Per `synthesis-experiments-001-004.md`'s three paths, Path A has now been executed to its natural conclusion — it resolved as far as it can on daily bars. The next decision is no longer "test Experiment 003 more" (that path is closed) — it is a fresh choice among: testing the exit-asymmetry finding as its own deliberately new, pre-committed experiment; moving to Path B (mean reversion, properly specified) or Path C (step back to C-13 monitoring); or reassessing the whole batch against the original ~5-family target, now effectively met (5 family-level experiments plus 1 confirmatory follow-up, total 6 entries logged).

---

*Next entry: Decision #007.*

---

## Decision #007 — Experiment 006 (Exit Mechanism Isolation Test) — RESOLVED: exit-asymmetry finding NOT confirmed as structural

**Date:** 2026-06-27

**Decision:** the exit-asymmetry pattern observed in Experiments 001, 003, and 005 (time-stop exits outperforming EMA-signal exits) is **not a genuine, entry-independent structural effect.** Under a neutral, information-free entry (long-only, fixed 5-day schedule), both exit mechanisms produced statistically indistinguishable results in all four markets. This question is now closed, with a clean, well-powered result — not left exploratory.

**Evidence:**

| Market | OOS n | Arm A (EMA exit) | Arm B (time-stop) | B−A diff | CI on diff |
|---|---|---|---|---|---|
| BTC/USD | 258 | +1.44%/trade | +1.69%/trade | +0.25% | [−0.74%, +1.25%] — crosses zero |
| ETH/USD | 189 | +0.32%/trade | +0.27%/trade | −0.06% | [−1.72%, +1.89%] — crosses zero |
| EUR/USD | 351 | +0.08%/trade | +0.06%/trade | −0.03% | [−0.18%, +0.13%] — crosses zero |
| XAU/USD | 389 | +0.98%/trade | +1.05%/trade | +0.06% | [−0.25%, +0.40%] — crosses zero |

All four markets exceeded the 150-trade confirmatory floor from Decision #003 (189–389 OOS trades each) — this is a genuinely well-powered, confirmatory result, not another exploratory one. Zero markets show a statistically meaningful difference between the two exit arms. Direction is inconsistent (B ahead in BTC/XAU, A ahead in ETH/EUR), and the median gap (+0.02%/trade) is economically negligible.

**The actual mechanism, now understood:** the original asymmetry in Experiment 003 was an artifact of entry-conditioning, not a property of the exits themselves. The ATR pullback entry required price above EMA(50) at entry (a regime filter). When the EMA exit later fired on those trades, it was by construction flagging cases where that entry-time regime assumption had just broken down — i.e., the EMA exit wasn't adding independent negative information, it was labeling trades already in the bad tail of the distribution, for reasons set at entry. Once entry no longer encodes any regime assumption (this experiment's random schedule), both exits simply sample the same underlying return distribution with no selection effect, and perform identically. This is a complete, mechanistic explanation — confirmed empirically by the fact that removing the entry-side regime filter made the asymmetry vanish entirely.

**Secondary finding — IS/OOS reversal, reported but not pursued:** in-sample data (BTC, ETH) showed EMA-exit *outperforming* time-stop, the opposite direction from Experiments 003/005's pattern — likely reflecting the 2014–2022 bear-market characteristics of that specific IS window (where cutting losses on a trend break would help). This reversed in OOS and is not statistically confirmed either direction. Noted as an interesting artifact of that specific historical period, not a new lead to chase.

**XAU/USD — third consecutive misleading-looking result, now a pattern worth treating as a standing caution:** both exit arms showed confirmed positive expectancy for XAU/USD specifically, but the gains are concentrated in the 2024–2025 gold bull run (2025 alone: Arm A +4.96%, Arm B +3.30%), not evenly distributed across history. This is the third time in this batch (after Experiments 002 and 005) that XAU/USD has produced a result that looks strong in aggregate but is driven by a specific bull-market window rather than a persistent effect. **Going forward, any positive XAU/USD result in this research program should be treated as likely period-specific until proven otherwise across multiple distinct market regimes — this is no longer a one-off caveat but an established pattern for this asset in this research context.**

**Outcome:** the exit-asymmetry question, open since Experiment 003, is now resolved. It does not generalize beyond entries that pre-select for a specific trend regime. No further experiments should be designed around "time-stop exits are structurally better" as a standalone premise — that premise is false. If exit-timing is revisited in the future, it should be studied as an interaction with specific entry-regime conditions, not as an independent, freestanding effect.

**Reproducibility verified:** the experiment script was re-run independently (seed=42, fixed) and produced byte-for-byte identical output to the original run. No hidden randomness or environment-dependence in the result.

**Batch status:** with this result, Experiments 001–006 collectively show **zero confirmed trading edges** across six independently audited, rigorously designed tests — three direct strategy tests (FAIL), one structurally voided test, one inconclusive-by-construction confirmatory re-test, and one isolation test that closed out the most promising remaining lead as non-structural. This is a complete, clean null result across the batch as a whole, consistent with — and now further reinforcing — the original 58-candidate research's core finding that near-zero hit rate is the expected outcome, with C-13 remaining the singular exception found across all research conducted to date.

---

*Next entry: Decision #008.*
