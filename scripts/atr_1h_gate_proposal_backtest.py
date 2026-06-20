"""
Proposed fix backtest: ATR gate measured on 1H (closed candles only)
instead of 5m, with a cost-derived threshold of ~0.19% (June 2026).

NOT a deployment - this only backtests the proposal against the same
90-day window already used, per request. SL/TP sizing is NOT changed
(stays 5m-ATR-based, matching the real code) - only the GATE's
volatility measurement changes. Scoped to S1/S4/S6/S8/S10 (BTC only),
matching the investigation that triggered this.

Reuses the exact same signal-generation and trade-simulation logic as
scripts/atr_threshold_outcome_backtest.py (verified against
strategy_lab.py already) - only the GATE check changes.

Read-only against Kraken's public candle API.
"""
import sys
sys.path.insert(0, '.')

import time
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pandas_ta as ta
import requests

SYMBOL = 'PI_XBTUSD'
CHARTS_URL = 'https://futures.kraken.com/api/charts/v1/trade'
DAYS = 90
MAX_NOTIONAL = 1000.0
TAKER_RT_COST_PCT = (0.00075 + 0.0005 + 0.0002) * 2
HARD_STOP_AMOUNT = 40.0
SL_FLOOR = 50.0
TRAILING_TRIGGER_MULT = 1.5
TRAILING_DIST_MULT = 1.0
ATR_MIN_PCT_1H = 0.00193          # derived: S6's 2x-margin breakeven (most conservative of the 5)
ATR_MIN_PCT_5M_OLD = 0.0024       # for side-by-side comparison

SL_TP = {'S1': (2.0, 4.0), 'S4': (1.5, 4.5), 'S6': (1.5, 3.0), 'S8': (2.0, 4.0), 'S10': (2.0, 4.0)}
MAX_HOURS = {'S1': 12, 'S4': 6, 'S6': 24, 'S8': 6, 'S10': 2}


def fetch(interval, days, chunk_days):
    now_s = int(datetime.now(timezone.utc).timestamp())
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
        time.sleep(0.2)
    df = (pd.concat(frames, ignore_index=True).drop_duplicates(subset="time")
            .sort_values("time").reset_index(drop=True)
            .dropna(subset=["open", "high", "low", "close", "volume"]))
    return df


