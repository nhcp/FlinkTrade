#!/usr/bin/env python3
"""Standalone dynamic spread calculator for Bot 1 live v3.

Pure logic, no exchange connectivity, no credentials, no order placement.
Implements the four-input spread rule described directly (per CrypticLines'
advice, quoted almost verbatim in the brief this implements):

    Quote tight around a computed fair value (NOT top-of-book of the
    illiquid leg - Steps 1-3 established that book is mostly noise).
    Spread width is calculated live from volatility, the raw market
    spread, our own latency, and recent trade volume. Never below a
    floor, even in a dead-flat market, to avoid latency-arbitrage
    overrun (a faster participant picking off a stale, too-tight quote).

FAIR VALUE, not top-of-book
----------------------------
be_buy/be_sell (breakeven prices, same formula as shadow_quoter.py/_v2.py)
already function as a fair-value reference independent of the illiquid
leg's own noisy book - they're derived entirely from the two hedge legs.
fair_mid = (be_buy + be_sell) / 2 is used as the quoting anchor.

CORRECTED after a live dry-run caught this (see git history / chat log for
2026-09-13): an earlier version of this module gated quoting on
be_buy > be_sell, on the theory that fair_mid +/- any half_spread stays
inside that "window" automatically. That's only true when be_buy > be_sell.
For DOGEUSD1/DOGEUSDT/USD1USDT, be_buy and be_sell come from two
independently-tight, highly liquid pairs and sit very close together -
their order can flip on ordinary fee/rounding asymmetry, with no relation
to whether quoting is actually profitable. Live data caught exactly this:
be_buy < be_sell (a "crossed" reading) while Step 1-3's proven formula -
edge measured against DOGEUSD1's OWN current top - showed +7.8bps buy and
+10.9bps sell edge at the same instant. fair_mid itself was already 6.65bps
above be_buy, so even half_spread=0 would have been unprofitable on the
bid side - the "any half_spread is safe" claim was wrong.

SECOND round of correction, same debugging session: gating per side wasn't
enough on its own. fair_mid = (be_buy+be_sell)/2 is trapped BETWEEN be_buy
and be_sell by construction - so when be_buy < be_sell (crossed), fair_mid
sits on the wrong side of BOTH thresholds simultaneously, and no half_spread
choice around it can ever be profitable on either side (confirmed live:
fair_mid was 6.65bps above be_buy even at half_spread=0). The correct
region to have been quoting in this regime - bid just under be_buy, ask
just over be_sell - isn't reachable by widening or narrowing a spread
centered on fair_mid at all; it needs a different center.

Fixed properly: each side anchors to its OWN breakeven, not a shared
midpoint - bid = be_buy * (1 - half_spread), ask = be_sell * (1 +
half_spread). This is profitable by construction for any half_spread > 0,
regardless of whether be_buy > be_sell or not, because each side no longer
depends on the other side's threshold. Verified against live data: for
today's actual crossed reading (be_buy=0.084296, be_sell=0.084408), this
produces bid=0.084290/ask=0.084414 - both inside DOGEUSD1's own
0.08422-0.08449 book (so it's a postable LIMIT_MAKER, doesn't cross) and
profitable per Step 1-3's proven test.

One regime where per-side anchoring breaks: when be_buy is substantially
ABOVE be_sell (a wide real window - the common case in Step 1's survey,
e.g. DOGE's own ~10bps positive edge), anchoring each side near its OWN
threshold can push bid above ask (inverted). So: use per-side anchoring
when it's a valid (bid < ask) quote; when it would invert, that only
happens because the window is wide and positive, so fall back to the
original fair_mid +/- half_spread instead, which is exactly the case that
approach was always intended for and proven correct on.

THE FOUR TERMS (each additive, in bps, each independently documented so
the constants can be re-tuned against live behavior once this runs):

  vol_term      = K_VOL * recent_vol_bps
                  Wider when the market's actually moving. recent_vol_bps
                  should be a short-window realized-volatility estimate
                  (e.g. stdev of 1s log-returns over the trailing ~30-60s,
                  expressed in bps) - the caller supplies it; this module
                  has no data feed of its own.

  latency_term  = K_LATENCY * latency_ms
                  Wider the slower we can react. latency_ms is the
                  caller's measured round-trip (ws receipt -> order
                  request landing) - Step 1 measured ~120-370ms for this
                  setup; pass the live figure once the order path exists,
                  a conservative constant until then.

  spread_term   = K_RAW_SPREAD * raw_spread_bps
                  A small bleed-through from the illiquid leg's own
                  displayed top-of-book spread. Not used as a quoting
                  anchor (that's the whole point of quoting off fair_mid
                  instead) but an unusually wide raw spread is itself a
                  signal of thin/uncertain conditions worth a little
                  extra caution.

  volume_term   = K_VOLUME / (trades_per_min + 1.0)
                  Wider when recent trade activity on the leg is sparse.
                  This is the main defense against the specific failure
                  mode flagged in the brief - a stale quote sitting alone
                  in a dead market is exactly what a latency-arbitrageur
                  picks off. As trades_per_min grows this term shrinks
                  toward 0; it does not by itself go below the floor.

  MIN_HALF_SPREAD_BPS is the hard floor applied after summing the four
  terms - the backstop for the dead-flat case even if the terms above
  somehow summed to something smaller than intended.

Calibration (see demo_scenarios() output) targets the brief's own
reference point: "roughly 1bp wide" in calm conditions, materially wider
under stress, and the floor visibly binding when computed terms would
otherwise go tighter than it.

CONSTANTS ARE A FIRST CUT, not a fitted model - there's no live fill data
to fit against yet (per the brief: fill rate can't be simulated, only
learned live). Treat K_VOL/K_LATENCY/K_RAW_SPREAD/K_VOLUME and
MIN_HALF_SPREAD_BPS as the first thing to revisit once real fills or
non-fills come in.
"""
import math
from dataclasses import dataclass, field

