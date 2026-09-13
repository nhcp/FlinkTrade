"""Offline tests for hedge_execution.py - no real credentials, no network.
Run before ever wiring this to a real fill: `python3 test_hedge_offline.py`.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))

import kill_switch
import hedge_execution
from hedge_execution import execute_hedge
from mexc_rest import MexcRestError

# Isolate from the real HALT file, same as test_offline.py - never read or
# write the actual production HALT from this suite.
kill_switch.HALT_FILE = Path(__file__).parent / "TEST_HALT_offline_tests_only"
if kill_switch.HALT_FILE.exists():
    kill_switch.HALT_FILE.unlink()

hedge_execution.LEG_RETRY_DELAY_S = 0.001
hedge_execution.ORDER_STATUS_POLL_DELAY_S = 0.001

META = {"DOGEUSDT": {"qty_precision": 2}, "USD1USDT": {"qty_precision": 2}}


class FakeHedgeClient:
    """Scripted sequence of market-order outcomes, consumed in call order.
    Each script item is either {"place_error": "..."} (the place call raises)
    or a status dict (returned by both the place response's orderId lookup
    and the subsequent order_status poll)."""
    def __init__(self, script):
        self.script = list(script)
        self.calls = []
        self._pending_status = None

    def _next(self):
        if not self.script:
            raise AssertionError("script exhausted - test made more calls than scripted")
        return self.script.pop(0)

    def place_market_order_by_qty(self, symbol, side, quantity):
        self.calls.append(("place_qty", symbol, side, quantity))
        item = self._next()
        if "place_error" in item:
            raise MexcRestError(item["place_error"])
        self._pending_status = item
        return {"symbol": symbol, "orderId": item["order_id"]}

    def place_market_order_by_quote(self, symbol, side, quote_order_qty):
        self.calls.append(("place_quote", symbol, side, quote_order_qty))
        item = self._next()
        if "place_error" in item:
            raise MexcRestError(item["place_error"])
        self._pending_status = item
        return {"symbol": symbol, "orderId": item["order_id"]}

    def order_status(self, symbol, order_id=None, client_order_id=None):
        self.calls.append(("status", symbol, order_id))
        return self._pending_status

    def cancel_all_open_orders(self, symbol):
        return {"symbol": symbol, "cancelled": True}

    def open_orders(self, symbol):
        return []


def test_bid_fill_success_leg2_sized_off_leg1_actual():
    """Realistic figures, matching prices actually observed live today
    (DOGEUSD1 ~0.084, ~$2 notional at QUOTE_USD=2.0). leg1_received (2.000)
    is deliberately not exactly filled_qty*fill_price - the point being
    tested is that leg2 uses leg1's ACTUAL received amount, not a
    pre-computed estimate."""
    client = FakeHedgeClient([
        {"order_id": "L1", "status": "FILLED", "executedQty": "23.8", "cummulativeQuoteQty": "2.000"},
        {"order_id": "L2", "status": "FILLED", "executedQty": "2.0006", "cummulativeQuoteQty": "2.000"},
    ])
    result = execute_hedge(client, fill_side="bid", filled_qty=23.8, fill_price=0.08402, meta=META)

    assert result.success, f"expected success, got failure_stage={result.failure_stage} error={result.error}"
    assert result.leg1_received == 2.000
    assert result.leg2_received == 2.0006
    # leg2's place call must have used leg1's ACTUAL received amount (2.000), not an estimate
    quote_calls = [c for c in client.calls if c[0] == "place_quote"]
    assert len(quote_calls) == 1 and quote_calls[0][3] == "2.0", \
        f"leg2 should be sized off leg1's actual result (2.000), got {quote_calls}"
    original_usd1 = 23.8 * 0.08402
    assert abs(result.realized_usd1_delta - (2.0006 - original_usd1)) < 1e-9
    assert not kill_switch.is_halted(), "a successful hedge must not halt anything"
    print(f"PASS: bid-fill hedge succeeds, leg2 correctly sized off leg1's actual fill "
          f"(realized_edge_bps={result.realized_edge_bps:.2f})")


def test_leg1_failure_halts_and_does_not_attempt_leg2():
    client = FakeHedgeClient([
        {"place_error": "HTTP 500: some transient error"},
        {"place_error": "HTTP 500: some transient error"},
        {"place_error": "HTTP 500: some transient error"},
    ])
    result = execute_hedge(client, fill_side="bid", filled_qty=23.8, fill_price=0.08402, meta=META)

    assert not result.success
    assert result.failure_stage == "leg1"
    assert kill_switch.is_halted(), "leg1 failure (unhedged inventory) must halt"
    quote_calls = [c for c in client.calls if c[0] == "place_quote"]
    assert len(quote_calls) == 0, "leg2 must never be attempted if leg1 never succeeded"
    kill_switch.clear_halt()
    print("PASS: leg1 failure halts, never attempts leg2, all 3 retries consumed")


def test_leg2_failure_after_leg1_success_still_halts():
    client = FakeHedgeClient([
        {"order_id": "L1", "status": "FILLED", "executedQty": "23.8", "cummulativeQuoteQty": "2.000"},
        {"place_error": "HTTP 500: leg2 down"},
        {"place_error": "HTTP 500: leg2 down"},
        {"place_error": "HTTP 500: leg2 down"},
    ])
    result = execute_hedge(client, fill_side="bid", filled_qty=23.8, fill_price=0.08402, meta=META)

    assert not result.success
    assert result.failure_stage == "leg2"
    assert result.leg1_received == 2.000, "leg1's actual result must still be recorded even though leg2 failed"
    assert kill_switch.is_halted(), "leg2 failure must still halt (incomplete hedge)"
    kill_switch.clear_halt()
    print("PASS: leg2 failure recorded with leg1's data intact, still halts")


def test_leg_retries_then_succeeds():
    """Transient failure on attempt 1, succeeds on attempt 2 - proves the
    retry loop itself works, not just the all-attempts-fail path."""
    client = FakeHedgeClient([
        {"place_error": "HTTP 500: transient"},
        {"order_id": "L1", "status": "FILLED", "executedQty": "23.8", "cummulativeQuoteQty": "2.000"},
        {"order_id": "L2", "status": "FILLED", "executedQty": "2.000", "cummulativeQuoteQty": "2.000"},
    ])
    result = execute_hedge(client, fill_side="bid", filled_qty=23.8, fill_price=0.08402, meta=META)
    assert result.success, f"expected eventual success after one retry, got {result.failure_stage}/{result.error}"
    assert not kill_switch.is_halted()
    print("PASS: a transient failure on attempt 1 recovers on retry, no halt")


def test_ask_fill_path_symmetric():
    """Not reachable in any currently scheduled window (ask is disabled,
    zero DOGE) - included for completeness/symmetry, tested the same way."""
    client = FakeHedgeClient([
        {"order_id": "L1", "status": "FILLED", "executedQty": "2.0", "cummulativeQuoteQty": "2.0"},
        {"order_id": "L2", "status": "FILLED", "executedQty": "23.7", "cummulativeQuoteQty": "2.0"},
    ])
    result = execute_hedge(client, fill_side="ask", filled_qty=23.8, fill_price=0.08402, meta=META)
    assert result.success
    assert result.path == "ask_fill"
    assert result.leg2_received == 23.7
    assert not kill_switch.is_halted()
    print("PASS: ask-fill path (symmetric, not currently reachable) works the same way")


if __name__ == "__main__":
    test_bid_fill_success_leg2_sized_off_leg1_actual()
    test_leg1_failure_halts_and_does_not_attempt_leg2()
    test_leg2_failure_after_leg1_success_still_halts()
    test_leg_retries_then_succeeds()
    test_ask_fill_path_symmetric()
    if kill_switch.HALT_FILE.exists():
        kill_switch.HALT_FILE.unlink()
    print("\nALL HEDGE OFFLINE TESTS PASSED")
    print(f"(real HALT file at {Path(__file__).parent / 'HALT'} was never touched by this suite)")
