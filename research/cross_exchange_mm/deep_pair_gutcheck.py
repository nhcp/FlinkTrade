#!/usr/bin/env python3
"""Bot 2 close-out check: does real dislocation exist on MEXC's DEEP/liquid
pairs vs OKX (BTCUSDT/ETHUSDT-class), as opposed to the thin USD1-quoted
legs already killed (see mexc_bookticker_unreliable_reference memory)?

Public market data only, no credentials, no orders, REST polling (no WS -
this is a quick gut-check, not a full build).

METHODOLOGY, applying the lesson this check exists to apply: measured
against REAL TRADE PRINTS on both venues (MEXC GET /api/v3/trades, OKX GET
/api/v5/market/trades), not bookTicker/ticker bid-ask - the same artifact
that fooled the original (thin-leg) Bot 2 investigation. Also independently
checks whether MEXC's bookTicker on these DEEP pairs actually tracks real
trades closely (validating the "deep = reliable proxy" assumption itself,
rather than assuming it because the pair is "deep").
"""
import time
import requests

MEXC_BASE = "https://api.mexc.com"
OKX_BASE = "https://www.okx.com"

PAIRS = [
    ("BTCUSDT", "BTC-USDT"),
    ("ETHUSDT", "ETH-USDT"),
]

OKX_TAKER_FEE = 0.0010  # confirmed OKX fee page, Lv1/Regular (same as Bot 2's mexc_okx_spread.py)


def mexc_fees(symbol):
    info = requests.get(f"{MEXC_BASE}/api/v3/exchangeInfo", params={"symbol": symbol}, timeout=10).json()
    s = info["symbols"][0]
    return float(s.get("makerCommission") or 0), float(s.get("takerCommission") or 0)


def mexc_last_trade(symbol):
    r = requests.get(f"{MEXC_BASE}/api/v3/trades", params={"symbol": symbol, "limit": 1}, timeout=10).json()
    return float(r[0]["price"])


def mexc_book_ticker(symbol):
    r = requests.get(f"{MEXC_BASE}/api/v3/ticker/bookTicker", params={"symbol": symbol}, timeout=10).json()
    return (float(r["bidPrice"]) + float(r["askPrice"])) / 2


def okx_last_trade(inst_id):
    r = requests.get(f"{OKX_BASE}/api/v5/market/trades", params={"instId": inst_id, "limit": 1}, timeout=10).json()
    return float(r["data"][0]["px"])


def run(mexc_sym, okx_inst, duration_s=75, poll_s=3):
    maker_fee, taker_fee = mexc_fees(mexc_sym)
    round_trip_cost_bps = (maker_fee + OKX_TAKER_FEE) * 1e4  # MEXC maker fill + OKX taker hedge, Bot 2's own model
    print(f"\n=== {mexc_sym} vs {okx_inst} ===")
    print(f"MEXC maker fee: {maker_fee*1e4:.2f}bps, OKX taker fee: {OKX_TAKER_FEE*1e4:.2f}bps, "
          f"round-trip cost floor: {round_trip_cost_bps:.2f}bps")

    dislocation_bps = []
    booktick_gap_bps = []  # (mexc bookTicker mid - mexc real trade) - validates the "deep=reliable" assumption
    t0 = time.time()
    while time.time() - t0 < duration_s:
        try:
            mexc_trade = mexc_last_trade(mexc_sym)
            mexc_mid = mexc_book_ticker(mexc_sym)
            okx_trade = okx_last_trade(okx_inst)
        except Exception as e:
            print(f"  (fetch error, skipping sample: {type(e).__name__}: {e})")
            time.sleep(poll_s)
            continue
        dislocation_bps.append((okx_trade - mexc_trade) / mexc_trade * 1e4)
        booktick_gap_bps.append((mexc_mid - mexc_trade) / mexc_trade * 1e4)
        time.sleep(poll_s)

    if not dislocation_bps:
        print("  no samples collected")
        return

    d = sorted(dislocation_bps)
    g = sorted(booktick_gap_bps)
    p = lambda a, q: a[min(len(a) - 1, int(len(a) * q))]
    print(f"  {len(d)} samples over {duration_s}s")
    print(f"  real-trade dislocation (OKX - MEXC), bps: "
          f"p10={p(d,.1):.3f} p50={p(d,.5):.3f} p90={p(d,.9):.3f} "
          f"max_abs={max(abs(x) for x in d):.3f}")
    print(f"  MEXC bookTicker-mid vs MEXC real-trade gap, bps: "
          f"p10={p(g,.1):.3f} p50={p(g,.5):.3f} p90={p(g,.9):.3f} "
          f"(validates whether bookTicker is actually trustworthy here)")
    net_bps = p(d, .5) - round_trip_cost_bps
    print(f"  median dislocation net of round-trip cost: {net_bps:+.3f}bps "
          f"({'clears cost' if net_bps > 0 else 'does NOT clear cost'})")


if __name__ == "__main__":
    for mexc_sym, okx_inst in PAIRS:
        run(mexc_sym, okx_inst)
