#!/usr/bin/env python3
"""Hedge execution for Bot 2 - MEXC DOGEUSD1 fill -> immediate OKX
DOGE-USDT hedge. Pure logic against a duck-typed OKX client interface
(place_market_order_by_qty/place_market_order_by_quote/order_status -
same shape as Bot 1's MexcRest); no real OKX REST client exists yet - that
gets built at live-wiring time, after this is reviewed. No credentials
here, no network in the tests.

TWO HARD GATES, BUILT IN FROM THE START - this is the direct response to
the standing lesson from Bot 1's bid-only incident (an agreed constraint
that was never translated into an actual code path). Both are structural,
not comments:

  GATE 1 - fill confirmation is RE-VERIFIED HERE, not trusted from the
  caller. execute_hedge() takes a MEXC order_id, not a pre-fetched status
  object - it calls mexc_client.order_status() itself and refuses to touch
  OKX at all unless that call shows a real FILLED/PARTIALLY_FILLED state
  with executedQty > 0. A caller that (by bug, by racing check_fills'
  polling cycle, or by any other path) invokes this before a fill is real
  gets a HedgeNotConfirmedError and zero OKX calls happen - proven in
  test_hedge_okx_offline.py by asserting the fake OKX client's call count
  is exactly 0 in that case, not just that an exception was raised.

  GATE 2 - a sanity bound on the resulting notional, independent of
  whether the fill is "confirmed": if the caller supplies the size it
  originally intended to quote (expected_notional_usd), the hedge refuses
  to fire if the actual fill's notional is wildly outside a sane multiple
  of that (default 5x) - defends against a qty/precision bug silently
  producing an order far larger than intended, rather than trusting
  whatever number comes back from the exchange without question.

WHY PROFITABILITY ISN'T A THIRD GATE HERE: once a MEXC fill is genuinely
confirmed, the hedge must fire unconditionally, profitable-looking or not
at that instant - refusing to hedge to protect a margin threshold would
leave real, unbounded directional inventory sitting exposed, which is
strictly worse than a smaller-or-occasionally-negative realized edge. The
profitability enforcement lives upstream, in mexc_okx_spread.py's
data-validity gate and (once built) balance-aware quoting - not here.

SEQUENTIAL, DATA-DRIVEN, SAME AS BOT 1: the hedge size comes from the
fill's ACTUAL executedQty/cummulativeQuoteQty (re-queried, not estimated),
matching hedge_execution.py's lesson that market-order responses can
report incomplete data in their immediate POST response.
"""
import time
from dataclasses import dataclass


class HedgeNotConfirmedError(Exception):
    """Raised when execute_hedge is called but MEXC's own order status does
    not show a real fill - GATE 1. No OKX call has happened when this is
    raised."""


class HedgeSanityError(Exception):
    """Raised when the fill's notional is outside a sane bound around the
    expected size - GATE 2. No OKX call has happened when this is raised."""


OKX_SYMBOL = "DOGE-USDT"
DEFAULT_SANITY_MULTIPLE = 5.0
MAX_LEG_ATTEMPTS = 3
LEG_RETRY_DELAY_S = 0.5
ORDER_STATUS_POLL_DELAY_S = 0.3
ORDER_STATUS_MAX_POLLS = 5


@dataclass
class HedgeResult:
    success: bool
    mexc_side: str               # 'bid' or 'ask' - which MEXC side filled
    confirmed_qty: float = None
    confirmed_price: float = None
    okx_side: str = None
    okx_received: float = None
    realized_usd1_delta: float = None
    realized_edge_bps: float = None
    failure_stage: str = None
    error: str = None


def _wait_for_fill(client, symbol, order_id):
    status = None
    for _ in range(ORDER_STATUS_MAX_POLLS):
        time.sleep(ORDER_STATUS_POLL_DELAY_S)
        status = client.order_status(symbol, order_id=order_id)
        if status.get("status") not in ("NEW", "PARTIALLY_FILLED"):
            return status
    return status


