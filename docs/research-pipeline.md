# Research Pipeline Rule

No strategy receives a Strategy Lab slot without first passing a pre-registered harness gate (research/harness.py). This rule applies without exception to new strategies and to revised configurations of existing ones.


## Pre-registration

The gate (a JSON file in research/gates/) and the strategy implementation (a Python file in research/strategies/) must both be committed to git before any run. The harness enforces this: if either file is untracked or carries uncommitted changes, the process exits before fetching data or computing any metrics. The constraint cannot be bypassed by adjusting the harness — the check runs unconditionally before any other logic.


## Verdicts are final

A KILL verdict is final for the exact configuration tested — the strategy code, timeframe, cost assumption, and gate conditions as committed at the time of the run. The entry in KILL_LOG.md stands permanently for that configuration.

A strategy may be retested only after a structural change: a different signal, different timeframe, different exit mechanism, or a materially different cost basis. Adjusting gate thresholds or conditions to convert a KILL to a PASS — without changing the underlying strategy — is not permitted. Any retest requires a new strategy file, a new gate file, and a new name; both files must be committed before the run proceeds.


## The kill log

research/KILL_LOG.md is append-only. Past entries are never edited, corrected, or replaced. Re-running a gate appends a new entry below the existing ones. The kill log is the authoritative record of all tested configurations and their outcomes. The commit hash recorded in each entry ties the result to the exact code state at the time of the run.


## Precedent

As of July 26 2026, seven experiments have been registered and run under this rule. All seven produced KILL verdicts. The set covers a funding carry strategy (funding_capture_v1, externally run before the harness existed), a 200-day trend following baseline (trend_200sma_v1), three successive configurations of the lab's S6 RSI mean reversion strategy (rsi_meanrev_1h_v1, v2, v3), and the lab's leading strategy by paper win rate — the S5 DCA Bot (dca_4h_v1).

The consistency of these kills carries a structural finding: retail round-trip costs in the range of 0.3 to 1.0 percent are the dominant failure mode across every high-frequency configuration tested. A strategy must either trade slowly enough that costs are irrelevant relative to the expected move, or produce enough edge per trade to clear them clearly and consistently. No tested configuration achieved either requirement.
