#!/usr/bin/env python3
"""The real kill switch for Bot 1 live v3 — DOGEUSD1 only.

Explicitly built to fix the gap in the existing production kill switch on
credentials 39/42, which only blocks NEW entries and leaves resting
orders open (this is what caused a real problem when disconnecting those
credentials). This one does both, in order, and does not report success
until it has VERIFIED zero open orders remain:

  1. set_halt()    - writes a HALT file. quoter_live.py checks for this
                      before every new quote/reprice and refuses to place
                      anything while it exists. Local, instant, no network
                      call, cannot fail even if MEXC is unreachable.
  2. cancel_all()  - calls DELETE /api/v3/openOrders for the symbol, then
                      re-queries GET /api/v3/openOrders to confirm the
                      book is actually empty. Retries up to
                      MAX_CANCEL_ATTEMPTS times if anything remains
                      (covers the case where a new fill or repost race
                      lands between the cancel and the verification read).

Trigger this with:  python3 kill_switch.py "reason for the record"
It sets HALT and cancels regardless of whether quoter_live.py is
currently running - safe to run any time, from any terminal, without
coordinating with the bot process.
"""
import sys
import time
import json
from pathlib import Path

import mexc_env
from mexc_rest import MexcRest, MexcRestError
from logger import log_event

HERE = Path(__file__).parent
HALT_FILE = HERE / "HALT"
SYMBOLS = ["DOGEUSD1"]  # extend here if hedge legs ever carry resting orders too
MAX_CANCEL_ATTEMPTS = 3
VERIFY_DELAY_S = 1.0


def is_halted():
    return HALT_FILE.exists()


def set_halt(reason=""):
    HALT_FILE.write_text(json.dumps({"ts": time.time(), "reason": reason}))
    log_event("halt", reason=reason)


def clear_halt():
    """Deliberate, separate action — never called automatically. Resuming
    after a kill is a decision, not a side effect of anything in this file."""
    if HALT_FILE.exists():
        HALT_FILE.unlink()
    log_event("halt_cleared")


def cancel_all(client: MexcRest, symbols=None):
    symbols = symbols or SYMBOLS
    per_symbol = {}
    for sym in symbols:
        attempt = 0
        remaining = None
        last_error = None
        while attempt < MAX_CANCEL_ATTEMPTS:
            attempt += 1
            try:
                cancel_resp = client.cancel_all_open_orders(sym)
            except MexcRestError as e:
                last_error = str(e)
                cancel_resp = None
            time.sleep(VERIFY_DELAY_S)
            try:
                remaining = client.open_orders(sym)
            except MexcRestError as e:
                last_error = str(e)
                remaining = None
            per_symbol[sym] = {
                "attempts": attempt, "cancel_response": cancel_resp,
                "remaining_open": remaining, "error": last_error,
            }
            if remaining == []:
                break
        log_event("kill_switch", symbol=sym, attempts=attempt,
                   remaining_open=remaining, error=last_error)
    return per_symbol


def kill(client: MexcRest, reason="manual kill"):
    set_halt(reason)
    per_symbol = cancel_all(client)
    all_clear = all(v.get("remaining_open") == [] for v in per_symbol.values())
    return {"halted": True, "all_clear": all_clear, "per_symbol": per_symbol}


def check_only(client: MexcRest, symbols=None):
    """Read-only: what's actually open right now, no cancel, no halt.
    Safe to run anytime, including before the .env key exists (it'll just
    fail clearly) or with zero open orders (the common case pre-launch)."""
    symbols = symbols or SYMBOLS
    return {sym: client.open_orders(sym) for sym in symbols}


if __name__ == "__main__":
    creds = mexc_env.load_credentials()
    client = MexcRest(creds["api_key"], creds["api_secret"])
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        print(json.dumps(check_only(client), indent=2, default=str))
        sys.exit(0)
    reason = sys.argv[1] if len(sys.argv) > 1 else "manual CLI kill, no reason given"
    result = kill(client, reason)
    print(json.dumps(result, indent=2, default=str))
    sys.exit(0 if result["all_clear"] else 1)
