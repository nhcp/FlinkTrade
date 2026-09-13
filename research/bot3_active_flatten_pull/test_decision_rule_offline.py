"""
Offline verification for decision_rule.py — synthetic state only, no
network call, no credentials, no broker client anywhere in this file.
Same isolation discipline as Bot 1/2's own offline test scripts
(research/mm_redesign/live/test_offline.py,
research/cross_exchange_mm/test_spread_offline.py).

Per the agreed validation approach for Bot 3 (don't over-simulate against
historical data — that's flagged as low-value until there's more real
forced-close history): every scenario below is a synthetic, illustrative
case chosen to exercise a specific boundary or invariant, NOT a
reconstruction of real historical price paths.

Checks:
  1. Boundary cases around the 0.35% threshold and the max_hold_hours
     timer, both sides (bid/ask).
  2. The core safety invariant: the new rule is a strict SUPERSET of the
     old one — for every synthetic scenario, if the OLD pure-timer rule
     would have closed a leg, the NEW rule closes it too (same reason,
     "max_hold_hours"), and closes at the same or an earlier hour, never
     later. The new rule only ever adds early closes; it never delays or
     removes a close the old rule would have made.
  3. With the adverse threshold effectively disabled (a very large
     number), should_force_close reproduces the OLD time-only decision
     exactly — proving this function generalizes rather than replaces the
     old behavior, which is what makes the opt-in-gate rollout plan safe
     (an un-opted-in credential is equivalent to calling this with the
     threshold disabled).
"""

from decision_rule import LegState, should_force_close, DEFAULT_ADVERSE_EXIT_THRESHOLD_PCT

DISABLED_THRESHOLD = 1e9  # "never triggers on price" stand-in for today's un-opted-in behavior


def old_rule_would_close(hours_held: float, max_hold_hours: float) -> bool:
    """The CURRENT production rule, restated here only as a reference
    oracle for the equivalence checks below — not imported from
    production, just the one-line condition already read straight out of
    user_trade_engine.py's _maybe_forced_close during investigation."""
    return hours_held >= max_hold_hours


SCENARIOS = [
    # (name, side, fill_price, mid_now, hours_held, max_hold_hours)
    ("bid_healthy_midway",        "bid", 1.00000, 0.99900, 1.5, 3.0),   # -0.10%, well within cushion+threshold
    ("bid_time_only_old_behavior","bid", 1.00000, 1.00050, 3.2, 3.0),   # timer expired, price fine -> old & new agree
    ("bid_adverse_before_timer",  "bid", 1.00000, 0.99640, 1.0, 3.0),   # -0.36%, crosses threshold well before 3h
    ("bid_just_under_threshold",  "bid", 1.00000, 0.99660, 1.0, 3.0),   # -0.34%, must NOT trigger (boundary)
    ("bid_past_threshold",        "bid", 1.00000, 0.99649, 1.0, 3.0),   # -0.351%, must trigger
    ("bid_both_conditions",       "bid", 1.00000, 0.99500, 6.1, 6.0),   # -0.50% AND timer expired (6h override)
    ("ask_healthy_midway",        "ask", 1.00000, 1.00100, 1.5, 3.0),   # -0.10% for ask, within cushion
    ("ask_adverse_before_timer",  "ask", 1.00000, 1.00360, 1.0, 3.0),   # -0.36%, mirrors bid case
    ("ask_just_under_threshold",  "ask", 1.00000, 1.00340, 1.0, 3.0),   # -0.34%, must NOT trigger
    ("ask_time_only_old_behavior","ask", 1.00000, 0.99950, 3.2, 3.0),   # timer expired, price fine
    ("bid_never_triggers",        "bid", 1.00000, 1.00200, 2.9, 3.0),   # in the black, timer not yet due -> no close
]


def run_scenarios():
    print(f"{'scenario':28s} {'side':4s} {'hrs_held':>8s} {'max_hrs':>7s} "
          f"{'unreal%':>9s} {'close?':>7s} {'reason':24s}")
    for name, side, fill_price, mid_now, hours_held, max_hold_hours in SCENARIOS:
        leg = LegState(side=side, fill_price=fill_price, hours_held=hours_held)
        d = should_force_close(leg, mid_now, max_hold_hours)
        print(f"{name:28s} {side:4s} {hours_held:8.2f} {max_hold_hours:7.1f} "
              f"{d.unrealized_pct:9.4f} {str(d.should_close):>7s} {d.reason:24s}")
    print()


