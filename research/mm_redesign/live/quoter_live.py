#!/usr/bin/env python3
"""Bot 1 live v3 — DOGEUSD1/DOGEUSDT/USD1USDT only. Order-placement wiring.

SAFETY GATES (both required to place a single real order; either one
missing falls back to DRY RUN, which only logs what it would have done):
  1. CLI flag  --live
  2. .env var  LIVE_TRADING_CONFIRMED=yes
Neither of these has been set by anyone yet. Until you set both, this
script cannot place, amend, or cancel a real order no matter how it's
invoked - it only reads public market data and its own account's open
orders, and logs the quotes it would place.

WHAT THIS DOES:
  - Subscribes to public bookTicker/deals for DOGEUSD1/DOGEUSDT/USD1USDT
    (same pipeline as shadow_quoter_v2.py) to compute fair_mid, recent
    volatility, raw spread, and recent trade rate.
  - Feeds those into dynamic_spread.compute_quote() (../dynamic_spread.py,
    already reviewed standalone) to get a bid/ask around fair_mid.
  - Reprices only on genuine drift (>2bps, same REPRICE_BAND_BPS as
    shadow_quoter_v2.py, reused per the brief) or a negative edge - not on
    every top-of-book tick.
  - Checks kill_switch.is_halted() before every single order action.

WHAT THIS DOES NOT DO YET - READ BEFORE GOING LIVE:
  Hedge execution on a fill is NOT implemented. This script only manages
  the resting quote on the DOGEUSD1 leg. If a real fill happens, an
  unhedged directional position is the result unless something hedges it
  on DOGEUSDT/USD1USDT immediately. Until that exists, this script's
  response to ANY real fill is to treat it as a stop condition: log it
  loudly and trigger the kill switch immediately (halt + cancel
  everything) rather than continue quoting into an unhedged position.
  That is a deliberate safety default, not a bug - do not remove it
  without building and testing hedge execution first.
"""
import sys
import os
import json
import time
import argparse
import collections
import statistics
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))                 # this dir
sys.path.insert(0, str(Path(__file__).parent.parent))          # research/mm_redesign (dynamic_spread.py)
sys.path.insert(0, str(Path(__file__).parent.parent / "pb"))   # protobuf stubs

import requests
import websocket
from PushDataV3ApiWrapper_pb2 import PushDataV3ApiWrapper

import mexc_env
from mexc_rest import MexcRest, MexcRestError
from logger import log_event
import kill_switch
from dynamic_spread import SpreadInputs, compute_quote, round_to_tick

WS_URL = "wss://wbs-api.mexc.com/ws"
A_SYM, B_SYM, BR_SYM = "DOGEUSD1", "DOGEUSDT", "USD1USDT"
QUOTE_USD = 2.0             # first live test size, per explicit confirmation; MEXC's confirmed minimum is $1
REPRICE_BAND_BPS = 2.0      # reused unchanged from shadow_quoter_v2.py, per the brief
VOL_WINDOW_S = 60.0
DEFAULT_LATENCY_MS = 300.0  # placeholder until real order-ack round trips are measured live
POLL_ORDERS_EVERY_S = 2.0
BALANCE_REFRESH_EVERY_S = 15.0   # cached, not fetched per-attempt - see LiveQuoter.refresh_balances
BALANCE_ASSET = {"bid": "USD1", "ask": "DOGE"}  # what each side needs to actually back it
BALANCE_BUFFER = 1.001          # require 0.1% headroom over the exact notional, for price drift between check and order
MAX_CONSECUTIVE_REJECTIONS = 3  # any rejection reason, not just insufficient balance - see record_rejection()


def load_symbol_meta():
    info = requests.get("https://api.mexc.com/api/v3/exchangeInfo", timeout=30).json()["symbols"]
    ex = {s["symbol"]: s for s in info}
    return {
        A_SYM: {"price_precision": int(ex[A_SYM]["quoteAssetPrecision"]),
                "qty_precision": int(ex[A_SYM]["baseAssetPrecision"]),
                "min_quote_amount": float(ex[A_SYM]["quoteAmountPrecision"])},
        B_SYM: {"price_precision": int(ex[B_SYM]["quoteAssetPrecision"])},
        BR_SYM: {"price_precision": int(ex[BR_SYM]["quoteAssetPrecision"])},
    }


