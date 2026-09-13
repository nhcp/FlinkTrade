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
import quoter_live
from quoter_live import LiveQuoter, A_SYM, B_SYM, BR_SYM
from mexc_rest import MexcRestError

# Isolate from the REAL halt file - this suite must never read or write the
# actual production HALT (kept set deliberately after the 2026-09-13
# incident, per explicit instruction, until the user clears it themselves).
# Redirecting the module-level path is enough: kill_switch's functions read
# kill_switch.HALT_FILE dynamically at call time, not at import time.
kill_switch.HALT_FILE = Path(__file__).parent / "TEST_HALT_offline_tests_only"
if kill_switch.HALT_FILE.exists():
    kill_switch.HALT_FILE.unlink()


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


class FakeInsufficientBalanceClient:
    """LIVE-mode client stand-in with zero DOGE/USD1: proves open_side()
    checks balance BEFORE calling the exchange, per the 2026-09-13 incident
    (95 rejections in ~40s from an ask side with no DOGE to back it,
    retried every tick with no circuit breaker). place_limit_order raising
    on any call is the test assertion itself - if balance-awareness is
    broken, this test fails loudly instead of silently passing."""
    def __init__(self, balances):
        self.balances = balances
        self.place_calls = 0

    def account(self):
        return {"balances": [{"asset": k, "free": str(v)} for k, v in self.balances.items()]}

    def place_limit_order(self, *a, **kw):
        self.place_calls += 1
        raise AssertionError("place_limit_order called despite insufficient balance - balance check is broken")

    def cancel_all_open_orders(self, symbol):
        return {"symbol": symbol, "cancelled": True}

    def open_orders(self, symbol):
        return []


def _live_meta_fees():
    meta = {A_SYM: {"price_precision": 5, "qty_precision": 2, "min_quote_amount": 1.0},
            B_SYM: {"price_precision": 5}, BR_SYM: {"price_precision": 5}}
    fees = {A_SYM: {"maker": 0.0001, "taker": 0.0001},
            B_SYM: {"maker": 0.0, "taker": 0.0005},
            BR_SYM: {"maker": 0.0, "taker": 0.0}}
    return meta, fees


def test_balance_aware_skip_no_api_call():
    kill_switch.VERIFY_DELAY_S = 0.01
    meta, fees = _live_meta_fees()
    client = FakeInsufficientBalanceClient({"USD1": 0.0, "DOGE": 0.0, "USDT": 5.0})
    q = LiveQuoter(client=client, meta=meta, fees=fees, live=True)
    q.refresh_balances(time.time(), force=True)

    t0 = time.time()
    q.on_tick(t0, 0.08380, 0.083842, 0.083758, raw_spread_bps=32)

    assert client.place_calls == 0, f"expected 0 real order attempts, got {client.place_calls}"
    assert q.bid is None and q.ask is None, "should not track a resting order that was never placed"
    assert q.consecutive_rejections["bid"] == 1 and q.consecutive_rejections["ask"] == 1, \
        f"expected 1 rejection recorded each side, got {q.consecutive_rejections}"
    print("PASS: insufficient balance skips the order with zero real API calls, streak recorded")


class FakeRejectingClient:
    """Balance is fine (has_capacity passes) but the exchange itself rejects
    every order for some OTHER reason - the genuinely unexpected case the
    full-process circuit breaker exists for, as opposed to insufficient
    balance (see test_insufficient_balance_disables_side_only, which is the
    other outcome and must NOT trip this)."""
    def __init__(self):
        self.place_calls = 0

    def account(self):
        return {"balances": [{"asset": "USD1", "free": "1000"}, {"asset": "DOGE", "free": "1000"}]}

    def place_limit_order(self, *a, **kw):
        self.place_calls += 1
        raise MexcRestError("HTTP 400: {'msg': 'Something genuinely wrong', 'code': 99999}")

    def cancel_all_open_orders(self, symbol):
        return {"symbol": symbol, "cancelled": True}

    def open_orders(self, symbol):
        return []


