"""
Bot 3 — active flatten-or-pull decision rule.

Standalone, pure-logic module. Built fresh here, same isolation discipline
as Bot 1 (research/mm_redesign/live/mexc_rest.py) and Bot 2
(research/cross_exchange_mm/hedge_execution_okx.py): does NOT import,
wrap, or reuse anything from user_trade_engine.py, automation_config.py,
live_trade.py, or any other file in the crypto_mm_weex_live repo. No
credentials, no broker client, no network call anywhere in this module.
Verified fully offline against synthetic state only — see
test_decision_rule_offline.py.

THE RULE (approved 2026-09-13):
    force-close a filled leg when:
        hours_held >= max_hold_hours                          <- existing
                                                                   backstop,
                                                                   unchanged
        OR
        unrealized_pct(side) <= -adverse_exit_threshold_pct    <- new

This is designed as a drop-in replacement for the single
`if hours_held < max_hold_hours: return` guard at the top of
user_trade_engine.py's real _maybe_forced_close() — nothing else in that
function would change (exit-price confirmation via get_order_status
before trusting any price, the ledger row, the notification). It is not
wired into anything here; that only happens on production, later, behind
an explicit opt-in gate, once the dry-run verification plan is approved.

unrealized_pct uses the SAME sign convention already used in
FlinkTrade/app/portfolio_view.py's _position_view (bid = long the base
asset, ask = short it):
    bid: (mid_now - fill_price) / fill_price * 100
    ask: (fill_price - mid_now) / fill_price * 100

DEFAULT THRESHOLD: 0.35% (35bps), approved starting value.
  - Both legs are quoted at mid_at_place * (1 +/- half_spread), so a fresh
    fill starts with roughly a half-spread's worth of cushion before
    unrealized_pct (measured off FILL price, not placement mid) even
    reaches zero — 35bps of further adverse move on top of that cushion
    is not a hair-trigger on ordinary noise.
  - Anchored just under the one real severity number available:
    automation_config.py documents XYOUSDT's mean forced-close severity
    going from -0.05% (3h) to -0.37% (6h). 35bps catches a position
    trending toward that -0.37%-mean outcome before it fully matures into
    one, without firing on the -0.05%-scale noise that usually resolves
    fine.
  - Comfortably clears round-trip fee cost on both venues (WEEX ~0.2%
    maker+taker; MEXC likely smaller), so an early exit here isn't "bad"
    purely because of fees.

Every position that never crosses -35bps sees ZERO behavior change from
today's pure-timer rule — this only changes the outcome for positions
already trending toward the documented bad case.
"""

from dataclasses import dataclass

DEFAULT_ADVERSE_EXIT_THRESHOLD_PCT = 0.35


@dataclass
class LegState:
    side: str            # "bid" or "ask"
    fill_price: float
    hours_held: float


@dataclass
class CloseDecision:
    should_close: bool
    reason: str           # "" | "max_hold_hours" | "adverse_move" | "max_hold_hours+adverse_move"
    unrealized_pct: float
    hours_held: float
    max_hold_hours: float
    adverse_exit_threshold_pct: float


def unrealized_pct(side: str, fill_price: float, mid_now: float) -> float:
    if side == "bid":
        return (mid_now - fill_price) / fill_price * 100.0
    elif side == "ask":
        return (fill_price - mid_now) / fill_price * 100.0
    raise ValueError(f"side must be 'bid' or 'ask', got {side!r}")


def should_force_close(leg: LegState, mid_now: float, max_hold_hours: float,
                        adverse_exit_threshold_pct: float = DEFAULT_ADVERSE_EXIT_THRESHOLD_PCT) -> CloseDecision:
    """Pure decision function — no I/O, no side effects, no broker/order
    awareness. Deciding "should this leg be closed right now" is the only
    thing this function does; everything about HOW to close it (which
    order type, confirming the exit price via get_order_status rather
    than trusting the placement response, ledger/notification) stays
    exactly as production's _maybe_forced_close already does it today and
    is out of scope for this module."""
    u_pct = unrealized_pct(leg.side, leg.fill_price, mid_now)

    time_trigger = leg.hours_held >= max_hold_hours
    adverse_trigger = u_pct <= -adverse_exit_threshold_pct

    if time_trigger and adverse_trigger:
        reason = "max_hold_hours+adverse_move"
    elif time_trigger:
        reason = "max_hold_hours"
    elif adverse_trigger:
        reason = "adverse_move"
    else:
        reason = ""

    return CloseDecision(
        should_close=time_trigger or adverse_trigger,
        reason=reason,
        unrealized_pct=round(u_pct, 5),
        hours_held=leg.hours_held,
        max_hold_hours=max_hold_hours,
        adverse_exit_threshold_pct=adverse_exit_threshold_pct,
    )
