import json
import urllib.request

SYMBOLS = {"PF_XBTUSD": "BTC", "PF_ETHUSD": "ETH", "PF_SOLUSD": "SOL"}
URL = "https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol={}"

ANNUALIZE = 8760
ENTER_ANNUAL = 20.0
EXIT_ANNUAL = 10.0
WINDOW = 24
COST_TAKER = 1.00
COST_MAKER = 0.70
GATE_NET_TAKER = 3.0
GATE_MIN_POS_TRADES = 2


def fetch(symbol):
    req = urllib.request.Request(URL.format(symbol),
                                 headers={"User-Agent": "phase-b/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.loads(r.read().decode())
    rows = [(x["timestamp"], float(x.get("relativeFundingRate") or 0))
            for x in d.get("rates", [])]
    rows.sort()
    return rows


def rolling_mean_annual(rates, i):
    if i + 1 < WINDOW:
        return None
    w = rates[i + 1 - WINDOW: i + 1]
    return sum(w) / WINDOW * ANNUALIZE * 100


def simulate(rows):
    rates = [r for _, r in rows]
    trades = []
    in_pos = False
    entry_i = None
    carry = 0.0
    for i in range(len(rates)):
        m = rolling_mean_annual(rates, i)
        if m is None:
            continue
        if in_pos:
            carry += rates[i]
            if m < EXIT_ANNUAL:
                trades.append({
                    "entry": rows[entry_i][0], "exit": rows[i][0],
                    "hours": i - entry_i, "gross_pct": carry * 100,
                })
                in_pos = False
        else:
            if m >= ENTER_ANNUAL and i + 1 < len(rates):
                in_pos = True
                entry_i = i + 1
                carry = 0.0
    if in_pos:
        trades.append({
            "entry": rows[entry_i][0], "exit": "OPEN",
            "hours": len(rates) - entry_i, "gross_pct": carry * 100,
        })
    return trades


def distribution(rows):
    ann = [r * ANNUALIZE * 100 for _, r in rows]
    n = len(ann)
    out = {}
    for th in (10, 20, 30, 50):
        out[th] = (sum(1 for a in ann if a >= th) / n * 100,
                   sum(1 for a in ann if a <= -th) / n * 100)
    return out, n


def main():
    all_trades = []
    for sym, asset in SYMBOLS.items():
        rows = fetch(sym)
        dist, n = distribution(rows)
        trades = simulate(rows)
        print(f"\n=== {asset} ({sym}) — {n} hourly rows, "
              f"{rows[0][0]} .. {rows[-1][0]} ===")
        print("hours with annualized funding >= +10/+20/+30/+50%: "
              + " / ".join(f"{dist[t][0]:.1f}%" for t in (10, 20, 30, 50)))
        print("hours with annualized funding <= -10/-20/-30/-50%: "
              + " / ".join(f"{dist[t][1]:.1f}%" for t in (10, 20, 30, 50))
              + "  (info only, not tradeable without margin)")
        if not trades:
            print("trades: none")
        for t in trades:
            nt = t["gross_pct"] - COST_TAKER
            nm = t["gross_pct"] - COST_MAKER
            print(f"  {t['entry']} -> {t['exit']}  {t['hours']}h  "
                  f"gross {t['gross_pct']:+.2f}%  "
                  f"net(taker) {nt:+.2f}%  net(maker) {nm:+.2f}%")
            t["asset"] = asset
            all_trades.append(t)

    closed = [t for t in all_trades if t["exit"] != "OPEN"]
    total_taker = sum(t["gross_pct"] - COST_TAKER for t in closed)
    total_maker = sum(t["gross_pct"] - COST_MAKER for t in closed)
    pos_taker = sum(1 for t in closed if t["gross_pct"] - COST_TAKER > 0)
    pos_maker = sum(1 for t in closed if t["gross_pct"] - COST_MAKER > 0)

    print("\n" + "=" * 60)
    print(f"closed trades: {len(closed)}")
    print(f"total net carry, all-taker:  {total_taker:+.2f}%  "
          f"(net-positive trades: {pos_taker})")
    print(f"total net carry, maker-spot: {total_maker:+.2f}%  "
          f"(net-positive trades: {pos_maker})")
    print(f"GATE (committed): net(taker) >= +{GATE_NET_TAKER}% "
          f"AND >= {GATE_MIN_POS_TRADES} net-positive trades")
    if total_taker >= GATE_NET_TAKER and pos_taker >= GATE_MIN_POS_TRADES:
        print("VERDICT: PASS")
    elif total_maker >= GATE_NET_TAKER and pos_maker >= GATE_MIN_POS_TRADES:
        print("VERDICT: CONDITIONAL PASS (maker-only execution)")
    else:
        print("VERDICT: KILL")
    print("note: assumes perfect hedge (no basis P&L), no funding while "
          "flat, costs as constants; paper phase tests execution reality")


if __name__ == "__main__":
    main()
