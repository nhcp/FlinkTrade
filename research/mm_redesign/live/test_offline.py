"""Offline tests for kill_switch retry logic and LiveQuoter's dry-run
reprice/halt behavior — no real credentials, no network. Run before ever
touching the real API: `python3 test_offline.py`.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))

import kill_switch
from quoter_live import LiveQuoter, A_SYM, B_SYM, BR_SYM


class FakeClient:
    """Simulates: 2 stale orders that take 2 cancel rounds to fully clear."""
    def __init__(self, open_after_cancel):
        self.open_after_cancel = list(open_after_cancel)  # list of lists, one per attempt
        self.cancel_calls = 0

    def cancel_all_open_orders(self, symbol):
        self.cancel_calls += 1
        return {"symbol": symbol, "cancelled": True}

    def open_orders(self, symbol):
        idx = min(self.cancel_calls - 1, len(self.open_after_cancel) - 1)
        return self.open_after_cancel[idx]


def test_kill_switch_retries_until_clear():
    kill_switch.VERIFY_DELAY_S = 0.01  # don't actually wait in tests
    client = FakeClient(open_after_cancel=[[{"orderId": "1"}], [{"orderId": "1"}], []])
    result = kill_switch.cancel_all(client, symbols=["DOGEUSD1"])
    assert result["DOGEUSD1"]["remaining_open"] == [], f"expected cleared, got {result}"
    assert result["DOGEUSD1"]["attempts"] == 3, f"expected 3 attempts, got {result['DOGEUSD1']['attempts']}"
    print("PASS: kill_switch.cancel_all retries until verified clear")


def test_kill_switch_gives_up_after_max_attempts():
    kill_switch.VERIFY_DELAY_S = 0.01
    client = FakeClient(open_after_cancel=[[{"orderId": "1"}]] * 5)  # never clears
    result = kill_switch.cancel_all(client, symbols=["DOGEUSD1"])
    assert result["DOGEUSD1"]["remaining_open"] == [{"orderId": "1"}]
    assert result["DOGEUSD1"]["attempts"] == kill_switch.MAX_CANCEL_ATTEMPTS
    print("PASS: kill_switch.cancel_all stops at MAX_CANCEL_ATTEMPTS and reports non-clear")


def test_dry_run_opens_quote_then_holds_inside_band():
    meta = {A_SYM: {"price_precision": 5, "qty_precision": 2, "min_quote_amount": 1.0},
            B_SYM: {"price_precision": 5}, BR_SYM: {"price_precision": 5}}
    fees = {A_SYM: {"maker": 0.0001, "taker": 0.0001},
            B_SYM: {"maker": 0.0, "taker": 0.0005},
            BR_SYM: {"maker": 0.0, "taker": 0.0}}
    q = LiveQuoter(client=None, meta=meta, fees=fees, live=False)
    fair_mid, be_buy, be_sell = 0.08380, 0.083842, 0.083758  # 10bps synthetic window
    t0 = time.time()
    q.on_tick(t0, fair_mid, be_buy, be_sell, raw_spread_bps=32)
    assert q.bid is not None and q.ask is not None, "expected both sides quoted"
    bid0, ask0 = q.bid.price, q.ask.price
    print(f"  opened bid={bid0} ask={ask0}")

    # tiny drift, well inside the 2bps band -> should NOT reprice
    q.on_tick(t0 + 1, fair_mid * 1.00001, be_buy * 1.00001, be_sell * 1.00001, raw_spread_bps=32)
    assert q.bid.price == bid0 and q.ask.price == ask0, "should not reprice on sub-band drift"
    print("PASS: sub-band drift does not reprice")

    # big drift, > 2bps band -> SHOULD reprice
    q.on_tick(t0 + 2, fair_mid * 1.001, be_buy * 1.001, be_sell * 1.001, raw_spread_bps=32)
    assert q.bid.price != bid0 or q.ask.price != ask0, "should reprice on >band drift"
    print("PASS: >band drift triggers reprice")


def test_halt_blocks_new_quotes_but_does_not_crash():
    meta = {A_SYM: {"price_precision": 5, "qty_precision": 2, "min_quote_amount": 1.0},
            B_SYM: {"price_precision": 5}, BR_SYM: {"price_precision": 5}}
    fees = {A_SYM: {"maker": 0.0001, "taker": 0.0001},
            B_SYM: {"maker": 0.0, "taker": 0.0005},
            BR_SYM: {"maker": 0.0, "taker": 0.0}}
    q = LiveQuoter(client=None, meta=meta, fees=fees, live=False)
    kill_switch.set_halt("test")
    try:
        t0 = time.time()
        q.on_tick(t0, 0.0838, 0.083842, 0.083758, raw_spread_bps=32)
        assert q.bid is None and q.ask is None, "should not open quotes while halted"
        print("PASS: HALT file blocks new quotes")
    finally:
        kill_switch.clear_halt()


if __name__ == "__main__":
    test_kill_switch_retries_until_clear()
    test_kill_switch_gives_up_after_max_attempts()
    test_dry_run_opens_quote_then_holds_inside_band()
    test_halt_blocks_new_quotes_but_does_not_crash()
    print("\nALL OFFLINE TESTS PASSED")
