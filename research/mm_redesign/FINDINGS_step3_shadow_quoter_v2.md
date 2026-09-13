# Bot 1 — Step 3: shadow quoter v2 (resting behind the flicker)

Date: 13 September 2026
Environment: flinktrade-staging. Public MEXC market data only — no credentials, no orders,
no production state, same as Steps 1-2. Reproduce with `shadow_quoter_v2.py`.

## Why this run exists

Step 2 (`FINDINGS_step2_shadow_quoter.md`) tested "rest a maker quote exactly at top-of-book,
reprice on every tick": 10,091 episodes across three triangles, zero fills. Diagnosed as real,
not a bug — the displayed top on these legs is a thin, flickering sliver (BTCUSD1 median size
at top ~$390, p10 ~$15) that depletes via cancellation, not trades. That report explicitly
flagged, but did not test, one alternative: rest a few bps behind that flickering tip, where
real order flow was independently measured to actually clear.

## Policy variant (distinct from Step 2, not a patch)

| | Step 2 (v1) | Step 3 (v2) |
|---|---|---|
| Resting price | exactly at top bid/ask | top bid/ask ± **6.0bps** (bid lower, ask higher) |
| Reprice trigger | any top-of-book change | target drifts >**2.0bps** from resting price, or edge at resting price turns negative |
| Queue model | bookTicker top-of-book qty | 20-level order-book depth, cumulative qty from top through resting price |
| Fill condition | trade prints at the exact resting price | any trade at-or-through the resting price, after in-zone trades (churn) and unexplained depth drops (frozen/cancelled) deplete the queue |
| Notional / triangles / method | $1,000, BTC/DOGE/BNB, read-only public data | unchanged |

**Offset justification.** 6.0bps is the midpoint of the only range Step 2 measured with a
real sample: BTCUSD1's independent probe (27 trades/150s) clustered ~5,000-7,700 ticks
(~5-8bps) from the instantaneous top. DOGE's own probe was reported in ticks only
(~±10-15); converted using live DOGE price at the start of this run (~$0.084, tick $0.00001),
that's **~12-18bps — roughly double BTC's zone, not the same number**. BNB had only 2 trades
in Step 2's 150s probe, too few for an independent figure. 6.0bps is applied uniformly because
it's the one figure with real statistical support, but it is a conservative (too-close-to-top)
choice for DOGE specifically relative to DOGE's own weaker signal — flagged so a DOGE null
result here isn't over-read as disproving the hypothesis for DOGE.

**Reprice trigger justification.** Step 2's own diagnostic showed the "reprice on any top
change" rule was itself pathological at the touch: BTC repriced 789/791 times in 120s, mean
live duration 537ms. A quote resting 6bps back is deliberately decoupled from that flicker —
repricing it on every top tick would reintroduce the same 300ms-gate problem for no reason.
v2 reprices only on a genuine, sustained move (>2bps drift, roughly a third of the offset) or
a real edge violation. Validated in a 2-min smoke test before committing to the full run:
episode counts dropped from 791/36/117 (v1, BTC/DOGE/BNB, 120s) to 5/12/7 (v2, same window),
and mean episode duration rose from ms/low-seconds to 20-60 seconds — quotes actually rest now.

**Queue model caveat (BTCUSD1 specifically).** bookTicker only reports size at the single best
price, so resting behind top required subscribing to MEXC's limit-depth channel (20 levels —
confirmed the max; a 50-level request was rejected). For BTCUSD1, 20 real levels span only
about $0.40 of price near top, far short of the ~$46 (6bps) needed — **31 of 39 BTC episodes
(79%) opened with the target price beyond the 20 levels returned**, meaning ahead_of_us for
BTC is a lower bound, not exact. This is itself informative: it confirms just how thin
BTCUSD1's real displayed book is even a few dollars from top. It also biases toward
false-positive fills (underestimated queue reads as easier to clear) — a caveat that turned
out not to matter, since BTC still produced zero fills. DOGE had full depth coverage on every
episode (0/194 insufficient); BNB was partial (44/155, 28%).

## Result: zero fills, again — across a materially different policy

