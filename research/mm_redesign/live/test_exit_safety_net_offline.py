"""Offline test for quoter_live.exit_safety_net — no real credentials, no
network. Proves the 2026-09-14 overnight-crash fix: if kill_switch.cancel_all
itself fails (e.g. the MEXC connection drops, as it did that night), the
process must set HALT before it dies, so the next scheduled window's
preflight refuses to launch until a human has verified real state - instead
of silently launching into a book we never confirmed was clean.

Run: python3 test_exit_safety_net_offline.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))

import kill_switch
import quoter_live

# Isolate from the REAL halt file, same convention as test_offline.py - this
# suite must never read or write the actual production HALT.
kill_switch.HALT_FILE = Path(__file__).parent / "TEST_HALT_exit_safety_net_offline_only"
if kill_switch.HALT_FILE.exists():
    kill_switch.HALT_FILE.unlink()


class FakeClientCancelAllRaises:
    """Simulates the real 2026-09-14 failure: cancel_all's underlying REST
    call throws (connection dropped) before it can even tell us whether the
    DELETE landed on MEXC's side."""
    def cancel_all_open_orders(self, symbol):
        raise ConnectionError("Connection aborted (simulated broken pipe)")

    def open_orders(self, symbol):
        raise ConnectionError("Connection aborted (simulated broken pipe)")


class FakeClientCancelAllSucceeds:
    def cancel_all_open_orders(self, symbol):
        return {"symbol": symbol, "cancelled": True}

    def open_orders(self, symbol):
        return []


def test_exit_safety_net_sets_halt_when_cancel_all_fails():
    assert not kill_switch.HALT_FILE.exists(), "test isolation broken - halt file pre-existed"
    kill_switch.MAX_CANCEL_ATTEMPTS = 1  # fail fast, don't wait through retries
    kill_switch.VERIFY_DELAY_S = 0.0

    client = FakeClientCancelAllRaises()
    raised = False
    try:
        quoter_live.exit_safety_net(client, live=True)
    except ConnectionError:
        raised = True

    assert raised, "expected exit_safety_net to re-raise the underlying failure, not swallow it"
    assert kill_switch.HALT_FILE.exists(), "expected HALT to be set when cancel_all itself failed"
    reason = kill_switch.HALT_FILE.read_text()
    assert "cancel_all failed" in reason and "ConnectionError" in reason, f"unexpected halt reason: {reason}"
    print("PASS: exit_safety_net sets HALT and re-raises when cancel_all fails")


def test_exit_safety_net_does_not_set_halt_when_cancel_all_succeeds():
    if kill_switch.HALT_FILE.exists():
        kill_switch.HALT_FILE.unlink()

    client = FakeClientCancelAllSucceeds()
    quoter_live.exit_safety_net(client, live=True)  # should not raise

    assert not kill_switch.HALT_FILE.exists(), "HALT must NOT be set on a clean, confirmed exit"
    print("PASS: exit_safety_net does not set HALT on a clean cancel_all")


def test_exit_safety_net_noop_in_dry_run():
    if kill_switch.HALT_FILE.exists():
        kill_switch.HALT_FILE.unlink()

    quoter_live.exit_safety_net(client=None, live=False)  # must not touch a None client

    assert not kill_switch.HALT_FILE.exists()
    print("PASS: exit_safety_net is a no-op when live=False")


if __name__ == "__main__":
    test_exit_safety_net_sets_halt_when_cancel_all_fails()
    test_exit_safety_net_does_not_set_halt_when_cancel_all_succeeds()
    test_exit_safety_net_noop_in_dry_run()
    if kill_switch.HALT_FILE.exists():
        kill_switch.HALT_FILE.unlink()
    print("\nALL PASS")
