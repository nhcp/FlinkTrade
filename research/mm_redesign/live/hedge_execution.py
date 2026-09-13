#!/usr/bin/env python3
"""Hedge execution for Bot 1 live v3 - flattens a DOGEUSD1 fill through the
two hedge legs (DOGEUSDT, USD1USDT) immediately after it happens.

NOT WIRED IN. quoter_live.py's check_fills() still auto-kills on any real
fill (logs it, halts, cancels, exits) - that behavior is UNTOUCHED. This
module is standalone, independently testable against a fake client, and is
not imported by quoter_live.py. Per explicit instruction: build and
offline-test this now, in parallel with the scheduled live windows, but do
not wire it to real orders or attempt to use it until at least one of those
windows produces a real fill that's been reviewed.

SEQUENTIAL, DATA-DRIVEN, NOT PRE-COMPUTED: leg 2 is sized off the ACTUAL
result of leg 1 (its real executedQty/cummulativeQuoteQty), not an estimate
computed in advance. Two independent reasons this matters:
  1. Market orders can report incomplete data in the immediate POST response
     - confirmed empirically earlier in this project (a real market BUY
       returned origQty='0' in its initial response) - so each leg's result
       is read via order_status() polling after placement, not trusted from
       the placement response alone.
  2. Sizing leg 2 off leg 1's ACTUAL fill (not a pre-trade estimate) means
     minor slippage on leg 1 can't leave USDT dust sitting unconverted or
     cause leg 2 to try spending more than leg 1 actually produced.

TWO HEDGE PATHS, mirroring the two round trips in breakeven_prices()
(shadow_quoter_v2.py / quoter_live.py):

  BID FILL (bought DOGE with USD1, now holding DOGE - flatten it):
    leg1: MARKET SELL the filled DOGE qty on DOGEUSDT -> receive USDT
    leg2: MARKET BUY USD1 on USD1USDT, quoteOrderQty = leg1's ACTUAL
          USDT received -> receive USD1
    realized edge = (USD1 received at the end) - (USD1 spent on the
    original DOGEUSD1 fill). Should be positive - matches what the
    dynamic spread module's bid_margin targeted, if fills are behaving
    as designed.

  ASK FILL (sold DOGE for USD1, need to replenish DOGE inventory):
    leg1: MARKET SELL the received USD1 qty on USD1USDT -> receive USDT
    leg2: MARKET BUY DOGE on DOGEUSDT, quoteOrderQty = leg1's ACTUAL
          USDT received -> receive DOGE
    Included for completeness (symmetry with the bid path) but NOT
    reachable in any currently scheduled window - the ask side is
    disabled (side_disabled) in every live run so far because there's no
    DOGE inventory to sell in the first place.

FAILURE HANDLING - the part that actually matters, since real inventory
risk (not just a resting order) is what's at stake once leg 1 has landed:
  - Each leg retries up to MAX_LEG_ATTEMPTS with a short backoff before
    being treated as failed.
  - leg1 failure = the dangerous case: real, unhedged directional
    inventory (DOGE, for a bid fill) sitting exposed to price movement,
    with nothing further attempted. Logged as a distinct, loud event and
    triggers kill_switch.kill() - which halts new quoting and cancels any
    other resting DOGEUSD1 orders, but CANNOT undo inventory already held.
    That distinction matters: the kill switch protects against taking on
    MORE exposure, not against exposure that already exists. Unwinding an
    actual stuck position after a leg1 failure is a manual decision, not
    something this module attempts automatically (retrying a failing SELL
    into an unknown-reason failure state automatically, unsupervised,
    is a worse idea than stopping and surfacing it clearly).
  - leg2 failure (leg1 succeeded) is logged loudly too but is lower
    urgency - the position at that point is USDT, not DOGE, and USDT is
    not directionally exposed to DOGE price movement.
  - Every attempt, success or failure, is logged with full before/after
    detail and (on success) the realized-vs-predicted edge, specifically
    so a fill can be reviewed against real data before this gets wired in.
"""
import time
from dataclasses import dataclass, field
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))

