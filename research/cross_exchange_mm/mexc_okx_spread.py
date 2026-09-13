#!/usr/bin/env python3
"""Dynamic spread / profitability module for Bot 2 (cross-exchange hedge MM,
MEXC DOGEUSD1 <-> OKX DOGE-USDT). Pure logic, no network, no credentials -
same standalone-and-reviewed-before-wiring pattern as Bot 1's
dynamic_spread.py.

MECHANISM (different from Bot 1's triangulation - this is direct 2-exchange
hedging, not a 3-leg bridge):
  Rest a maker-only quote on MEXC DOGEUSD1, anchored to OKX's live price
  (not MEXC's own noisy top-of-book - same lesson as Bot 1 v3: the thin
  exchange's own book is where you quote, never where you price from).
  The instant a MEXC fill happens, hedge immediately on OKX (market/taker)
  to lock in whatever margin remains.

PROFITABILITY - applying Bot 1's fix from the START this time, not after an
incident. Each side anchors to its OWN breakeven, independently:
  be_buy  (max MEXC bid we can pay and still profit) =
      okx_bid * (1 - okx_taker_fee) / (1 + mexc_maker_fee)
  be_sell (min MEXC ask we must receive and still profit) =
      okx_ask * (1 + okx_taker_fee) * (1 + mexc_maker_fee)
  bid = be_buy * (1 - h), ask = be_sell * (1 + h) - profitable by
  construction for any h > 0, independent of how be_buy/be_sell relate to
  each other (no bridge leg here, so the "wide positive window" fallback
  regime from Bot 1's fix doesn't apply - there's nothing to fall back to
  or from, each side is simply and always anchored to its own number).

  CORRECTED DURING BUILD, NOT AFTER (see test_spread_offline.py's original
  failing test, kept in git history): a first draft added should_quote_bid/
  should_quote_ask gates mirroring Bot 1's structure. A test tried to
  construct a "should be blocked" scenario and couldn't - because here
  bid/ask are computed DIRECTLY FROM be_buy/be_sell (bid = be_buy*(1-h)),
  not from an independent price checked against them. That makes the
  margin calculation collapse to margin ~= h algebraically - ALWAYS
  positive, always exceeds any threshold, unconditionally true. It looked
  like a real profitability gate; it was decorative.
  The actual reason: Bot 1's triangulation used two INDEPENDENTLY-derived
  breakevens (via three legs, different pairs, different fee structures)
  that genuinely could cross. This is a straight two-exchange hedge, one
  pair - be_buy is always strictly below be_sell whenever OKX has any
  valid book at all (fees only widen that gap, never invert it). There is
  no crossed-breakeven failure mode here to gate against.
  What DOES need a real gate: whether OKX's data is even valid (stale,
  crossed, non-positive) before trusting it to compute anything from at
  all - should_quote_bid/ask now check that, not profitability. The
  profitability enforcement that matters in THIS design lives elsewhere:
  balance-aware quoting (do we actually hold what a side needs, exactly
  the Bot 1 incident) and the fill-confirmation gate in hedge_execution -
  both hard-coded, not documented intentions. See those modules.

COSTS ARE REAL, MEASURED NUMBERS, NOT PLACEHOLDERS (2026-09-13/14):
  OKX taker: 0.10% (confirmed against OKX's own fee page cross-checked by
  two independent sources, after Kraken's fee - initially misquoted from a
  generic summary at 0.40%, really 0.80% at Tier 1 from Kraken's own page -
  taught the lesson to verify official/authenticated numbers directly).
  MEXC maker: 0.01% (from MEXC's own exchangeInfo, confirmed live).
  Round-trip cost floor: ~11bps. MIN_HALF_SPREAD_BPS below is set against
  this real number, not an arbitrary constant.

VOLATILITY CALIBRATION IS FROM REAL DATA, NOT A GUESS:
  1,476 live OKX DOGE-USDT ticks collected 2026-09-13, ~290ms-lagged price
  moves: median 0.000bps, p90 0.000bps, p99 1.19bps, max 7.13bps in 4
  minutes. K_VOL below is calibrated so calm conditions (median case) sit
  near the floor and the tail (p99-adjacent vol readings) pushes visibly
  wider - not fit to arbitrary numbers the way Bot 1's first-cut constants
  were (Bot 1 had no real vol data yet at this stage of its build; this
  does, because the tail-risk question got asked and measured first).

STILL AN ESTIMATE, FLAGGED EXPLICITLY: LATENCY_MS below uses OKX's PUBLIC
REST round trip (~290ms). Per explicit instruction, this must be replaced
with the REAL authenticated order-placement latency once a real OKX API
key exists, and this module's calibration re-checked if that number is
meaningfully different - not carried forward silently.
"""
import math
from dataclasses import dataclass, field

