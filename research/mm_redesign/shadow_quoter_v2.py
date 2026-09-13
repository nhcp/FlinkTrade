#!/usr/bin/env python3
"""Read-only shadow quoter, POLICY VARIANT 2 for Bot 1 (same-exchange triangulation MM).

No credentials, no orders, no production state. Public MEXC market data only.

WHY THIS EXISTS
----------------
shadow_quoter.py (v1) tested "rest a maker quote exactly at the current best
bid/ask, reprice every time top moves." Result: 10,091 episodes across three
45-min-equivalent triangles, zero fills. A 2-min diagnostic and an independent
probe (trade_vs_top_probe.py) both confirmed this wasn't a bug: the displayed
top on these illiquid legs is a thin, flickering sliver (BTCUSD1 median size
at top ~$390, p10 ~$15) that depletes via cancellation, not trades. Real order
flow prints 5-8bps away from wherever that flickering tip happens to be
(directly measured for BTCUSD1: 27 trades/150s, p10-p90 tick distance from
top converts to ~5-8bps; see FINDINGS_step2_shadow_quoter.md).

This script tests the flagged-but-not-pursued alternative: rest BEHIND the
flicker, a fixed number of bps deeper into the book than best bid/ask, at a
price real flow's own measured clustering suggests it might actually trade
through. This is a genuinely different policy, not a patch:

  1. OFFSET: 6.0 bps behind top (bid lower / ask higher), fixed for all three
     triangles. Justification: FINDINGS_step2 measured BTCUSD1 real trades
     clustering ~5,000-7,700 ticks (~5-8bps) from instantaneous top - the only
     triangle with a large-enough independent sample (27 trades/150s) to
     support a number. 6.0bps is the midpoint of that measured range.
     CAVEAT (checked against live data before this run): DOGEUSD1's own
     probe result was reported in ticks only ("~ten to fifteen ticks"), which
     at DOGEUSD1's actual price (~$0.084, tick $0.00001) converts to ~12-18bps
     - roughly double BTC's zone, not the same. BNBUSDC had only 2 trades in
     150s, too few to derive an independent number. So 6.0bps is the best
     data-grounded SINGLE number available (it's what the report's strongest
     sample actually measured), applied uniformly for a clean experiment, but
     it is a conservative (closer-to-top) choice for DOGE specifically versus
     DOGE's own weaker signal - flagged explicitly so a DOGE null result isn't
     over-read as "the hypothesis is wrong for DOGE" when it may just mean
     "6bps isn't far back enough for DOGE."

  2. QUEUE MODEL: v1 read ahead-of-us straight off bookTicker's top-of-book
     qty, which only exists because v1 always quoted exactly at top. Resting
     behind top means there is no single "displayed size at our price" from
     bookTicker alone, so this version subscribes to the 20-level limit-depth
     channel per quoting leg and computes ahead_of_us as the CUMULATIVE
     displayed size from current best price through our resting price
     (inclusive) - i.e. every order that has price priority over us, which is
     what a real resting order at that price actually queues behind. Same
     churn-vs-frozen depletion split as v1, generalized from a single price
     level to a price range: any in-zone trade print depletes ahead_of_us
     (churn); an unexplained drop in cumulative depth between depth snapshots
     is treated as cancellation (frozen). A print only fills us once
     ahead_of_us has hit zero AND that same print's price is at-or-through our
     resting price (price <= our bid, or price >= our ask) - a print that
     stays between top and our price depletes the queue but cannot fill us,
     matching real price-time priority (the matching engine cannot print a
     trade past our price without having already consumed everything, us
     included, at better prices).

  3. REPRICE TRIGGER: v1 closed the episode on ANY top-of-book price change -
     appropriate when quoting AT top, since top's flicker literally is the
     process being modeled, but v1's own diagnostic showed this is also what
     was killing episodes: BTC repriced 789/791 times in 120s. A quote
     resting 6bps back is deliberately decoupled from that flicker. Repricing
     it on every top tick would just reintroduce the same 300ms-gate problem
     v1's diagnostic run had to rule out, for no reason - our price does not
     need to move just because the noisy tip moved. Instead this version
     rerices only when either:
       (a) the live top-derived target price drifts more than a 2.0bps BAND
           from our current resting price (roughly a third of the 6bps
           offset - tight enough to still track a genuine, sustained market
           move, loose enough to absorb top-of-book flicker without
           chasing it), or
       (b) breakeven edge computed AT OUR RESTING PRICE (not at top) turns
           non-positive.
     The 300ms reprice-latency gap is kept when a reprice does happen (same
     value as v1) - it models real order placement/cancel latency, which
     doesn't change just because it fires less often.

  4. Same $1,000 notional per side, same three triangles, same read-only
     public-data method, no credentials, no orders.

Usage: python3 shadow_quoter_v2.py [duration_seconds]
Output: shadow_run_v2_<timestamp>.json + printed summary.
"""
import sys, os, json, time, math, collections, statistics
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "pb"))
import requests
import websocket
from PushDataV3ApiWrapper_pb2 import PushDataV3ApiWrapper