MIN_HALF_SPREAD_BPS = 0.5   # floor -> 1.0bp minimum total width, dead-flat backstop
K_VOL = 0.25                # bps of half-spread per bp of recent realized vol
K_LATENCY = 0.0008          # bps of half-spread per ms of round-trip latency
K_RAW_SPREAD = 0.004        # bps of half-spread per bp of the leg's own raw top-of-book spread
K_VOLUME = 2.0              # numerator for the inverse-trade-rate term (bps at trades_per_min=0)

MIN_PROFIT_MARGIN_BPS = 0.1  # per-side: don't quote a side unless its actual margin exceeds this


@dataclass
class SpreadInputs:
    fair_mid: float           # (be_buy + be_sell) / 2 - independent of the illiquid leg's own book
    be_buy: float              # breakeven ceiling for the buy side
    be_sell: float             # breakeven floor for the sell side
    recent_vol_bps: float      # short-window realized vol of fair_mid, in bps
    raw_spread_bps: float      # illiquid leg's own top-of-book spread, in bps
    latency_ms: float          # measured/assumed round-trip latency
    trades_per_min: float      # recent trade rate on the illiquid leg


@dataclass
class Quote:
    should_quote_bid: bool
    should_quote_ask: bool
    bid: float = None
    ask: float = None
    half_spread_bps: float = None
    total_width_bps: float = None
    floor_bound: bool = False
    components: dict = field(default_factory=dict)
    bid_margin_bps: float = None
    ask_margin_bps: float = None
    reason: str = ""


def compute_half_spread_bps(recent_vol_bps, raw_spread_bps, latency_ms, trades_per_min):
    vol_term = K_VOL * recent_vol_bps
    latency_term = K_LATENCY * latency_ms
    spread_term = K_RAW_SPREAD * raw_spread_bps
    volume_term = K_VOLUME / (trades_per_min + 1.0)
    raw = vol_term + latency_term + spread_term + volume_term
    half_spread = max(MIN_HALF_SPREAD_BPS, raw)
    return half_spread, {
        "vol_term_bps": round(vol_term, 4),
        "latency_term_bps": round(latency_term, 4),
        "spread_term_bps": round(spread_term, 4),
        "volume_term_bps": round(volume_term, 4),
        "raw_sum_bps": round(raw, 4),
        "floor_bound": raw < MIN_HALF_SPREAD_BPS,
    }


def round_to_tick(price, precision, direction):
    factor = 10 ** precision
    if direction == "down":
        n = math.floor(price * factor + 1e-9)
    else:
        n = math.ceil(price * factor - 1e-9)
    return n / factor


