#!/usr/bin/env python3
"""One-off funding conversion: USDT -> USD1, to fund a bid-only first test
on DOGEUSD1 (which settles in USD1, not USDT). This is deliberately NOT
part of quoter_live.py's --live gate - it's a single, explicitly-approved
real trade on USD1USDT, not the quoting bot going live. Not reusable as a
general tool; hardcoded to this one purpose.

Usage: python3 convert_funding.py 18
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import mexc_env
from mexc_rest import MexcRest, MexcRestError
from logger import log_event

SYMBOL = "USD1USDT"


def main():
    if len(sys.argv) != 2:
        print("Usage: python3 convert_funding.py <usdt_amount>")
        sys.exit(1)
    usdt_amount = sys.argv[1]

    creds = mexc_env.load_credentials()
    client = MexcRest(creds["api_key"], creds["api_secret"])

    acct = client.account()
    usdt_before = next((b for b in acct["balances"] if b["asset"] == "USDT"), {"free": "0"})
    usd1_before = next((b for b in acct["balances"] if b["asset"] == "USD1"), {"free": "0"})
    print(f"BEFORE: USDT free={usdt_before['free']}  USD1 free={usd1_before['free']}")

    print(f"\nPLAN: MARKET BUY {SYMBOL} with quoteOrderQty={usdt_amount} USDT "
          f"(spends exactly {usdt_amount} USDT, receives USD1 at current market price)")
    confirm = input("Type EXACTLY 'convert' to submit this real order, anything else cancels: ")
    if confirm.strip() != "convert":
        print("Cancelled, nothing submitted.")
        sys.exit(0)

    try:
        resp = client.place_market_order_by_quote(SYMBOL, "BUY", usdt_amount)
    except MexcRestError as e:
        log_event("order_rejected", symbol=SYMBOL, side="BUY", quote_order_qty=usdt_amount, error=str(e))
        print(f"ORDER REJECTED: {e}")
        sys.exit(1)

    log_event("order_placed", symbol=SYMBOL, side="BUY", quote_order_qty=usdt_amount, response=resp)
    print(f"\nORDER RESPONSE:\n{resp}")

    acct_after = client.account()
    usdt_after = next((b for b in acct_after["balances"] if b["asset"] == "USDT"), {"free": "0"})
    usd1_after = next((b for b in acct_after["balances"] if b["asset"] == "USD1"), {"free": "0"})
    print(f"\nAFTER:  USDT free={usdt_after['free']}  USD1 free={usd1_after['free']}")
    log_event("connectivity_check", stage="post_conversion_balances",
              usdt_free=usdt_after["free"], usd1_free=usd1_after["free"])


if __name__ == "__main__":
    main()
