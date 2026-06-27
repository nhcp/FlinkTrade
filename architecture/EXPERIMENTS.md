# EXPERIMENTS.md

## Experiment 001 — EMA Trend, Cross-Market Validation

**Status:** LOCKED — READY TO RUN
**Date locked:** 2026-06-27
**Environment:** `rule-lab` (isolated, no shared state with C-13 or FlinkTrade production)

---

### 1. Hypothesis

> Trend-following using EMA crossover has a real, exploitable edge after realistic transaction costs, on at least some liquid markets.

This is one hypothesis, not a parameter sweep. EMA(20/50) vs EMA(21/50) is NOT a separate hypothesis — it's tuning, and tuning is explicitly out of scope for this run (see Section 4).

### 2. Markets (locked at 4 — see note below)

| Market | Asset class |
|---|---|
| BTC/USD | Crypto |
| ETH/USD | Crypto |
| EUR/USD | Forex |
| XAU/USD (Gold) | Metal |

**Note on scope:** this was widened from an earlier "2-3 markets" lock to 4. This is the last adjustment to market count for this experiment. Any future proposal to add a 5th market, a second family in parallel, or new broker integration before this experiment concludes should be treated as scope drift, not new information, and rejected on that basis alone unless something material has actually changed (e.g., this experiment's result).

### 3. Fee / cost assumptions (LOCKED)

| Market | Assumption |
|---|---|
| BTC/USD | Real Kraken fee model from prior research |
| ETH/USD | Real Kraken fee model from prior research |
| EUR/USD | 0.8 pip spread (fixed conservative estimate — no live OANDA account yet) |
| XAU/USD | 25 cents spread (fixed conservative estimate — no live OANDA account yet) |

**Rule:** these numbers are written down before the backtest runs and are not adjusted afterward, even if results look marginal.

**Caveat on the EUR/USD and Gold estimates:** these are placeholder figures, not verified against OANDA's actual current published spreads. If EUR/USD or Gold individually PASS, treat that specific market's result as *promising, pending confirmation* — verify against real OANDA spreads before promoting that market to the next phase. A pass driven by BTC/ETH (real fee data) is on firmer ground than one driven only by EUR/USD or Gold.

### 4. Execution rules (no exceptions)

- Same strategy, same parameters, across all 4 markets — no per-market tuning.
- One run per market. No re-running to "see if it looks better."
- Full existing validation pipeline applies: real transaction costs, two-window OOS split, bootstrap confidence intervals — reuse the methodology already proven on the 58-candidate research, don't invent a new ad hoc check.

### 5. Pass/fail thresholds (LOCKED — final)

**Minimum sample size:** ≥ 100 trades per market, or a statistically equivalent sample if fewer.

**Pass condition** — strategy is VALID only if ALL of the following hold:
- Positive expectancy after fees in **≥ 2 of 4 markets**
- No market has worse than **-5% expectancy**
- Max drawdown in every market is **< 25%**
- Bootstrap 95% CI lower bound is **> 0 in at least 2 markets**

**Clarification — same markets required:** the ≥2 markets satisfying "positive expectancy" and the ≥2 markets satisfying "CI lower bound > 0" must be **the same two markets**, not any independent pair. A market only counts toward PASS if it clears both bars itself. (Example: if BTC and ETH have positive expectancy, but only ETH and EUR/USD clear the CI bar, only ETH satisfies both — that's 1 qualifying market, which is a FAIL, not a 2-and-2 pass.)

**Fail condition:**
- Negative expectancy in all markets → reject
- Or fewer than 2 markets satisfy both the expectancy and CI bar jointly → reject
- Or unstable/inconsistent CI sign → reject

### 6. Decision rule (applied once, after the run)

- ❌ **Fails everywhere** → discard the EMA trend family. Record in `DECISION_LOG.md` with evidence. Move to next family.
- ⚠️ **Works in 0-1 markets only** → treat as likely noise / market-specific artifact, not robust edge. Do not promote. Record and move on.
- ✅ **Works in 2+ markets per the thresholds above** → first real candidate. Only then does cross-market expansion, parameter robustness work, or further markets become justified.

### 7. What this experiment explicitly does NOT include

- No OANDA integration or live broker connection (cost estimates only, for backtest purposes)
- No broker-abstraction layer
- No second strategy family run in parallel
- No 8-market matrix
- No changes to C-13 or its frozen state

---

*This spec is fully locked. Run it once in `rule-lab`. The result — PASS, FAIL, or INCONCLUSIVE — goes into `DECISION_LOG.md` as the next dated decision, with the evidence attached. No re-running, no adjusting thresholds after seeing results.*

---

## Experiment 002 — Volatility-Regime-Filtered Breakout

**Status:** LOCKED — READY TO RUN
**Date locked:** 2026-06-27
**Environment:** `rule-lab` (isolated, no shared state with C-13 or FlinkTrade production)
**Selected independent of Experiment 001's outcome** — see `DECISION_LOG.md` Decision #001 for the sequence-bias rule this selection followed.

---

### 1. Hypothesis

> Whether low-volatility compression (a low realized-volatility regime) improves breakout efficiency after costs.

**Explicit interpretation rule (locked, not optional):** this experiment does NOT isolate causality between breakout mechanics and volatility regime. It tests the combined system as a single trading hypothesis. A FAIL here does not cleanly distinguish "breakouts don't work," "volatility regime adds no information," or "the interaction is neutral" — all three remain possible interpretations. This ambiguity is accepted upfront rather than resolved with a second baseline experiment at this stage.

This is a structurally different hypothesis from Experiment 001 (trend persistence) — it tests compression-to-expansion market structure, not a parameter variant of EMA trend.

### 2. Markets (same 4 as Experiment 001)

| Market | Asset class |
|---|---|
| BTC/USD | Crypto |
| ETH/USD | Crypto |
| EUR/USD | Forex |
| XAU/USD (Gold) | Metal |

### 3. Strategy definition (fully specified, no open parameters)

**Regime signal:**
- Realized volatility, 50-day rolling window, daily timeframe
- Converted to a rolling percentile
- Low vol: < 30th percentile · Normal: 30–70 · High vol: > 70th percentile
- Thresholds are fixed at definition time, not tuned afterward

**Entry rule:**
- Only when market is currently in the Low Volatility regime
- AND price breaks above or below the 20-day Donchian channel (20-day high/low)
- Long on upside breakout, short on downside breakout

**Exit rule:**
- Exit on regime transition to High Volatility, OR
- 14-day fixed time stop
- Whichever occurs first

**No-trade rule:** no positions are taken while in Normal or High Vol regimes. Volatility regime is used strictly as a filter/context, not as a standalone directional signal.

**Why N=20 and 14 days were chosen:** both are canonical, structurally-motivated values (standard Donchian baseline; a post-breakout expansion window roughly double the regime's own multi-week timescale) — not chosen by testing what would clear the trade-count bar. See conversation record for full reasoning.

### 4. Fee / cost assumptions (LOCKED — inherited unchanged from Experiment 001)

| Market | Assumption |
|---|---|
| BTC/USD | Real Kraken fee model from prior research |
| ETH/USD | Real Kraken fee model from prior research |
| EUR/USD | 0.8 pip spread (fixed conservative estimate — pending OANDA spread verification) |
| XAU/USD | 25 cents spread (fixed conservative estimate — pending OANDA spread verification) |

Same caveat as Experiment 001: if the final verdict depends on EUR/USD or Gold specifically, flag as pending spread verification rather than treating it as equivalent in confidence to a BTC/ETH-driven result.

### 5. Execution rules (no exceptions)

- Identical strategy logic across all 4 markets — no per-market tuning.
- One run per market. No re-running to "see if it looks better."
- Full existing validation pipeline applies: real transaction costs, two-window OOS split, bootstrap confidence intervals — same methodology reused from the 58-candidate research and Experiment 001.

### 6. Pass/fail thresholds (LOCKED — identical to Experiment 001, deliberately not adjusted)

**Minimum sample size:** ≥ 100 trades per market, or a statistically equivalent sample if fewer.

**Pass condition** — strategy is VALID only if ALL of the following hold:
- Positive expectancy after fees in **≥ 2 of 4 markets**
- No market has worse than **-5% expectancy**
- Max drawdown in every market is **< 25%**
- Bootstrap 95% CI lower bound is **> 0 in at least 2 markets**
- The ≥2 markets satisfying the expectancy bar and the ≥2 markets satisfying the CI bar must be **the same two markets** — a market only counts toward PASS if it clears both bars itself.

**Fail condition:**
- Negative expectancy in all markets → reject
- Or fewer than 2 markets satisfy both the expectancy and CI bar jointly → reject
- Or unstable/inconsistent CI sign → reject

**Note on why thresholds were not adjusted:** this strategy may naturally produce fewer or more clustered trades than Experiment 001 (it only trades during a subset of regime-days). That is a result to observe, not a reason to relax the bar in advance. Adjusting thresholds per-experiment would destroy cross-experiment comparability and reintroduce success-shaped evaluation — exactly what this methodology exists to prevent.

### 7. Decision rule (applied once, after the run)

- ❌ **Fails everywhere** → discard this hybrid construction. Record in `DECISION_LOG.md` with evidence and the interpretation caveat from Section 1.
- ⚠️ **Works in 0-1 markets only** → treat as likely noise / market-specific artifact, not robust edge. Do not promote. Record and move on.
- ✅ **Works in 2+ markets per the thresholds above** → first real candidate from this family. Only then does further investigation (e.g. isolating breakout vs. regime contribution) become justified.

### 8. What this experiment explicitly does NOT include

- No second/baseline experiment to isolate causality (deferred — see Section 1)
- No OANDA integration or live broker connection
- No new markets beyond the locked 4
- No parameter search on N=20 or the 14-day stop
- No changes to C-13 or its frozen state
- No threshold adjustments from Experiment 001

---

*This spec is fully locked. Run it once in `rule-lab`. The result — PASS, FAIL, or INCONCLUSIVE — goes into `DECISION_LOG.md` as the next dated decision, with the evidence attached. No re-running, no adjusting thresholds after seeing results.*

---

## Experiment 003 — ATR-Based Pullback Entry with EMA Regime Filter

**Status:** LOCKED — READY TO RUN
**Date locked:** 2026-06-27
**Environment:** `rule-lab` (isolated, no shared state with C-13 or FlinkTrade production)
**Family selected independent of Experiment 001/002 outcomes** — anchored in pre-existing research (58-candidate findings, bootstrap/OOS conclusions, three-AI convergence on exposure-management over directional prediction), not in EMA/breakout failure patterns. See `DECISION_LOG.md` Decision #001/#002 for the sequence-bias rule this followed.

**Naming note:** originally discussed as "dip-buying / averaging-in." The locked design is single-entry only, with no scale-in — it is more accurately described as an ATR-based pullback entry, not averaging-in. Named accordingly to avoid future confusion with true multi-level scale-in logic.

---

### 1. Hypothesis

> Volatility-relative price dislocations (ATR-defined pullbacks), filtered by a slower-moving trend-regime gate, contain exploitable mean-reversion edge — independent of directional prediction.

This is structurally distinct from C-13: this design is single-shot (no scale-in/add-on), where C-13 uses an asymmetric add-on mechanic. A PASS here would be a genuinely separate data point about the exposure-management direction, not a near-restatement of C-13's own result.

### 2. Markets (same 4 as Experiments 001/002)

| Market | Asset class |
|---|---|
| BTC/USD | Crypto |
| ETH/USD | Crypto |
| EUR/USD | Forex |
| XAU/USD (Gold) | Metal |

### 3. Strategy definition (fully specified, no open parameters)

**Entry rule:**
- Price pulls back ≥ 2 × ATR(14) from the most recent swing high
- Single entry only — no scale-in, no averaging, no rescue buying

**Exit rule (whichever triggers first — OR logic):**
- Price closes back below EMA(50) (trend-invalidation — used strictly as a context gate, not a signal generator)
- 14-day fixed time stop
- Stop-loss hit at 2.5 × ATR(14) from entry

### 4. Parameter selection caveat (required, honest record)

Parameter values (2× ATR entry depth, 2.5× ATR stop-loss, EMA(50) regime filter, 14-day time stop) were selected within conventional, literature-standard ranges. **Some choices were informed by observed failure modes in Experiments 001 and 002** (EMA crossover's drawdown problem, breakout's low-N problem) during the reasoning process used to narrow the range — e.g., "3× ATR was rejected partly because it would recreate EMA's drawdown profile." This introduces mild heuristic bias in the *justification* for the values.

**This does not invalidate the experiment.** No parameter optimization or outcome-based tuning was performed against Experiment 003's own data — the values were fixed before this experiment ran. The distinction: the reasoning path that arrived at these conventional values referenced prior failures; the values themselves were not curve-fit to any data from this experiment. This caveat travels with the result — if Experiment 003 PASSes, this should be noted as a minor confidence qualifier, not grounds for dismissal.

### 5. Fee / cost assumptions (LOCKED — inherited unchanged from Experiments 001/002)

| Market | Assumption |
|---|---|
| BTC/USD | Real Kraken fee model from prior research |
| ETH/USD | Real Kraken fee model from prior research |
| EUR/USD | 0.8 pip spread (fixed conservative estimate — pending OANDA spread verification) |
| XAU/USD | 25 cents spread (fixed conservative estimate — pending OANDA spread verification) |

### 6. Execution rules (no exceptions)

- Identical strategy logic across all 4 markets — no per-market tuning.
- One run per market. No re-running to "see if it looks better."
- Full existing validation pipeline applies: real transaction costs, two-window OOS split, bootstrap confidence intervals.

### 7. Pass/fail thresholds (LOCKED — identical to Experiments 001/002, deliberately not adjusted)

**Minimum sample size:** ≥ 100 trades per market, or a statistically equivalent sample if fewer.

**Pass condition** — strategy is VALID only if ALL of the following hold:
- Positive expectancy after fees in **≥ 2 of 4 markets**
- No market has worse than **-5% expectancy**
- Max drawdown in every market is **< 25%**
- Bootstrap 95% CI lower bound is **> 0 in at least 2 markets**
- The ≥2 markets satisfying the expectancy bar and the ≥2 markets satisfying the CI bar must be **the same two markets**.

**Fail condition:**
- Negative expectancy in all markets → reject
- Or fewer than 2 markets satisfy both the expectancy and CI bar jointly → reject
- Or unstable/inconsistent CI sign → reject

### 8. Decision rule (applied once, after the run)

- ❌ **Fails everywhere** → discard this construction. Record in `DECISION_LOG.md` with evidence, including the parameter-caveat note.
- ⚠️ **Works in 0-1 markets only** → treat as likely noise / market-specific artifact. Do not promote. Record and move on.
- ✅ **Works in 2+ markets per the thresholds above** → candidate. Note the parameter-selection caveat explicitly alongside any PASS. Given structural similarity to C-13's general direction (not its specific mechanism), treat as a second independent data point for the exposure-management thesis, not confirmation of C-13 itself.

### 9. What this experiment explicitly does NOT include

- No multi-level scale-in (single entry only, by design)
- No OANDA integration or live broker connection
- No new markets beyond the locked 4
- No further parameter re-litigation (caveat is logged instead of reopening design)
- No changes to C-13 or its frozen state
- No threshold adjustments from Experiments 001/002

---

*This spec is fully locked. Run it once in `rule-lab`. The result — PASS, FAIL, or INCONCLUSIVE — goes into `DECISION_LOG.md` as the next dated decision, with the evidence attached. No re-running, no adjusting thresholds after seeing results.*

---

## Experiment 004 — RSI Mean Reversion with Trend-Context Filter

**Status:** LOCKED — READY TO RUN
**Date locked:** 2026-06-27
**Environment:** `rule-lab` (isolated, no shared state with C-13 or FlinkTrade production)
**Family selected as the next untested slot in the pre-existing taxonomy** (trend / breakout / pullback / mean reversion) — not as a reaction to Experiments 001–003's results. See `DECISION_LOG.md` Decisions #001, #002, #003.

**Interpretation mode (required — see Decision #003):** results from this experiment are **exploratory, not confirmatory**. The current 100-trade / 95% CI framework is underpowered by roughly 5–10x for a ~1%/trade effect size (see Decision #003's power analysis). A PASS here should be read as "promising enough to warrant a properly-powered follow-up," not as "edge confirmed." Thresholds are left unchanged for cross-experiment comparability — this is a labeling correction, not a threshold change.

---

### 1. Hypothesis

> Markets exhibit exploitable short-horizon mean reversion after RSI extreme conditions, when conditioned on intact medium-term trend context, across major liquid asset classes.

Not testing: optimal RSI thresholds, optimal SMA length, optimal ATR multiple, or "best configuration." This is a single fixed specification, tested once.

### 2. Markets (same 4 as Experiments 001–003)

| Market | Asset class |
|---|---|
| BTC/USD | Crypto |
| ETH/USD | Crypto |
| EUR/USD | Forex |
| XAU/USD (Gold) | Metal |

**Why unchanged:** these 4 represent a minimal cross-asset spectrum (crypto high-vol/fat-tail, forex low-vol/efficient, gold macro-sensitive hybrid). Keeping markets constant across Experiments 001–004 preserves comparability — this experiment asks whether mean reversion is universal or asset-class dependent, which requires the same test set as before.

### 3. Timeframe: Daily (same as Experiments 001–003)

**Why:** RSI(14) on daily bars corresponds to ~2–3 weeks of market memory, matching classical swing-scale mean-reversion horizons in liquid markets. This tests swing-scale mean reversion, not intraday microstructure noise. Not chosen for trade-count reasons — kept constant for comparability with prior experiments.

### 4. Strategy definition (fully specified, no open parameters)

**Core indicator:** RSI(14)

**LONG entry:**
- RSI(14) ≤ 30 (oversold)
- AND price is **above** SMA(20) — i.e., buying a dip within an intact uptrend, not betting against an active downtrend. This is a deliberate correction from an earlier draft of this spec, which had the filter inverted (price below SMA would mean betting against the trend, closer to "falling knife with a permission slip" than avoiding one).

**SHORT entry:**
- RSI(14) ≥ 70 (overbought)
- AND price is **below** SMA(20) — mirror logic: selling a bounce within an intact downtrend.

**Exit rule (whichever triggers first — OR logic):**
- RSI(14) returns to 50 (mean reversion realized), OR
- 12 trading days maximum hold (time stop), OR
- Stop-loss hit at 2.5 × ATR(14) from entry

**No profit target.** Exits are signal-based (RSI reversion or time/risk stop), not fixed reward targets — mean reversion here is treated as asymmetric in time, not in price.

**Position logic:** single position per signal per market. No scaling, no averaging-in.

### 5. Fee / cost assumptions (LOCKED — inherited unchanged from Experiments 001–003)

| Market | Assumption |
|---|---|
| BTC/USD | Real Kraken fee model from prior research |
| ETH/USD | Real Kraken fee model from prior research |
| EUR/USD | 0.8 pip spread (fixed conservative estimate — pending OANDA spread verification) |
| XAU/USD | 25 cents spread (fixed conservative estimate — pending OANDA spread verification) |

### 6. Execution rules (no exceptions)

- Identical strategy logic across all 4 markets — no per-market tuning.
- One run per market. No re-running to "see if it looks better."
- Full existing validation pipeline applies: real transaction costs, two-window OOS split, bootstrap confidence intervals.

### 7. Pass/fail thresholds (LOCKED — identical to Experiments 001–003, unchanged per Decision #003)

**Minimum sample size:** ≥ 100 trades per market, or a statistically equivalent sample if fewer. (Note: Decision #003 establishes this bar itself is underpowered for confirmatory inference — retained here for cross-experiment comparability, not because it's been validated as sufficient.)

**Pass condition** — strategy is VALID only if ALL of the following hold:
- Positive expectancy after fees in **≥ 2 of 4 markets**
- No market has worse than **-5% expectancy**
- Max drawdown in every market is **< 25%**
- Bootstrap 95% CI lower bound is **> 0 in at least 2 markets**
- The ≥2 markets satisfying the expectancy bar and the ≥2 markets satisfying the CI bar must be **the same two markets**.

**Fail condition:**
- Negative expectancy in all markets → reject
- Or fewer than 2 markets satisfy both the expectancy and CI bar jointly → reject
- Or unstable/inconsistent CI sign → reject

**Both PASS and FAIL here are exploratory-mode results** per Decision #003 — neither outcome should be reported as statistically confirmatory.

### 8. Decision rule (applied once, after the run)

- ❌ **Fails everywhere** → discard. Record in `DECISION_LOG.md`, labeled exploratory per Decision #003.
- ⚠️ **Works in 0-1 markets only** → treat as likely noise. Do not promote. Record and move on.
- ✅ **Works in 2+ markets per the thresholds above** → exploratory candidate, not a confirmed edge. Flag for a properly-powered follow-up (150–250 trades per market) before any promotion consideration.

### 9. What this experiment explicitly does NOT include

- No averaging-in or scale-in (single position per signal)
- No profit-target optimization
- No OANDA integration or live broker connection
- No new markets or timeframe beyond what's locked
- No threshold changes from Experiments 001–003
- No changes to C-13 or its frozen state

### 10. After this experiment

Per the design intent behind selecting this as the 4th family: the next step after Experiment 004 should NOT default to a 5th individual strategy in isolation. It should be a synthesis pass across Experiments 001–004 as a complete first-order taxonomy (trend, breakout, pullback, mean reversion) — looking for patterns visible only at the set level, before deciding whether a 5th family, a properly-powered re-test of a promising candidate, or a return to C-13-monitoring is the right next move.

---

*This spec is fully locked. Run it once in `rule-lab`. The result — PASS, FAIL, or INCONCLUSIVE — goes into `DECISION_LOG.md` as the next dated decision, with the evidence attached, labeled exploratory per Decision #003. No re-running, no adjusting thresholds after seeing results.*

---

## Experiment 005 — ATR Pullback, Extended-History Confirmatory Re-Test

**Status:** LOCKED — READY TO RUN
**Date locked:** 2026-06-27
**Environment:** `rule-lab` (isolated, no shared state with C-13 or FlinkTrade production)
**Purpose:** a confirmatory re-test of Experiment 003, not a new strategy. Experiment 003 was the most promising result in the batch (positive expectancy in all 4 markets) but failed on statistical power (Decision #003: ~150–250 trades needed per market for 95% confidence on a ~1%/trade effect; Experiment 003 produced only 13–36). This experiment exists to find out whether that result holds up with enough data to actually confirm or rule it out — not to improve, tune, or redesign the strategy.

---

### 1. Hypothesis (unchanged from Experiment 003)

> Volatility-relative price dislocations (ATR-defined pullbacks), filtered by a slower-moving trend-regime gate, contain exploitable mean-reversion edge — independent of directional prediction.

This is the identical hypothesis. Experiment 005 changes only the amount of data observed, not the strategy being tested.

### 2. What is changing, and why (the only two differences from Experiment 003)

**Change 1 — Extended OOS history.** Pull the maximum available historical daily data for each of the 4 markets and extend the out-of-sample window backward in time, rather than using the same ~2.3–3.5 year OOS window as Experiment 003. Target: reach 150–250 OOS trades per market.

**Why extend history rather than change timeframe:** moving to a faster timeframe (e.g. 4H) to generate more signals would change the underlying economic hypothesis — ATR, EMA(50), and the 14-day hold period all carry different meaning relative to market structure at a different bar frequency. That would produce a new experiment, not a confirmatory re-test of this one. Extending the daily-bar OOS window backward keeps the same data-generating process under test, just observed for longer — the cleanest way to add statistical power without changing what's being asked.

**If full available history does not reach 150+ trades in any market:** report this as a finding in its own right (this strategy's natural trade frequency may be incompatible with reaching confirmatory power within available data history) rather than substituting a different timeframe to compensate.

**Change 2 — none.** Every other aspect of the strategy is identical to Experiment 003.

### 3. Strategy definition (unchanged from Experiment 003 — no parameter changes)

**Entry rule:**
- Price pulls back ≥ 2 × ATR(14) from the most recent swing high
- Single entry only — no scale-in, no averaging

**Exit rule (whichever triggers first — OR logic):**
- Price closes back below EMA(50)
- 14-day fixed time stop
- Stop-loss hit at 2.5 × ATR(14) from entry

**These parameters are NOT being re-derived or re-optimized for the longer window.** Using the same exact values as Experiment 003 is the entire point — this experiment isolates the effect of sample size alone. If parameters were also changed, a PASS or FAIL couldn't be attributed to either cause cleanly.

### 4. Markets (same 4 as Experiment 003)

| Market | Asset class |
|---|---|
| BTC/USD | Crypto |
| ETH/USD | Crypto |
| EUR/USD | Forex |
| XAU/USD (Gold) | Metal |

### 5. Fee / cost assumptions (LOCKED — inherited unchanged)

| Market | Assumption |
|---|---|
| BTC/USD | Real Kraken fee model from prior research |
| ETH/USD | Real Kraken fee model from prior research |
| EUR/USD | 0.8 pip spread (fixed conservative estimate — pending OANDA spread verification) |
| XAU/USD | 25 cents spread (fixed conservative estimate — pending OANDA spread verification) |

### 6. Execution rules

- Identical strategy logic across all 4 markets — no per-market tuning.
- One run per market. No re-running to "see if it looks better."
- Same validation methodology: two-window OOS split (now over the extended window), bootstrap confidence intervals.
- Use the maximum historical data actually available per market — do not artificially cap it once 150–250 trades is reached, but do not exceed data availability to chase a number either.

### 7. Pass/fail thresholds — THIS IS A CONFIRMATORY TEST, thresholds upgraded accordingly

Because this experiment is explicitly designed to reach the power level Decision #003 specified, its result should be read as **confirmatory, not exploratory** (unlike Experiments 001–004, which remain exploratory per Decision #003). The same structural pass conditions apply, now backed by adequate sample size:

**Minimum sample size:** ≥ 150 trades per market (the lower bound of the Decision #003 power-analysis range). If any market falls short of 150 trades even with maximum available history, that market's result is reported as still-exploratory, not confirmatory — do not lower this bar to fit available data.

**Pass condition** — unchanged structurally from Experiment 003:
- Positive expectancy after fees in **≥ 2 of 4 markets**
- No market has worse than **-5% expectancy**
- Max drawdown in every market is **< 25%**
- Bootstrap 95% CI lower bound is **> 0 in at least 2 markets**
- The ≥2 markets satisfying the expectancy bar and the ≥2 markets satisfying the CI bar must be **the same two markets**

**Fail condition:** same as before — negative expectancy everywhere, or fewer than 2 markets jointly satisfying both bars, or unstable CI sign.

### 8. Decision rule (applied once, after the run)

- ❌ **Fails, with adequate sample size reached** → this is now a real, confirmatory rejection of the ATR-pullback construction. Discard with confidence — do not re-test again.
- ⚠️ **Fails, but sample size still fell short of 150 in one or more markets** → remains exploratory for those markets specifically. Report honestly; do not claim confirmation either way for under-powered markets.
- ✅ **Passes with adequate sample size** → first genuinely confirmed candidate from this batch. Promotion consideration (toward Strategy Lab, S11+) becomes appropriate — still subject to the parameter-selection caveat carried from Experiment 003 (some parameter choices were informed by avoiding EMA's/breakout's failure modes, though not curve-fit to any data).

### 9. What this experiment explicitly does NOT include

- No timeframe change (daily bars only, as in Experiment 003)
- No parameter re-optimization for the longer window
- No new markets
- No new strategy family
- No changes to C-13 or its frozen state
- No threshold relaxation if available history falls short of 150 trades in any market

---

*This spec is fully locked. Run it once in `rule-lab`. The result — PASS, FAIL, or a mixed confirmatory/exploratory outcome — goes into `DECISION_LOG.md` as Decision #006. No re-running, no adjusting thresholds after seeing results.*

---

## Experiment 006 — Exit-Mechanism Isolation Test (Neutral Entry)

**Status:** LOCKED — READY TO RUN
**Date locked:** 2026-06-27
**Environment:** `rule-lab` (isolated, no shared state with C-13 or FlinkTrade production)
**Purpose:** isolate whether the exit-asymmetry finding from Experiments 003/005 (time-stop exits consistently outperform EMA-signal exits, across 3 entry mechanisms and 4 markets, IS and OOS) is a genuine, entry-independent structural effect — or whether it was always partly attributable to interaction with the entry logic used so far. This is the first experiment in the batch selected directly from observed evidence rather than from a pre-existing taxonomy slot, justified because the evidence (cross-experiment, cross-market reproducibility) is itself unusually strong — not because prior entries failed.

---

### 1. Hypothesis

> The previously observed exit-type asymmetry (time-stop exits outperforming EMA(50)-signal exits) is a structural effect of the exit mechanism itself, independent of which entry logic produced the position.

**Why this is not sequence bias, addressed directly:** Decisions #001/#002 established that picking a new family *because* a prior one failed is invalid reasoning. This experiment is different in kind: it isn't reacting to a FAIL by trying something else — it's directly testing a specific, reproducible pattern that appeared consistently across three independent, structurally different entry mechanisms (EMA trend, volatility-regime breakout, ATR pullback) and held up under both small and extended-history samples. That level of cross-experiment reproducibility is itself the justification, not an attempt to rescue a failing strategy.

### 2. Design: neutral entry, two exits compared head-to-head

**Entry (deliberately information-free):** enter a new position every 5th trading day, on a fixed schedule, regardless of any price, indicator, or market condition. N=5 was chosen specifically because it doesn't echo any period already used in this batch (not 14, 20, 50, or 2/2.5×ATR) and produces a high enough trade count to plausibly reach confirmatory power without requiring maximum-history extension.

**Direction:** alternate long/short on each scheduled entry (or fix to long-only — see Section 3) — this needs to be decided and is not left ambiguous; see below.

**Two exit conditions run as separate, parallel test arms on the same entries:**
- **Arm A (signal exit):** exit when price closes below EMA(50) (mirrored for shorts), or at a 25-day maximum hold if EMA never triggers (a backstop only, to bound worst-case holding period — not the primary exit)
- **Arm B (time-stop exit):** exit at a fixed 14-day hold, no signal condition at all

Both arms use the **same entries** — i.e., for every scheduled entry date, simulate both exit rules independently and compare the resulting trade populations. This is the cleanest possible isolation: identical entries, only the exit mechanism differs between arms.

### 3. Open design decision — resolved here, not left ambiguous

**Direction on entry:** long-only. A random long/short coin-flip would add a second source of randomness on top of the entry-timing randomness, making results noisier and harder to interpret without adding isolation value. Long-only on a fixed schedule is the simplest clean test; if this experiment's result is interesting enough to warrant it, a long/short version would be a legitimate, separate future test — not added here.

### 4. Markets (same 4 as Experiments 001–005)

| Market | Asset class |
|---|---|
| BTC/USD | Crypto |
| ETH/USD | Crypto |
| EUR/USD | Forex |
| XAU/USD (Gold) | Metal |

**XAU/USD caveat carried forward:** per Decision #006, XAU/USD has produced misleadingly strong small-sample results twice already in this batch (Experiments 002 and 005). Any positive XAU/USD result here should be treated with extra scrutiny by default, not at face value.

### 5. Fee / cost assumptions (LOCKED — inherited unchanged)

| Market | Assumption |
|---|---|
| BTC/USD | Real Kraken fee model from prior research |
| ETH/USD | Real Kraken fee model from prior research |
| EUR/USD | 0.8 pip spread (fixed conservative estimate — pending OANDA spread verification) |
| XAU/USD | 25 cents spread (fixed conservative estimate — pending OANDA spread verification) |

### 6. Execution rules

- Identical entry schedule and exit rules across all 4 markets — no per-market tuning.
- Use maximum available historical data per market (same approach as Experiment 005) to maximize the chance of reaching confirmatory sample size in a single run.
- Same OOS-split and bootstrap CI methodology as all prior experiments.
- Both exit arms (A and B) run on the identical entry set per market — report results for both arms side by side, not as separate experiments with potentially different entry samples.

### 7. Pass/fail framing — this experiment asks a comparison question, not a strategy-viability question

This is not evaluated against the standard PASS/FAIL thresholds from Experiments 001–005, because the question here is "which exit performs better," not "does this strategy have an edge." Report instead:

- Expectancy, drawdown, and bootstrap CI for Arm A and Arm B, separately, per market
- Whether Arm B (time-stop) outperforms Arm A (EMA-exit) in the same direction observed in Experiments 003/005, under a genuinely neutral entry
- Trade count per arm per market, and whether the 150-trade confirmatory floor (Decision #003) is reached
- Statistical comparison between the two arms' expectancy distributions, if feasible (e.g. whether the difference between arms is itself significant) — this is the actual question, more than whether either arm alone is profitable

**Possible outcomes and what they'd mean:**
- **Time-stop outperforms EMA-exit here too, with adequate power** → the exit-asymmetry finding is confirmed as a genuine, entry-independent structural effect. This becomes the most important finding in the project's research history, worth designing a dedicated strategy around (separately, later).
- **No meaningful difference between arms under neutral entry** → the earlier asymmetry was likely an interaction effect with the specific entries tested (003/005's ATR-pullback logic), not a standalone exit phenomenon. Valuable to know — it closes the question rather than leaving it open.
- **EMA-exit outperforms under neutral entry** → would suggest the original finding was itself confounded in an unexpected way; worth a careful re-examination of 003/005's data before drawing further conclusions.

### 8. What this experiment explicitly does NOT include

- No directional entry logic of any kind (entry is schedule-only, by design)
- No new markets
- No parameter optimization on N=5, the 14-day stop, or EMA(50)
- No long/short coin-flip (long-only, as decided in Section 3)
- No changes to C-13 or its frozen state

---

*This spec is fully locked. Run it once in `rule-lab`. The result goes into `DECISION_LOG.md` as Decision #007. No re-running, no adjusting design after seeing results.*