def build_signals(df_1h, df_15m, df_4h):
    df = df_1h.copy()
    df['ema9']   = ta.ema(df['close'], length=9)
    df['ema21']  = ta.ema(df['close'], length=21)
    df['ema200'] = ta.ema(df['close'], length=200)
    df['rsi14']  = ta.rsi(df['close'], length=14)
    adx = ta.adx(df['high'], df['low'], df['close'], length=14)
    df['adx'] = adx[next(c for c in adx.columns if c.startswith('ADX_'))]
    df['regime'] = df['adx'].apply(
        lambda v: 'trending' if v > 25 else ('ranging' if v < 20 else 'transition') if pd.notna(v) else 'unknown')
    df['vol_ema20'] = ta.ema(df['volume'].astype(float), length=20)
    df['return_1h'] = df['close'].pct_change(1)

    df_4h = df_4h.copy()
    df_4h['ema9_4h']  = ta.ema(df_4h['close'], length=9)
    df_4h['ema21_4h'] = ta.ema(df_4h['close'], length=21)
    df = pd.merge_asof(df.sort_values('time'),
                        df_4h[['time', 'ema9_4h', 'ema21_4h']].sort_values('time'),
                        on='time', direction='backward')

    df_15m = df_15m.copy()
    st = ta.supertrend(df_15m['high'], df_15m['low'], df_15m['close'], length=10, multiplier=2.0)
    st_col = next(c for c in st.columns if 'SUPERTd' in c)
    df_15m['st_dir'] = st[st_col]
    df_15m['ema21_15m'] = ta.ema(df_15m['close'], length=21)
    df_15m['vol_ema20_15m'] = ta.ema(df_15m['volume'].astype(float), length=20)
    df_15m['st_prev'] = df_15m['st_dir'].shift(1)
    df_15m['s4_bull_cross'] = (df_15m['st_prev'] == -1) & (df_15m['st_dir'] == 1)
    df_15m['s4_bear_cross'] = (df_15m['st_prev'] == 1) & (df_15m['st_dir'] == -1)
    df_15m['s4_vol_ok'] = df_15m['vol_ema20_15m'] > 0
    df_15m['s4_vol_ok'] &= df_15m['volume'] > df_15m['vol_ema20_15m']
    df = pd.merge_asof(df.sort_values('time'),
                        df_15m[['time', 'close', 's4_bull_cross', 's4_bear_cross', 's4_vol_ok', 'ema21_15m']]
                        .rename(columns={'close': 'close_15m'}).sort_values('time'),
                        on='time', direction='backward')

    macro_sell_block = df['ema9'] > df['ema21']

    sig = pd.DataFrame(index=df.index)
    sig['time'] = df['time']

    s1_buy  = (df['adx'] >= 20) & (df['ema9'] > df['ema21']) & (df['low'] <= df['ema21']) & \
              (df['close'] > df['ema21']) & (df['close'] > df['ema200'])
    s1_sell = (df['adx'] >= 20) & (df['ema9'] < df['ema21']) & (df['high'] >= df['ema21']) & \
              (df['close'] < df['ema21']) & (df['close'] < df['ema200']) & ~macro_sell_block
    sig['S1'] = np.select([s1_buy, s1_sell], ['BUY', 'SELL'], default='HOLD')

    s4_buy  = (df['adx'] >= 20) & df['s4_bull_cross'].fillna(False) & \
              (df['close_15m'] > df['ema21_15m']) & df['s4_vol_ok'].fillna(False)
    s4_sell = (df['adx'] >= 20) & df['s4_bear_cross'].fillna(False) & \
              (df['close_15m'] < df['ema21_15m']) & df['s4_vol_ok'].fillna(False) & ~macro_sell_block
    sig['S4'] = np.select([s4_buy, s4_sell], ['BUY', 'SELL'], default='HOLD')

    s6_buy  = (df['adx'] < 25) & (df['rsi14'] < 30)
    s6_sell = (df['adx'] < 25) & (df['rsi14'] > 70) & ~macro_sell_block
    sig['S6'] = np.select([s6_buy, s6_sell], ['BUY', 'SELL'], default='HOLD')

    ema9_prev, ema21_prev = df['ema9'].shift(1), df['ema21'].shift(1)
    vol_ok_s8 = (df['vol_ema20'] > 0) & (df['volume'] > df['vol_ema20'] * 1.3)
    s8_buy  = (df['adx'] >= 20) & (ema9_prev <= ema21_prev) & (df['ema9'] > df['ema21']) & vol_ok_s8
    s8_sell = (df['adx'] >= 20) & (ema9_prev >= ema21_prev) & (df['ema9'] < df['ema21']) & vol_ok_s8 & ~macro_sell_block
    sig['S8'] = np.select([s8_buy, s8_sell], ['BUY', 'SELL'], default='HOLD')

    vol_ok_s10 = (df['vol_ema20'] > 0) & (df['volume'] > df['vol_ema20'] * 1.5)
    s10_buy  = (df['return_1h'] > 0.007) & vol_ok_s10 & (df['ema9_4h'] > df['ema21_4h'])
    s10_sell = (df['return_1h'] < -0.007) & vol_ok_s10 & (df['ema9_4h'] < df['ema21_4h']) & ~macro_sell_block
    sig['S10'] = np.select([s10_buy, s10_sell], ['BUY', 'SELL'], default='HOLD')

    sig['regime'] = df['regime']
    sig['adx'] = df['adx']
    return sig


def simulate_trade(df_5m, entry_idx_5m, side, entry_price, atr_at_entry, sl_mult, tp_mult, max_hours):
    sl_dist = max(atr_at_entry * sl_mult, SL_FLOOR)
    tp_dist = atr_at_entry * tp_mult
    sl = entry_price - sl_dist if side == 'BUY' else entry_price + sl_dist
    tp = entry_price + tp_dist if side == 'BUY' else entry_price - tp_dist
    qty = MAX_NOTIONAL / entry_price
    trigger = atr_at_entry * TRAILING_TRIGGER_MULT
    trail_dist = atr_at_entry * TRAILING_DIST_MULT
    rt_cost_dollars = MAX_NOTIONAL * TAKER_RT_COST_PCT
    trailing_active = False
    trail_price = None
    entry_time = df_5m.loc[entry_idx_5m, 'time']
    n = len(df_5m)
    for j in range(entry_idx_5m + 1, n):
        row = df_5m.loc[j]
        elapsed_h = (row['time'] - entry_time).total_seconds() / 3600.0
        unrealised = (row['close'] - entry_price) * qty if side == 'BUY' else (entry_price - row['close']) * qty
        if unrealised < -HARD_STOP_AMOUNT:
            return row['close'], 'hard_stop', row['time']
        if elapsed_h >= max_hours:
            return row['close'], 'max_duration', row['time']
        trailing_allowed = elapsed_h * 3600 >= 900 and unrealised > rt_cost_dollars
        if trailing_allowed:
            if side == 'BUY':
                profit = row['close'] - entry_price
                if profit >= trigger:
                    new_trail = row['close'] - trail_dist
                    if not trailing_active or new_trail > trail_price:
                        trailing_active, trail_price = True, new_trail
            else:
                profit = entry_price - row['close']
                if profit >= trigger:
                    new_trail = row['close'] + trail_dist
                    if not trailing_active or new_trail < trail_price:
                        trailing_active, trail_price = True, new_trail
        if trailing_active:
            if side == 'BUY' and row['low'] <= trail_price:
                return trail_price, 'trailing_stop', row['time']
            if side == 'SELL' and row['high'] >= trail_price:
                return trail_price, 'trailing_stop', row['time']
        if side == 'BUY':
            if row['low'] <= sl: return sl, 'stop_loss', row['time']
            if row['high'] >= tp: return tp, 'take_profit', row['time']
        else:
            if row['high'] >= sl: return sl, 'stop_loss', row['time']
            if row['low'] <= tp: return tp, 'take_profit', row['time']
    return df_5m.iloc[-1]['close'], 'data_end', df_5m.iloc[-1]['time']


