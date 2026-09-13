#!/usr/bin/env python3
"""Read-only shadow quoter for Bot 1 (same-exchange triangulation MM).

No credentials, no orders, no production state. Public MEXC market data only.
Simulates resting a maker quote on the illiquid leg of each triangle, exactly
at the price the "hedge immediately or don't quote" rule would pick, and asks:
would it actually have filled, accounting for real queue position - not just
whether the tape touched the price.

FILL MODEL (see FINDINGS_step1.md and the chat writeup for the full spec):
  - Quote rests at the current best bid (buy side) / best ask (sell side) of
    the illiquid leg, gated on breakeven edge > 0 at that price.
  - ahead_of_us = displayed size at that price (from bookTicker) the moment
    we join it.
  - ahead_of_us depletes two ways, tracked separately:
      churn  = matched trade volume from the deals tape at that exact price
      frozen = a drop in displayed size at that unchanged price NOT explained
               by the deals tape (i.e. cancellations) - moves us toward the
               front but does not fill us on its own.
  - We only receive a fill once ahead_of_us <= 0, and only on the next real
    trade print at that price.
  - Reprice (top-of-book price moves) closes the episode and opens a new one,
    with a 300ms latency gap (no fills counted) before the new quote is live.
  - $1,000 notional per side. Partial fills are tracked and reported
    separately from full fills.

Triangles (a_sym = the leg we quote on; b_sym/br_sym = the hedge legs):
  BTC   a=BTCUSD1   b=BTCUSDT   br=USD1USDT
  DOGE  a=DOGEUSD1  b=DOGEUSDT  br=USD1USDT
  BNB   a=BNBUSDC   b=BNBUSDT   br=USDCUSDT

Usage: python3 shadow_quoter.py [duration_seconds]
Output: shadow_run_<timestamp>.json (raw episodes/fills) + a printed summary.
"""
import sys, os, json, time, collections, statistics
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "pb"))
import requests
import websocket
from PushDataV3ApiWrapper_pb2 import PushDataV3ApiWrapper

WS_URL = "wss://wbs-api.mexc.com/ws"
NOTIONAL_USD = 1000.0
REPRICE_LATENCY_MS = 300
ADVERSE_WINDOW_S = 3.0
CHURN_MIN_PRINTS = 2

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


def edges_bps(a_bk, b_bk, br_bk, fees, a_sym, b_sym, br_sym):
    """Breakeven bps for resting BUY and SELL on a_sym, vs its current top of book.
    Same formula validated in edge_survey.py (Step 1)."""
    ab, abq, aa, aaq = a_bk
    bb, bbq, ba, baq = b_bk
    rb, rbq, ra, raq = br_bk
    fa, fb, fr = fees[a_sym]["taker"], fees[b_sym]["taker"], fees[br_sym]["taker"]
    ma = fees[a_sym]["maker"]
    be_buy = bb * (1 - fb) / (ra * (1 + fr)) / (1 + ma)
    be_sell = ba * (1 + fb) / (rb * (1 - fr)) * (1 + ma)
    return (be_buy - ab) / ab * 1e4, (aa - be_sell) / aa * 1e4, be_buy, be_sell


class Episode:
    __slots__ = ("triangle", "side", "price", "size_base", "filled_base", "ahead_of_us",
                 "opened_ts", "live_ts", "closed_ts", "close_reason", "fills",
                 "last_qty_at_price", "_pending_frozen")

    def __init__(self, triangle, side, price, size_base, ahead_of_us, opened_ts, live_ts):
        self.triangle = triangle
        self.side = side              # 'bid' or 'ask'
        self.price = price
        self.size_base = size_base
        self.filled_base = 0.0
        self.ahead_of_us = ahead_of_us
        self.opened_ts = opened_ts
        self.live_ts = live_ts
        self.closed_ts = None
        self.close_reason = None
        self.fills = []               # list of (ts, price, size_base, edge_bps_at_fill)
        self.last_qty_at_price = ahead_of_us
        self._pending_frozen = 0.0

    def is_live(self, now):
        return self.closed_ts is None and now >= self.live_ts

    def outcome(self):
        if self.filled_base <= 1e-9:
            return "none"
        if self.filled_base >= self.size_base * 0.999:
            return "full"
        return "partial"


