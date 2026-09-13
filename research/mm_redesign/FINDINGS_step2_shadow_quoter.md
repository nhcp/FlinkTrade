# Bot 1 — Step 2: shadow quoter results

Date: 13 September 2026
Environment: flinktrade-staging. Public MEXC market data only — no credentials, no orders,
no production state, same as Step 1. Reproduce with `shadow_quoter.py` (the simulator) and
`trade_vs_top_probe.py` (the independent validation check), both in this directory.

## Locked spec (agreed before running)

- Rest a maker quote exactly at the current best bid/ask of the illiquid leg
  (BTCUSD1/DOGEUSD1/BNBUSDC), gated on the Step 1 breakeven edge being positive at that price.
- `ahead_of_us` = real displayed size at that price (from `bookTicker`), split into **churn**
  (depletes via matched trades from the deals tape) vs **frozen** (depletes via a size drop
  the trade tape doesn't explain, i.e. cancellations — moves us to the front but does not
  fill us).
- Fill requires `ahead_of_us` to reach zero **and** a real subsequent trade print at that price.
- Reprice (top-of-book moves) closes the episode; 300ms latency before a new quote is live.
- $1,000 notional per side. Partial fills tracked separately from full fills.
- **Decision thresholds, set in advance:** build if ≥20 fills/day/triangle and ≤35% of fills
  adverse (post-fill edge collapses >50% or goes negative within 3s); don't build if
  <5/day or >50% adverse.

## Result: zero fills, across three independent checks

**Run 1 — 45 minutes, all three triangles simultaneously:**

| triangle | episodes | any-fill | full | partial |
|---|---|---|---|---|
| BTC (BTCUSD1) | 6,746 | 0 | 0 | 0 |
| DOGE (DOGEUSD1) | 818 | 0 | 0 | 0 |
| BNB (BNBUSDC) | 2,527 | 0 | 0 | 0 |

**10,091 quote episodes, zero fills.** That's decisively below the 5/day "don't build" floor —
not a borderline read.

### Ruling out the obvious modeling artifact

A zero result this clean demands checking it isn't a bug. The two live candidates: the 300ms
repricing-latency gate killing episodes before they're ever live, or an error in the
price-matching logic. Added per-episode instrumentation and reran 2 minutes:

| triangle | % episodes ever live | mean live duration | matching-price trades while live |
|---|---|---|---|
| BTC | 23.8% (188/791) | 537ms | **0** |
| DOGE | 80.6% (29/36) | 7,932ms | **0** |
| BNB | 74.4% (87/117) | 2,415ms | **0** |

DOGE orders were live for an average of **almost 8 seconds** each, and still saw zero trades
print at the exact resting price. That rules out the latency gate — this isn't orders dying
before they get a chance.

**Independent confirmation, no episode/reprice code involved at all:** a second, much simpler
script (`trade_vs_top_probe.py`) just watches every real trade against the book-ticker top at
that instant, with none of the simulator's state machine:

| symbol | trades observed (150s) | exactly at top-of-book |
|---|---|---|
| BTCUSD1 | 27 | **0%** |
| DOGEUSD1 | 43 | **0%** |
| BNBUSDC | 2 | 1 of 2 |

BTCUSD1 trades clustered ~5,000–7,700 ticks (≈5–8 bps) away from the instantaneous top;
DOGEUSD1 trades clustered within about ±10–15 ticks but essentially never exactly on it.

## What this means

The zero is real, not a bug. The mechanism: **the displayed best bid/ask on these legs is
mostly quote noise, not liquidity that real trades interact with.** BTCUSD1's median
resting size at the top was **0.0051 BTC (~$390)** and its 10th percentile was
**0.0002 BTC (~$15)** — a sliver that flickers in and out without ever getting traded
against. Real order flow clears a few bps away from wherever that flickering tip happens to
be, not on it. This is exactly the "persistent edge nobody arbitrages is itself a warning
sign" risk flagged at the end of Step 1, now directly measured rather than inferred.

**Verdict against the pre-set threshold: don't build Bot 1 as specified.** A quoter that
rests exactly at top-of-book and reprices every time that top moves would, on this evidence,
sit for minutes at a time without ever transacting on any of the three candidate triangles.

## One thing this result does *not* rule out, flagged but not pursued

The policy tested was specifically "rest at the literal top tick, cancel/reprice on every
move." It does not test whether resting a few ticks back — inside the wide illiquid-leg
spread but behind the flickering top, sacrificing some of the 4–10bps Step 1 measured for a
price level real flow might actually trade through — would fill more often. DOGEUSD1's real
trades landing within ~±10 ticks of top (not on it) suggests that gap might be small. This is
a genuinely different design (and changes the queue-position math, the reprice cadence, and
the edge math all at once), so it isn't a small tweak to rerun — it's a separate proposal.
Noting it for the record, not recommending it: the threshold set in advance was for *this*
policy, and on *this* policy the answer is no.

## Files

- `shadow_quoter.py` — the simulator (fill model, episode/reprice state machine, diagnostics,
  adverse-selection pass).
- `trade_vs_top_probe.py` — the independent validation check (no episode logic).
- `shadow_run_diagnostic_120s.json` — raw output of the 2-minute instrumented run.