def _run_okx_leg(okx_client, side, quantity=None, quote_order_qty=None):
    last_error = None
    for attempt in range(1, MAX_LEG_ATTEMPTS + 1):
        try:
            if quote_order_qty is not None:
                resp = okx_client.place_market_order_by_quote(OKX_SYMBOL, side, quote_order_qty)
            else:
                resp = okx_client.place_market_order_by_qty(OKX_SYMBOL, side, quantity)
            order_id = resp.get("orderId")
            status = _wait_for_fill(okx_client, OKX_SYMBOL, order_id)
            if status.get("status") == "FILLED":
                return status, None
            last_error = f"OKX order ended status={status.get('status')}, not FILLED: {status}"
        except Exception as e:  # noqa: BLE001 - deliberately broad, any OKX client error is a retry trigger
            last_error = str(e)
        if attempt < MAX_LEG_ATTEMPTS:
            time.sleep(LEG_RETRY_DELAY_S)
    return None, last_error


def execute_hedge(mexc_client, okx_client, mexc_symbol, mexc_order_id, mexc_side,
                   expected_notional_usd=None, sanity_multiple=DEFAULT_SANITY_MULTIPLE,
                   kill_switch_fn=None, log_fn=None) -> HedgeResult:
    """mexc_side: 'bid' (we bought DOGE, must SELL it on OKX) or 'ask' (we
    sold DOGE, must BUY it back on OKX).
    kill_switch_fn: called with (reason) on any hard failure needing a
    process-level halt - injected rather than imported, so this module has
    zero dependency on a specific kill-switch implementation to be tested.
    log_fn: called with (event_type, **fields) - injected the same way."""
    log = log_fn or (lambda *a, **k: None)
    result = HedgeResult(success=False, mexc_side=mexc_side)

    # --- GATE 1: re-verify the fill ourselves. Zero OKX calls before this passes. ---
    status = mexc_client.order_status(mexc_symbol, order_id=mexc_order_id)
    if status.get("status") not in ("FILLED", "PARTIALLY_FILLED"):
        raise HedgeNotConfirmedError(
            f"refusing to hedge: MEXC order {mexc_order_id} status={status.get('status')!r}, not a real fill")
    filled_qty = float(status.get("executedQty") or 0)
    if filled_qty <= 0:
        raise HedgeNotConfirmedError(
            f"refusing to hedge: MEXC order {mexc_order_id} reports FILLED but executedQty={filled_qty}")
    quote_qty = float(status.get("cummulativeQuoteQty") or status.get("cumulativeQuoteQty") or 0)
    fill_price = quote_qty / filled_qty if filled_qty else 0
    result.confirmed_qty, result.confirmed_price = filled_qty, fill_price

    # --- GATE 2: sanity bound on the confirmed notional, before any OKX call ---
    notional = filled_qty * fill_price
    if expected_notional_usd is not None:
        if notional <= 0 or notional > expected_notional_usd * sanity_multiple:
            raise HedgeSanityError(
                f"refusing to hedge: notional {notional} outside sane bound "
                f"({sanity_multiple}x of expected {expected_notional_usd})")

    log("hedge_fill_confirmed", mexc_side=mexc_side, qty=filled_qty, price=fill_price, notional=notional)

    okx_side = "SELL" if mexc_side == "bid" else "BUY"
    result.okx_side = okx_side
    if mexc_side == "bid":
        status_okx, err = _run_okx_leg(okx_client, "SELL", quantity=filled_qty)
    else:
        # buying back DOGE - size by quote spend (what the MEXC sell actually raised)
        status_okx, err = _run_okx_leg(okx_client, "BUY", quote_order_qty=notional)

    if status_okx is None:
        result.failure_stage, result.error = "okx_leg", err
        log("hedge_okx_leg_failed", mexc_side=mexc_side, error=err,
            NOTE="UNHEDGED position after a confirmed MEXC fill - real exposure")
        if kill_switch_fn:
            kill_switch_fn(f"OKX hedge leg failed after confirmed MEXC fill: {err}")
        return result

    if mexc_side == "bid":
        okx_received = float(status_okx.get("cummulativeQuoteQty") or status_okx.get("cumulativeQuoteQty") or 0)
        result.okx_received = okx_received
        result.realized_usd1_delta = okx_received - notional
    else:
        okx_received = float(status_okx.get("executedQty") or 0)
        result.okx_received = okx_received
        result.realized_usd1_delta = None  # ask-fill path: DOGE replenished, not a direct USD1 delta

    if result.realized_usd1_delta is not None:
        result.realized_edge_bps = (result.realized_usd1_delta / notional * 1e4) if notional else None

    result.success = True
    log("hedge_complete", mexc_side=mexc_side, notional=notional, okx_received=okx_received,
        realized_edge_bps=result.realized_edge_bps)
    return result
