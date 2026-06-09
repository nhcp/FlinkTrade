# ─────────────────────────────────────────────
#  backtester.py  —  Test strategy on history
#
#  Runs the exact same signal logic against
#  old price data to see how the strategy
#  would have performed — before risking money.
# ─────────────────────────────────────────────

import pandas as pd
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.fetcher import get_candles
from app.indicators import run_all
from app.signals import generate_signal
import config


def run_backtest(symbol=config.DEFAULT_COIN, candle_limit=500):
    """
    Simulate the bot trading on the last `candle_limit` candles.
    Returns performance stats and list of all simulated trades.
    """
    df = get_candles(symbol, interval=config.TIMEFRAME, limit=candle_limit)
    if df is None or len(df) < 50:
        return {"error": "Not enough data"}

    balance      = config.STARTING_BALANCE
    position     = None
    trades       = []
    equity_curve = []   # balance after each closed trade (for chart)

    # Walk forward candle by candle (start at 50 to have enough history)
    for i in range(50, len(df)):
        window = df.iloc[:i].copy()
        _, latest = run_all(window)
        signal_data = generate_signal(latest)
        signal  = signal_data["signal"]
        price   = latest["current_price"]
        time    = str(df["time"].iloc[i])

        # Check SL/TP on open position
        if position:
            pnl = None
            reason = None

            if position["side"] == "BUY":
                if price <= position["stop_loss"]:
                    pnl, reason = (price - position["entry"]) * position["qty"], "stop_loss"
                elif price >= position["take_profit"]:
                    pnl, reason = (price - position["entry"]) * position["qty"], "take_profit"
            else:
                if price >= position["stop_loss"]:
                    pnl, reason = (position["entry"] - price) * position["qty"], "stop_loss"
                elif price <= position["take_profit"]:
                    pnl, reason = (position["entry"] - price) * position["qty"], "take_profit"

            # Opposite signal → close trade
            if signal == "BUY" and position["side"] == "SELL":
                pnl, reason = (position["entry"] - price) * position["qty"], "signal_reversal"
            elif signal == "SELL" and position["side"] == "BUY":
                pnl, reason = (price - position["entry"]) * position["qty"], "signal_reversal"

            if pnl is not None:
                balance += pnl
                trades.append({
                    "symbol":       symbol,
                    "side":         position["side"],
                    "entry":        position["entry"],
                    "exit":         price,
                    "entry_time":   position["time"],
                    "exit_time":    time,
                    "pnl":          round(pnl, 2),
                    "pnl_pct":      round((pnl / (position["entry"] * position["qty"])) * 100, 2),
                    "close_reason": reason,
                })
                equity_curve.append({"time": time, "balance": round(balance, 2)})
                position = None

        # Open new position on signal
        if position is None and signal in ("BUY", "SELL"):
            risk_amt = balance * config.RISK_PER_TRADE
            if signal == "BUY":
                sl = price * (1 - config.STOP_LOSS_PCT)
                tp = price * (1 + config.TAKE_PROFIT_PCT)
            else:
                sl = price * (1 + config.STOP_LOSS_PCT)
                tp = price * (1 - config.TAKE_PROFIT_PCT)

            qty = risk_amt / abs(price - sl)
            position = {
                "side": signal, "entry": price,
                "stop_loss": sl, "take_profit": tp,
                "qty": qty, "time": time
            }

    # ── Stats ─────────────────────────────────
    wins   = [t for t in trades if t["pnl"] > 0]
    losses = [t for t in trades if t["pnl"] <= 0]
    total_pnl = sum(t["pnl"] for t in trades)

    # Buy & Hold comparison
    first_price = df["close"].iloc[50]
    last_price  = df["close"].iloc[-1]
    bh_return   = ((last_price - first_price) / first_price) * 100

    # Max drawdown
    peak = config.STARTING_BALANCE
    max_dd = 0
    running = config.STARTING_BALANCE
    for t in trades:
        running += t["pnl"]
        peak = max(peak, running)
        dd = (peak - running) / peak * 100
        max_dd = max(max_dd, dd)

    return {
        "symbol":           symbol,
        "candles_tested":   candle_limit,
        "total_trades":     len(trades),
        "wins":             len(wins),
        "losses":           len(losses),
        "win_rate":         round(len(wins) / len(trades) * 100 if trades else 0, 1),
        "total_pnl":        round(total_pnl, 2),
        "total_pnl_pct":    round((total_pnl / config.STARTING_BALANCE) * 100, 2),
        "max_drawdown_pct": round(max_dd, 2),
        "buy_hold_return":  round(bh_return, 2),
        "final_balance":    round(balance, 2),
        "trades":           trades[-20:],   # last 20 for display
        "equity_curve":     equity_curve,
    }