WS_URL = "wss://wbs-api.mexc.com/ws"
NOTIONAL_USD = 1000.0
REPRICE_LATENCY_MS = 300
ADVERSE_WINDOW_S = 3.0
CHURN_MIN_PRINTS = 2
OFFSET_BPS = 6.0
REPRICE_BAND_BPS = 2.0
DEPTH_LEVELS = 20

TRIANGLES = [
    {"name": "BTC",  "a": "BTCUSD1",  "b": "BTCUSDT",  "br": "USD1USDT"},
    {"name": "DOGE", "a": "DOGEUSD1", "b": "DOGEUSDT", "br": "USD1USDT"},
    {"name": "BNB",  "a": "BNBUSDC",  "b": "BNBUSDT",  "br": "USDCUSDT"},
]


def load_fees_and_precision(symbols):
    info = requests.get("https://api.mexc.com/api/v3/exchangeInfo", timeout=30).json()["symbols"]
    ex = {s["symbol"]: s for s in info}
    out = {}
    for s in symbols:
        e = ex[s]
        out[s] = {
            "maker": float(e.get("makerCommission") or 0),
            "taker": float(e.get("takerCommission") or 0),
            "precision": int(e["quoteAssetPrecision"]),
        }
    return out


def breakeven_prices(b_bk, br_bk, fees, a_sym, b_sym, br_sym):
    bb, bbq, ba, baq = b_bk
    rb, rbq, ra, raq = br_bk
    fb, fr = fees[b_sym]["taker"], fees[br_sym]["taker"]
    ma = fees[a_sym]["maker"]
    be_buy = bb * (1 - fb) / (ra * (1 + fr)) / (1 + ma)
    be_sell = ba * (1 + fb) / (rb * (1 - fr)) * (1 + ma)
    return be_buy, be_sell


def edge_bps_at(price, side, be_buy, be_sell):
    if side == "bid":
        return (be_buy - price) / price * 1e4
    return (price - be_sell) / price * 1e4


def round_to_tick(price, precision, direction):
    factor = 10 ** precision
    if direction == "down":
        n = math.floor(price * factor + 1e-9)
    else:
        n = math.ceil(price * factor - 1e-9)
    return n / factor


def cum_to(levels_best_first, target_price, side):
    """Sum displayed qty from best price through target_price inclusive.
    Returns (cum_qty, reached) - reached=False means the snapshot didn't
    extend far enough to confirm the sum is complete (target deeper than the
    levels we have); cum_qty is then a lower bound, not exact."""
    total = 0.0
    for p, q in levels_best_first:
        if side == "bid":
            if p >= target_price:
                total += q
            else:
                return total, True
        else:
            if p <= target_price:
                total += q
            else:
                return total, True
    return total, False