def run_backtest(sig, df_5m, gate_series, gate_threshold, time_to_5m_idx):
    """gate_series: a pd.Series indexed by 'time' (1H grid) giving the gate
    metric value to compare against gate_threshold - either 1H ATR% (new
    proposal) or 5m ATR% (old, for side-by-side)."""
    results = {}
    for strat in SL_TP:
        sl_mult, tp_mult = SL_TP[strat]
        max_hours = MAX_HOURS[strat]
        regime_filter = (sig['regime'] != 'ranging') if strat != 'S8' else (sig['regime'] == 'trending')
        if strat == 'S6':
            regime_filter = pd.Series(True, index=sig.index)

        trades = []
        in_position_until = None
        for i in range(len(sig)):
            t = sig.loc[i, 'time']
            if in_position_until is not None and t < in_position_until:
                continue
            direction = sig.loc[i, strat]
            if direction not in ('BUY', 'SELL'):
                continue
            if not regime_filter.iloc[i]:
                continue
            gate_val = gate_series.get(t, np.nan)
            if pd.isna(gate_val) or gate_val < gate_threshold:
                continue

            entry_5m_idx = time_to_5m_idx(t)
            if entry_5m_idx is None:
                continue
            entry_row = df_5m.loc[entry_5m_idx]
            entry_price = entry_row['close']
            atr_at_entry = entry_row['atr']     # SL/TP sizing STILL 5m ATR - unchanged
            if pd.isna(atr_at_entry) or atr_at_entry <= 0:
                continue

            exit_price, reason, exit_time = simulate_trade(
                df_5m, entry_5m_idx, direction, entry_price, atr_at_entry, sl_mult, tp_mult, max_hours)
            qty = MAX_NOTIONAL / entry_price
            gross = (exit_price - entry_price) * qty if direction == 'BUY' else (entry_price - exit_price) * qty
            net = gross - MAX_NOTIONAL * TAKER_RT_COST_PCT
            trades.append({'entry_time': t, 'exit_time': exit_time, 'net_pnl': net})
            in_position_until = exit_time
        results[strat] = trades
    return results


def summarize(trades):
    if not trades:
        return {'n': 0, 'win_rate': None, 'pf': None, 'max_dd': None}
    n = len(trades)
    wins = [t for t in trades if t['net_pnl'] > 0]
    losses = [t for t in trades if t['net_pnl'] <= 0]
    win_rate = 100 * len(wins) / n
    gross_win = sum(t['net_pnl'] for t in wins)
    gross_loss = -sum(t['net_pnl'] for t in losses)
    pf = gross_win / gross_loss if gross_loss > 0 else None
    cum = peak = max_dd = 0.0
    for t in sorted(trades, key=lambda x: x['exit_time']):
        cum += t['net_pnl']
        peak = max(peak, cum)
        max_dd = max(max_dd, peak - cum)
    return {'n': n, 'win_rate': win_rate, 'pf': pf, 'max_dd': max_dd}


