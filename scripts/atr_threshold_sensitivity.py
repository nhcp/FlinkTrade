"""
ATR_MIN_PCT sensitivity sweep (June 2026).

Reuses the same 90-day BTC 1H/5m data and causal regime/ATR calc as
scripts/gate_hours_full_90d.py, but sweeps ATR_MIN_PCT across several
candidate values to show how much eligible-hours/day actually changes
for S1/S4/S6/S8/S10 - a quick before-you-decide-where-to-set-it check,
not a recommendation.

Scope intentionally narrowed per request: BTC only, S1/S4/S6/S8/S10
only, no S2/S3/S5/S7/S9 (S2/S5 aren't ATR-gated at all; S3 needs F&G;
S7/S9 need the ML replay - none of those would move with this
threshold sweep anyway, except S7/S9 partially, which is out of scope
for this quick pass).

Read-only against Kraken's public candle API.
"""
import sys
sys.path.insert(0, '.')

import time
from datetime import datetime, timedelta, timezone

import pandas as pd
import pandas_ta as ta
import requests

SYMBOL     = 'PI_XBTUSD'
CHARTS_URL = 'https://futures.kraken.com/api/charts/v1/trade'
DAYS       = 90
CURRENT_THRESHOLD = 0.0024
CANDIDATE_THRESHOLDS = [0.0010, 0.0015, 0.0020, 0.0024]


def fetch(interval, days, chunk_days):
    now_s   = int(datetime.now(timezone.utc).timestamp())
    start_s = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())
    chunk_s = chunk_days * 24 * 60 * 60
    frames = []
    t = start_s
    while t < now_s - 60:
        t_end = min(t + chunk_s, now_s)
        r = requests.get(f"{CHARTS_URL}/{SYMBOL}/{interval}",
                          params={"from": t, "to": t_end}, timeout=15)
        r.raise_for_status()
        candles = r.json().get("candles", [])
        if candles:
            df_c = pd.DataFrame(candles)
            df_c["time"] = pd.to_datetime(df_c["time"], unit="ms").astype('datetime64[ns]')
            for col in ["open", "high", "low", "close", "volume"]:
                df_c[col] = pd.to_numeric(df_c[col], errors="coerce")
            frames.append(df_c[["time", "open", "high", "low", "close", "volume"]])
        t = t_end - 3600 if t_end < now_s else t_end
        time.sleep(0.25)
    df = (pd.concat(frames, ignore_index=True).drop_duplicates(subset="time")
            .sort_values("time").reset_index(drop=True)
            .dropna(subset=["open", "high", "low", "close", "volume"]))
    return df


def main():
    print(f"Fetching {DAYS}d of {SYMBOL} 1H and 5m candles...")
    df_1h = fetch('1h', DAYS, 25)
    df_5m = fetch('5m', DAYS, 6)
    print(f"  1H: {len(df_1h)}  5m: {len(df_5m)}")

    adx_1h = ta.adx(df_1h['high'], df_1h['low'], df_1h['close'], length=14)
    df_1h['adx'] = adx_1h[next(c for c in adx_1h.columns if c.startswith('ADX_'))]
    df_1h['regime'] = df_1h['adx'].apply(
        lambda v: 'trending' if v > 25 else ('ranging' if v < 20 else 'transition') if pd.notna(v) else 'unknown')

    df_5m['atr'] = ta.atr(df_5m['high'], df_5m['low'], df_5m['close'], length=14)
    df_5m['atr_pct'] = df_5m['atr'] / df_5m['close']

    master = pd.merge_asof(
        df_1h[['time', 'adx', 'regime']].sort_values('time'),
        df_5m[['time', 'atr_pct']].sort_values('time'),
        on='time', direction='backward')
    master = master.dropna(subset=['adx', 'atr_pct']).reset_index(drop=True)
    total_hours = len(master)
    print(f"\nUsable 1H rows: {total_hours} (~{total_hours/24:.1f} days)\n")

    regime_open_trend_trans = master['regime'].isin(['trending', 'transition'])
    regime_open_trend_only  = master['regime'] == 'trending'

    thresholds = sorted(set(CANDIDATE_THRESHOLDS + [CURRENT_THRESHOLD]))
    rows = []
    for thr in thresholds:
        atr_pass = master['atr_pct'] >= thr
        row = {'threshold': thr}
        for name, regime_mask in (('S1', regime_open_trend_trans), ('S4', regime_open_trend_trans),
                                   ('S10', regime_open_trend_trans), ('S8', regime_open_trend_only)):
            n = int((regime_mask & atr_pass).sum())
            row[name] = n
        row['S6'] = int(((master['adx'] < 25.0) & atr_pass).sum())
        rows.append(row)

    print(f"{'Threshold':<12}" + ''.join(f"{s:<22}" for s in ['S1/S4/S10', 'S8', 'S6']))
    print(f"{'':<12}" + ''.join(f"{'hrs/day (hrs, %)':<22}" for _ in range(3)))
    for row in rows:
        thr = row['threshold']
        marker = '  <-- current' if abs(thr - CURRENT_THRESHOLD) < 1e-9 else ''
        def fmt(n):
            return f"{n/(total_hours/24):.2f} ({n}, {100*n/total_hours:.1f}%)"
        print(f"{thr:<12.2%} {fmt(row['S1']):<22}{fmt(row['S8']):<22}{fmt(row['S6']):<22}{marker}")

    print("\n(S1/S4/S10 share an identical formula - regime non-ranging + ATR - so one column "
          "covers all three. S8 requires strict 'trending'. S6 bypasses regime, uses ADX<25 + ATR.)")
    print("S2/S5 are not ATR-gated at all (unaffected by this threshold). S3/S7/S9 need F&G/ML "
          "data not included in this quick pass.")


if __name__ == '__main__':
    main()
