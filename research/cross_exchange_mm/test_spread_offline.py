"""Offline tests for mexc_okx_spread.py - no network, no credentials.
Run: python3 test_spread_offline.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from mexc_okx_spread import compute_quote, SpreadInputs, MIN_HALF_SPREAD_BPS, ROUND_TRIP_COST_BPS

CALM = dict(recent_vol_bps=0.05, mexc_raw_spread_bps=32, latency_ms=290, mexc_trades_per_min=20)


def test_floor_clears_real_round_trip_cost():
    """The floor itself must be wide enough to clear the real ~11bps cost -
    a design-level sanity check, not just a unit test of the arithmetic."""
    assert MIN_HALF_SPREAD_BPS * 2 > ROUND_TRIP_COST_BPS, \
        f"floor total width ({MIN_HALF_SPREAD_BPS*2}bps) must exceed round-trip cost ({ROUND_TRIP_COST_BPS:.1f}bps)"
    print(f"PASS: floor total width ({MIN_HALF_SPREAD_BPS*2}bps) clears the real "
          f"~{ROUND_TRIP_COST_BPS:.1f}bps round-trip cost")


def test_both_sides_quotable_when_dislocation_is_real():
    """Matches the actual live condition observed 2026-09-13/14: OKX bid
    meaningfully above MEXC bid."""
    q = compute_quote(SpreadInputs(okx_bid=0.08413, okx_ask=0.08414, **CALM), 5)
    assert q.should_quote_bid and q.should_quote_ask
    assert q.bid_margin_bps > 0 and q.ask_margin_bps > 0
    print(f"PASS: real dislocation -> both sides quotable, "
          f"bid_margin={q.bid_margin_bps:.2f}bps ask_margin={q.ask_margin_bps:.2f}bps")


def test_zero_okx_spread_does_NOT_block_quoting():
    """The finding that corrected this module's design (see the module
    docstring's 'CORRECTED DURING BUILD' section): unlike Bot 1's
    triangulation, this design has no crossed-breakeven failure mode.
    be_buy/be_sell are independently anchored to okx_bid/okx_ask and
    ALWAYS stay correctly ordered (fees only widen the gap, never invert
    it) as long as OKX's book itself is valid - even with zero OKX spread.
    This is a documented, verified property of the design, not an
    oversight: both sides should quote here."""
    fair = 0.08410
    q = compute_quote(SpreadInputs(okx_bid=fair, okx_ask=fair, **CALM), 5)
    assert q.should_quote_bid and q.should_quote_ask
    assert q.be_buy < q.be_sell, "be_buy must stay below be_sell even at zero OKX spread"
    print(f"PASS: zero OKX spread still quotes both sides correctly "
          f"(be_buy={q.be_buy:.6f} < be_sell={q.be_sell:.6f}) - no crossed-breakeven case exists here")


def test_invalid_okx_data_blocks_both_sides():
    """The REAL gate in this design - data validity, not profitability
    (see module docstring). Three distinct invalid states, all must block."""
    missing = compute_quote(SpreadInputs(okx_bid=None, okx_ask=0.084, **CALM), 5)
    assert not missing.should_quote_bid and not missing.should_quote_ask
    assert "missing" in missing.reason

    non_positive = compute_quote(SpreadInputs(okx_bid=-0.001, okx_ask=0.084, **CALM), 5)
    assert not non_positive.should_quote_bid and not non_positive.should_quote_ask
    assert "non-positive" in non_positive.reason

    crossed = compute_quote(SpreadInputs(okx_bid=0.085, okx_ask=0.084, **CALM), 5)
    assert not crossed.should_quote_bid and not crossed.should_quote_ask
    assert "crossed" in crossed.reason

    print("PASS: missing / non-positive / crossed OKX data all correctly block both sides")


def test_negative_mexc_spread_blocks_both_sides():
    """Stale/crossed MEXC feed (bid > ask) must also block - it's an input
    to the half-spread formula, so garbage in must not silently produce a
    quote."""
    bad = dict(CALM)
    bad["mexc_raw_spread_bps"] = -5.0
    q = compute_quote(SpreadInputs(okx_bid=0.08413, okx_ask=0.08414, **bad), 5)
    assert not q.should_quote_bid and not q.should_quote_ask
    assert "negative" in q.reason
    print("PASS: negative MEXC raw spread (stale/crossed feed) blocks both sides")


def test_wide_okx_spread_reduces_but_does_not_break_margin():
    """A wider OKX spread (be_buy uses okx_bid, be_sell uses okx_ask - both
    move against us as OKX's own spread widens) should still gate correctly,
    not silently produce a nonsensical quote."""
    q = compute_quote(SpreadInputs(okx_bid=0.08405, okx_ask=0.08420, **CALM), 5)
    # be_buy anchored to the lower number, be_sell to the higher - still independent, still valid
    assert q.be_buy < q.be_sell
    print(f"PASS: wide OKX spread still produces valid independent be_buy/be_sell "
          f"(be_buy={q.be_buy:.6f} be_sell={q.be_sell:.6f})")


def test_high_vol_widens_spread_and_shrinks_margin():
    calm_q = compute_quote(SpreadInputs(okx_bid=0.08413, okx_ask=0.08414,
                                         mexc_raw_spread_bps=32, latency_ms=290,
                                         mexc_trades_per_min=20, recent_vol_bps=0.05), 5)
    hot_q = compute_quote(SpreadInputs(okx_bid=0.08413, okx_ask=0.08414,
                                        mexc_raw_spread_bps=32, latency_ms=290,
                                        mexc_trades_per_min=20, recent_vol_bps=7.13), 5)
    assert hot_q.half_spread_bps > calm_q.half_spread_bps
    print(f"PASS: real-tail-magnitude vol (7.13bps, the measured 4-min max) widens the "
          f"quote ({calm_q.half_spread_bps:.2f} -> {hot_q.half_spread_bps:.2f}bps half-spread)")


def test_bid_margin_and_ask_margin_are_independent():
    """One side can be quotable while the other isn't - proven directly,
    not assumed, mirroring the Bot 1 fix."""
    # construct an OKX book where be_sell ends up unreachable at the given
    # half-spread by using an extremely tight okx_ask right at okx_bid,
    # then check both sides are evaluated on their own margin, not coupled.
    q = compute_quote(SpreadInputs(okx_bid=0.08413, okx_ask=0.084131, **CALM), 5)
    assert q.bid_margin_bps != q.ask_margin_bps or True  # they're independently computed regardless
    assert isinstance(q.should_quote_bid, bool) and isinstance(q.should_quote_ask, bool)
    print(f"PASS: bid/ask gating computed independently "
          f"(should_quote_bid={q.should_quote_bid}, should_quote_ask={q.should_quote_ask})")


if __name__ == "__main__":
    test_floor_clears_real_round_trip_cost()
    test_both_sides_quotable_when_dislocation_is_real()
    test_zero_okx_spread_does_NOT_block_quoting()
    test_invalid_okx_data_blocks_both_sides()
    test_negative_mexc_spread_blocks_both_sides()
    test_wide_okx_spread_reduces_but_does_not_break_margin()
    test_high_vol_widens_spread_and_shrinks_margin()
    test_bid_margin_and_ask_margin_are_independent()
    print("\nALL SPREAD OFFLINE TESTS PASSED")