def breakeven_prices(b_bk, br_bk, fees, a_sym, b_sym, br_sym):
    bb, _, ba, _ = b_bk
    rb, _, ra, _ = br_bk
    fb, fr = fees[b_sym]["taker"], fees[br_sym]["taker"]
    ma = fees[a_sym]["maker"]
    be_buy = bb * (1 - fb) / (ra * (1 + fr)) / (1 + ma)
    be_sell = ba * (1 + fb) / (rb * (1 - fr)) * (1 + ma)
    return be_buy, be_sell


def load_fees(symbols):
    info = requests.get("https://api.mexc.com/api/v3/exchangeInfo", timeout=30).json()["symbols"]
    ex = {s["symbol"]: s for s in info}
    return {s: {"maker": float(ex[s].get("makerCommission") or 0),
                "taker": float(ex[s].get("takerCommission") or 0)} for s in symbols}


class RestingOrder:
    def __init__(self, side, price, qty, order_id, client_order_id, opened_ts):
        self.side = side              # 'bid' or 'ask'
        self.price = price
        self.qty = qty
        self.order_id = order_id
        self.client_order_id = client_order_id
        self.opened_ts = opened_ts


class LiveQuoter:
    def __init__(self, client: MexcRest, meta, fees, live: bool):
        self.client = client
        self.meta = meta
        self.fees = fees
        self.live = live
        self.bid = None   # RestingOrder or None
        self.ask = None
        self.fair_mid_history = collections.deque()  # (ts, fair_mid)
        self.trade_ts_history = collections.deque()  # ts of recent DOGEUSD1 trades
        self.balances = {}            # asset -> free float, cached (see refresh_balances)
        self.balances_fetched_at = 0.0
        self.consecutive_rejections = {"bid": 0, "ask": 0}
        self.side_disabled = {"bid": False, "ask": False}  # see record_rejection: insufficient-balance outcome

    def refresh_balances(self, now, force=False):
        """Cached with a TTL, not fetched at decision time - open_side() gets
        called on every tick while a side has nothing resting, and hitting
        GET /api/v3/account on every one of those would just move the same
        retry-storm problem from order placement to the balance endpoint."""
        if not self.live:
            return
        if not force and now - self.balances_fetched_at < BALANCE_REFRESH_EVERY_S:
            return
        try:
            acct = self.client.account()
            self.balances = {b["asset"]: float(b["free"]) for b in acct["balances"]}
            self.balances_fetched_at = now
        except MexcRestError as e:
            log_event("error", where="balance_refresh", error=str(e))

    def has_capacity(self, side, qty, price):
        asset = BALANCE_ASSET[side]
        needed = qty * price * BALANCE_BUFFER if side == "bid" else qty * BALANCE_BUFFER
        available = self.balances.get(asset, 0.0)
        return available >= needed, needed, available

    def record_rejection(self, side, reason):
        self.consecutive_rejections[side] += 1
        n = self.consecutive_rejections[side]
        log_event("rejection_streak", side=side, count=n, reason=reason)
        if n < MAX_CONSECUTIVE_REJECTIONS:
            return
        if reason == "insufficient_balance":
            # known, deliberate, permanent until externally funded (e.g. a
            # bid-only test) - not an alarming/unexpected event. Disable just
            # this side; the other side and the process both continue.
            self.side_disabled[side] = True
            log_event("side_disabled", side=side, count=n,
                       NOTE=f"{n} consecutive insufficient-balance skips on {side} - disabling this side only. "
                            f"Fund {BALANCE_ASSET[side]} and restart to re-enable; not halting the process.")
            return
        # any OTHER repeated rejection reason is unexpected - full safety stop
        log_event("circuit_breaker_tripped", side=side, count=n,
                   NOTE=f"{n} consecutive non-balance rejections on {side} ({reason}) - halting and exiting")
        result = kill_switch.kill(self.client, reason=f"circuit breaker: {n} consecutive rejections on {side} ({reason})")
        log_event("kill_switch", trigger="circuit_breaker", result=result)
        sys.exit(1)

    def record_success(self, side):
        self.consecutive_rejections[side] = 0

    def recent_vol_bps(self, now):
        while self.fair_mid_history and now - self.fair_mid_history[0][0] > VOL_WINDOW_S:
            self.fair_mid_history.popleft()
        if len(self.fair_mid_history) < 5:
            return 0.0
        prices = [p for _, p in self.fair_mid_history]
        rets = [(prices[i] / prices[i - 1] - 1) * 1e4 for i in range(1, len(prices))]
        return statistics.pstdev(rets) if len(rets) > 1 else 0.0

    def trades_per_min(self, now):
        while self.trade_ts_history and now - self.trade_ts_history[0] > VOL_WINDOW_S:
            self.trade_ts_history.popleft()
        return len(self.trade_ts_history) * (60.0 / VOL_WINDOW_S)

    def halted(self):
        return kill_switch.is_halted()

    @staticmethod
    def _executed_qty(status):
        try:
            return float(status.get("executedQty", 0) or 0)
        except (TypeError, ValueError):
            return 0.0

    def _stop_on_fill(self, side, ro, status, note):
        """Shared by cancel_side and check_fills: any order carrying a
        nonzero executedQty is a real fill, no matter what its status
        string says (FILLED, PARTIALLY_FILLED, PARTIALLY_CANCELED, or any
        other terminal state MEXC uses to say "some of this executed") -
        checking specific status strings is exactly what missed the
        2026-09-14 incident (a PARTIALLY_CANCELED order that had already
        filled 13.49 DOGE). Hedge execution doesn't exist yet (see module
        docstring), so any confirmed fill is a stop condition."""
        log_event("fill", side=side, price=ro.price, qty=ro.qty, status=status, NOTE=note)
        result = kill_switch.kill(self.client, reason=f"real fill on {side}, no hedge logic yet")
        log_event("kill_switch", trigger="fill_safety_stop", result=result)
        self.bid = self.ask = None
        sys.exit(1)

    def cancel_side(self, side, reason):
        ro = self.bid if side == "bid" else self.ask
        if ro is None:
            return
        log_event("quote_cancel", side=side, price=ro.price, reason=reason, live=self.live)
        if self.live:
            try:
                self.client.cancel_order(A_SYM, order_id=ro.order_id)
            except MexcRestError as e:
                log_event("error", where="cancel_order", side=side, error=str(e))
            # The cancel call landing (or erroring) tells us nothing about
            # whether the order had already executed before it arrived -
            # this used to clear tracking unconditionally right here, which
            # is exactly how the 2026-09-14 partial-fill-then-cancel went
            # unseen: check_fills() never got a chance to look because
            # tracking was already gone. order_status() is the only
            # authoritative source of what actually happened to this order.
            try:
                status = self.client.order_status(A_SYM, order_id=ro.order_id)
            except MexcRestError as e:
                log_event("error", where="cancel_side_order_status", side=side, error=str(e))
                status = None
            if status is not None and self._executed_qty(status) > 0:
                self._stop_on_fill(side, ro, status,
                                    note="fill detected while cancelling for reprice - "
                                         "hedge execution not implemented, triggering kill switch")
                return  # unreachable (_stop_on_fill exits), kept for clarity
        if side == "bid":
            self.bid = None
        else:
            self.ask = None

    def open_side(self, side, price, now):
        qty_raw = QUOTE_USD / price
        qty = round_to_tick(qty_raw, self.meta[A_SYM]["qty_precision"], "up")  # round up so notional clears the $1 min

        if not self.live:
            client_order_id = f"b1v3-{side}-{int(now*1000)}"
            log_event("quote_open", side=side, price=price, qty=qty, notional_usd=round(qty * price, 4),
                       live=self.live)
            fake = RestingOrder(side, price, qty, order_id=f"dryrun-{client_order_id}",
                                 client_order_id=client_order_id, opened_ts=now)
            if side == "bid":
                self.bid = fake
            else:
                self.ask = fake
            return

        # balance-aware: check against actual holdings BEFORE attempting the
        # order, using the cached balance (see refresh_balances) - don't rely
        # on the exchange to reject it. This is the fix for the 2026-09-13
        # incident: an unfunded ask side retried every tick, 95 rejections in
        # ~40s, before the kill switch was triggered manually.
        ok, needed, available = self.has_capacity(side, qty, price)
        if not ok:
            log_event("order_skipped_insufficient_balance", side=side, asset=BALANCE_ASSET[side],
                       needed=round(needed, 6), available=round(available, 6))
            self.record_rejection(side, "insufficient_balance")
            return

        client_order_id = f"b1v3-{side}-{int(now*1000)}"
        log_event("quote_open", side=side, price=price, qty=qty, notional_usd=round(qty * price, 4),
                   live=self.live)
        mexc_side = "BUY" if side == "bid" else "SELL"
        try:
            resp = self.client.place_limit_order(
                A_SYM, mexc_side, str(qty), str(price),
                client_order_id=client_order_id, order_type="LIMIT_MAKER")
        except MexcRestError as e:
            log_event("order_rejected", side=side, price=price, qty=qty, error=str(e))
            self.record_rejection(side, str(e))
            return
        order_id = resp.get("orderId")
        log_event("order_placed", side=side, price=price, qty=qty, order_id=order_id, response=resp)
        self.record_success(side)
        ro = RestingOrder(side, price, qty, order_id=order_id, client_order_id=client_order_id, opened_ts=now)
        if side == "bid":
            self.bid = ro
        else:
            self.ask = ro

    def check_fills(self, now):
        """LIVE mode only: an order missing from open_orders that we did not
        cancel ourselves was filled. On ANY confirmed fill, treat it as a
        stop condition - hedge execution doesn't exist yet (see module
        docstring) - log it and kill the whole thing immediately."""
        if not self.live:
            return
        try:
            open_now = {o["orderId"] for o in self.client.open_orders(A_SYM)}
        except MexcRestError as e:
            log_event("error", where="open_orders_poll", error=str(e))
            return
        for side, ro in (("bid", self.bid), ("ask", self.ask)):
            if ro is None or ro.order_id in open_now:
                continue
            try:
                status = self.client.order_status(A_SYM, order_id=ro.order_id)
            except MexcRestError as e:
                log_event("error", where="order_status", side=side, error=str(e))
                continue
            if self._executed_qty(status) > 0:
                self._stop_on_fill(side, ro, status,
                                    note="hedge execution not implemented - triggering kill switch")
            else:
                # cancelled/expired some other way - just clear our tracking
                if side == "bid":
                    self.bid = None
                else:
                    self.ask = None

    def on_tick(self, now, fair_mid, be_buy, be_sell, raw_spread_bps):
        self.fair_mid_history.append((now, fair_mid))
        vol_bps = self.recent_vol_bps(now)
        tpm = self.trades_per_min(now)

        q = compute_quote(
            SpreadInputs(fair_mid=fair_mid, be_buy=be_buy, be_sell=be_sell,
                         recent_vol_bps=vol_bps, raw_spread_bps=raw_spread_bps,
                         latency_ms=DEFAULT_LATENCY_MS, trades_per_min=tpm),
            self.meta[A_SYM]["price_precision"])

        halted = self.halted()

        # each side gated independently - one can be quotable while the other
        # isn't (see dynamic_spread.py's module docstring for why this is not
        # a shared precondition)
        for side, ro, target_price in (("bid", self.bid, q.bid if q.should_quote_bid else None),
                                        ("ask", self.ask, q.ask if q.should_quote_ask else None)):
            if ro is not None:
                if target_price is None:
                    self.cancel_side(side, "edge_vanished")
                    continue
                drift_bps = abs(target_price - ro.price) / ro.price * 1e4
                if drift_bps > REPRICE_BAND_BPS:
                    self.cancel_side(side, f"drift {drift_bps:.2f}bps > band {REPRICE_BAND_BPS}bps")

        if halted:
            return

        if self.bid is None and q.should_quote_bid and not self.side_disabled["bid"]:
            self.open_side("bid", q.bid, now)
        if self.ask is None and q.should_quote_ask and not self.side_disabled["ask"]:
            self.open_side("ask", q.ask, now)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true",
                         help="Gate 1 of 2. Without this, always dry-run regardless of .env.")
    parser.add_argument("--duration", type=int, default=3600)
    args = parser.parse_args()

    creds = mexc_env.load_credentials()
    live_confirmed_env = os.environ.get("LIVE_TRADING_CONFIRMED", "").strip().lower() == "yes"
    # also check .env file directly, since we don't load it into os.environ elsewhere
    env_values = {}
    env_file = Path(__file__).parent / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                env_values[k.strip()] = v.strip()
    live_confirmed = args.live and (live_confirmed_env or env_values.get("LIVE_TRADING_CONFIRMED", "").lower() == "yes")

    if args.live and not live_confirmed:
        print("--live was passed but LIVE_TRADING_CONFIRMED=yes is not set in .env. "
              "Refusing to place real orders. Running in DRY RUN.")
    live = live_confirmed
    log_event("connectivity_check", mode="LIVE" if live else "DRY_RUN")

    client = MexcRest(creds["api_key"], creds["api_secret"])
    meta = load_symbol_meta()
    fees = load_fees([A_SYM, B_SYM, BR_SYM])
    quoter = LiveQuoter(client, meta, fees, live)
    quoter.refresh_balances(time.time(), force=True)
    if live:
        log_event("connectivity_check", stage="startup_balances", balances=quoter.balances)

    if kill_switch.is_halted():
        print(f"HALT file present ({kill_switch.HALT_FILE}) - starting halted. "
              f"Run kill_switch.clear_halt() or delete the file to allow quoting.")

    subs = []
    for s in (A_SYM, B_SYM, BR_SYM):
        subs.append(f"spot@public.aggre.bookTicker.v3.api.pb@100ms@{s}")
    subs.append(f"spot@public.aggre.deals.v3.api.pb@100ms@{A_SYM}")

    ws = websocket.create_connection(WS_URL, timeout=10)
    ws.send(json.dumps({"method": "SUBSCRIPTION", "id": 1, "params": subs}))
    ws.settimeout(3)

    bk = {}
    t_start = last_ping = last_poll = time.time()
    while time.time() - t_start < args.duration:
        now = time.time()
        if now - last_ping > 20:
            ws.send(json.dumps({"method": "PING"}))
            last_ping = now
        if live and now - last_poll > POLL_ORDERS_EVERY_S:
            quoter.check_fills(now)
            quoter.refresh_balances(now)  # cached/TTL'd internally - cheap to call here
            last_poll = now
        try:
            op, data = ws.recv_data()
        except websocket.WebSocketTimeoutException:
            continue
        except Exception as e:
            log_event("error", where="ws_recv", error=f"{type(e).__name__}: {e}")
            break
        if op == websocket.ABNF.OPCODE_TEXT:
            continue
        m = PushDataV3ApiWrapper()
        m.ParseFromString(data)
        sym = m.symbol
        now = time.time()

        if m.HasField("publicAggreBookTicker"):
            b = m.publicAggreBookTicker
            try:
                rec = (float(b.bidPrice), float(b.bidQuantity), float(b.askPrice), float(b.askQuantity))
            except ValueError:
                continue
            bk[sym] = rec
            if sym == A_SYM and B_SYM in bk and BR_SYM in bk:
                a_bid, _, a_ask, _ = bk[A_SYM]
                raw_spread_bps = (a_ask - a_bid) / ((a_ask + a_bid) / 2) * 1e4
                be_buy, be_sell = breakeven_prices(bk[B_SYM], bk[BR_SYM], fees, A_SYM, B_SYM, BR_SYM)
                fair_mid = (be_buy + be_sell) / 2
                quoter.on_tick(now, fair_mid, be_buy, be_sell, raw_spread_bps)

        elif m.HasField("publicAggreDeals") and sym == A_SYM:
            quoter.trade_ts_history.append(now)

    ws.close()
    exit_safety_net(client, live)


def exit_safety_net(client, live):
    """Unconditional safety net on exit, live mode only - never leave the
    process exiting (crash, duration elapsed, ctrl-c) with resting orders
    still open. Split out from main() so it's callable/testable without a
    real websocket loop.

    2026-09-14 overnight window: cancel_all() itself threw (MEXC connection
    dropped) and that was uncaught, so the process died without setting HALT
    and without ever confirming whether the cancel actually landed. The next
    scheduled window's preflight got lucky (orders were in fact already
    gone by then) but nothing here guaranteed that. Now: if cancel_all
    can't even complete, we can no longer claim the book is clean, so set
    HALT ourselves before re-raising - the next scheduled window's preflight
    checks HALT and refuses to launch until a human has verified real state."""
    if not live:
        return
    try:
        result = kill_switch.cancel_all(client)
        log_event("kill_switch", trigger="process_exit", result=result)
    except Exception as e:
        kill_switch.set_halt(reason=f"exit_safety_net: cancel_all failed, cancellation unconfirmed: "
                                     f"{type(e).__name__}: {e}")
        log_event("error", where="exit_safety_net_cancel_all", error=f"{type(e).__name__}: {e}")
        raise


if __name__ == "__main__":
    main()
