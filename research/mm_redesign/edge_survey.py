#!/usr/bin/env python3
"""Survey the break-even maker edge across many MEXC triangles at once.

For each triangle and each of the four quote configurations, compute the price at which a
resting quote could be immediately flattened through the other two legs at zero net profit,
and express that as bps relative to current top-of-book on the quoting leg.

  edge > 0  the quote can rest at top-of-book and still be flattened for a profit
  edge < 0  the quote must sit |edge| bps behind top-of-book, where it fills only on a sweep

Per-symbol maker/taker fees are read live from exchangeInfo - they are NOT uniform on MEXC
and the difference decides which configurations are viable.

Public market data only. No credentials, no orders.
"""
import sys, os, json, time, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "pb"))
import requests
import websocket
from PushDataV3ApiWrapper_pb2 import PushDataV3ApiWrapper

WS = "wss://wbs-api.mexc.com/ws"
MAX_SUBS = 30          # documented ceiling for one connection

# (base, quote_a, quote_b) - quoting leg is base/quote_a, hedge runs base/quote_b + bridge
TRIANGLES = [
    ("BTC", "USDC", "USDT"),
    ("ETH", "USDC", "USDT"),
    ("SOL", "USDC", "USDT"),
    ("XRP", "USDC", "USDT"),
    ("BNB", "USDC", "USDT"),
    ("GOLD(XAUT)", "USD1", "USDT"),
    ("BTC", "USD1", "USDT"),
    ("DOGE", "USD1", "USDT"),
]


def symbols_for(tri):
    base, qa, qb = tri
    return base + qa, base + qb, qa + qb if qa + qb else None


def load_fees(symbols):
    info = requests.get("https://api.mexc.com/api/v3/exchangeInfo", timeout=30).json()["symbols"]
    ex = {s["symbol"]: s for s in info}
    fees = {}
    for s in symbols:
        if s not in ex:
            continue
        fees[s] = (float(ex[s].get("makerCommission") or 0),
                   float(ex[s].get("takerCommission") or 0))
    return fees


def edges(a_sym, b_sym, br_sym, bk, fees):
    """Return {config: edge_bps}. a_sym is base/qa, b_sym is base/qb, br_sym is qa/qb."""
    ab, abq, aa, aaq = bk[a_sym]      # base priced in qa
    bb, bbq, ba, baq = bk[b_sym]      # base priced in qb
    rb, rbq, ra, raq = bk[br_sym]     # qa priced in qb
    fa, fb, fr = fees[a_sym][1], fees[b_sym][1], fees[br_sym][1]
    ma, mb = fees[a_sym][0], fees[b_sym][0]
    out = {}

    # A: maker BUY on base/qa. Long base, paid qa. Unwind: sell base for qb, buy qa back.
    be = bb * (1 - fb) / (ra * (1 + fr)) / (1 + ma)
    out["A_buy_qa"] = (be - ab) / ab * 1e4

    # B: maker SELL on base/qa. Short base, hold qa. Unwind: buy base with qb, sell qa.
    be = ba * (1 + fb) / (rb * (1 - fr)) * (1 + ma)
    out["B_sell_qa"] = (aa - be) / aa * 1e4

    # C: maker BUY on base/qb. Unwind: sell base for qa, convert qa to qb.
    be = ab * (1 - fa) * rb * (1 - fr) / (1 + mb)
    out["C_buy_qb"] = (be - bb) / bb * 1e4

    # D: maker SELL on base/qb. Unwind: buy base with qa, buy qa with qb.
    be = aa * (1 + fa) * ra * (1 + fr) * (1 + mb)
    out["D_sell_qb"] = (ba - be) / ba * 1e4
    return out


def main(dur=240):
    tris = [(t, symbols_for(t)) for t in TRIANGLES]
    syms = sorted({s for _, trio in tris for s in trio})
    if len(syms) > MAX_SUBS:
        sys.exit("%d symbols exceeds the %d-subscription limit for one connection"
                 % (len(syms), MAX_SUBS))
    fees = load_fees(syms)
    missing = [s for s in syms if s not in fees]
    if missing:
        sys.exit("not listed on MEXC: %s" % missing)

    ws = websocket.create_connection(WS, timeout=10)
    ws.send(json.dumps({"method": "SUBSCRIPTION", "id": 1,
                        "params": [f"spot@public.aggre.bookTicker.v3.api.pb@100ms@{s}" for s in syms]}))
    ws.settimeout(3)
    bk = {}
    acc = collections.defaultdict(lambda: collections.defaultdict(list))
    t0 = last_ping = time.time()
    while time.time() - t0 < dur:
        if time.time() - last_ping > 20:
            ws.send(json.dumps({"method": "PING"}))
            last_ping = time.time()
        try:
            op, data = ws.recv_data()
        except websocket.WebSocketTimeoutException:
            continue
        if op == websocket.ABNF.OPCODE_TEXT:
            txt = data.decode("utf-8", "replace")
            if '"code":0' not in txt:
                print("  ws:", txt[:200])
            continue
        m = PushDataV3ApiWrapper()
        m.ParseFromString(data)
        b = m.publicAggreBookTicker
        try:
            bk[m.symbol] = (float(b.bidPrice), float(b.bidQuantity),
                            float(b.askPrice), float(b.askQuantity))
        except ValueError:
            continue
        for tri, trio in tris:
            if all(s in bk for s in trio) and all(bk[s][0] > 0 and bk[s][2] > 0 for s in trio):
                for k, v in edges(trio[0], trio[1], trio[2], bk, fees).items():
                    acc[tri][k].append(v)
    ws.close()

    print("\nMaker-quote edge by triangle, bps vs top-of-book on the quoting leg.")
    print("Sampled over %ds at 100ms aggregation. Fees are live per-symbol values.\n" % dur)
    hdr = "%-34s %-11s %8s %8s %8s %8s" % ("triangle", "config", "p25", "p50", "p75", "%>0")
    print(hdr)
    print("-" * len(hdr))
    best = []
    for tri, trio in tris:
        if not acc[tri]:
            print("%-34s  no quotes seen" % "/".join(trio))
            continue
        for k in ("A_buy_qa", "B_sell_qa", "C_buy_qb", "D_sell_qb"):
            a = sorted(acc[tri][k])
            if not a:
                continue
            p = lambda q: a[min(len(a) - 1, int(len(a) * q))]
            pos = sum(1 for x in a if x > 0) / len(a) * 100
            flag = "  <-- viable" if pos > 50 and p(.50) > 0 else ""
            print("%-34s %-11s %8.2f %8.2f %8.2f %7.1f%%%s"
                  % ("/".join(trio), k, p(.25), p(.50), p(.75), pos, flag))
            if pos > 50 and p(.50) > 0:
                best.append((p(.50), "/".join(trio), k, pos))
        print()

    print("Viable configurations ranked by median edge:")
    if not best:
        print("  none - every configuration requires quoting behind top-of-book")
    for med, tri, k, pos in sorted(best, reverse=True):
        print("  %7.2f bps  %-34s %-11s positive %.1f%% of the time" % (med, tri, k, pos))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 240)
