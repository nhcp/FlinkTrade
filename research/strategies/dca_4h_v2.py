"""
DCA Bot v2 — 4h accumulation, basket exits, lot cap (Strategy Lab S5).

Ported from: app/strategy_lab.py
  DCA constants:    lines 52–56   (DCA_INTERVAL_HOURS, DCA_FIXED_AMOUNT,
                                   DCA_EXIT_PROFIT, DCA_EXIT_LOSS)
  Main tick logic:  lines 1187–1275 (_run_dca_tick)
    Drawdown safety:   lines 1199–1205
    EMA200 filter:     lines 1207–1212
    RSI buy modifier:  lines 1214–1235
    Exit check:        lines 1254–1275

Live rule (exact):
  Entry cadence:   every 4 hours (enforced by harness via entry_cadence_bars=4).
  Entry condition: close > 1H EMA200.
  Drawdown safety: skip entry if total unrealised USD loss across open lots > $150.
  Lot size:        $500 base (RSI modifier omitted — see deviation 3).
  Exit (basket):   close ALL open lots simultaneously when
                   (total_unrealised / total_invested) >= +2%  OR
                   (total_unrealised / total_invested) <= −1.5%.
                   total_invested = sum(lot.dca_cost), NOT sum(qty × entry_price).
                   total_unrealised = sum((current_price − entry_price) × qty).
                   Exit price = bar close.  After exit: cadence timer resets.
  Max open lots:   No explicit count cap in live code.  The gate JSON
                   max_concurrent_lots enforces a cap at the harness level to
                   prevent unbounded leverage stacking during extended flat periods.

This is a long-only DCA strategy — the live S5 has no short side.

Changes vs dca_4h_v1 (dca_4h.py + dca_4h_v1.json):
  v1 gate had no max_concurrent_lots, allowing unlimited lot accumulation.
  v2 gate adds max_concurrent_lots=6, capping leverage at 6× the 1-lot
  reference notional (24 h of entries at 4 h cadence without an exit).

Known deviations from live:
1. Close-bar exit checks.
   Live checks every 30 s against the live price; intra-bar threshold
   crossings that close before bar end are not caught here.

2. EMA200 source.
   Live reads _regime_cache['ema200_1h']['PI_XBTUSD'] (Kraken perpetual).
   This port computes EMA200 from BTCUSDT spot data; the two series track
   closely but may diverge slightly at regime transitions.

3. RSI buy-size modifier omitted.
   Live adjusts lot size 0.5×–1.5× using 1D RSI, requiring a separate
   daily data fetch.  This port uses a fixed $500 lot (lot_notional=500),
   equivalent to the neutral 1.0× modifier.  Impact: removes the mild
   contrarian sizing edge; effective average lot is $500 vs live ≈$480–$520.

4. total_invested denominator.
   Live sums p.get('dca_cost', p['entry_price'] * p['quantity']).  This
   port stores lot_notional as each lot's dca_cost, so the denominator is
   always the dollar amount paid (not the current-price reconstructed cost).
   These are identical when qty = buy_amount / entry_price.
"""

import pandas as pd

_DCA_EXIT_PROFIT = 0.02    # +2% basket P&L  (strategy_lab.py line 55)
_DCA_EXIT_LOSS   = 0.015   # −1.5% basket P&L (strategy_lab.py line 56)
_DRAWDOWN_SAFETY = 150.0   # USD; skip entry if basket unrealised loss > $150 (line 1203)
_EMA_SPAN        = 200     # 1H EMA200 trend filter (line 1209)


def entries(df: pd.DataFrame) -> pd.Series:
    """
    Return 1 on bars where a new lot SHOULD be opened (EMA200 condition met).

    Mirrors strategy_lab.py lines 1207–1212:
        if current_price < ema200_btc: skip buy.

    Entry cadence (every 4 bars = 4 h on 1H data) is enforced by the harness
    via gate JSON entry_cadence_bars=4.  Lot count cap is enforced via
    max_concurrent_lots in the gate.
    """
    ema200 = df["close"].ewm(span=_EMA_SPAN, adjust=False).mean()
    return (df["close"] > ema200).astype(int)


def exit_all(open_lots: list, current_price: float) -> bool:
    """
    Close ALL open lots when basket P&L hits the profit or loss threshold.

    Mirrors strategy_lab.py lines 1254–1275:
        total_invested   = sum(dca_cost)
        total_unrealised = sum((current_price − entry_price) × qty)
        pnl_pct          = total_unrealised / total_invested
        if pnl_pct >= +0.02 or pnl_pct <= −0.015: close all

    Each harness lot dict: {"entry_price": float, "notional": float, ...}
    notional is used as dca_cost (dollar amount paid).  qty is implicitly
    notional / entry_price.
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
    Skip the new entry if total unrealised loss across the basket > $150 USD.
    """
    if not open_lots:
        return True
    unrealised_usd = sum(
        (current_price - l["entry_price"]) / l["entry_price"] * l["notional"]
        for l in open_lots
    )
    return unrealised_usd >= -_DRAWDOWN_SAFETY