class DepthBook:
    __slots__ = ("bids", "asks")

    def __init__(self):
        self.bids = []  # sorted desc by price (best/highest first)
        self.asks = []  # sorted asc by price (best/lowest first)


class Episode:
    __slots__ = ("triangle", "side", "price", "ref_top", "size_base", "filled_base",
                 "ahead_of_us", "last_cum_qty", "pending_frozen", "depth_reached",
                 "opened_ts", "live_ts", "closed_ts", "close_reason", "fills")

    def __init__(self, triangle, side, price, ref_top, size_base, ahead_of_us, depth_reached,
                 opened_ts, live_ts):
        self.triangle = triangle
        self.side = side
        self.price = price
        self.ref_top = ref_top
        self.size_base = size_base
        self.filled_base = 0.0
        self.ahead_of_us = ahead_of_us
        self.last_cum_qty = ahead_of_us
        self.pending_frozen = 0.0
        self.depth_reached = depth_reached
        self.opened_ts = opened_ts
        self.live_ts = live_ts
        self.closed_ts = None
        self.close_reason = None
        self.fills = []

    def is_live(self, now):
        return self.closed_ts is None and now >= self.live_ts

    def outcome(self):
        if self.filled_base <= 1e-9:
            return "none"
        if self.filled_base >= self.size_base * 0.999:
            return "full"
        return "partial"

    def in_zone(self, price):
        if self.side == "bid":
            return self.price <= price <= self.ref_top
        return self.ref_top <= price <= self.price

    def crosses(self, price):
        if self.side == "bid":
            return price <= self.price
        return price >= self.price


