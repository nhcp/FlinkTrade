#!/usr/bin/env python3
"""How far from top-of-book can a resting quote sit and still be flattenable at a profit?

That is the only question that decides whether "hedge immediately or don't quote" is
viable on a given triangle. For each of the four quote configurations we compute the
break-even resting price - the price at which an immediate taker hedge through the other
two legs exactly repays the fill - and express it as basis points of edge relative to the
current best bid/ask on the quoting leg.

  edge > 0  quote can rest AT or INSIDE top-of-book and still be flattened for a profit
  edge < 0  quote must rest |edge| bps BEHIND top-of-book, where it only fills on a sweep

Public market data only. No credentials, no orders.
"""
import sys, os, json, time, statistics, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "pb"))
import websocket
from PushDataV3ApiWrapper_pb2 import PushDataV3ApiWrapper

QUOTE_LEG_C, QUOTE_LEG_T, BRIDGE = "BTCUSDC", "BTCUSDT", "USDCUSDT"
LEGS = [QUOTE_LEG_T, QUOTE_LEG_C, BRIDGE]

# from GET /api/v3/exchangeInfo, per symbol
TAKER = {"BTCUSDT": 0.0005, "BTCUSDC": 0.0, "USDCUSDT": 0.0}
MAKER = {"BTCUSDT": 0.0,    "BTCUSDC": 0.0, "USDCUSDT": 0.0}

CONFIGS = {
    "A  maker BUY  BTCUSDC -> hedge SELL BTCUSDT + BUY USDC": "A",
    "B  maker SELL BTCUSDC -> hedge BUY  BTCUSDT + SELL USDC": "B",
    "C  maker BUY  BTCUSDT -> hedge SELL BTCUSDC + SELL USDC": "C",
    "D  maker SELL BTCUSDT -> hedge BUY  BTCUSDC + BUY  USDC": "D",
}


def edges(bk):
    tb, tbq, ta, taq = bk["BTCUSDT"]
    cb, cbq, ca, caq = bk["BTCUSDC"]
    ub, ubq, ua, uaq = bk["USDCUSDT"]
    ft, fc, fu = TAKER["BTCUSDT"], TAKER["BTCUSDC"], TAKER["USDCUSDT"]
    mc, mt = MAKER["BTCUSDC"], MAKER["BTCUSDT"]
    out = {}

    # A: filled long BTC at P (USDC). Unwind: sell BTC->USDT at tb, buy USDC at ua.
    be = tb * (1 - ft) / (ua * (1 + fu)) / (1 + mc)
    out["A"] = ((be - cb) / cb * 1e4, min(tb * tbq, ua * uaq))

    # B: filled short BTC at P (USDC). Unwind: buy BTC with USDT at ta, sell USDC at ub.
    be = ta * (1 + ft) / (ub * (1 - fu)) * (1 + mc)
    out["B"] = ((ca - be) / ca * 1e4, min(ta * taq, ub * ubq))

    # C: filled long BTC at P (USDT). Unwind: sell BTC->USDC at cb, sell USDC->USDT at ub.
    be = cb * (1 - fc) * ub * (1 - fu) / (1 + mt)
    out["C"] = ((be - tb) / tb * 1e4, min(cb * cbq, ub * ubq))

    # D: filled short BTC at P (USDT). Unwind: buy BTC with USDC at ca, buy USDC at ua.
    be = ca * (1 + fc) * ua * (1 + fu) * (1 + mt)
    out["D"] = ((ta - be) / ta * 1e4, min(ca * caq, ua * uaq))
    return out


def main(dur=300):
    ws = websocket.create_connection("wss://wbs-api.mexc.com/ws", timeout=10)
    ws.send(json.dumps({"method": "SUBSCRIPTION", "id": 1,
                        "params": [f"spot@public.aggre.bookTicker.v3.api.pb@10ms@{s}" for s in LEGS]}))
    ws.settimeout(3)
    bk, acc = {}, collections.defaultdict(list)
    hedge_sz = collections.defaultdict(list)
    t0 = last_ping = time.time()
    while time.time() - t0 < dur:
        if time.time() - last_ping > 20:
            ws.send(json.dumps({"method": "PING"})); last_ping = time.time()
        try:
            op, data = ws.recv_data()
        except websocket.WebSocketTimeoutException:
            continue
        if op == websocket.ABNF.OPCODE_TEXT:
            continue
        m = PushDataV3ApiWrapper(); m.ParseFromString(data)
        b = m.publicAggreBookTicker
        bk[m.symbol] = (float(b.bidPrice), float(b.bidQuantity),
                        float(b.askPrice), float(b.askQuantity))
        if len(bk) < 3:
            continue
        for k, (e, sz) in edges(bk).items():
            acc[k].append(e); hedge_sz[k].append(sz)
    ws.close()

    print(f"\n{len(acc['A']):,} samples over {dur}s on {'/'.join(LEGS)}")
    print("\nEdge in bps relative to best bid/ask on the quoting leg.")
    print("Positive = a resting quote at top-of-book can be flattened profitably on fill.\n")
    for label, k in CONFIGS.items():
        a = sorted(acc[k]); h = sorted(hedge_sz[k])
        p = lambda q: a[min(len(a) - 1, int(len(a) * q))]
        pos = sum(1 for x in a if x > 0) / len(a) * 100
        print(f"  {label}")
        print(f"      edge bps   p1={p(.01):7.2f}  p25={p(.25):7.2f}  p50={p(.50):7.2f}  "
              f"p75={p(.75):7.2f}  p99={p(.99):7.2f}")
        print(f"      positive {pos:6.2f}% of the time   "
              f"hedge top-of-book $ p50={h[len(h)//2]:,.0f} p10={h[len(h)//10]:,.0f}\n")
    json.dump({k: v for k, v in acc.items()}, open("maker_edge_samples.json", "w"))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 300)