def main():
    print(f"Fetching {DAYS}d of {SYMBOL} 1H, 15m, 4H, 5m candles...")
    df_1h = fetch('1h', DAYS, 25)
    df_15m = fetch('15m', DAYS, 10)
    df_4h = fetch('4h', DAYS, 25)
    df_5m = fetch('5m', DAYS, 6)
    print(f"  1H:{len(df_1h)} 15m:{len(df_15m)} 4H:{len(df_4h)} 5m:{len(df_5m)}")

    df_5m = df_5m.copy()
    df_5m['atr'] = ta.atr(df_5m['high'], df_5m['low'], df_5m['close'], length=14)
    df_5m['atr_pct'] = df_5m['atr'] / df_5m['close']
    df_5m = df_5m.dropna(subset=['atr']).reset_index(drop=True)
    time_index_5m = df_5m['time'].values

    def time_to_5m_idx(t):
        pos = np.searchsorted(time_index_5m, np.datetime64(t), side='right') - 1
        return None if pos < 0 else pos

    # 1H ATR%, computed on CLOSED candles only (drop the still-forming last bar)
    df_1h_closed = df_1h.iloc[:-1].copy()
    df_1h_closed['atr_1h'] = ta.atr(df_1h_closed['high'], df_1h_closed['low'], df_1h_closed['close'], length=14)
    df_1h_closed['atr_1h_pct'] = df_1h_closed['atr_1h'] / df_1h_closed['close']
    gate_series_1h = pd.Series(df_1h_closed['atr_1h_pct'].values, index=df_1h_closed['time'])

    gate_series_5m_old = pd.Series(df_5m['atr_pct'].values, index=df_5m['time'])
    # align old 5m gate onto the 1H grid for a fair side-by-side (asof lookup)
    gate_5m_on_1h_grid = pd.Series(
        [gate_series_5m_old.asof(t) for t in df_1h['time']], index=df_1h['time'])

    sig = build_signals(df_1h, df_15m, df_4h)
    sig = sig.dropna(subset=['adx']).reset_index(drop=True)
    print(f"\nUsable signal rows: {len(sig)} (~{len(sig)/24:.1f} days)")

    print(f"\n=== Gate-open-time comparison: OLD (5m, {ATR_MIN_PCT_5M_OLD:.2%}) vs NEW (1H closed, {ATR_MIN_PCT_1H:.3%}) ===")
    n_total = len(sig)
    n_open_old = int((gate_5m_on_1h_grid.reindex(sig['time']).values >= ATR_MIN_PCT_5M_OLD).sum())
    n_open_new = int((gate_series_1h.reindex(sig['time']).values >= ATR_MIN_PCT_1H).sum())
    print(f"OLD (5m @ {ATR_MIN_PCT_5M_OLD:.2%}): {n_open_old}/{n_total} hours open "
          f"({100*n_open_old/n_total:.1f}%, {n_open_old/(n_total/24):.2f}h/day)")
    print(f"NEW (1H @ {ATR_MIN_PCT_1H:.3%}): {n_open_new}/{n_total} hours open "
          f"({100*n_open_new/n_total:.1f}%, {n_open_new/(n_total/24):.2f}h/day)")

    print(f"\n=== Outcome backtest at the proposed NEW (1H) gate ===")
    results_new = run_backtest(sig, df_5m, gate_series_1h, ATR_MIN_PCT_1H, time_to_5m_idx)
    print(f"\n{'Strategy':<10}{'Trades':<8}{'WinRate':<10}{'PF (net)':<12}{'MaxDD($)':<10}")
    for strat, trades in results_new.items():
        s = summarize(trades)
        wr = f"{s['win_rate']:.1f}%" if s['win_rate'] is not None else 'n/a'
        pf = f"{s['pf']:.3f}" if s['pf'] is not None else 'n/a'
        dd = f"{s['max_dd']:.2f}" if s['max_dd'] is not None else 'n/a'
        print(f"{strat:<10}{s['n']:<8}{wr:<10}{pf:<12}{dd:<10}")

    print(f"\n=== For reference: outcome backtest at the OLD (5m) gate, same window ===")
    results_old = run_backtest(sig, df_5m, gate_5m_on_1h_grid, ATR_MIN_PCT_5M_OLD, time_to_5m_idx)
    print(f"\n{'Strategy':<10}{'Trades':<8}{'WinRate':<10}{'PF (net)':<12}{'MaxDD($)':<10}")
    for strat, trades in results_old.items():
        s = summarize(trades)
        wr = f"{s['win_rate']:.1f}%" if s['win_rate'] is not None else 'n/a'
        pf = f"{s['pf']:.3f}" if s['pf'] is not None else 'n/a'
        dd = f"{s['max_dd']:.2f}" if s['max_dd'] is not None else 'n/a'
        print(f"{strat:<10}{s['n']:<8}{wr:<10}{pf:<12}{dd:<10}")

    print("\nNOTE: all PF/win-rate figures here are on small samples - structural "
          "sanity check, not a performance claim, per request.")


if __name__ == '__main__':
    main()