class TriangleSim:
    def __init__(self, spec, fees, precision):
        self.spec = spec
        self.fees = fees
        self.precision = precision
        self.a, self.b, self.br = spec["a"], spec["b"], spec["br"]
        self.bid_ep = None
        self.ask_ep = None
        self.episodes = []
        self.fills = []
        self.diag = {
            "episodes_ever_live": 0, "episodes_never_live": 0,
            "live_duration_sum": 0.0, "total_duration_sum": 0.0,
            "zone_deals_total": 0, "zone_deals_while_live": 0,
            "zone_deal_qty_while_live": 0.0,
            "ahead_of_us_at_open": [],
            "depth_insufficient_at_open": 0,
        }

    def close(self, ep, now, reason):
        ep.closed_ts = now
        ep.close_reason = reason
        ever_live = now >= ep.live_ts
        self.diag["episodes_ever_live" if ever_live else "episodes_never_live"] += 1
        self.diag["total_duration_sum"] += now - ep.opened_ts
        if ever_live:
            self.diag["live_duration_sum"] += now - ep.live_ts
        self.episodes.append(ep)

    def _target(self, top_bid, top_ask):
        bid_t = round_to_tick(top_bid * (1 - OFFSET_BPS / 1e4), self.precision, "down")
        ask_t = round_to_tick(top_ask * (1 + OFFSET_BPS / 1e4), self.precision, "up")
        return bid_t, ask_t

    def on_a_tick(self, now, bk, depth, be_buy, be_sell):
        a_bid, a_bidq, a_ask, a_askq = bk[self.a]
        bid_target, ask_target = self._target(a_bid, a_ask)

        # --- bid side ---
        if self.bid_ep is not None and self.bid_ep.closed_ts is None:
            drift = abs(bid_target - self.bid_ep.price) / self.bid_ep.price * 1e4
            cur_edge = edge_bps_at(self.bid_ep.price, "bid", be_buy, be_sell)
            if drift > REPRICE_BAND_BPS or cur_edge <= 0:
                self.close(self.bid_ep, now, "repriced" if cur_edge > 0 else "edge_vanished")
                self.bid_ep = None
        if self.bid_ep is None:
            new_edge = edge_bps_at(bid_target, "bid", be_buy, be_sell)
            if new_edge > 0 and depth is not None and depth.bids:
                cum, reached = cum_to(depth.bids, bid_target, "bid")
                if not reached:
                    self.diag["depth_insufficient_at_open"] += 1
                size_base = NOTIONAL_USD / bid_target
                self.bid_ep = Episode(self.spec["name"], "bid", bid_target, a_bid, size_base,
                                       cum, reached, now, now + REPRICE_LATENCY_MS / 1000.0)
                self.diag["ahead_of_us_at_open"].append(cum)

        # --- ask side ---
        if self.ask_ep is not None and self.ask_ep.closed_ts is None:
            drift = abs(ask_target - self.ask_ep.price) / self.ask_ep.price * 1e4
            cur_edge = edge_bps_at(self.ask_ep.price, "ask", be_buy, be_sell)
            if drift > REPRICE_BAND_BPS or cur_edge <= 0:
                self.close(self.ask_ep, now, "repriced" if cur_edge > 0 else "edge_vanished")
                self.ask_ep = None
        if self.ask_ep is None:
            new_edge = edge_bps_at(ask_target, "ask", be_buy, be_sell)
            if new_edge > 0 and depth is not None and depth.asks:
                cum, reached = cum_to(depth.asks, ask_target, "ask")
                if not reached:
                    self.diag["depth_insufficient_at_open"] += 1
                size_base = NOTIONAL_USD / ask_target
                self.ask_ep = Episode(self.spec["name"], "ask", ask_target, a_ask, size_base,
                                       cum, reached, now, now + REPRICE_LATENCY_MS / 1000.0)

    def on_depth(self, now, depth):
        for ep in (self.bid_ep, self.ask_ep):
            if ep is None or ep.closed_ts is not None:
                continue
            levels = depth.bids if ep.side == "bid" else depth.asks
            if not levels:
                continue
            cum, reached = cum_to(levels, ep.price, ep.side)
            ep.depth_reached = ep.depth_reached and reached
            dq = ep.last_cum_qty - cum
            if dq > 0:
                ep.pending_frozen += dq
            ep.last_cum_qty = cum

    def on_deal(self, now, price, qty, trade_type, bk, fees):
        for ep, side_type in ((self.bid_ep, 2), (self.ask_ep, 1)):
            if ep is None or ep.closed_ts is not None:
                continue
            if trade_type != side_type or not ep.in_zone(price):
                continue
            self.diag["zone_deals_total"] += 1
            if not ep.is_live(now):
                continue
            self.diag["zone_deals_while_live"] += 1
            self.diag["zone_deal_qty_while_live"] += qty

            if ep.pending_frozen:
                ep.ahead_of_us = max(0.0, ep.ahead_of_us - ep.pending_frozen)
                ep.pending_frozen = 0.0

            remaining_qty = qty
            if ep.ahead_of_us > 0:
                consume = min(ep.ahead_of_us, remaining_qty)
                ep.ahead_of_us -= consume
                remaining_qty -= consume

            if ep.crosses(price) and remaining_qty > 0 and ep.filled_base < ep.size_base:
                fill_amt = min(remaining_qty, ep.size_base - ep.filled_base)
                ep.filled_base += fill_amt
                be_buy, be_sell = breakeven_prices(bk[self.b], bk[self.br], fees, self.a, self.b, self.br)
                edge_now = edge_bps_at(ep.price, ep.side, be_buy, be_sell)
                fill_rec = {"triangle": self.spec["name"], "side": ep.side, "ts": now,
                            "price": price, "quote_price": ep.price, "size_base": fill_amt,
                            "edge_bps_at_fill": edge_now}
                ep.fills.append(fill_rec)
                self.fills.append(fill_rec)
                if ep.filled_base >= ep.size_base * 0.999:
                    self.close(ep, now, "filled")
                    if ep.side == "bid":
                        self.bid_ep = None
                    else:
                        self.ask_ep = None


