"""Offline reproduction of the 2026-09-14 unhedged-exposure incident: a
resting bid partially fills, then the drift-reprice loop cancels the
remainder before check_fills() ever gets a look at it. MEXC's terminal
status for that order is PARTIALLY_CANCELED - a status check_fills() didn't
recognize, and cancel_side() discarded the order's tracking unconditionally
without ever asking what had happened to it. Real effect: the bot kept
quoting normally into an unhedged 13.49 DOGE position it never detected.

This proves the fix: cancel_side() now queries order_status() before
discarding tracking, and both cancel_side() and check_fills() key off
executedQty > 0 (not specific status strings), so this exact scenario now
triggers the kill switch instead of going unseen.

No real credentials, no network. Run: python3 test_partial_fill_race_offline.py
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))

import kill_switch
import quoter_live
from quoter_live import LiveQuoter, RestingOrder, A_SYM, B_SYM, BR_SYM

# Isolate from the REAL halt file, same convention as test_offline.py.
kill_switch.HALT_FILE = Path(__file__).parent / "TEST_HALT_partial_fill_race_offline_only"
if kill_switch.HALT_FILE.exists():
    kill_switch.HALT_FILE.unlink()

META = {A_SYM: {"price_precision": 5, "qty_precision": 2, "min_quote_amount": 1.0},
        B_SYM: {"price_precision": 5}, BR_SYM: {"price_precision": 5}}
FEES = {A_SYM: {"maker": 0.0001, "taker": 0.0001},
        B_SYM: {"maker": 0.0, "taker": 0.0005},
        BR_SYM: {"maker": 0.0, "taker": 0.0}}


class FakeClientPartialFillThenCancel:
    """Exactly reproduces the real 09:23:25Z-09:23:37Z sequence: a resting
    bid for 23.86 DOGE @ 0.08384 partially fills to 13.49 DOGE, then the
    cancel (fired by drift-reprice) lands after the fill and MEXC reports
    the order PARTIALLY_CANCELED with executedQty still showing the 13.49
    that actually executed."""
    def __init__(self):
        self.cancel_order_calls = 0
        self.cancel_all_calls = 0
        self.kill_switch_verified_empty = False

    def cancel_order(self, symbol, order_id=None, client_order_id=None):
        self.cancel_order_calls += 1
        # MEXC's real cancel response for this order also showed the fill,
        # but cancel_side() deliberately does NOT trust this response -
        # it re-queries order_status() as the authoritative source instead.
        return {"symbol": symbol, "orderId": order_id, "status": "PARTIALLY_CANCELED", "executedQty": "13.49"}

    def order_status(self, symbol, order_id=None, client_order_id=None):
        return {"symbol": symbol, "orderId": order_id, "status": "PARTIALLY_CANCELED",
                "executedQty": "13.49", "origQty": "23.86", "price": "0.08384"}

    def cancel_all_open_orders(self, symbol):
        self.cancel_all_calls += 1
        return {"symbol": symbol, "cancelled": True}

    def open_orders(self, symbol):
        self.kill_switch_verified_empty = True
        return []


def test_cancel_side_catches_partial_fill_and_triggers_kill_switch():
    if kill_switch.HALT_FILE.exists():
        kill_switch.HALT_FILE.unlink()

    client = FakeClientPartialFillThenCancel()
    q = LiveQuoter(client=client, meta=META, fees=FEES, live=True)
    q.bid = RestingOrder("bid", price=0.08384, qty=23.86, order_id="C02__728112484325429249092",
                          client_order_id="b1v3-bid-1789377779416", opened_ts=time.time())

    exited = False
    try:
        q.cancel_side("bid", "drift 2.40bps > band 2.0bps")
    except SystemExit as e:
        exited = True
        assert e.code == 1, f"expected exit code 1, got {e.code}"

    assert exited, "expected cancel_side to hard-exit on a detected fill, not continue quoting"
    assert client.cancel_order_calls == 1, "expected the normal reprice cancel to still fire"
    assert client.cancel_all_calls == 1, "expected kill_switch.kill() to run cancel_all as part of the stop"
    assert client.kill_switch_verified_empty, "expected kill_switch to verify the book afterward"
    assert kill_switch.HALT_FILE.exists(), "expected HALT to be set by the fill safety stop"
    assert q.bid is None and q.ask is None, "expected tracking cleared after the stop"
    print("PASS: cancel_side detects a partial-fill-then-cancel (PARTIALLY_CANCELED) and halts")


def test_check_fills_also_catches_partially_canceled_as_backstop():
    """Even if cancel_side's own check were somehow bypassed, check_fills()
    polling independently must still catch the same PARTIALLY_CANCELED
    order rather than only recognizing FILLED/PARTIALLY_FILLED."""
    if kill_switch.HALT_FILE.exists():
        kill_switch.HALT_FILE.unlink()

    client = FakeClientPartialFillThenCancel()
    q = LiveQuoter(client=client, meta=META, fees=FEES, live=True)
    # Simulate tracking that (hypothetically) survived past the cancel,
    # e.g. an older/alternate code path - the order is no longer in
    # open_orders (it's PARTIALLY_CANCELED, a terminal state).
    q.bid = RestingOrder("bid", price=0.08384, qty=23.86, order_id="C02__728112484325429249092",
                          client_order_id="b1v3-bid-1789377779416", opened_ts=time.time())

    exited = False
    try:
        q.check_fills(time.time())
    except SystemExit as e:
        exited = True
        assert e.code == 1

    assert exited, "expected check_fills to hard-exit on a PARTIALLY_CANCELED order with executedQty > 0"
    assert kill_switch.HALT_FILE.exists()
    print("PASS: check_fills backstop also catches PARTIALLY_CANCELED fills, not just FILLED/PARTIALLY_FILLED")


def test_cancel_side_does_not_false_positive_on_a_clean_cancel():
    """Control: a genuine zero-fill cancel (executedQty stays 0) must NOT
    trigger the kill switch - only real executed quantity should."""
    if kill_switch.HALT_FILE.exists():
        kill_switch.HALT_FILE.unlink()

    class FakeClientCleanCancel:
        def cancel_order(self, symbol, order_id=None, client_order_id=None):
            return {"symbol": symbol, "orderId": order_id, "status": "CANCELED", "executedQty": "0"}

        def order_status(self, symbol, order_id=None, client_order_id=None):
            return {"symbol": symbol, "orderId": order_id, "status": "CANCELED", "executedQty": "0"}

    client = FakeClientCleanCancel()
    q = LiveQuoter(client=client, meta=META, fees=FEES, live=True)
    q.bid = RestingOrder("bid", price=0.08384, qty=23.86, order_id="abc",
                          client_order_id="cid", opened_ts=time.time())

    q.cancel_side("bid", "drift 2.40bps > band 2.0bps")  # must NOT raise/exit

    assert q.bid is None, "expected normal tracking clear on a genuine zero-fill cancel"
    assert not kill_switch.HALT_FILE.exists(), "must NOT halt on a cancel with zero executed quantity"
    print("PASS: a genuine zero-fill cancel does not false-positive the kill switch")


if __name__ == "__main__":
    test_cancel_side_catches_partial_fill_and_triggers_kill_switch()
    test_check_fills_also_catches_partially_canceled_as_backstop()
    test_cancel_side_does_not_false_positive_on_a_clean_cancel()
    if kill_switch.HALT_FILE.exists():
        kill_switch.HALT_FILE.unlink()
    print("\nALL PASS")
