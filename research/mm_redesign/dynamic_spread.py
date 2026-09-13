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
fair_mid = (be_buy + be_sell) / 2 sits in the middle of the profitable
window Step 1 measured. Quoting bid = fair_mid - half_spread and
ask = fair_mid + half_spread keeps BOTH sides inside that window for any
half_spread >= 0 (bid is always <= be_buy, ask always >= be_sell, since
fair_mid is their midpoint) - the choice of half_spread is purely a
fill-probability/risk decision, not a profitability one. Profitability
gating is a separate, simpler check: only quote at all when
be_buy > be_sell by more than a small epsilon (a real, non-trivial window
exists right now).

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

MIN_PROFIT_WINDOW_BPS = 0.1  # don't quote at all if be_buy-be_sell window is this thin or less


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
    should_quote: bool
    bid: float = None
    ask: float = None
    half_spread_bps: float = None
    total_width_bps: float = None
    floor_bound: bool = False
    components: dict = field(default_factory=dict)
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
    window_bps = (inputs.be_buy - inputs.be_sell) / inputs.fair_mid * 1e4
    if window_bps <= MIN_PROFIT_WINDOW_BPS:
        return Quote(should_quote=False,
                     reason=f"profit window {window_bps:.3f}bps <= floor {MIN_PROFIT_WINDOW_BPS}bps")

    half_spread_bps, components = compute_half_spread_bps(
        inputs.recent_vol_bps, inputs.raw_spread_bps, inputs.latency_ms, inputs.trades_per_min)

    bid_raw = inputs.fair_mid * (1 - half_spread_bps / 1e4)
    ask_raw = inputs.fair_mid * (1 + half_spread_bps / 1e4)
    bid = round_to_tick(bid_raw, precision, "down")
    ask = round_to_tick(ask_raw, precision, "up")

    return Quote(should_quote=True, bid=bid, ask=ask, half_spread_bps=half_spread_bps,
                 total_width_bps=2 * half_spread_bps, floor_bound=components["floor_bound"],
                 components=components,
                 reason=f"profit window {window_bps:.3f}bps, fair_mid={inputs.fair_mid}")


def demo_scenarios():
    """Fixed, hand-picked scenarios against a realistic DOGEUSD1 fair value
    (today's live be_buy/be_sell would need the b/br legs; this demo uses a
    representative fair_mid derived from live DOGEUSD1 data observed during
    Step 3's run, ~0.0838, with a synthetic 10bps profit window - the window
    width itself doesn't come from live b/br data here, only fair_mid does)."""
    fair_mid = 0.08380
    be_buy = fair_mid * 1.0005   # +5bps synthetic profit window, for demo only
    be_sell = fair_mid * 0.9995  # -5bps
    precision = 5

    scenarios = {
        "calm":             dict(recent_vol_bps=1.5,  raw_spread_bps=32, latency_ms=150, trades_per_min=40),
        "volatile":         dict(recent_vol_bps=25.0, raw_spread_bps=32, latency_ms=150, trades_per_min=60),
        "wide_raw_spread":  dict(recent_vol_bps=2.0,  raw_spread_bps=80, latency_ms=150, trades_per_min=20),
        "tight_raw_spread": dict(recent_vol_bps=1.0,  raw_spread_bps=10, latency_ms=150, trades_per_min=80),
        "dead_flat":        dict(recent_vol_bps=0.1,  raw_spread_bps=32, latency_ms=150, trades_per_min=1),
    }

    print(f"fair_mid={fair_mid}  be_buy={be_buy:.6f}  be_sell={be_sell:.6f}  "
          f"(synthetic 10bps profit window for demo)\n")
    print(f"{'scenario':18s} {'half_bps':>9s} {'width_bps':>10s} {'bid':>10s} {'ask':>10s} "
          f"{'floor?':>7s}  components")
    for name, s in scenarios.items():
        q = compute_quote(SpreadInputs(fair_mid=fair_mid, be_buy=be_buy, be_sell=be_sell, **s), precision)
        print(f"{name:18s} {q.half_spread_bps:9.3f} {q.total_width_bps:10.3f} "
              f"{q.bid:10.5f} {q.ask:10.5f} {str(q.floor_bound):>7s}  {q.components}")


if __name__ == "__main__":
    demo_scenarios()
