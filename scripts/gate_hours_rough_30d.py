"""
Rough, fast version (June 2026) — NOT the full faithful backtest.

Question: over the last 30 days, how many hours would each strategy's
ATR + regime gate (BTC only) have been open? Ballpark check for whether
today's near-zero trade rate is normal for these thresholds, before
investing in the full build (F&G history, 24h cooldown simulation,
ML model replay for S7/S9).

Explicit simplifications (by request, not hidden):
- BTC only, no ETH/SOL.
- S1/S4/S8/S10's own internal ADX>20 checks are SKIPPED here, not
  because they don't exist, but because S1/S4/S10 already proved
  redundant with the regime gate (same cached ADX value) and S10's
  real filters are return%/volume/4H-direction, not ADX - none of
  which are in scope for this rough pass. S8's gate is therefore
  IDENTICAL to "regime == trending" in this rough version.
- S6's ADX<25 check is approximated using the SAME 1H ADX series as
  the regime calc (real code does an independent fresh fetch, but
  it's the same indicator/symbol/window family - close enough for a
  ballpark).
- S2 uses its real, independent 4H ADX>25 pause gate.
- S5 is skipped entirely - it's ungated by regime/ATR (dedicated
  tick path), gated only by a time interval + drawdown check, neither
  of which is "ATR + regime."
- S3, S7, S9 are out of scope for this pass entirely (cooldown/F&G
  and ML confidence need the full build).

Read-only: only hits Kraken's public candle API.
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
DAYS       = 30
ATR_MIN_PCT = 0.0024   # matches strategy_lab.py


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
            df_c["time"] = pd.to_datetime(df_c["time"], unit="ms")
            for col in ["open", "high", "low", "close", "volume"]:
                df_c[col] = pd.to_numeric(df_c[col], errors="coerce")
            frames.append(df_c[["time", "open", "high", "low", "close", "volume"]])
        t = t_end - 3600 if t_end < now_s else t_end
        time.sleep(0.3)
    df = (pd.concat(frames, ignore_index=True).drop_duplicates(subset="time")
            .sort_values("time").reset_index(drop=True)
            .dropna(subset=["open", "high", "low", "close", "volume"]))
    return df


def main():
    print(f"Fetching {DAYS}d of {SYMBOL} 1H, 4H, 5m candles...")
    df_1h = fetch('1h', DAYS, 25)
    df_4h = fetch('4h', DAYS, 25)
    df_5m = fetch('5m', DAYS, 6)
    print(f"  1H: {len(df_1h)} candles  4H: {len(df_4h)} candles  5m: {len(df_5m)} candles")

    # 1H regime/ADX (causal: ta.adx is a trailing rolling calc, no lookahead)
    adx_1h = ta.adx(df_1h['high'], df_1h['low'], df_1h['close'], length=14)
    col_1h = next(c for c in adx_1h.columns if c.startswith('ADX_'))
    df_1h['adx'] = adx_1h[col_1h]
    df_1h['regime'] = df_1h['adx'].apply(
        lambda v: 'trending' if v > 25 else ('ranging' if v < 20 else 'transition') if pd.notna(v) else 'unknown')

    # 4H ADX for S2
    adx_4h = ta.adx(df_4h['high'], df_4h['low'], df_4h['close'], length=14)
    col_4h = next(c for c in adx_4h.columns if c.startswith('ADX_'))
    df_4h['adx_4h'] = adx_4h[col_4h]

    # 5m ATR% for the ATR gate
    df_5m['atr'] = ta.atr(df_5m['high'], df_5m['low'], df_5m['close'], length=14)
    df_5m['atr_pct'] = df_5m['atr'] / df_5m['close']
    df_5m['atr_pass'] = df_5m['atr_pct'] >= ATR_MIN_PCT

    # Align 4H ADX and 5m ATR onto the 1H timeline (last known value at/before each 1H timestamp)
    df_1h = df_1h.sort_values('time')
    df_4h_small = df_4h[['time', 'adx_4h']].sort_values('time')
    df_5m_small = df_5m[['time', 'atr_pct', 'atr_pass']].sort_values('time')

    merged = pd.merge_asof(df_1h, df_4h_small, on='time', direction='backward')
    merged = pd.merge_asof(merged, df_5m_small, on='time', direction='backward')
    merged = merged.dropna(subset=['adx', 'adx_4h', 'atr_pct'])

    total_hours = len(merged)
    print(f"\nUsable hours after dropping warmup NaNs: {total_hours} "
          f"(~{total_hours/24:.1f} days)\n")

    regime_open = merged['regime'].isin(['trending', 'transition'])
    atr_open = merged['atr_pass']

    results = {
        'S1': regime_open & atr_open,
        'S4': regime_open & atr_open,
        'S8': (merged['regime'] == 'trending') & atr_open,
        'S10': regime_open & atr_open,
        'S6': (merged['adx'] < 25.0) & atr_open,        # regime bypassed (REGIME_ALWAYS)
        'S2': merged['adx_4h'] <= 25.0,                   # regime/ATR bypassed, own 4H gate only
    }

    print(f"{'Strategy':<6} {'Hours open':<12} {'% of period':<12} {'Avg hrs/day':<12}")
    for name, mask in results.items():
        n = int(mask.sum())
        pct = 100 * n / total_hours
        per_day = n / (total_hours / 24)
        print(f"{name:<6} {n:<12} {pct:<12.1f} {per_day:<12.2f}")

    print(f"\n{'S5':<6} not gated by ATR/regime - skipped (time-interval + drawdown gated only)")
    print(f"{'S3':<6} out of scope this pass - needs F&G history + cooldown simulation")
    print(f"{'S7/S9':<6} out of scope this pass - needs ML model replay")

    print(f"\nCurrent live reading for comparison: BTC 5m ATR was last measured at "
          f"~0.027%-0.079% (well below the {ATR_MIN_PCT:.2%} threshold) across this "
          f"session's checks - compare against how rare/common that is in the table above.")


if __name__ == '__main__':
    main()
