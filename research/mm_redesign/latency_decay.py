#!/usr/bin/env python3
"""Does the measured edge survive the time it takes to act on it?

Config C is the only profitable quote configuration on BTCUSDT/BTCUSDC/USDCUSDT, with a
median edge around half a basis point. Between a fill happening and the hedge landing there
is websocket push latency plus REST round trip. This measures two things over that delay:

  1. how far BTC moves - if the move dwarfs the edge, the edge is noise
  2. whether an edge that is positive now is still positive when the hedge lands

Public market data only. No credentials, no orders.
"""
import sys, os, json, time, bisect, statistics
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "pb"))
import websocket
from PushDataV3ApiWrapper_pb2 import PushDataV3ApiWrapper

LEGS = ["BTCUSDT", "BTCUSDC", "USDCUSDT"]
TAKER = {"BTCUSDT": 0.0005, "BTCUSDC": 0.0, "USDCUSDT": 0.0}
DELAYS_MS = [120, 250, 370, 500, 1000]   # ws-only, rest-only, realistic total, slow, very slow


def config_c_edge(bk):
    """bps of edge on a resting BUY at the BTCUSDT bid, hedged out through the other two legs."""
    tb = bk["BTCUSDT"][0]
    cb = bk["BTCUSDC"][0]
    ub = bk["USDCUSDT"][0]
    be = cb * (1 - TAKER["BTCUSDC"]) * ub * (1 - TAKER["USDCUSDT"])
    return (be - tb) / tb * 1e4


def main(dur=300):
    ws = websocket.create_connection("wss://wbs-api.mexc.com/ws", timeout=10)
    ws.send(json.dumps({"method": "SUBSCRIPTION", "id": 1,
                        "params": [f"spot@public.aggre.bookTicker.v3.api.pb@10ms@{s}" for s in LEGS]}))
    ws.settimeout(3)
    bk = {}
    ts, mids, edges = [], [], []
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
            continue
        m = PushDataV3ApiWrapper()
        m.ParseFromString(data)
        b = m.publicAggreBookTicker
        bk[m.symbol] = (float(b.bidPrice), float(b.bidQuantity),
                        float(b.askPrice), float(b.askQuantity))
        if len(bk) < 3:
            continue
        ts.append(time.time() * 1000)
        mids.append((bk["BTCUSDT"][0] + bk["BTCUSDT"][2]) / 2)
        edges.append(config_c_edge(bk))
    ws.close()

    print("\n%s samples over %ds\n" % (format(len(ts), ","), dur))
    print("BTCUSDT mid move over the hedge delay, in bps (absolute):")
    print("  %8s %8s %8s %8s %8s   vs the +0.52bps median edge" % ("delay", "p50", "p75", "p90", "p99"))
    for d in DELAYS_MS:
        mv = []
        for i, t in enumerate(ts):
            j = bisect.bisect_left(ts, t + d)
            if j < len(ts):
                mv.append(abs(mids[j] - mids[i]) / mids[i] * 1e4)
        if not mv:
            continue
        mv.sort()
        p = lambda q: mv[min(len(mv) - 1, int(len(mv) * q))]
        print("  %6dms %8.2f %8.2f %8.2f %8.2f" % (d, p(.50), p(.75), p(.90), p(.99)))

    print("\nEdge decay - given the edge is positive now, is it still positive after the delay?")
    print("  %8s %9s %13s %18s" % ("delay", "still>0", "still>0.5bps", "median edge then"))
    for d in DELAYS_MS:
        later = []
        for i, t in enumerate(ts):
            if edges[i] <= 0:
                continue
            j = bisect.bisect_left(ts, t + d)
            if j < len(ts):
                later.append(edges[j])
        if not later:
            continue
        pos = sum(1 for x in later if x > 0) / len(later) * 100
        half = sum(1 for x in later if x > 0.5) / len(later) * 100
        print("  %6dms %8.1f%% %12.1f%% %17.2f" % (d, pos, half, statistics.median(later)))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 300)
