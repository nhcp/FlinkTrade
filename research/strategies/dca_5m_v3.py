"""
DCA Bot v3 — 5m resolution faithful retest (Strategy Lab S5).

Structural reason for this retest (see research/KILL_LOG.md, dca_4h_v2 entry):
    v2 ran on 1H bars with a -1.5% basket exit threshold.  Typical 1H BTC moves
    routinely exceed 1.5%, so the exit condition can be breached intra-bar and the
    harness charges the full bar return at N-lot leverage before the exit fires at
    bar-close.  Single bars contributed as much as -47% to reference equity, making
    the 1H backtest uninterpretable as live P&L.

    Live checks every 30 seconds.  5m bars (the narrowest standard Binance kline)
    reduce the intra-bar timing deviation to 5 minutes vs 30 seconds — minor relative
    to the prior 60-minute window.  Worst-case: BTC moves -1.5% in the first 30s of
    a 5m bar; live exits there while this port exits at the 5m close.  Maximum
    single-bar exposure at 6 lots: 6 × (any_5m_bar_return) before exit fires.
    Empirically, 5m BTC moves rarely exceed -3% and almost never exceed -5%.

Ported from: app/strategy_lab.py
  DCA constants:    lines 52–56   (DCA_INTERVAL_HOURS, DCA_FIXED_AMOUNT,
                                   DCA_EXIT_PROFIT, DCA_EXIT_LOSS)
  Main tick logic:  lines 1187–1275 (_run_dca_tick)
    Drawdown safety:   lines 1199–1205
    EMA200 filter:     lines 1207–1212
    Exit check:        lines 1254–1275

Live rule (exact):
  Entry cadence:   every 4 hours → every 48 bars at 5m resolution.
  Entry condition: close > 1H EMA200.
  Drawdown safety: skip entry if total unrealised USD loss across basket > $150.
  Lot size:        $500 base (RSI modifier omitted — same as v2, deviation 3).
  Exit (basket):   close ALL open lots simultaneously when
                   (total_unrealised / total_invested) >= +2%  OR  <= −1.5%.
                   Exit price = 5m bar close.  Cadence timer resets after exit.
  Max open lots:   6 (gate JSON max_concurrent_lots=6, enforced by harness).

EMA200 span adaptation:
  Live reads EMA200 on 1H bars (200 hours time-constant).
  On 5m bars: EMA(2400) → centre-of-mass = 2399 × 5 min = 199.9 hours ≈ 200h.
  This matches the live time-constant exactly; the only difference is the
  discretisation step (5 min vs 60 min), which is negligible on a ~200h horizon.

Known deviations from live:
1. 5m-close vs 30-second exit check.
   Live exits within ~30s of the threshold crossing; this port exits at the
   5m close — at most ~4.5 min late.  Worst-case extra exposure at 6 lots:
   6 × (5m return in a volatile bar).  Empirically < 3% on most bars.

2. EMA200 source.
   Live reads _regime_cache['ema200_1h']['PI_XBTUSD'] (Kraken perpetual).
   This port computes EMA(2400) from BTCUSDT spot 5m data; the two series
   track closely over the 200h horizon.

3. RSI buy-size modifier omitted.
   Live adjusts lot size 0.5×–1.5× using 1D RSI.  This port uses fixed $500.
   (Unchanged from v2.)
"""

import pandas as pd

_DCA_EXIT_PROFIT = 0.02    # +2% basket P&L  (strategy_lab.py line 55)
_DCA_EXIT_LOSS   = 0.015   # −1.5% basket P&L (strategy_lab.py line 56)
_DRAWDOWN_SAFETY = 150.0   # USD; skip entry if basket unrealised loss > $150 (line 1203)
_EMA_SPAN        = 2400    # 2400 × 5m = 200h = EMA200 on 1H bars (line 1209 equivalent)


def entries(df: pd.DataFrame) -> pd.Series:
    """
    Return 1 on bars where a new lot SHOULD be opened (EMA2400 condition met).

    Mirrors strategy_lab.py lines 1207–1212:
        if current_price < ema200_1h_btc: skip buy.

    On 5m bars, EMA(2400) gives the same 200-hour time-constant as EMA(200)
    on 1H bars.  Entry cadence (every 48 bars = 4h) is enforced by the harness
    via gate JSON entry_cadence_bars=48.
    """
    ema = df["close"].ewm(span=_EMA_SPAN, adjust=False).mean()
    return (df["close"] > ema).astype(int)


def exit_all(open_lots: list, current_price: float) -> bool:
    """
    Close ALL open lots when basket P&L hits the profit or loss threshold.

    Identical to dca_4h_v2.  Mirrors strategy_lab.py lines 1254–1275.
    """
    if not open_lots:
        return False
    total_invested   = sum(l["notional"] for l in open_lots)
    total_unrealised = sum(
        (current_price - l["entry_price"]) / l["entry_price"] * l["notional"]
        for l in open_lots
    )
    pnl_pct = total_unrealised / total_invested
    return pnl_pct >= _DCA_EXIT_PROFIT or pnl_pct <= -_DCA_EXIT_LOSS


def can_enter(open_lots: list, current_price: float) -> bool:
    """
    Drawdown safety gate — mirrors strategy_lab.py lines 1199–1205.
    Skip new entry if total unrealised loss across the basket > $150 USD.
    """
    if not open_lots:
        return True
    unrealised_usd = sum(
        (current_price - l["entry_price"]) / l["entry_price"] * l["notional"]
        for l in open_lots
    )
    return unrealised_usd >= -_DRAWDOWN_SAFETY