OKX_TAKER_FEE = 0.0010      # confirmed via OKX's own fee page + cross-source check, Lv1/Regular, no threshold
MEXC_MAKER_FEE = 0.0001     # confirmed via MEXC exchangeInfo (DOGEUSD1)
ROUND_TRIP_COST_BPS = (OKX_TAKER_FEE + MEXC_MAKER_FEE) * 1e4  # ~11.0bps, the real floor to clear

MIN_HALF_SPREAD_BPS = 6.0   # floor -> 12bps min total width, clears the ~11bps real round-trip cost
                            # with a small buffer even in the calm/median case
K_VOL = 0.6                 # bps of half-spread per bp of recent realized vol (see docstring: real
                            # OKX data has p99 ~1.2bps/290ms - this keeps calm conditions near the
                            # floor and pushes meaningfully wider only when real vol actually rises)
K_LATENCY = 0.01            # bps of half-spread per ms of round-trip latency - STILL AN ESTIMATE,
                            # see module docstring; recalibrate once real authenticated latency exists
K_RAW_SPREAD = 0.02         # bps of half-spread per bp of MEXC's own raw top-of-book spread
K_VOLUME = 3.0               # inverse-trade-rate term numerator (bps at trades_per_min=0)

MIN_PROFIT_MARGIN_BPS = 0.1  # per-side: don't quote a side unless its actual margin exceeds this


@dataclass
class SpreadInputs:
    okx_bid: float
    okx_ask: float
    recent_vol_bps: float      # short-window realized vol of OKX mid, in bps
    mexc_raw_spread_bps: float  # MEXC DOGEUSD1's own top-of-book spread, in bps
    latency_ms: float          # measured/assumed round-trip to OKX (see docstring caveat)
    mexc_trades_per_min: float  # recent trade rate on MEXC DOGEUSD1


@dataclass
class Quote:
    should_quote_bid: bool
    should_quote_ask: bool
    bid: float = None
    ask: float = None
    be_buy: float = None
    be_sell: float = None
    half_spread_bps: float = None
    total_width_bps: float = None
    floor_bound: bool = False
    components: dict = field(default_factory=dict)
    bid_margin_bps: float = None
    ask_margin_bps: float = None
    reason: str = ""


def compute_half_spread_bps(recent_vol_bps, mexc_raw_spread_bps, latency_ms, mexc_trades_per_min):
    vol_term = K_VOL * recent_vol_bps
    latency_term = K_LATENCY * latency_ms
    spread_term = K_RAW_SPREAD * mexc_raw_spread_bps
    volume_term = K_VOLUME / (mexc_trades_per_min + 1.0)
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


