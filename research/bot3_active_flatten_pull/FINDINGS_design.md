# Bot 3 — active flatten-or-pull, decision rule + rollout plan

Date: 13 September 2026
Environment: flinktrade-staging. Fully isolated — no credentials anywhere in this
directory, no network call, no import of anything from the crypto_mm_weex_live repo
(user_trade_engine.py, automation_config.py, live_trade.py, brokers/*). Same
isolation discipline as Bot 1 (`research/mm_redesign/live/mexc_rest.py`'s docstring)
and Bot 2 (`research/cross_exchange_mm/hedge_execution_okx.py`).

Reproduce with: `python3 decision_rule.py` (module only, no entrypoint) and
`python3 test_decision_rule_offline.py` (prints the scenario table, runs all checks,
exits non-zero on any failure — currently: all pass).

## The rule

```
force-close a filled leg when:
    hours_held >= max_hold_hours                          <- existing backstop, unchanged
    OR
    unrealized_pct(side) <= -adverse_exit_threshold_pct    <- new
```

`unrealized_pct` matches `app/portfolio_view.py`'s `_position_view` sign convention
(bid = long, ask = short). Implemented in `decision_rule.py::should_force_close` as a
pure function — no I/O, no order/broker awareness. It is designed as a drop-in
replacement for the single `if hours_held < max_hold_hours: return` guard at the top
of production's `_maybe_forced_close`; nothing else in that function would change
(get_order_status-confirmed exit price, ledger row, notification all stay as-is).

## Threshold: 0.35% (35bps), approved

Reasoning (unchanged from the design conversation, restated in the module docstring):
half-spread cushion built into every fill, anchored just under the one real severity
number available (XYOUSDT: -0.05% mean at 3h -> -0.37% mean at 6h, from
`automation_config.py`'s own comments), comfortably clears round-trip fees on both
venues.

## Offline verification performed

`test_decision_rule_offline.py`, synthetic scenarios only (per the agreed approach —
no historical-data backtest, not enough real forced-close history yet to make that
meaningful):

- Boundary check: a price straddling the threshold by ±0.001pp, constructed from the
  threshold constant itself (not a re-typed decimal literal, to avoid a float-
  precision false failure — hit this once during development, fixed by deriving the
  test's mid-price from the same arithmetic rather than a hardcoded literal).
- **Superset invariant**: for every scenario, whenever the OLD time-only rule would
  close a leg, the NEW rule also closes it (same "max_hold_hours" reason present) —
  the new rule only ever adds early closes, never delays or removes one the old rule
  would have made.
- **Disabled-threshold equivalence**: calling `should_force_close` with the adverse
  threshold effectively off reproduces the OLD rule's decision exactly on every
  scenario. This is the property the rollout plan below depends on — an un-opted-in
  credential is mathematically equivalent to this case, so gating by omission (not
  in the override set) is provably a no-op, not just assumed to be.
- bid/ask math mirrors correctly for equal-magnitude adverse moves on either side.

All checks pass. Nothing here places an order, reads a credential, or calls a
network endpoint.

## What this does NOT include (by design, scope of this step)

- No cron wiring, no automation_config.py touched, no user_trade_engine.py touched.
- No real credentials, no broker client, no historical-data backtest.
- No decision yet on WHICH real credential (39 or 42) goes first once reactivated —
  that's an operator call for step 3 below, not decided here.

---

## Dry-run verification plan for production rollout (not yet executed — approval gate)

Modeled directly on this same repo's own documented precedent for the 2026-09-07
automation rollout (`README.md`'s "Startup safety performed before any of the above
was enabled" — synthetic rows, zero real orders, confirmed via `execution_audit_log`,
rows deleted immediately after).

**Step 1 — two small, separately-reviewable production edits, gate left OFF:**
- `automation_config.py`: add `ADVERSE_EXIT_THRESHOLD_PCT_DEFAULT = 0.35` and a new
  opt-in dict `ADVERSE_EXIT_ENABLED_FOR: set[tuple[int, str]] = set()` — empty, so
  this edit alone changes nothing for any credential.
- `user_trade_engine.py`: extend `_maybe_forced_close`'s guard to the OR-condition
  above, but only evaluate the adverse-move branch when
  `(user_id, symbol) in automation_config.ADVERSE_EXIT_ENABLED_FOR`; otherwise behave
  exactly as today. (Per the disabled-threshold-equivalence check above, this is
  provably a no-op for every credential not in the set.)
- Note: this touches `automation_config.py`, the same file with the known
  `MAX_HOLD_HOURS_OVERRIDES` / CAPINFRAUSDT gap flagged separately (see memory) —
  your call whether to bundle that fix into this same edit or keep them as two
  separate, separately-reviewed commits; I'll follow whichever you prefer when we
  get there, flagging it again at that point.

**Step 2 — deploy with the gate still empty:**
`git pull` on the host; no service restart needed (this engine runs from cron each
hour, not a daemon — the next `:15` tick picks up the new code automatically).

**Step 3 — prove zero behavior change, same technique as the 2026-09-07 rollout:**
- Manual `run-scheduled` (no `--live`) against production's real `users.db` — confirm
  a clean run identical to today's output.
- Insert one synthetic `user_broker_credentials` row with `ADVERSE_EXIT_ENABLED_FOR`
  populated for a synthetic `(user_id, symbol)`, confirm in dry-run that the new
  branch is reachable (visible in the printed/logged decision) and places no order.
  Delete the synthetic row immediately after.
- Inspect `execution_audit_log` to confirm zero real orders/cancels were placed
  anywhere during this step.

**Step 4 — enable for exactly one real credential:**
Add exactly one `(user_id, symbol)` to `ADVERSE_EXIT_ENABLED_FOR` — your call which of
the two (39/WEEX/CAPINFRAUSDT or 42/MEXC/XYOUSDT) goes first once reactivated, not
decided here. Watch its `execution_audit_log` and ledger closely for a defined
initial window before considering the second. **Explicit non-goal: never flip both
credentials at once.**

**Step 5 — pre-live recheck (standing rule):** before Step 4 goes live on the first
real credential, explicitly re-verify the deployed file content against every
agreement made across this conversation — the 0.35% threshold, OR-not-replacing the
timer, opt-in-only gating, single-credential-first rollout — cross-checked against
the actual deployed code and `execution_audit_log`, not a checklist alone.

Nothing past Step 0 (this document) has been executed. Let me know if you want any
changes to the rule/threshold/rollout plan before I take this to Step 1.
