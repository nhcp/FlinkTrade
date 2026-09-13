"""Independent check, no episode/reprice logic: for every real trade on the three
quoting legs, how far (in ticks) was it from the currently cached best bid/ask?
If trades routinely print away from the literal top tick, that - not a bug in
shadow_quoter.py - explains the zero-matching-price-deals result."""
import sys, json, time, collections
sys.path.insert(0, "pb")
import websocket
from PushDataV3ApiWrapper_pb2 import PushDataV3ApiWrapper

SYMS = ["BTCUSD1", "DOGEUSD1", "BNBUSDC"]
PREC = {"BTCUSD1": 2, "DOGEUSD1": 5, "BNBUSDC": 2}

ws = websocket.create_connection("wss://wbs-api.mexc.com/ws", timeout=10)
subs = []
for s in SYMS:
    subs.append(f"spot@public.aggre.bookTicker.v3.api.pb@100ms@{s}")
    subs.append(f"spot@public.aggre.deals.v3.api.pb@100ms@{s}")
ws.send(json.dumps({"method": "SUBSCRIPTION", "id": 1, "params": subs}))
ws.settimeout(3)

bk = {}
exact_top = collections.Counter()
away_ticks = collections.defaultdict(list)
n_trades = collections.Counter()
t0 = last_ping = time.time()
DUR = 150
while time.time() - t0 < DUR:
    if time.time() - last_ping > 20:
        ws.send(json.dumps({"method": "PING"})); last_ping = time.time()
    try:
        op, data = ws.recv_data()
    except websocket.WebSocketTimeoutException:
        continue
    if op == websocket.ABNF.OPCODE_TEXT:
        continue
    m = PushDataV3ApiWrapper(); m.ParseFromString(data)
    sym = m.symbol
    if m.HasField("publicAggreBookTicker"):
        b = m.publicAggreBookTicker
        try:
            bk[sym] = (float(b.bidPrice), float(b.askPrice))
        except ValueError:
            continue
    elif m.HasField("publicAggreDeals") and sym in bk:
        bid, ask = bk[sym]
        tick = 10 ** (-PREC[sym])
        for d in m.publicAggreDeals.deals:
            try:
                p = float(d.price)
            except ValueError:
                continue
            n_trades[sym] += 1
            if abs(p - bid) < 1e-12 or abs(p - ask) < 1e-12:
                exact_top[sym] += 1
            else:
                ref = bid if p < (bid + ask) / 2 else ask
                away_ticks[sym].append(round((p - ref) / tick))
ws.close()

print(f"\n{DUR}s independent probe, bookTicker+deals only, no episode logic\n")
for s in SYMS:
    n = n_trades[s]
    print(f"{s}: {n} trades total, {exact_top[s]} printed exactly at that instant's top-of-book "
          f"({exact_top[s]/n*100:.1f}%)" if n else f"{s}: 0 trades")
    if n and away_ticks[s]:
        at = sorted(away_ticks[s])
        print(f"    ticks away from nearest top-of-book side (0=exact): "
              f"p10={at[len(at)//10]} p50={at[len(at)//2]} p90={at[int(len(at)*.9)]} max={at[-1]}")