def main(duration=2700):
    syms = sorted({t[k] for t in TRIANGLES for k in ("a", "b", "br")})
    a_syms = [t["a"] for t in TRIANGLES]
    print(f"Symbols: {syms}  ({len(syms)} unique)  depth-tracked legs: {a_syms}")
    fees = load_fees_and_precision(syms)
    for s in syms:
        print(f"  {s:<10} maker={fees[s]['maker']} taker={fees[s]['taker']} precision={fees[s]['precision']}")

    sims = [TriangleSim(t, fees, fees[t["a"]]["precision"]) for t in TRIANGLES]
    a_to_sim = {s.a: s for s in sims}

    subs = []
    for s in syms:
        subs.append(f"spot@public.aggre.bookTicker.v3.api.pb@100ms@{s}")
        subs.append(f"spot@public.aggre.deals.v3.api.pb@100ms@{s}")
    for s in a_syms:
        subs.append(f"spot@public.limit.depth.v3.api.pb@{s}@{DEPTH_LEVELS}")
    print(f"Subscriptions: {len(subs)} (limit 30)  offset={OFFSET_BPS}bps  band={REPRICE_BAND_BPS}bps")

    ws = websocket.create_connection(WS_URL, timeout=10)
    ws.send(json.dumps({"method": "SUBSCRIPTION", "id": 1, "params": subs}))
    ws.settimeout(3)

    bk = {}
    bk_history = collections.defaultdict(list)
    deal_history = collections.defaultdict(list)
    depth = {s: DepthBook() for s in a_syms}

    t_start = last_ping = time.time()
    n_ticks = n_deals = n_depth = 0
    while time.time() - t_start < duration:
        if time.time() - last_ping > 20:
            ws.send(json.dumps({"method": "PING"}))
            last_ping = time.time()
        try:
            op, data = ws.recv_data()
        except websocket.WebSocketTimeoutException:
            continue
        except Exception as e:
            print("recv error:", type(e).__name__, e)
            break
        if op == websocket.ABNF.OPCODE_TEXT:
            continue
        m = PushDataV3ApiWrapper()
        m.ParseFromString(data)
        now = time.time()
        sym = m.symbol

        if m.HasField("publicAggreBookTicker"):
            b = m.publicAggreBookTicker
            try:
                rec = (float(b.bidPrice), float(b.bidQuantity), float(b.askPrice), float(b.askQuantity))
            except ValueError:
                continue
            bk[sym] = rec
            bk_history[sym].append((now, *rec))
            n_ticks += 1
            if sym in a_to_sim:
                sim = a_to_sim[sym]
                if sim.b in bk and sim.br in bk:
                    be_buy, be_sell = breakeven_prices(bk[sim.b], bk[sim.br], fees, sim.a, sim.b, sim.br)
                    sim.on_a_tick(now, bk, depth.get(sym), be_buy, be_sell)

        elif m.HasField("publicLimitDepths"):
            n_depth += 1
            d = m.publicLimitDepths
            db = depth.setdefault(sym, DepthBook())
            db.bids = sorted(((float(x.price), float(x.quantity)) for x in d.bids), key=lambda t: -t[0])
            db.asks = sorted(((float(x.price), float(x.quantity)) for x in d.asks), key=lambda t: t[0])
            if sym in a_to_sim:
                a_to_sim[sym].on_depth(now, db)

        elif m.HasField("publicAggreDeals"):
            for d in m.publicAggreDeals.deals:
                try:
                    price, qty = float(d.price), float(d.quantity)
                except ValueError:
                    continue
                deal_history[sym].append((now, price, qty, d.tradeType))
                n_deals += 1
                if sym in a_to_sim:
                    sim = a_to_sim[sym]
                    if sim.b in bk and sim.br in bk:
                        sim.on_deal(now, price, qty, d.tradeType, bk, fees)

    ws.close()
    t_end = time.time()
    run_s = t_end - t_start

    for sim in sims:
        for ep in (sim.bid_ep, sim.ask_ep):
            if ep is not None and ep.closed_ts is None:
                sim.close(ep, t_end, "run_ended")

    print(f"\nRun complete: {run_s:.0f}s, {n_ticks} bookTicker ticks, {n_deals} trades, {n_depth} depth snapshots")

    def window_stats(sym, ts):
        pre = [d for d in deal_history[sym] if ts - ADVERSE_WINDOW_S <= d[0] < ts]
        post = [d for d in deal_history[sym] if ts < d[0] <= ts + ADVERSE_WINDOW_S]
        return len(pre), len(post)

    def post_min_edge(sim, ts, side):
        pts = [h for h in bk_history[sim.a] if ts <= h[0] <= ts + ADVERSE_WINDOW_S]
        vals = []
        for h in pts:
            b_pt = next((x for x in reversed(bk_history[sim.b]) if x[0] <= h[0]), None)
            br_pt = next((x for x in reversed(bk_history[sim.br]) if x[0] <= h[0]), None)
            if b_pt is None or br_pt is None:
                continue
            b_bk = (b_pt[1], b_pt[2], b_pt[3], b_pt[4])
            br_bk = (br_pt[1], br_pt[2], br_pt[3], br_pt[4])
            be_buy, be_sell = breakeven_prices(b_bk, br_bk, fees, sim.a, sim.b, sim.br)
            vals.append(edge_bps_at(h[1] if side == "bid" else h[3], side, be_buy, be_sell))
        return min(vals) if vals else None

    all_fills_annotated = []
    for sim in sims:
        for f in sim.fills:
            ts = f["ts"]
            pre_b, post_b = window_stats(sim.b, ts)
            pre_r, post_r = window_stats(sim.br, ts)
            churn_pre = (pre_b + pre_r) >= CHURN_MIN_PRINTS
            churn_post = (post_b + post_r) >= CHURN_MIN_PRINTS
            min_post_edge = post_min_edge(sim, ts, f["side"])
            edge0 = f["edge_bps_at_fill"]
            adverse = False
            if min_post_edge is not None:
                if min_post_edge <= 0 or min_post_edge < edge0 - max(1.0, 0.5 * edge0):
                    adverse = True
            rec = dict(f, pre_deals_hedge=pre_b + pre_r, post_deals_hedge=post_b + post_r,
                       churning_pre=churn_pre, churning_post=churn_post,
                       min_post_edge_bps=min_post_edge, adverse=adverse)
            all_fills_annotated.append(rec)

    print("\n" + "=" * 100)
    print("PER-TRIANGLE SUMMARY (v2: rest 6bps behind top, band-triggered reprice)")
    print("=" * 100)
    summary = {}
    for sim in sims:
        eps = sim.episodes
        n_ep = len(eps)
        any_fill = [e for e in eps if e.outcome() != "none"]
        full_fill = [e for e in eps if e.outcome() == "full"]
        partial_fill = [e for e in eps if e.outcome() == "partial"]
        fills_here = [f for f in all_fills_annotated if f["triangle"] == sim.spec["name"]]
        adverse_n = sum(1 for f in fills_here if f["adverse"])

        fills_per_day = (len(fills_here) / run_s * 86400) if run_s > 0 else 0
        any_fill_eps_per_day = (len(any_fill) / run_s * 86400) if run_s > 0 else 0
        adverse_frac = (adverse_n / len(fills_here)) if fills_here else None

        print(f"\n{sim.spec['name']} ({sim.a} / {sim.b} / {sim.br})")
        print(f"  episodes: {n_ep}   any-fill: {len(any_fill)}   full: {len(full_fill)}   "
              f"partial: {len(partial_fill)}   none: {n_ep - len(any_fill)}")
        print(f"  raw fills: {len(fills_here)}   extrapolated: {any_fill_eps_per_day:.1f} any-fill eps/day, "
              f"{fills_per_day:.1f} fills/day")
        if fills_here:
            print(f"  adverse-selection: {adverse_n}/{len(fills_here)} ({adverse_frac*100:.1f}%)")
            edges0 = [f["edge_bps_at_fill"] for f in fills_here]
            print(f"  edge at fill: mean={statistics.mean(edges0):.2f}bps median={statistics.median(edges0):.2f}bps")
        else:
            print("  no fills observed in this run")

        d = sim.diag
        n_ever_live = d["episodes_ever_live"]
        mean_live_ms = (d["live_duration_sum"] / n_ever_live * 1000) if n_ever_live else 0.0
        mean_total_ms = (d["total_duration_sum"] / n_ep * 1000) if n_ep else 0.0
        ahead = d["ahead_of_us_at_open"]
        print(f"  DIAGNOSTIC: episodes ever live: {n_ever_live}/{n_ep} "
              f"({n_ever_live/n_ep*100:.1f}%)  mean duration: {mean_total_ms:.0f}ms total / {mean_live_ms:.0f}ms live")
        print(f"    zone-crossing trades: {d['zone_deals_total']} total, {d['zone_deals_while_live']} while live, "
              f"qty {d['zone_deal_qty_while_live']:.6f} base units")
        print(f"    episodes opened with insufficient depth coverage (target beyond {DEPTH_LEVELS} levels): "
              f"{d['depth_insufficient_at_open']}/{n_ep}")
        if ahead:
            ahead_s = sorted(ahead)
            print(f"    ahead_of_us at quote-open: p10={ahead_s[len(ahead_s)//10]:.4f}  "
                  f"p50={ahead_s[len(ahead_s)//2]:.4f}  p90={ahead_s[int(len(ahead_s)*.9)]:.4f}")

        summary[sim.spec["name"]] = {
            "episodes": n_ep, "any_fill_episodes": len(any_fill), "full_fill_episodes": len(full_fill),
            "partial_fill_episodes": len(partial_fill), "raw_fills": len(fills_here),
            "any_fill_episodes_per_day_est": any_fill_eps_per_day, "fills_per_day_est": fills_per_day,
            "adverse_fraction": adverse_frac,
            "close_reasons": dict(collections.Counter(e.close_reason for e in eps)),
            "diag": {
                "episodes_ever_live": n_ever_live, "episodes_never_live": d["episodes_never_live"],
                "mean_live_ms": mean_live_ms, "mean_total_ms": mean_total_ms,
                "zone_deals_total": d["zone_deals_total"], "zone_deals_while_live": d["zone_deals_while_live"],
                "zone_deal_qty_while_live": d["zone_deal_qty_while_live"],
                "depth_insufficient_at_open": d["depth_insufficient_at_open"],
                "ahead_of_us_p10_p50_p90": (
                    [ahead_s[len(ahead_s)//10], ahead_s[len(ahead_s)//2], ahead_s[int(len(ahead_s)*.9)]]
                    if ahead else None),
            },
        }

    out = {
        "run_seconds": run_s, "n_ticks": n_ticks, "n_deals": n_deals, "n_depth_snapshots": n_depth,
        "notional_usd": NOTIONAL_USD, "reprice_latency_ms": REPRICE_LATENCY_MS,
        "offset_bps": OFFSET_BPS, "reprice_band_bps": REPRICE_BAND_BPS, "depth_levels": DEPTH_LEVELS,
        "adverse_window_s": ADVERSE_WINDOW_S, "summary": summary,
        "fills": all_fills_annotated,
    }
    fn = f"shadow_run_v2_{int(t_start)}.json"
    json.dump(out, open(fn, "w"), indent=1, default=str)
    print(f"\nRaw output written to {fn}")
    return out


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2700)