def test_insufficient_balance_disables_side_only_does_not_halt():
    """The bug this fixes: a permanently-unfunded side (e.g. a deliberate
    bid-only test) used to trip the SAME full-process kill as a genuine
    error, which would have killed the working bid side too. Insufficient
    balance must disable only the affected side and leave the process (and
    the other side) running."""
    meta, fees = _live_meta_fees()
    client = FakeInsufficientBalanceClient({"USD1": 0.0, "DOGE": 0.0})
    q = LiveQuoter(client=client, meta=meta, fees=fees, live=True)
    q.refresh_balances(time.time(), force=True)

    t0 = time.time()
    for i in range(quoter_live.MAX_CONSECUTIVE_REJECTIONS + 2):
        q.on_tick(t0 + i, 0.08380, 0.083842, 0.083758, raw_spread_bps=32)  # must NOT raise SystemExit

    assert q.side_disabled["bid"] and q.side_disabled["ask"], \
        f"expected both sides disabled after repeated insufficient balance, got {q.side_disabled}"
    assert not kill_switch.is_halted(), "insufficient balance must not halt the whole process"
    assert client.place_calls == 0, "still zero real order attempts - disabled sides stop trying at all"
    print("PASS: repeated insufficient balance disables the affected side(s) only, process keeps running")


def test_genuine_rejection_still_trips_full_circuit_breaker():
    kill_switch.VERIFY_DELAY_S = 0.01
    meta, fees = _live_meta_fees()
    client = FakeRejectingClient()
    q = LiveQuoter(client=client, meta=meta, fees=fees, live=True)
    q.refresh_balances(time.time(), force=True)

    t0 = time.time()
    tripped = False
    for i in range(quoter_live.MAX_CONSECUTIVE_REJECTIONS + 2):
        try:
            q.on_tick(t0 + i, 0.08380, 0.083842, 0.083758, raw_spread_bps=32)
        except SystemExit:
            tripped = True
            break
    assert tripped, f"circuit breaker never tripped after {quoter_live.MAX_CONSECUTIVE_REJECTIONS + 2} genuine rejections"
    assert kill_switch.is_halted(), "a genuine repeated rejection reason must still halt the whole process"
    kill_switch.clear_halt()
    print(f"PASS: {quoter_live.MAX_CONSECUTIVE_REJECTIONS} consecutive NON-balance rejections still halts everything")


def test_successful_open_resets_rejection_streak():
    meta, fees = _live_meta_fees()
    client = FakeInsufficientBalanceClient({"USD1": 0.0, "DOGE": 0.0})  # bid will fail (no USD1)
    q = LiveQuoter(client=client, meta=meta, fees=fees, live=True)
    q.consecutive_rejections["bid"] = quoter_live.MAX_CONSECUTIVE_REJECTIONS - 1  # one away from tripping
    q.record_success("bid")
    assert q.consecutive_rejections["bid"] == 0, "a successful open must reset the streak, not just decrement it"
    print("PASS: record_success resets the rejection streak to zero")


if __name__ == "__main__":
    test_kill_switch_retries_until_clear()
    test_kill_switch_gives_up_after_max_attempts()
    test_dry_run_opens_quote_then_holds_inside_band()
    test_halt_blocks_new_quotes_but_does_not_crash()
    test_balance_aware_skip_no_api_call()
    test_insufficient_balance_disables_side_only_does_not_halt()
    test_genuine_rejection_still_trips_full_circuit_breaker()
    test_successful_open_resets_rejection_streak()
    if kill_switch.HALT_FILE.exists():
        kill_switch.HALT_FILE.unlink()
    print("\nALL OFFLINE TESTS PASSED")
    print(f"(real HALT file at {Path(__file__).parent / 'HALT'} was never touched by this suite)")
