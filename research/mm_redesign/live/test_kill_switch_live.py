#!/usr/bin/env python3
"""One-off, explicitly-authorized test: place one tiny real resting order on
DOGEUSD1, well away from market (so it cannot fill during the test), then
verify kill_switch.py actually cancels it and confirms the book is empty
afterward. This is the one gap offline/mocked tests couldn't cover - the
real cancel path against a real order. Not reusable; hardcoded to this one
purpose. Run once, report the result.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))
import requests
import mexc_env
from mexc_rest import MexcRest, MexcRestError
import kill_switch
from dynamic_spread import round_to_tick

SYMBOL = "DOGEUSD1"
PRICE_PRECISION = 5
QTY_PRECISION = 2
SAFETY_MARGIN = 0.05  # rest 5% below best bid - cannot realistically fill during this test


def main():
    creds = mexc_env.load_credentials()
    client = MexcRest(creds["api_key"], creds["api_secret"])

    print("=== BEFORE ===")
    before = client.open_orders(SYMBOL)
    print(f"open orders on {SYMBOL}: {before}")
    assert before == [], "expected a clean book before starting - aborting, investigate first"

    bk = requests.get("https://api.mexc.com/api/v3/ticker/bookTicker",
                       params={"symbol": SYMBOL}, timeout=10).json()
    best_bid = float(bk["bidPrice"])
    price = round_to_tick(best_bid * (1 - SAFETY_MARGIN), PRICE_PRECISION, "down")
    qty = round_to_tick(1.05 / price, QTY_PRECISION, "up")  # ~$1.05 notional, above MEXC's $1 min
    notional = round(qty * price, 4)
    print(f"\nbest_bid={best_bid}  resting test price={price} ({SAFETY_MARGIN*100:.0f}% below best bid, "
          f"cannot cross)  qty={qty}  notional=${notional}")

    print("\n=== PLACING TEST ORDER ===")
    t_place = time.time()
    resp = client.place_limit_order(SYMBOL, "BUY", str(qty), str(price),
                                     client_order_id=f"killtest-{int(t_place)}", order_type="LIMIT_MAKER")
    print(f"place response: {resp}")
    order_id = resp["orderId"]

    time.sleep(1.0)
    mid_state = client.open_orders(SYMBOL)
    print(f"\n=== CONFIRMED RESTING (before kill) ===")
    print(f"open orders on {SYMBOL}: {mid_state}")
    assert any(o["orderId"] == order_id for o in mid_state), "test order not showing as open - unexpected"

    print("\n=== TRIGGERING KILL SWITCH ===")
    t_kill = time.time()
    result = kill_switch.kill(client, reason="kill-switch-vs-real-order verification test")
    t_done = time.time()
    print(f"kill_switch.kill() result:\n{result}")
    print(f"\ntime from kill trigger to confirmed result: {t_done - t_kill:.2f}s")

    print("\n=== AFTER ===")
    after = client.open_orders(SYMBOL)
    print(f"open orders on {SYMBOL}: {after}")
    print(f"\nRESULT: {'PASS - book confirmed empty' if after == [] else 'FAIL - order still present'}")

    kill_switch.clear_halt()  # this test intentionally triggered halt; clear it so it doesn't linger
    print("HALT cleared (this test's halt, not a real trading halt).")


if __name__ == "__main__":
    main()
