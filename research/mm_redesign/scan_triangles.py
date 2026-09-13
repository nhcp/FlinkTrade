#!/usr/bin/env python3
"""Scan MEXC spot for triangulation candidates: base/Q1, base/Q2, Q1/Q2.

Public market data only - no credentials, no production state. Read-only.
Produces the liquidity table used to pick Bot 1's trading set.

Usage: python3 scan_triangles.py [--min-vol 100000] [--out tri.json]
"""
import argparse, collections, itertools, json, sys
import requests

BASE = "https://api.mexc.com"
TIMEOUT = 30


def fetch(path, **params):
    r = requests.get(f"{BASE}{path}", params=params or None, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-vol", type=float, default=100_000,
                    help="minimum 24h quote volume on the WEAKEST leg")
    ap.add_argument("--depth-top", type=int, default=8,
                    help="pull real order books for the top N triangles")
    ap.add_argument("--out", default="triangles.json")
    args = ap.parse_args()

    info = fetch("/api/v3/exchangeInfo")["symbols"]
    tradable = set(fetch("/api/v3/defaultSymbols")["data"])
    ex = {s["symbol"]: s for s in info if s["symbol"] in tradable}
    tick = {t["symbol"]: t for t in fetch("/api/v3/ticker/24hr")}
    book = {b["symbol"]: b for b in fetch("/api/v3/ticker/bookTicker")}
    print(f"{len(info)} listed symbols, {len(ex)} enabled for API trading", file=sys.stderr)

    by_base = collections.defaultdict(set)
    pairs = set()
    for s in ex.values():
        by_base[s["baseAsset"]].add(s["quoteAsset"])
        pairs.add((s["baseAsset"], s["quoteAsset"]))

    def bridge(q1, q2):
        if (q1, q2) in pairs:
            return q1 + q2
        if (q2, q1) in pairs:
            return q2 + q1
        return None

    rows = []
    for base, quotes in by_base.items():
        for q1, q2 in itertools.combinations(sorted(quotes), 2):
            br = bridge(q1, q2)
            if not br:
                continue
            legs = [base + q1, base + q2, br]
            stats = [leg_stats(s, ex, tick, book) for s in legs]
            if any(x is None for x in stats):
                continue
            rows.append({
                "base": base, "quotes": [q1, q2], "legs": legs,
                "min_vol": min(x["vol"] for x in stats),
                "max_spread_bps": max(x["spread_bps"] for x in stats),
                "vols": [round(x["vol"]) for x in stats],
                "spreads_bps": [round(x["spread_bps"], 2) for x in stats],
                "fees": [[x["maker"], x["taker"]] for x in stats],
                # a leg with no MARKET type cannot be flattened with a market order
                "market_order_ok": [x["market_ok"] for x in stats],
            })

    rows.sort(key=lambda r: -r["min_vol"])
    keep = [r for r in rows if r["min_vol"] >= args.min_vol]
    print(f"{len(rows)} structural triangles, {len(keep)} above the volume floor", file=sys.stderr)

    for r in keep[: args.depth_top]:
        r["depth"] = {s: depth_profile(s) for s in r["legs"]}

    json.dump(keep, open(args.out, "w"), indent=1)
    for r in keep[:25]:
        print(f"{r['base']:<10} {'/'.join(r['legs']):<40} weakest leg ${r['min_vol']:>12,.0f}  "
              f"spreads {r['spreads_bps']}  market-order-ok {r['market_order_ok']}")


def leg_stats(sym, ex, tick, book):
    e, t, b = ex.get(sym), tick.get(sym), book.get(sym)
    if not (e and t and b):
        return None
    try:
        bid, ask = float(b["bidPrice"]), float(b["askPrice"])
    except (TypeError, ValueError):
        return None
    if bid <= 0 or ask <= 0:
        return None
    return {
        "vol": float(t["quoteVolume"] or 0),
        "spread_bps": (ask - bid) / ((ask + bid) / 2) * 1e4,
        "maker": e.get("makerCommission"), "taker": e.get("takerCommission"),
        "market_ok": "MARKET" in e["orderTypes"],
    }


def depth_profile(sym, levels=(5, 10, 25)):
    """Cumulative notional available within N bps of mid - what a hedge can actually eat."""
    d = fetch("/api/v3/depth", symbol=sym, limit=100)
    bids = sorted(((float(p), float(q)) for p, q in d["bids"]), key=lambda x: -x[0])
    asks = sorted(((float(p), float(q)) for p, q in d["asks"]), key=lambda x: x[0])
    if not bids or not asks:
        return None
    mid = (bids[0][0] + asks[0][0]) / 2
    out = {"spread_bps": round((asks[0][0] - bids[0][0]) / mid * 1e4, 3)}
    for bps in levels:
        out[f"bid_usd_{bps}bps"] = round(sum(p * q for p, q in bids if p >= mid * (1 - bps / 1e4)))
        out[f"ask_usd_{bps}bps"] = round(sum(p * q for p, q in asks if p <= mid * (1 + bps / 1e4)))
    return out


if __name__ == "__main__":
    main()