def compute_quote(inputs: SpreadInputs, precision: int) -> Quote:
    half_spread_bps, components = compute_half_spread_bps(
        inputs.recent_vol_bps, inputs.raw_spread_bps, inputs.latency_ms, inputs.trades_per_min)

    # primary: anchor each side to its OWN breakeven - always profitable by
    # construction for any half_spread > 0, independent of be_buy vs be_sell.
    bid_anchor = inputs.be_buy * (1 - half_spread_bps / 1e4)
    ask_anchor = inputs.be_sell * (1 + half_spread_bps / 1e4)

    if bid_anchor < ask_anchor:
        bid_raw, ask_raw, anchor_mode = bid_anchor, ask_anchor, "per_side"
    else:
        # per-side anchoring inverted -> only happens when be_buy is well
        # above be_sell (a wide real window), where the shared-midpoint
        # approach is valid and was always the right tool for this case.
        fair_mid = (inputs.be_buy + inputs.be_sell) / 2
        bid_raw = fair_mid * (1 - half_spread_bps / 1e4)
        ask_raw = fair_mid * (1 + half_spread_bps / 1e4)
        anchor_mode = "fair_mid_fallback"

    bid = round_to_tick(bid_raw, precision, "down")
    ask = round_to_tick(ask_raw, precision, "up")

    # per-side profitability: is THIS specific proposed price actually inside
    # the profitable region for that side. Independent - one side can be
    # quotable and not the other.
    bid_margin_bps = (inputs.be_buy - bid) / bid * 1e4
    ask_margin_bps = (ask - inputs.be_sell) / ask * 1e4
    should_quote_bid = bid_margin_bps > MIN_PROFIT_MARGIN_BPS
    should_quote_ask = ask_margin_bps > MIN_PROFIT_MARGIN_BPS

    return Quote(should_quote_bid=should_quote_bid, should_quote_ask=should_quote_ask,
                 bid=bid if should_quote_bid else None, ask=ask if should_quote_ask else None,
                 half_spread_bps=half_spread_bps, total_width_bps=2 * half_spread_bps,
                 floor_bound=components["floor_bound"], components=components,
                 bid_margin_bps=bid_margin_bps, ask_margin_bps=ask_margin_bps,
                 reason=f"anchor={anchor_mode} bid_margin={bid_margin_bps:.3f}bps "
                        f"ask_margin={ask_margin_bps:.3f}bps")


def _print_row(name, q):
    bid_s = f"{q.bid:.5f}" if q.bid is not None else "  BLOCKED"
    ask_s = f"{q.ask:.5f}" if q.ask is not None else "  BLOCKED"
    print(f"{name:18s} {q.half_spread_bps:9.3f} {q.total_width_bps:10.3f} "
          f"{bid_s:>10s} {ask_s:>10s} {str(q.should_quote_bid):>5s} {str(q.should_quote_ask):>5s}  {q.reason}")


