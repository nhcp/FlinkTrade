"""
DCA Bot — 4h accumulation strategy (Strategy Lab S5, lots mode).

Ported from: app/strategy_lab.py
  DCA constants:    lines 52-56   (DCA_INTERVAL_HOURS, DCA_FIXED_AMOUNT,
                                   DCA_EXIT_PROFIT, DCA_EXIT_LOSS)
  Main tick logic:  lines 1187-1275 (_run_dca_tick)
    Drawdown safety:   lines 1199-1205
    EMA200 filter:     lines 1207-1212
    RSI buy modifier:  lines 1214-1235
    Exit check:        lines 1254-1275

Live rule (exact):
  Entry cadence:   every 4 hours (enforced by harness via entry_cadence_bars=4).
  Entry condition: close > 1H EMA200.
  Drawdown safety: skip entry if total unrealised loss > $150 USD across open lots.
  Lot size:        $500 base (RSI modifier omitted — see deviation 3 below).
  Exit:            close ALL lots when total_unrealised / total_invested >= +2% OR
                   <= -1.5%.  Exit price = bar close.
  After exit:      cadence timer resets immediately (entry_cadence_resets_after_exit=true).

This is a long-only DCA strategy — the live S5 has no short side.

Known deviations from live:
1. Close-bar exit checks (optimistic on loss exits, pessimistic on profit exits).
   Live checks every 30 seconds against the live price; a bar that ticks through
   the exit threshold intra-bar then closes back may not be caught here.

2. EMA200 source.
   Live reads from _regime_cache['ema200_1h']['PI_XBTUSD'] (Kraken perpetual).
   This port computes EMA200 from the same BTCUSDT spot data used for backtesting;
   the two series track closely but may diverge slightly at regime transitions.

3. RSI buy-size modifier omitted.
   Live adjusts lot size by 0.5x (RSI>65) to 1.5x (RSI<35) using daily RSI,
   requiring a separate daily data fetch.  This port uses a fixed $500 lot
   (gate JSON: lot_notional=500), effectively 1.0x neutral modifier always.
   Impact: reduces buy-size variance; eliminates the mild contrarian sizing edge.

4. No hard stop / max position cap.
   Live has no explicit max-lots cap, but the drawdown safety ($150 loss threshold)
   limits accumulation in severe drawdowns.  This port replicates that check.
"""

import pandas as pd

_DCA_EXIT_PROFIT    = 0.02     # +2% total portfolio P&L  (line 55)
_DCA_EXIT_LOSS      = 0.015    # -1.5% total portfolio P&L (line 56)
_DRAWDOWN_SAFETY    = 150.0    # USD; skip entry if unrealised loss exceeds (line 1203)
_EMA_SPAN           = 200      # 1H EMA200 filter


def entries(df: pd.DataFrame) -> pd.Series:
    """
    Return 1 on bars where a new lot SHOULD be opened (EMA200 condition met).
    Entry cadence (every 4 bars on 1H data) is enforced by the harness
    via gate JSON entry_cadence_bars=4.
    """
    ema200 = df["close"].ewm(span=_EMA_SPAN, adjust=False).mean()
    return (df["close"] > ema200).astype(int)


def exit_all(open_lots: list, current_price: float) -> bool:
    """
    Close ALL open lots when the portfolio P&L hits the profit or loss threshold.

    Mirrors live lines 1254-1275:
        pnl_pct = total_unrealized / total_invested
        if pnl_pct >= DCA_EXIT_PROFIT or pnl_pct <= -DCA_EXIT_LOSS: exit all
    """
    if not open_lots:
        return False
    total_invested  = sum(l["notional"] for l in open_lots)
    total_unrealised = sum(
        (current_price - l["entry_price"]) / l["entry_price"] * l["notional"]
        for l in open_lots
    )
    pnl_pct = total_unrealised / total_invested
    return pnl_pct >= _DCA_EXIT_PROFIT or pnl_pct <= -_DCA_EXIT_LOSS


def can_enter(open_lots: list, current_price: float) -> bool:
    """
    Drawdown safety gate — mirrors live lines 1199-1205.
    Skip the new entry if total unrealised loss > $150 USD.
    Uses lot_notional=500 to convert from price return to dollar P&L.
    """
    if not open_lots:
        return True
    unrealised_usd = sum(
        (current_price - l["entry_price"]) / l["entry_price"] * l["notional"]
        for l in open_lots
    )
    return unrealised_usd >= -_DRAWDOWN_SAFETY
