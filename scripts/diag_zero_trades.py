"""One-off read-only diagnostic for the zero-trades investigation (June 20 2026).
Replicates the bot's own regime/ATR gate logic (app/strategy_lab.py) without
touching the running process. Safe to delete after use."""
import sys
sys.path.insert(0, '.')

import pandas as pd
import pandas_ta as ta
from app.fetcher import get_candles, compute_atr

ATR_MIN_PCT = 0.0024  # must match strategy_lab.py

# ── Regime: same calc as _update_market_regime() ────────────────────────────
df_btc_1h = get_candles('PI_XBTUSD', '1h', 50)
regime = 'unknown'
adx_1h_btc = None
if df_btc_1h is not None and len(df_btc_1h) >= 20:
    adx_df = ta.adx(df_btc_1h['high'], df_btc_1h['low'], df_btc_1h['close'], length=14)
    adx_col = next((c for c in adx_df.columns if c.startswith('ADX_')), None)
    if adx_col:
        v = float(adx_df[adx_col].iloc[-1])
        if pd.notna(v):
            adx_1h_btc = v
            regime = 'trending' if v > 25 else ('ranging' if v < 20 else 'transition')

print(f"REGIME: {regime}  (1H BTC ADX(14) = {adx_1h_btc})")
print()

# ── ATR% per coin: same calc as the ATR_MIN_PCT gate ────────────────────────
for symbol in ('PI_XBTUSD', 'PI_ETHUSD', 'PF_SOLUSD'):
    atr = compute_atr(symbol)
    df = get_candles(symbol, '5m', 5)
    price = float(df['close'].iloc[-1]) if df is not None and len(df) else None
    if atr is not None and price:
        atr_pct = atr / price
        blocked = atr_pct < ATR_MIN_PCT
        print(f"{symbol}: atr={atr} price={price} atr_pct={atr_pct:.4%} "
              f"{'BLOCKED by ATR gate' if blocked else 'passes ATR gate'}")
    else:
        print(f"{symbol}: atr={atr} price={price} -- insufficient data")

print()

# ── 14-16h price history: last close vs close ~14h ago (168 x 5m candles) ──
for symbol in ('PI_XBTUSD', 'PI_ETHUSD', 'PF_SOLUSD'):
    df = get_candles(symbol, '5m', 180)
    if df is not None and len(df) >= 170:
        old_close = float(df['close'].iloc[-170])
        new_close = float(df['close'].iloc[-1])
        pct_move = (new_close - old_close) / old_close
        hi = float(df['close'].iloc[-170:].max())
        lo = float(df['close'].iloc[-170:].min())
        range_pct = (hi - lo) / old_close
        print(f"{symbol}: ~14h ago={old_close} now={new_close} "
              f"net_move={pct_move:.3%} hi-lo_range={range_pct:.3%}")
    else:
        print(f"{symbol}: insufficient candle history for 14h lookback")
