# ─────────────────────────────────────────────────────────────────────────────
#  backtester.py  —  Walk-forward simulation on historical candles
#
#  Uses the 3-layer rules engine signal logic (replicated inline for speed)
#  with ATR-based SL/TP and 6-hour max-duration — matching the live bot exactly.
# ─────────────────────────────────────────────────────────────────────────────

import pandas as pd
import pandas_ta as ta
import sys
import os
import math

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.fetcher import get_candles
import config

# ── Indicator helpers (replicated from rules_engine for offline use) ──────────

def _compute_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df['rsi']     = ta.rsi(df['close'], length=14)
    macd          = ta.macd(df['close'], fast=12, slow=26, signal=9)
    df['macd']    = macd['MACD_12_26_9']
    df['macd_sig'] = macd['MACDs_12_26_9']
    df['ema200']  = ta.ema(df['close'], length=200)
    df['vol_ma']  = df['volume'].rolling(20).mean()
    df['vol_ratio'] = df['volume'] / df['vol_ma']
    df['atr']     = ta.atr(df['high'], df['low'], df['close'], length=14)
    return df


def _rules_signal(row, prev_row) -> str:
    """
    Simplified 3-layer rules check on a single candle row.
    Returns "BUY", "SELL", or "HOLD".
    """
    try:
        # Layer 1: EMA200 trend
        if pd.isna(row['ema200']) or pd.isna(row['macd']):
            return 'HOLD'
        trend = 'up' if row['close'] > row['ema200'] and row['macd'] > 0 else \
                'down' if row['close'] < row['ema200'] and row['macd'] < 0 else 'neutral'

        # Layer 2: MACD crossover (current or previous candle)
        cross_up   = row['macd'] > row['macd_sig'] and prev_row['macd'] <= prev_row['macd_sig']
        cross_down = row['macd'] < row['macd_sig'] and prev_row['macd'] >= prev_row['macd_sig']

        # Layer 3: RSI mid-range + volume spike
        rsi_ok  = 40 <= row['rsi'] <= 60 if not pd.isna(row['rsi']) else False
        vol_ok  = row['vol_ratio'] >= 1.5 if not pd.isna(row['vol_ratio']) else False

        if trend == 'up'   and cross_up   and rsi_ok and vol_ok:
            return 'BUY'
        if trend == 'down' and cross_down and rsi_ok and vol_ok:
            return 'SELL'
    except Exception:
        pass
    return 'HOLD'


# ── Main backtest ─────────────────────────────────────────────────────────────

