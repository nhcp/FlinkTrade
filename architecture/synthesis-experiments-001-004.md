# Synthesis — Experiments 001–004

*2026-06-27*

## What was actually tested

| # | Family | Mechanism | Verdict | Usable data? |
|---|---|---|---|---|
| 001 | EMA Trend | Trend-following lag (20/50 crossover) | FAIL | Yes |
| 002 | Volatility-Regime Breakout | Low-vol filter + Donchian breakout | FAIL | Yes |
| 003 | ATR Pullback | Volatility-relative dip-buy + EMA regime exit | FAIL (closest to passing) | Yes |
| 004 | RSI Mean Reversion | Oversold/overbought + trend filter | FAIL (structural — zero trades, untested) | No |

So there are really only **3 informative data points** (001, 002, 003) plus one void result (004) that tells you about spec-design risk, not about markets.

---

## Pattern 1 — Every directional strategy that generated any trades showed *some* positive expectancy somewhere

001: BTC +4.91%, ETH +3.19%, EUR/USD +0.18% (3 of 4 positive)
002: ETH +3.36%, XAU +6.01% (2 of 4 positive)
003: **all 4 markets positive** — BTC +2.50%, ETH +0.43%, EUR/USD +0.39%, XAU +1.57%

**This is moving in a consistent direction across experiments, not bouncing randomly.** 001 → 002 → 003 shows an increasing fraction of markets with positive expectancy (75% → 50% → 100%). That's worth noticing, but also worth not over-reading: three data points is not a trend, and 003 passing C1 for the first time may simply reflect that ATR-relative pullback entries are a structurally sounder mechanism than crossovers or rare joint conditions — not that you're "getting closer" to something via iteration. No parameter was carried forward between 001→002→003 (each was a genuinely separate family), so there's no mechanism by which they should be converging. Treat this as three independent partial successes on the expectancy dimension, not a trajectory.

## Pattern 2 — Every single experiment failed on statistical significance (C4), and now you know why: structurally insufficient power

001, 002, 003 all failed C4 (CI lower bound > 0 in ≥2 markets) — and Decision #003's power analysis explains why this was close to inevitable: the framework needs 150–250 trades to confirm a 1%/trade edge at 95% confidence, and these strategies produced 6–36 OOS trades. **This is the single most important finding across the whole batch.** It means: none of these three results have been given a fair chance to prove themselves under a properly-powered test. The FAILs are real (the pre-committed bar wasn't cleared), but "FAIL" here has consistently meant "insufficient evidence," not "demonstrated absence of edge" — except where drawdown or negative expectancy made the case clearly (more below).

## Pattern 3 — Drawdown failures cluster specifically in BTC and ETH, every time a strategy held positions through adverse moves

001: BTC −49.93%, ETH −34.20% (no stop-loss at all)
002: BTC −53.03%, ETH −41.20% (stop existed but was regime-based, didn't fire fast enough)
003: ETH −34.39% only (BTC's drawdown dropped to −16.96% once an ATR-based stop was added)

**This is a real, structural, repeatable finding: crypto's volatility punishes any strategy without a tight, price-distance-based stop.** 003's improvement on BTC's drawdown specifically (from ~50% down to ~17%) when an ATR-based stop was introduced is the clearest piece of engineering evidence in the whole batch — not a coincidence, a direct mechanical consequence of adding real risk control. ETH still breached even with the ATR stop in 003, suggesting ETH specifically needs either a tighter stop or is simply a noisier instrument than BTC at this position-sizing logic.

## Pattern 4 — Time-stop exits were systematically more profitable than signal-based exits in Experiment 003 — a real, unexploited finding

003's exit diagnostic showed something striking and consistent across all 4 markets: trades that exited via the 14-day time stop were profitable in every market; trades that exited via the EMA-invalidation signal were unprofitable in every market. Claude Code correctly didn't act on this mid-experiment (would have been in-run optimization) — but this is now a legitimate, pre-existing empirical finding that could inform a *future*, separately-designed experiment: e.g., "does removing the early EMA-exit and holding purely to a time/price stop improve the ATR-pullback construction?" That would be a clean follow-up, justified by 003's own diagnostic data, not invented after the fact to fix a failure.

## Pattern 5 — XAU/USD passes individual criteria suspiciously often, and every time, for a different reason that turns out to be an artifact

002: XAU "passed" via 6 trades during a 40% bull run (survivorship-of-luck, explicitly flagged)
003: XAU jointly passed C1+C4 — but flagged as the only market with both a verified-trade-count edge AND unverified spread costs

**XAU/USD's apparent strength across this batch should be treated with real suspicion, not promotion-readiness.** Two different mechanisms produced "good-looking" XAU results in two different experiments, and both times a closer look revealed the result was less trustworthy than it first appeared (lucky sample in 002; unverified costs plus the smallest moves-relative-to-spread of any asset in 003). Before XAU/USD is taken seriously in any future result, the OANDA spread placeholder needs to be replaced with a real number — this is the one piece of unfinished homework that's now touched two separate results.

## Pattern 6 — The actual biggest risk in this batch wasn't market behavior, it was process

Decision #001 caught sequence bias (picking next parameters based on the last failure). Decision #003 caught a too-lenient sample-size bar. Decision #004 caught a logically impossible spec that got locked without a feasibility check. **None of these were caused by the markets — they were all caught by deliberately slowing down and checking reasoning before running code.** That's arguably the most valuable output of this entire batch: a working discipline that's now caught three distinct categories of methodological error before they corrupted a result.

---

## What this batch actually tells you, honestly

1. **No family has been confirmed to have edge.** Every PASS-shaped result so far has either failed outright or carried a caveat serious enough to disqualify it as confirmatory (low-N, survivorship-of-luck, unverified costs).
2. **Experiment 003 (ATR pullback) is the most promising lead in the batch**, not because it passed (it didn't), but because it's the only one where the *failure mode* (insufficient power, not negative or unstable results) is the kind that a properly-powered re-test could resolve, rather than a fundamental flaw in the strategy's economics.
3. **You have a real, usable improvement already discovered**: ATR-based stops measurably reduced BTC's drawdown by roughly 3x (003 vs. 001/002). This is worth carrying forward into any future crypto-market strategy design as a default, not just for this family.
4. **The sample-size problem is the actual bottleneck for this batch's research questions**, more than which strategy family is being tested. Three structurally different strategies all hit the same statistical wall.

## Decision point — three honest paths from here, not one default

**Path A — Properly-power-test the one promising lead.** Take Experiment 003's construction (or a close variant informed by Pattern 4's exit-timing finding) and run it over a longer OOS history or higher-frequency variant specifically designed to reach 150–250 trades, with the goal of getting a real confirmatory answer instead of another exploratory one. This directly answers "is there real edge here" rather than collecting another exploratory data point.

**Path B — Continue the original ~5-family taxonomy survey** by fixing Experiment 004's mean-reversion design properly (a feasible trend-filter, checked for co-occurrence before locking) and running a genuine 5th data point, accepting that it will likely also be exploratory-only given the same sample-size ceiling.

**Path C — Stop the family-survey approach entirely** and reallocate effort toward C-13 monitoring plus addressing the actual constraint (sample size) head-on — e.g., deciding whether to extend OOS windows, move to a higher-frequency variant of the most promising construction, or accept that this validation framework is best suited to confirming already-strong candidates rather than discovering new ones from scratch.

This is a real decision, not a formality — worth picking deliberately rather than defaulting to "just run #5 because that was the original plan."
