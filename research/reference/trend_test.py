import json
import time
import urllib.request

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
URL = ("https://api.binance.com/api/v3/klines"
       "?symbol={}&interval=1d&limit=1000&startTime={}")
SMA = 200
COST_SIDE = 0.0045
GATE_DD_FACTOR = 0.6


def fetch_daily(symbol):
    start = 1483228800000
    closes, stamps = [], []
    while True:
        req = urllib.request.Request(URL.format(symbol, start),
                                     headers={"User-Agent": "trend-test/1.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            batch = json.loads(r.read().decode())
        if not batch:
            break
        for k in batch:
            stamps.append(int(k[0]))
            closes.append(float(k[4]))
        if len(batch) < 1000:
            break
        start = batch[-1][0] + 86400000
        time.sleep(0.3)
    return stamps, closes


def max_drawdown(equity):
    peak, mdd = equity[0], 0.0
    for e in equity:
        peak = max(peak, e)
        mdd = max(mdd, (peak - e) / peak)
    return mdd


def sharpe(rets):
    n = len(rets)
    if n < 2:
        return 0.0
    m = sum(rets) / n
    var = sum((r - m) ** 2 for r in rets) / (n - 1)
    sd = var ** 0.5
    return (m / sd) * (365 ** 0.5) if sd > 0 else 0.0


def run(symbol):
    stamps, closes = fetch_daily(symbol)
    n = len(closes)
    sma = [None] * n
    for i in range(SMA - 1, n):
        sma[i] = sum(closes[i - SMA + 1: i + 1]) / SMA

    strat_rets, bh_rets = [], []
    strat_eq, bh_eq = [1.0], [1.0]
    pos, switches = 0, 0
    start_i = SMA
    for i in range(start_i, n):
        new_pos = 1 if closes[i - 1] > sma[i - 1] else 0
        r = closes[i] / closes[i - 1] - 1
        cost = COST_SIDE if new_pos != pos else 0.0
        if new_pos != pos:
            switches += 1
        sr = new_pos * r - cost
        pos = new_pos
        strat_rets.append(sr)
        bh_rets.append(r)
        strat_eq.append(strat_eq[-1] * (1 + sr))
        bh_eq.append(bh_eq[-1] * (1 + r))

    days = len(strat_rets)
    years = days / 365
    half = days // 2

    def tot(rets):
        e = 1.0
        for r in rets:
            e *= 1 + r
        return (e - 1) * 100

    s_tot, b_tot = tot(strat_rets), tot(bh_rets)
    s_cagr = ((1 + s_tot / 100) ** (1 / years) - 1) * 100
    b_cagr = ((1 + b_tot / 100) ** (1 / years) - 1) * 100
    s_sh, b_sh = sharpe(strat_rets), sharpe(bh_rets)
    s_dd, b_dd = max_drawdown(strat_eq) * 100, max_drawdown(bh_eq) * 100
    h1, h2 = tot(strat_rets[:half]), tot(strat_rets[half:])

    import datetime
    d0 = datetime.datetime.utcfromtimestamp(stamps[start_i] / 1000).date()
    d1 = datetime.datetime.utcfromtimestamp(stamps[-1] / 1000).date()
    print(f"\n=== {symbol}  {d0} .. {d1}  ({years:.1f}y, "
          f"{switches} switches ~ {switches / 2 / years:.1f} round trips/yr) ===")
    print(f"strategy: total {s_tot:+.0f}%  CAGR {s_cagr:+.1f}%  "
          f"Sharpe {s_sh:.2f}  maxDD {s_dd:.1f}%")
    print(f"buy&hold: total {b_tot:+.0f}%  CAGR {b_cagr:+.1f}%  "
          f"Sharpe {b_sh:.2f}  maxDD {b_dd:.1f}%")
    print(f"halves net: H1 {h1:+.0f}%  H2 {h2:+.0f}%")

    c1 = h1 > 0 and h2 > 0
    c2 = s_sh >= b_sh
    c3 = s_dd <= GATE_DD_FACTOR * b_dd
    print(f"gate: both halves >0: {c1} | Sharpe >= B&H: {c2} | "
          f"maxDD <= {GATE_DD_FACTOR}x B&H: {c3}")
    return c1 and c2 and c3


def main():
    passed = [s for s in SYMBOLS if run(s)]
    print("\n" + "=" * 60)
    if passed:
        print(f"VERDICT: PASS on {', '.join(passed)} -> "
              "eligible for Strategy Lab paper candidate")
    else:
        print("VERDICT: KILL — no asset met all three committed conditions")


if __name__ == "__main__":
    main()