from mexc_rest import MexcRest, MexcRestError
from logger import log_event
from dynamic_spread import round_to_tick
import kill_switch

DOGE_USDT_SYM = "DOGEUSDT"
USD1_USDT_SYM = "USD1USDT"
MAX_LEG_ATTEMPTS = 3
LEG_RETRY_DELAY_S = 0.5
ORDER_STATUS_POLL_DELAY_S = 0.3
ORDER_STATUS_MAX_POLLS = 5


@dataclass
class HedgeResult:
    success: bool
    path: str                        # 'bid_fill' or 'ask_fill'
    original_side: str
    original_qty: float
    original_price: float
    original_usd1: float             # usd1 spent (bid fill) or received (ask fill) on the DOGEUSD1 fill
    leg1_symbol: str = None
    leg1_side: str = None
    leg1_received: float = None      # actual quote-asset amount received from leg1
    leg2_symbol: str = None
    leg2_side: str = None
    leg2_received: float = None      # actual base-asset amount received from leg2
    realized_usd1_delta: float = None
    realized_edge_bps: float = None
    failure_stage: str = None
    error: str = None
    attempts: dict = field(default_factory=dict)


def _wait_for_fill(client, symbol, order_id):
    status = None
    for _ in range(ORDER_STATUS_MAX_POLLS):
        time.sleep(ORDER_STATUS_POLL_DELAY_S)
        status = client.order_status(symbol, order_id=order_id)
        if status.get("status") != "NEW" and status.get("status") != "PARTIALLY_FILLED":
            return status
    return status


def _run_leg(client, symbol, side, quantity=None, quote_order_qty=None):
    """One market-order leg with retries. Returns (status_dict, error_str) -
    exactly one of the pair is None."""
    last_error = None
    for attempt in range(1, MAX_LEG_ATTEMPTS + 1):
        try:
            if quote_order_qty is not None:
                resp = client.place_market_order_by_quote(symbol, side, quote_order_qty)
            else:
                resp = client.place_market_order_by_qty(symbol, side, quantity)
            order_id = resp.get("orderId")
            status = _wait_for_fill(client, symbol, order_id)
            if status.get("status") == "FILLED":
                return status, None
            last_error = f"order ended status={status.get('status')}, not FILLED: {status}"
        except MexcRestError as e:
            last_error = str(e)
        log_event("hedge_leg_retry", symbol=symbol, side=side, attempt=attempt, error=last_error)
        if attempt < MAX_LEG_ATTEMPTS:
            time.sleep(LEG_RETRY_DELAY_S)
    return None, last_error


def _extract_quote_received(status):
    return float(status.get("cummulativeQuoteQty") or status.get("cumulativeQuoteQty") or 0)


def _extract_base_received(status):
    return float(status.get("executedQty") or 0)