def compute_quote(inputs: SpreadInputs, mexc_price_precision: int,
                   okx_taker_fee=OKX_TAKER_FEE, mexc_maker_fee=MEXC_MAKER_FEE) -> Quote:
    # REAL gate #1: OKX data must be structurally valid before anything else
    # is computed from it. This is the check that actually has teeth in this
    # design (see module docstring for why a profitability gate doesn't).
    if inputs.okx_bid is None or inputs.okx_ask is None:
        return Quote(should_quote_bid=False, should_quote_ask=False,
                     reason="OKX data missing (bid or ask is None)")
    if inputs.okx_bid <= 0 or inputs.okx_ask <= 0:
        return Quote(should_quote_bid=False, should_quote_ask=False,
                     reason=f"OKX price non-positive: bid={inputs.okx_bid} ask={inputs.okx_ask}")
    if inputs.okx_bid > inputs.okx_ask:
        return Quote(should_quote_bid=False, should_quote_ask=False,
                     reason=f"OKX book crossed/stale: bid={inputs.okx_bid} > ask={inputs.okx_ask}")
    if inputs.mexc_raw_spread_bps < 0:
        return Quote(should_quote_bid=False, should_quote_ask=False,
                     reason=f"MEXC raw spread negative ({inputs.mexc_raw_spread_bps}bps) - stale/crossed feed")

    be_buy = inputs.okx_bid * (1 - okx_taker_fee) / (1 + mexc_maker_fee)
    be_sell = inputs.okx_ask * (1 + okx_taker_fee) * (1 + mexc_maker_fee)

    half_spread_bps, components = compute_half_spread_bps(
        inputs.recent_vol_bps, inputs.mexc_raw_spread_bps, inputs.latency_ms, inputs.mexc_trades_per_min)

    bid_raw = be_buy * (1 - half_spread_bps / 1e4)
    ask_raw = be_sell * (1 + half_spread_bps / 1e4)
    bid = round_to_tick(bid_raw, mexc_price_precision, "down")
    ask = round_to_tick(ask_raw, mexc_price_precision, "up")

    bid_margin_bps = (be_buy - bid) / bid * 1e4 if bid > 0 else None
    ask_margin_bps = (ask - be_sell) / ask * 1e4 if ask > 0 else None

    # REAL gate #2: defensive sanity floor, not a profitability check (see
    # docstring - margin here is ~= half_spread_bps by construction given
    # valid inputs, always positive). This catches genuine breakage: rounding
    # producing a non-positive price, or be_buy/be_sell computed as
    # non-positive (shouldn't happen given gate #1, but not assumed).
    should_quote_bid = bid > 0 and be_buy > 0 and (bid_margin_bps is not None and bid_margin_bps > MIN_PROFIT_MARGIN_BPS)
    should_quote_ask = ask > 0 and be_sell > 0 and (ask_margin_bps is not None and ask_margin_bps > MIN_PROFIT_MARGIN_BPS)

    return Quote(should_quote_bid=should_quote_bid, should_quote_ask=should_quote_ask,
                 bid=bid if should_quote_bid else None, ask=ask if should_quote_ask else None,
                 be_buy=be_buy, be_sell=be_sell,
                 half_spread_bps=half_spread_bps, total_width_bps=2 * half_spread_bps,
                 floor_bound=components["floor_bound"], components=components,
                 bid_margin_bps=bid_margin_bps, ask_margin_bps=ask_margin_bps,
                 reason=f"be_buy={be_buy:.6f} be_sell={be_sell:.6f} "
                        f"bid_margin={bid_margin_bps:.3f}bps ask_margin={ask_margin_bps:.3f}bps")


def demo_scenarios():
    """Real, live-fetched OKX/MEXC prices, not synthetic - the exact thing
    that would have caught Bot 1's profitability bug earlier if it had been
    the standard from the start."""
    import requests
    m = requests.get("https://api.mexc.com/api/v3/ticker/bookTicker",
                      params={"symbol": "DOGEUSD1"}, timeout=10).json()
    o = requests.get("https://www.okx.com/api/v5/market/ticker",
                      params={"instId": "DOGE-USDT"}, timeout=10).json()["data"][0]
    mexc_bid, mexc_ask = float(m["bidPrice"]), float(m["askPrice"])
    okx_bid, okx_ask = float(o["bidPx"]), float(o["askPx"])
    mexc_raw_spread_bps = (mexc_ask - mexc_bid) / mexc_bid * 1e4
    print(f"LIVE: MEXC bid={mexc_bid} ask={mexc_ask} (spread {mexc_raw_spread_bps:.2f}bps)  "
          f"OKX bid={okx_bid} ask={okx_ask}")
    print(f"gross dislocation (OKX bid - MEXC bid): "
          f"{(okx_bid - mexc_bid) / mexc_bid * 1e4:.2f}bps\n")

    scenarios = {
        "calm":      dict(recent_vol_bps=0.05, latency_ms=290, mexc_trades_per_min=20),
        "p99_vol":   dict(recent_vol_bps=1.19, latency_ms=290, mexc_trades_per_min=20),
        "high_vol":  dict(recent_vol_bps=7.13, latency_ms=290, mexc_trades_per_min=20),
        "dead_flat": dict(recent_vol_bps=0.02, latency_ms=290, mexc_trades_per_min=1),
    }
    print(f"{'scenario':12s} {'half_bps':>9s} {'width_bps':>10s} {'bid':>10s} {'ask':>10s} "
          f"{'q_bid':>5s} {'q_ask':>5s}  margins")
    for name, s in scenarios.items():
        q = compute_quote(SpreadInputs(okx_bid=okx_bid, okx_ask=okx_ask,
                                        mexc_raw_spread_bps=mexc_raw_spread_bps, **s), 5)
        bid_s = f"{q.bid:.5f}" if q.bid is not None else "  BLOCKED"
        ask_s = f"{q.ask:.5f}" if q.ask is not None else "  BLOCKED"
        print(f"{name:12s} {q.half_spread_bps:9.3f} {q.total_width_bps:10.3f} "
              f"{bid_s:>10s} {ask_s:>10s} {str(q.should_quote_bid):>5s} {str(q.should_quote_ask):>5s}  "
              f"bid_margin={q.bid_margin_bps:.2f}bps ask_margin={q.ask_margin_bps:.2f}bps")


if __name__ == "__main__":
    demo_scenarios()