def check_boundaries():
    # Derive the threshold-adjacent mid prices FROM the threshold constant
    # itself (not hardcoded literals) so the test isn't at the mercy of
    # float representation of an arbitrary decimal like 0.99650.
    fill_price = 1.00000
    threshold = DEFAULT_ADVERSE_EXIT_THRESHOLD_PCT
    just_under_mid = fill_price * (1 - (threshold - 0.001) / 100)   # 0.001pp short of the threshold
    just_over_mid = fill_price * (1 - (threshold + 0.001) / 100)    # 0.001pp past the threshold

    under = should_force_close(LegState("bid", fill_price, 1.0), just_under_mid, 3.0)
    over = should_force_close(LegState("bid", fill_price, 1.0), just_over_mid, 3.0)
    assert not under.should_close, f"expected no trigger just under threshold, got {under}"
    assert over.should_close and over.reason == "adverse_move", f"expected trigger just past threshold, got {over}"
    # Deliberately not testing float equality AT the threshold: a forward
    # (pct -> price) then backward (price -> pct) round-trip through two
    # different arithmetic paths doesn't reliably land on the exact same
    # float even when mathematically equal — the <=0.001pp-wide straddle
    # above is the meaningful, non-brittle version of this same check.
    print("OK  boundary: just under threshold does not trigger, just past it does")


def check_default_threshold_matches_approved_value():
    assert DEFAULT_ADVERSE_EXIT_THRESHOLD_PCT == 0.35, \
        f"default threshold drifted from the approved 0.35, got {DEFAULT_ADVERSE_EXIT_THRESHOLD_PCT}"
    print("OK  default threshold is the approved 0.35%")


def check_superset_invariant():
    """For every scenario, whenever the OLD rule would close, the NEW
    rule (at the default 0.35% threshold) must ALSO close, with a reason
    that includes 'max_hold_hours' — the new rule never removes or delays
    a close the old rule already made."""
    for name, side, fill_price, mid_now, hours_held, max_hold_hours in SCENARIOS:
        old_close = old_rule_would_close(hours_held, max_hold_hours)
        if not old_close:
            continue
        leg = LegState(side=side, fill_price=fill_price, hours_held=hours_held)
        new = should_force_close(leg, mid_now, max_hold_hours)
        assert new.should_close, f"{name}: old rule would close but new rule did not — regression"
        assert "max_hold_hours" in new.reason, f"{name}: closed for the wrong reason: {new.reason}"
    print("OK  superset invariant: new rule closes everything the old timer-only rule would have")


def check_disabled_threshold_reproduces_old_rule():
    """With the adverse threshold effectively off, should_force_close must
    agree with old_rule_would_close on every scenario — this is the
    equivalence an un-opted-in credential relies on."""
    for name, side, fill_price, mid_now, hours_held, max_hold_hours in SCENARIOS:
        leg = LegState(side=side, fill_price=fill_price, hours_held=hours_held)
        new = should_force_close(leg, mid_now, max_hold_hours,
                                  adverse_exit_threshold_pct=DISABLED_THRESHOLD)
        old_close = old_rule_would_close(hours_held, max_hold_hours)
        assert new.should_close == old_close, \
            f"{name}: disabled-threshold decision ({new.should_close}) != old rule ({old_close})"
    print("OK  with the threshold disabled, decision exactly matches today's time-only rule "
          "on every scenario (this is what an un-opted-in credential gets)")


def check_side_math_is_mirrored():
    # Same magnitude adverse move, opposite sides, must produce the same |unrealized_pct|
    bid = should_force_close(LegState("bid", 1.00000, 1.0), 0.99640, 3.0)
    ask = should_force_close(LegState("ask", 1.00000, 1.0), 1.00360, 3.0)
    assert abs(bid.unrealized_pct - ask.unrealized_pct) < 1e-6, \
        f"bid/ask math not mirrored: bid={bid.unrealized_pct} ask={ask.unrealized_pct}"
    assert bid.should_close and ask.should_close
    print("OK  bid/ask unrealized_pct math is correctly mirrored")


if __name__ == "__main__":
    run_scenarios()
    check_boundaries()
    check_default_threshold_matches_approved_value()
    check_superset_invariant()
    check_disabled_threshold_reproduces_old_rule()
    check_side_math_is_mirrored()
    print("\nALL CHECKS PASSED — offline only, no network call, no credentials, no broker client.")