def execute_hedge(client, fill_side, filled_qty, fill_price, meta) -> HedgeResult:
    """meta: {symbol: {"qty_precision": int}} for DOGEUSDT and USD1USDT -
    same shape as quoter_live.py's load_symbol_meta() output."""
    original_usd1 = filled_qty * fill_price
    result = HedgeResult(success=False, path="bid_fill" if fill_side == "bid" else "ask_fill",
                          original_side=fill_side, original_qty=filled_qty, original_price=fill_price,
                          original_usd1=original_usd1)

    if fill_side == "bid":
        sell_qty = round_to_tick(filled_qty, meta[DOGE_USDT_SYM]["qty_precision"], "down")
        result.leg1_symbol, result.leg1_side = DOGE_USDT_SYM, "SELL"
        status1, err1 = _run_leg(client, DOGE_USDT_SYM, "SELL", quantity=str(sell_qty))
        if status1 is None:
            result.failure_stage, result.error = "leg1", err1
            log_event("hedge_leg1_failed", fill_side=fill_side, filled_qty=filled_qty, error=err1,
                       NOTE="UNHEDGED DOGE INVENTORY - real exposure, halting new quotes. "
                            "Does not undo the held position - manual review needed.")
            kres = kill_switch.kill(client, reason=f"hedge leg1 failed: {err1}")
            log_event("kill_switch", trigger="hedge_leg1_failure", result=kres)
            return result
        usdt_received = _extract_quote_received(status1)
        result.leg1_received = usdt_received
        log_event("hedge_leg1_done", symbol=DOGE_USDT_SYM, side="SELL", sell_qty=sell_qty,
                   usdt_received=usdt_received, status=status1)

        result.leg2_symbol, result.leg2_side = USD1_USDT_SYM, "BUY"
        status2, err2 = _run_leg(client, USD1_USDT_SYM, "BUY", quote_order_qty=str(usdt_received))
        if status2 is None:
            result.failure_stage, result.error = "leg2", err2
            log_event("hedge_leg2_failed", usdt_amount=usdt_received, error=err2,
                       NOTE="holding USDT instead of USD1 - lower urgency (stable value) but incomplete")
            kres = kill_switch.kill(client, reason=f"hedge leg2 failed: {err2}")
            log_event("kill_switch", trigger="hedge_leg2_failure", result=kres)
            return result
        usd1_received = _extract_base_received(status2)
        result.leg2_received = usd1_received
        log_event("hedge_leg2_done", symbol=USD1_USDT_SYM, side="BUY", usd1_received=usd1_received, status=status2)

        result.realized_usd1_delta = usd1_received - original_usd1
        result.realized_edge_bps = (result.realized_usd1_delta / original_usd1 * 1e4) if original_usd1 else None
        result.success = True
        log_event("hedge_complete", path="bid_fill", original_usd1=original_usd1, final_usd1=usd1_received,
                   realized_delta=result.realized_usd1_delta, realized_edge_bps=result.realized_edge_bps)
        return result

    else:  # ask fill - not reachable in current scheduled windows, implemented for completeness
        sell_qty = round_to_tick(original_usd1, meta[USD1_USDT_SYM]["qty_precision"], "down")
        result.leg1_symbol, result.leg1_side = USD1_USDT_SYM, "SELL"
        status1, err1 = _run_leg(client, USD1_USDT_SYM, "SELL", quantity=str(sell_qty))
        if status1 is None:
            result.failure_stage, result.error = "leg1", err1
            log_event("hedge_leg1_failed", fill_side=fill_side, error=err1,
                       NOTE="UNHEDGED - holding USD1 instead of intended DOGE inventory, halting")
            kres = kill_switch.kill(client, reason=f"hedge leg1 failed: {err1}")
            log_event("kill_switch", trigger="hedge_leg1_failure", result=kres)
            return result
        usdt_received = _extract_quote_received(status1)
        result.leg1_received = usdt_received
        log_event("hedge_leg1_done", symbol=USD1_USDT_SYM, side="SELL", sell_qty=sell_qty,
                   usdt_received=usdt_received, status=status1)

        result.leg2_symbol, result.leg2_side = DOGE_USDT_SYM, "BUY"
        status2, err2 = _run_leg(client, DOGE_USDT_SYM, "BUY", quote_order_qty=str(usdt_received))
        if status2 is None:
            result.failure_stage, result.error = "leg2", err2
            log_event("hedge_leg2_failed", usdt_amount=usdt_received, error=err2)
            kres = kill_switch.kill(client, reason=f"hedge leg2 failed: {err2}")
            log_event("kill_switch", trigger="hedge_leg2_failure", result=kres)
            return result
        doge_received = _extract_base_received(status2)
        result.leg2_received = doge_received
        log_event("hedge_leg2_done", symbol=DOGE_USDT_SYM, side="BUY", doge_received=doge_received, status=status2)
        result.success = True
        log_event("hedge_complete", path="ask_fill", original_usd1=original_usd1, doge_replenished=doge_received)
        return result