**45-minute run, all three triangles simultaneously.** 215,978 book-ticker ticks, 21,228 real
trades, 16,198 depth snapshots observed — this was an active market, not a quiet window.

| triangle | episodes | ever-live | mean live duration | zone-crossing trades | qty in zone | any-fill | depth-insufficient |
|---|---|---|---|---|---|---|---|
| BTC (BTCUSD1) | 39 | 34/39 (87%) | 158.5s | 0 | 0 | 0 | 31/39 (79%) |
| DOGE (DOGEUSD1) | 194 | 184/194 (95%) | 29.0s | **2** | 228.96 | 0 | 0/194 (0%) |
| BNB (BNBUSDC) | 155 | 145/155 (94%) | 36.9s | **2** | 0.04 | 0 | 44/155 (28%)|

**388 total episodes, zero fills, zero partial fills.** All episode closes were `repriced`
(genuine market drift past the 2bps band) or `run_ended` — none closed on `edge_vanished`,
confirming the positive edge Step 1 measured held throughout.

DOGE and BNB each saw real trades enter the target zone twice — proof the zone isn't
theoretical, real flow does occasionally reach there — but in both cases the trade volume
(228.96 units for DOGE, 0.04 for BNB) was far smaller than the queue already resting ahead of
us at that price (DOGE median ahead-of-us at open: 908.64 units; BNB: 82.15). The zone exists;
the displayed size waiting in it exceeds what actually trades through it, on the timescale of
this run.

## Verdict against the pre-set decision thresholds

Same framework as Step 2 (build if ≥20 fills/day/triangle and ≤35% adverse; don't build if
<5/day or >50% adverse) applies unchanged here — the thresholds are about realized fill rate,
which is policy-agnostic; nothing about resting behind top instead of at top changes what
"enough real profit-generating fills" means. No adjustment needed, and none is applied.

**0 fills/day, all three triangles. Decisively below the 5/day floor — don't build, same as
Step 2.** Adverse-selection rate is not computable (no fills to measure).

## What this does and doesn't establish

This was a materially different policy — not a retest of Step 2 with different numbers, but a
design specifically engineered to sit where Step 2's own data said real flow clusters, with a
reprice cadence redesigned around that, and a genuine (if depth-limited) queue model instead of
reusing top-of-book size. It still produced zero fills, over a second independent 45-minute
window, with real trades confirmed reaching the target zone on two of three triangles.

That's a materially stronger null than Step 2 alone: it's not just that "the top-of-book tip is
fake." Even a few bps back, where real prints do occasionally land, the displayed resting size
already there is larger than what real flow clears through it inside a 45-minute window, at
$1,000 notional, on these three specific legs (BTCUSD1/DOGEUSD1/BNBUSDC).

**Does this rule out triangulation on MEXC entirely?** No — it rules out passive resting-maker
fills on **these three legs, at this notional, within this timescale**, under two genuinely
different resting policies now (at-top and 6bps-behind). What it does not test: smaller
notional (less queue to clear before a real print reaches you), other illiquid legs among the
513 structural triangles Step 1 found (only 3 were shadow-quoted), or a much longer observation
window to see if fills the run window happened to miss occur at low single-digit-per-day rates
(still below the "don't build" floor, but not literally provably zero over an infinite window).
None of those change the read for the three legs actually tested here.

**Recommendation: close Bot 1 as scoped (same-exchange triangulation via passive maker fills
on BTCUSD1/DOGEUSD1/BNBUSDC) and move to Bot 2 (cross-exchange hedging).** Two independent
policies, ~90 minutes of combined live observation, real order flow confirmed active
throughout, zero fills either way. Continuing to iterate on resting-price policy for these
three legs specifically has a weak evidence base for a different outcome; the more informative
next move is a different mechanism (Bot 2) rather than a third variant of the same one.

## Files

- `shadow_quoter_v2.py` — the v2 simulator (offset/band policy, depth-based queue model).
- `shadow_run_v2_diagnostic_120s.json` — 2-min smoke-test output (design validation, pre-run).
- `shadow_run_v2_45min.json` — raw output of the full 45-minute run.
