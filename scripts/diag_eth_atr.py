"""Focused ETH ATR=0.0 investigation (June 20 2026).
Prints the exact raw candles compute_atr() consumes for PI_ETHUSD and checks
for duplicate-fetch fingerprints (repeated timestamps or repeated OHLC rows).
Run multiple times, a few minutes apart. Safe to delete after use."""
import sys
sys.path.insert(0, '.')

from datetime import datetime, timezone
import pandas_ta as ta
from app.fetcher import get_candles, compute_atr
import config

SYMBOL = 'PI_ETHUSD'
PERIOD = config.ATR_PERIOD          # 14, same as compute_atr()
WARMUP = PERIOD * 3 + 10            # same formula as compute_atr()

print(f"=== {SYMBOL} ATR check @ {datetime.now(timezone.utc).isoformat()} ===")

atr = compute_atr(SYMBOL)
df  = get_candles(SYMBOL, '5m', 5)
price = float(df['close'].iloc[-1]) if df is not None and len(df) else None
atr_pct = (atr / price) if (atr is not None and price) else None
print(f"compute_atr() result: atr={atr} price={price} "
      f"atr_pct={f'{atr_pct:.4%}' if atr_pct is not None else None}")
print()

# ── Exact same fetch compute_atr() uses internally ──────────────────────────
raw = get_candles(SYMBOL, '5m', WARMUP)
if raw is None:
    print("get_candles() returned None — fetch failed entirely.")
else:
    print(f"Fetched {len(raw)} candles (requested {WARMUP}). Last 15 rows:")
    last15 = raw.tail(15).reset_index(drop=True)
    for i, row in last15.iterrows():
        print(f"  [{i}] time={row['time']} open={row['open']} high={row['high']} "
              f"low={row['low']} close={row['close']} volume={row['volume']}")

    print()
    # ── Duplicate fingerprint checks ─────────────────────────────────────────
    dup_ts  = last15[last15.duplicated(subset=['time'], keep=False)]
    dup_ohlc = last15[last15.duplicated(subset=['open', 'high', 'low', 'close'], keep=False)]
    flat_hl = last15[last15['high'] == last15['low']]

    print(f"Duplicate timestamps in last 15: {len(dup_ts)} rows")
    if len(dup_ts):
        print(dup_ts)
    print(f"Duplicate OHLC rows in last 15: {len(dup_ohlc)} rows")
    if len(dup_ohlc):
        print(dup_ohlc)
    print(f"Rows where high == low (zero range) in last 15: {len(flat_hl)} rows")
    if len(flat_hl):
        print(flat_hl)

    # ── Manual ATR recompute for cross-check against compute_atr() ─────────
    atr_series = ta.atr(raw['high'], raw['low'], raw['close'], length=PERIOD)
    print(f"\nManual ta.atr() last value: {atr_series.iloc[-1]}")
    print(f"Last {PERIOD} true-range inputs (high-low) for sanity check:")
    print((raw['high'] - raw['low']).tail(PERIOD).to_string())

print("=" * 70)