def demo_scenarios():
    """Two sets of scenarios:
    1. Synthetic, always-positive-margin be_buy/be_sell - isolates and
       exercises just the half-spread WIDTH formula (vol/latency/spread/
       volume terms), independent of any particular market state.
    2. Live DOGEUSD1/DOGEUSDT/USD1USDT be_buy/be_sell, fetched fresh - the
       real, current market. This is the case that originally caught the
       gating bug (see module docstring): be_buy/be_sell can be "crossed"
       for this triangle while Step 1-3's proven edge formula shows real
       positive margin on both sides. Run this to see today's actual
       should_quote_bid/should_quote_ask, not a synthetic stand-in."""
    precision = 5
    width_scenarios = {
        "calm":             dict(recent_vol_bps=1.5,  raw_spread_bps=32, latency_ms=150, trades_per_min=40),
        "volatile":         dict(recent_vol_bps=25.0, raw_spread_bps=32, latency_ms=150, trades_per_min=60),
        "wide_raw_spread":  dict(recent_vol_bps=2.0,  raw_spread_bps=80, latency_ms=150, trades_per_min=20),
        "tight_raw_spread": dict(recent_vol_bps=1.0,  raw_spread_bps=10, latency_ms=150, trades_per_min=80),
        "dead_flat":        dict(recent_vol_bps=0.1,  raw_spread_bps=32, latency_ms=150, trades_per_min=1),
    }

    print("=== 1. WIDTH FORMULA, synthetic always-positive-margin be_buy/be_sell ===")
    fair_mid = 0.08380
    be_buy_synth = fair_mid * 1.0005
    be_sell_synth = fair_mid * 0.9995
    print(f"fair_mid={fair_mid}  be_buy={be_buy_synth:.6f}  be_sell={be_sell_synth:.6f}\n")
    print(f"{'scenario':18s} {'half_bps':>9s} {'width_bps':>10s} {'bid':>10s} {'ask':>10s} "
          f"{'q_bid':>5s} {'q_ask':>5s}  margins")
    for name, s in width_scenarios.items():
        q = compute_quote(SpreadInputs(fair_mid=fair_mid, be_buy=be_buy_synth, be_sell=be_sell_synth, **s), precision)
        _print_row(name, q)

    print("\n=== 1b. WIDE POSITIVE WINDOW (fair_mid fallback regime) ===")
    be_buy_wide = fair_mid * 1.0010   # +10bps window each side, order-of-magnitude of Step 1's DOGE finding
    be_sell_wide = fair_mid * 0.9990
    q = compute_quote(SpreadInputs(fair_mid=fair_mid, be_buy=be_buy_wide, be_sell=be_sell_wide,
                                    **width_scenarios["calm"]), precision)
    print(f"be_buy={be_buy_wide:.6f} be_sell={be_sell_wide:.6f} (20bps window)")
    _print_row("wide_window_calm", q)
    assert q.bid < q.ask, "wide-window fallback produced an inverted quote - bug"

    print("\n=== 2. LIVE be_buy/be_sell, fetched now (real market, not synthetic) ===")
    try:
        import requests
        a = requests.get("https://api.mexc.com/api/v3/ticker/bookTicker", params={"symbol": "DOGEUSD1"}, timeout=10).json()
        b = requests.get("https://api.mexc.com/api/v3/ticker/bookTicker", params={"symbol": "DOGEUSDT"}, timeout=10).json()
        r = requests.get("https://api.mexc.com/api/v3/ticker/bookTicker", params={"symbol": "USD1USDT"}, timeout=10).json()
        info = requests.get("https://api.mexc.com/api/v3/exchangeInfo", timeout=30).json()["symbols"]
        ex = {s["symbol"]: s for s in info}
        fees = {sym: {"maker": float(ex[sym].get("makerCommission") or 0), "taker": float(ex[sym].get("takerCommission") or 0)}
                for sym in ("DOGEUSD1", "DOGEUSDT", "USD1USDT")}
        b_bk = (float(b["bidPrice"]), float(b["bidQty"]), float(b["askPrice"]), float(b["askQty"]))
        r_bk = (float(r["bidPrice"]), float(r["bidQty"]), float(r["askPrice"]), float(r["askQty"]))
        bb, _, ba, _ = b_bk
        rb, _, ra, _ = r_bk
        fb, fr = fees["DOGEUSDT"]["taker"], fees["USD1USDT"]["taker"]
        ma = fees["DOGEUSD1"]["maker"]
        be_buy_live = bb * (1 - fb) / (ra * (1 + fr)) / (1 + ma)
        be_sell_live = ba * (1 + fb) / (rb * (1 - fr)) * (1 + ma)
        fair_mid_live = (be_buy_live + be_sell_live) / 2
        a_bid, a_ask = float(a["bidPrice"]), float(a["askPrice"])
        print(f"be_buy={be_buy_live:.6f}  be_sell={be_sell_live:.6f}  fair_mid={fair_mid_live:.6f}  "
              f"(be_buy-be_sell={(be_buy_live-be_sell_live)/fair_mid_live*1e4:.2f}bps - "
              f"{'crossed, old gate would block' if be_buy_live <= be_sell_live else 'not crossed'})")
        print(f"DOGEUSD1 own top: bid={a_bid} ask={a_ask}  "
              f"(Step1-3 edge: buy={(be_buy_live-a_bid)/a_bid*1e4:.2f}bps sell={(a_ask-be_sell_live)/a_ask*1e4:.2f}bps)\n")
        print(f"{'scenario':18s} {'half_bps':>9s} {'width_bps':>10s} {'bid':>10s} {'ask':>10s} "
              f"{'q_bid':>5s} {'q_ask':>5s}  margins")
        q = compute_quote(SpreadInputs(fair_mid=fair_mid_live, be_buy=be_buy_live, be_sell=be_sell_live,
                                        recent_vol_bps=1.5, raw_spread_bps=(a_ask - a_bid) / a_bid * 1e4,
                                        latency_ms=150, trades_per_min=40), precision)
        _print_row("live_calm", q)
    except Exception as e:
        print(f"(live fetch failed: {type(e).__name__}: {e} - skipping live scenario)")


if __name__ == "__main__":
    demo_scenarios()