class TriangleSim:
    def __init__(self, spec, fees):
        self.spec = spec
        self.fees = fees
        self.a, self.b, self.br = spec["a"], spec["b"], spec["br"]
        self.bid_ep = None
        self.ask_ep = None
        self.episodes = []            # closed episodes
        self.fills = []               # flat list of fill dicts for adverse-selection pass
        # diagnostics: is zero fills a real market finding or a modeling artifact?
        self.diag = {
            "episodes_ever_live": 0, "episodes_never_live": 0,
            "live_duration_sum": 0.0, "total_duration_sum": 0.0,
            "matching_price_deals_total": 0, "matching_price_deals_while_live": 0,
            "matching_deal_qty_while_live": 0.0,
            "ahead_of_us_at_open": [],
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

    def on_a_tick(self, now, bk, edge_buy, edge_sell, be_buy, be_sell):
        a_bid, a_bidq, a_ask, a_askq = bk[self.a]

        # --- bid side ---
        want_bid = edge_buy > 0
        if self.bid_ep is not None and self.bid_ep.closed_ts is None:
            if self.bid_ep.price != a_bid or not want_bid:
                self.close(self.bid_ep, now, "repriced" if want_bid else "edge_vanished")
                self.bid_ep = None
            else:
                # same price still - apply frozen-liquidity depletion
                dq = self.bid_ep.last_qty_at_price - a_bidq
                if dq > 0:
                    self.bid_ep.last_qty_at_price = a_bidq
                    # churn (trade-driven) is applied separately in on_deal; here we only
                    # apply the *unexplained* remainder once per tick via a pending debit
                    self.bid_ep.ahead_of_us = max(0.0, self.bid_ep.ahead_of_us - 0.0)
                    self.bid_ep._pending_frozen = self.bid_ep._pending_frozen + dq
                elif dq < 0:
                    self.bid_ep.last_qty_at_price = a_bidq  # new size joined behind us, ignore
        if self.bid_ep is None and want_bid:
            size_base = NOTIONAL_USD / a_bid
            self.bid_ep = Episode(self.spec["name"], "bid", a_bid, size_base, a_bidq, now, now + REPRICE_LATENCY_MS / 1000.0)
            self.diag["ahead_of_us_at_open"].append(a_bidq)

        # --- ask side ---
        want_ask = edge_sell > 0
        if self.ask_ep is not None and self.ask_ep.closed_ts is None:
            if self.ask_ep.price != a_ask or not want_ask:
                self.close(self.ask_ep, now, "repriced" if want_ask else "edge_vanished")
                self.ask_ep = None
            else:
                dq = self.ask_ep.last_qty_at_price - a_askq
                if dq > 0:
                    self.ask_ep.last_qty_at_price = a_askq
                    self.ask_ep._pending_frozen = self.ask_ep._pending_frozen + dq
                elif dq < 0:
                    self.ask_ep.last_qty_at_price = a_askq
        if self.ask_ep is None and want_ask:
            size_base = NOTIONAL_USD / a_ask
            self.ask_ep = Episode(self.spec["name"], "ask", a_ask, size_base, a_askq, now, now + REPRICE_LATENCY_MS / 1000.0)

    def on_deal(self, now, price, qty, trade_type, bk_hist):
        for ep, side_type in ((self.bid_ep, 2), (self.ask_ep, 1)):
            if ep is None or ep.closed_ts is not None:
                continue
            if trade_type != side_type or abs(price - ep.price) > 1e-12:
                continue
            # price+side matches our resting order regardless of live/queue state -
            # diagnostic only, to separate "never a matching trade" from "queue never cleared"
            self.diag["matching_price_deals_total"] += 1
            if not ep.is_live(now):
                continue
            self.diag["matching_price_deals_while_live"] += 1
            self.diag["matching_deal_qty_while_live"] += qty
            # apply any pending frozen depletion first (cancellations ahead of us)
            pending = ep._pending_frozen
            if pending:
                ep.ahead_of_us = max(0.0, ep.ahead_of_us - pending)
                ep._pending_frozen = 0.0
            remaining_qty = qty
            if ep.ahead_of_us > 0:
                consume = min(ep.ahead_of_us, remaining_qty)
                ep.ahead_of_us -= consume
                remaining_qty -= consume
            if remaining_qty > 0 and ep.filled_base < ep.size_base:
                fill_amt = min(remaining_qty, ep.size_base - ep.filled_base)
                ep.filled_base += fill_amt
                edge_buy, edge_sell, _, _ = edges_bps(bk_hist[self.a], bk_hist[self.b], bk_hist[self.br],
                                                      self.fees, self.a, self.b, self.br)
                edge_now = edge_buy if ep.side == "bid" else edge_sell
                fill_rec = {"triangle": self.spec["name"], "side": ep.side, "ts": now,
                           "price": price, "size_base": fill_amt, "edge_bps_at_fill": edge_now}
                ep.fills.append(fill_rec)
                self.fills.append(fill_rec)
                if ep.filled_base >= ep.size_base * 0.999:
                    self.close(ep, now, "filled")
                    if ep.side == "bid":
                        self.bid_ep = None
                    else:
                        self.ask_ep = None


def main(duration=1800):
    syms = sorted({t[k] for t in TRIANGLES for k in ("a", "b", "br")})
    print(f"Symbols: {syms}  ({len(syms)} unique)")
    fees = load_fees_and_precision(syms)
    for s in syms:
        print(f"  {s:<10} maker={fees[s]['maker']} taker={fees[s]['taker']}")

    sims = [TriangleSim(t, fees) for t in TRIANGLES]
    a_to_sim = {s.a: s for s in sims}

    subs = []
    for s in syms:
        subs.append(f"spot@public.aggre.bookTicker.v3.api.pb@100ms@{s}")
        subs.append(f"spot@public.aggre.deals.v3.api.pb@100ms@{s}")
    print(f"Subscriptions: {len(subs)} (limit 30)")

    ws = websocket.create_connection(WS_URL, timeout=10)
    ws.send(json.dumps({"method": "SUBSCRIPTION", "id": 1, "params": subs}))
    ws.settimeout(3)

    bk = {}                                  # symbol -> (bid, bidQty, ask, askQty)
    bk_history = collections.defaultdict(list)   # symbol -> [(ts, bid, bidQty, ask, askQty)]
    deal_history = collections.defaultdict(list)  # symbol -> [(ts, price, qty, tradeType)]

    t_start = last_ping = time.time()
    n_ticks = n_deals = 0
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
                    edge_buy, edge_sell, be_buy, be_sell = edges_bps(bk[sim.a], bk[sim.b], bk[sim.br],
                                                                     fees, sim.a, sim.b, sim.br)
                    sim.on_a_tick(now, bk, edge_buy, edge_sell, be_buy, be_sell)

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
                        sim.on_deal(now, price, qty, d.tradeType, bk)

        if int(now - t_start) % 120 == 0 and int(now - t_start) > 0:
            pass  # heartbeat suppressed; progress printed by caller via background polling

    ws.close()
    t_end = time.time()
    run_s = t_end - t_start

    # close any still-open episodes at run end
    for sim in sims:
        for ep in (sim.bid_ep, sim.ask_ep):
            if ep is not None and ep.closed_ts is None:
                sim.close(ep, t_end, "run_ended")

    print(f"\nRun complete: {run_s:.0f}s, {n_ticks} bookTicker ticks, {n_deals} individual trades")

    # ---- adverse-selection pass: for every fill, look at hedge-leg activity ±3s ----
    def window_stats(sym, ts):
        pre = [d for d in deal_history[sym] if ts - ADVERSE_WINDOW_S <= d[0] < ts]
        post = [d for d in deal_history[sym] if ts < d[0] <= ts + ADVERSE_WINDOW_S]
        return len(pre), len(post)

    def post_min_edge(sim, ts, side):
        pts = [h for h in bk_history[sim.a] if ts <= h[0] <= ts + ADVERSE_WINDOW_S]
        vals = []
        for h in pts:
            hb = {sim.a: bk[sim.a]}
            # use nearest available b/br ticks (last known at/after h time, fallback current)
            b_pt = next((x for x in reversed(bk_history[sim.b]) if x[0] <= h[0]), None)
            br_pt = next((x for x in reversed(bk_history[sim.br]) if x[0] <= h[0]), None)
            if b_pt is None or br_pt is None:
                continue
            a_bk = (h[1], h[2], h[3], h[4])
            b_bk = (b_pt[1], b_pt[2], b_pt[3], b_pt[4])
            br_bk = (br_pt[1], br_pt[2], br_pt[3], br_pt[4])
            eb, es, _, _ = edges_bps(a_bk, b_bk, br_bk, fees, sim.a, sim.b, sim.br)
            vals.append(eb if side == "bid" else es)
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

    # ---- summary ----
    print("\n" + "=" * 100)
    print("PER-TRIANGLE SUMMARY")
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
        static_pre_n = sum(1 for f in fills_here if not f["churning_pre"])

        fills_per_day = (len(fills_here) / run_s * 86400) if run_s > 0 else 0
        any_fill_eps_per_day = (len(any_fill) / run_s * 86400) if run_s > 0 else 0
        adverse_frac = (adverse_n / len(fills_here)) if fills_here else None

        print(f"\n{sim.spec['name']} ({sim.a} / {sim.b} / {sim.br})")
        print(f"  episodes: {n_ep}   any-fill: {len(any_fill)}   full: {len(full_fill)}   "
              f"partial: {len(partial_fill)}   none: {n_ep - len(any_fill)}")
        print(f"  raw fills (partial fills count individually): {len(fills_here)}")
        print(f"  extrapolated: {any_fill_eps_per_day:.1f} any-fill episodes/day, "
              f"{fills_per_day:.1f} individual fills/day")
        if fills_here:
            print(f"  adverse-selection: {adverse_n}/{len(fills_here)} fills ({adverse_frac*100:.1f}%) "
                  f"had post-fill edge collapse >50% or turn negative within {ADVERSE_WINDOW_S:.0f}s")
            print(f"  static hedge legs immediately before fill: {static_pre_n}/{len(fills_here)} "
                  f"({static_pre_n/len(fills_here)*100:.1f}%)")
            edges0 = [f["edge_bps_at_fill"] for f in fills_here]
            print(f"  edge at fill: mean={statistics.mean(edges0):.2f}bps  "
                  f"median={statistics.median(edges0):.2f}bps")
        else:
            print("  no fills observed in this run")

        d = sim.diag
        n_ever_live = d["episodes_ever_live"]
        mean_live_ms = (d["live_duration_sum"] / n_ever_live * 1000) if n_ever_live else 0.0
        mean_total_ms = (d["total_duration_sum"] / n_ep * 1000) if n_ep else 0.0
        ahead = d["ahead_of_us_at_open"]
        print(f"  DIAGNOSTIC - is zero fills real or an artifact of the 300ms latency gate?")
        print(f"    episodes that ever went live: {n_ever_live}/{n_ep} ({n_ever_live/n_ep*100:.1f}%)   "
              f"never-live (repriced before latency elapsed): {d['episodes_never_live']}")
        print(f"    mean episode duration: {mean_total_ms:.0f}ms total, "
              f"{mean_live_ms:.0f}ms of that live")
        print(f"    trades printing exactly at our resting price: {d['matching_price_deals_total']} total, "
              f"{d['matching_price_deals_while_live']} of those while we were live")
        if d["matching_price_deals_while_live"]:
            print(f"    total qty of those live matching-price trades: "
                  f"{d['matching_deal_qty_while_live']:.6f} base units")
        if ahead:
            ahead_s = sorted(ahead)
            print(f"    ahead_of_us at quote-open (base units): "
                  f"p10={ahead_s[len(ahead_s)//10]:.4f}  p50={ahead_s[len(ahead_s)//2]:.4f}  "
                  f"p90={ahead_s[int(len(ahead_s)*.9)]:.4f}")

        summary[sim.spec["name"]] = {
            "episodes": n_ep, "any_fill_episodes": len(any_fill), "full_fill_episodes": len(full_fill),
            "partial_fill_episodes": len(partial_fill), "raw_fills": len(fills_here),
            "any_fill_episodes_per_day_est": any_fill_eps_per_day,
            "fills_per_day_est": fills_per_day,
            "adverse_fraction": adverse_frac,
            "close_reasons": dict(collections.Counter(e.close_reason for e in eps)),
            "diag": {
                "episodes_ever_live": n_ever_live, "episodes_never_live": d["episodes_never_live"],
                "mean_live_ms": mean_live_ms, "mean_total_ms": mean_total_ms,
                "matching_price_deals_total": d["matching_price_deals_total"],
                "matching_price_deals_while_live": d["matching_price_deals_while_live"],
                "matching_deal_qty_while_live": d["matching_deal_qty_while_live"],
                "ahead_of_us_p10_p50_p90": (
                    [ahead_s[len(ahead_s)//10], ahead_s[len(ahead_s)//2], ahead_s[int(len(ahead_s)*.9)]]
                    if ahead else None),
            },
        }

    out = {
        "run_seconds": run_s, "n_ticks": n_ticks, "n_deals": n_deals,
        "notional_usd": NOTIONAL_USD, "reprice_latency_ms": REPRICE_LATENCY_MS,
        "adverse_window_s": ADVERSE_WINDOW_S, "summary": summary,
        "fills": all_fills_annotated,
    }
    fn = f"shadow_run_{int(t_start)}.json"
    json.dump(out, open(fn, "w"), indent=1, default=str)
    print(f"\nRaw output written to {fn}")
    return out


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1800)