def run_backtest(symbol=config.DEFAULT_COIN, candle_limit=500):
    df = get_candles(symbol, interval=config.TIMEFRAME, limit=candle_limit)
    if df is None or len(df) < 220:
        return {'error': 'Not enough candles (need 220+ for EMA200 warmup)'}

    df = _compute_indicators(df)

    balance      = config.STARTING_BALANCE
    position     = None
    trades       = []
    equity_curve = []

    # Start at 210 so EMA200 + ATR are fully warmed up
    for i in range(210, len(df)):
        row      = df.iloc[i]
        prev_row = df.iloc[i - 1]
        price    = float(row['close'])
        atr      = float(row['atr']) if not pd.isna(row['atr']) else None
        time_str = str(row['time'])

        # ── Check open position ───────────────────────────────────────────────
        if position:
            pnl    = None
            reason = None
            elapsed_candles = i - position['open_i']

            if position['side'] == 'BUY':
                if price <= position['stop_loss']:
                    pnl, reason = (price - position['entry']) * position['qty'], 'stop_loss'
                elif price >= position['take_profit']:
                    pnl, reason = (price - position['entry']) * position['qty'], 'take_profit'
            else:
                if price >= position['stop_loss']:
                    pnl, reason = (position['entry'] - price) * position['qty'], 'stop_loss'
                elif price <= position['take_profit']:
                    pnl, reason = (position['entry'] - price) * position['qty'], 'take_profit'

            # 6-hour max duration (6h / 5m = 72 candles)
            if pnl is None and elapsed_candles >= 72:
                if position['side'] == 'BUY':
                    pnl = (price - position['entry']) * position['qty']
                else:
                    pnl = (position['entry'] - price) * position['qty']
                reason = 'max_duration'

            if pnl is not None:
                balance += pnl
                trades.append({
                    'symbol':       symbol,
                    'side':         position['side'],
                    'entry':        position['entry'],
                    'exit':         price,
                    'entry_time':   position['time'],
                    'exit_time':    time_str,
                    'pnl':          round(pnl, 2),
                    'pnl_pct':      round(pnl / (position['entry'] * position['qty']) * 100, 2),
                    'close_reason': reason,
                })
                equity_curve.append({'time': time_str, 'balance': round(balance, 2)})
                position = None

        # ── Open new position ─────────────────────────────────────────────────
        if position is None and atr and atr > 0:
            signal = _rules_signal(row, prev_row)

            if signal in ('BUY', 'SELL'):
                sl_dist  = atr * config.ATR_SL_MULT
                tp_dist  = atr * config.ATR_TP_MULT
                risk_amt = balance * config.RISK_PER_TRADE
                qty      = risk_amt / sl_dist

                if signal == 'BUY':
                    sl = price - sl_dist
                    tp = price + tp_dist
                else:
                    sl = price + sl_dist
                    tp = price - tp_dist

                position = {
                    'side': signal, 'entry': price,
                    'stop_loss': sl, 'take_profit': tp,
                    'qty': qty, 'time': time_str,
                    'open_i': i,
                }

    # ── Performance metrics ───────────────────────────────────────────────────
    wins   = [t for t in trades if t['pnl'] > 0]
    losses = [t for t in trades if t['pnl'] <= 0]
    total_pnl = sum(t['pnl'] for t in trades)
    pnl_list  = [t['pnl'] for t in trades]

    # Max drawdown
    peak = config.STARTING_BALANCE
    max_dd = 0.0
    running = config.STARTING_BALANCE
    for t in trades:
        running += t['pnl']
        peak     = max(peak, running)
        dd       = (peak - running) / peak * 100
        max_dd   = max(max_dd, dd)

    # Profit factor = gross wins / gross losses
    gross_win  = sum(t['pnl'] for t in wins)
    gross_loss = abs(sum(t['pnl'] for t in losses))
    profit_factor = round(gross_win / gross_loss, 2) if gross_loss > 0 else 0.0

    # Sharpe ratio (simplified: mean pnl / std pnl × sqrt(252))
    sharpe = 0.0
    if len(pnl_list) >= 2:
        mean = sum(pnl_list) / len(pnl_list)
        std  = math.sqrt(sum((x - mean) ** 2 for x in pnl_list) / len(pnl_list))
        if std > 0:
            sharpe = round((mean / std) * math.sqrt(252), 2)

    # Max consecutive losses
    max_consec_losses = cur = 0
    for t in trades:
        if t['pnl'] <= 0:
            cur += 1
            max_consec_losses = max(max_consec_losses, cur)
        else:
            cur = 0

    # Buy & hold comparison
    bh_return = round(
        (float(df['close'].iloc[-1]) - float(df['close'].iloc[210]))
        / float(df['close'].iloc[210]) * 100, 2
    )

    return {
        'symbol':             symbol,
        'candles_tested':     candle_limit,
        'total_trades':       len(trades),
        'wins':               len(wins),
        'losses':             len(losses),
        'win_rate':           round(len(wins) / len(trades) * 100 if trades else 0, 1),
        'total_pnl':          round(total_pnl, 2),
        'total_pnl_pct':      round(total_pnl / config.STARTING_BALANCE * 100, 2),
        'max_drawdown_pct':   round(max_dd, 2),
        'profit_factor':      profit_factor,
        'sharpe_ratio':       sharpe,
        'max_consec_losses':  max_consec_losses,
        'buy_hold_return':    bh_return,
        'final_balance':      round(balance, 2),
        'trades':             trades[-20:],
        'equity_curve':       equity_curve,
    }
