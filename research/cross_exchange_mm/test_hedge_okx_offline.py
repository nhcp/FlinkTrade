"""Offline tests for hedge_execution_okx.py - no network, no credentials.
Run: python3 test_hedge_okx_offline.py

The point of these tests is specifically to PROVE the two hard gates work,
not just that the function returns something reasonable - each gate test
asserts the OKX client's call count is exactly 0, so a broken gate that
"fails safe" via an exception AFTER already calling OKX would still fail
these tests.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import hedge_execution_okx
from hedge_execution_okx import execute_hedge, HedgeNotConfirmedError, HedgeSanityError

hedge_execution_okx.LEG_RETRY_DELAY_S = 0.001
hedge_execution_okx.ORDER_STATUS_POLL_DELAY_S = 0.001


class FakeMexcClient:
    def __init__(self, status):
        self.status = status
        self.calls = 0

    def order_status(self, symbol, order_id=None, client_order_id=None):
        self.calls += 1
        return self.status


class FakeOkxClient:
    """Tracks call count explicitly - the thing each gate test actually
    checks, not just whether an exception was raised."""
    def __init__(self, script=None):
        self.script = list(script or [])
        self.calls = 0

    def place_market_order_by_qty(self, symbol, side, quantity):
        self.calls += 1
        item = self.script.pop(0)
        return {"symbol": symbol, "orderId": item["order_id"]}

    def place_market_order_by_quote(self, symbol, side, quote_order_qty):
        self.calls += 1
        item = self.script.pop(0)
        return {"symbol": symbol, "orderId": item["order_id"]}

    def order_status(self, symbol, order_id=None, client_order_id=None):
        return self.script_status


def test_gate1_unconfirmed_fill_raises_and_makes_zero_okx_calls():
    for bad_status in ("NEW", "CANCELED", "REJECTED", "EXPIRED"):
        mexc = FakeMexcClient({"status": bad_status, "executedQty": "0"})
        okx = FakeOkxClient()
        try:
            execute_hedge(mexc, okx, "DOGEUSD1", "order123", "bid", expected_notional_usd=2.0)
            raise AssertionError(f"expected HedgeNotConfirmedError for status={bad_status}")
        except HedgeNotConfirmedError:
            pass
        assert okx.calls == 0, f"OKX was called ({okx.calls}x) despite status={bad_status} - gate 1 is broken"
    print("PASS: unconfirmed fill (NEW/CANCELED/REJECTED/EXPIRED) raises and makes zero OKX calls")


def test_gate1_filled_status_but_zero_qty_still_blocks():
    """A real edge case: MEXC reports FILLED but executedQty is 0 (data
    inconsistency) - must still refuse, not treat FILLED as sufficient on
    its own."""
    mexc = FakeMexcClient({"status": "FILLED", "executedQty": "0", "cummulativeQuoteQty": "0"})
    okx = FakeOkxClient()
    try:
        execute_hedge(mexc, okx, "DOGEUSD1", "order123", "bid", expected_notional_usd=2.0)
        raise AssertionError("expected HedgeNotConfirmedError for FILLED-but-zero-qty")
    except HedgeNotConfirmedError:
        pass
    assert okx.calls == 0
    print("PASS: FILLED status with executedQty=0 still blocks, zero OKX calls")


def test_gate2_sanity_bound_blocks_absurd_notional_zero_okx_calls():
    """Fill looks confirmed (real FILLED status) but the notional is 50x
    the expected size - simulating a qty/precision bug - must refuse
    before ever touching OKX."""
    mexc = FakeMexcClient({"status": "FILLED", "executedQty": "1000", "cummulativeQuoteQty": "100"})
    okx = FakeOkxClient()
    try:
        execute_hedge(mexc, okx, "DOGEUSD1", "order123", "bid", expected_notional_usd=2.0)
        raise AssertionError("expected HedgeSanityError for 50x-expected notional")
    except HedgeSanityError:
        pass
    assert okx.calls == 0, f"OKX was called ({okx.calls}x) despite an absurd notional - gate 2 is broken"
    print("PASS: notional 50x expected size blocks via sanity gate, zero OKX calls")


def test_confirmed_normal_fill_proceeds_and_hedges_correctly():
    """The success path - confirmed fill, sane size, hedge fires and
    completes."""
    mexc = FakeMexcClient({"status": "FILLED", "executedQty": "23.8", "cummulativeQuoteQty": "2.0000"})
    okx = FakeOkxClient(script=[
        {"order_id": "OKX1", "status": "FILLED", "cummulativeQuoteQty": "2.0006"},
    ])
    okx.script_status = {"status": "FILLED", "cummulativeQuoteQty": "2.0006", "executedQty": "23.8"}

    events = []
    result = execute_hedge(mexc, okx, "DOGEUSD1", "order123", "bid",
                            expected_notional_usd=2.0, log_fn=lambda t, **f: events.append((t, f)))

    assert result.success, f"expected success, got {result.failure_stage}/{result.error}"
    assert result.confirmed_qty == 23.8
    assert abs(result.confirmed_price - (2.0000 / 23.8)) < 1e-9
    assert result.okx_received == 2.0006
    assert abs(result.realized_usd1_delta - (2.0006 - 2.0000)) < 1e-9
    assert okx.calls == 1, "exactly one OKX leg for a bid-fill hedge"
    assert any(t == "hedge_complete" for t, _ in events)
    print(f"PASS: confirmed normal fill hedges correctly "
          f"(realized_edge_bps={result.realized_edge_bps:.2f}, 1 OKX call)")


def test_okx_leg_failure_triggers_kill_switch_with_real_reason():
    mexc = FakeMexcClient({"status": "FILLED", "executedQty": "23.8", "cummulativeQuoteQty": "2.0000"})
    okx = FakeOkxClient(script=[])  # empty script -> place call raises IndexError internally, retried, exhausted
    okx.script_status = {"status": "NEW"}

    killed = []
    result = execute_hedge(mexc, okx, "DOGEUSD1", "order123", "bid",
                            expected_notional_usd=2.0, kill_switch_fn=lambda reason: killed.append(reason))

    assert not result.success
    assert result.failure_stage == "okx_leg"
    assert len(killed) == 1 and "OKX hedge leg failed" in killed[0]
    print(f"PASS: OKX leg failure (after a confirmed MEXC fill) triggers kill switch: {killed[0][:60]}...")


if __name__ == "__main__":
    test_gate1_unconfirmed_fill_raises_and_makes_zero_okx_calls()
    test_gate1_filled_status_but_zero_qty_still_blocks()
    test_gate2_sanity_bound_blocks_absurd_notional_zero_okx_calls()
    test_confirmed_normal_fill_proceeds_and_hedges_correctly()
    test_okx_leg_failure_triggers_kill_switch_with_real_reason()
    print("\nALL HEDGE-OKX OFFLINE TESTS PASSED")
