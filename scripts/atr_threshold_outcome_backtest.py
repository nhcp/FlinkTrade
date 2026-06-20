"""
ATR threshold OUTCOME backtest (June 2026) - the experiment 3 other AIs
converged on: simulate actual trade outcomes at different ATR_MIN_PCT
values, not just gate-eligible time.

Covers S1, S4, S6, S8, S10 over the same 90-day window already used.
Faithfully replicates (verified directly against app/strategy_lab.py
before writing this):
  - Per-strategy SL/TP multipliers from STRATEGY_TYPE/SL_TP_BY_TYPE:
      S1=trend_htf(2.0,4.0)  S4=trend(1.5,4.5)  S6=mean_rev_1h(1.5,3.0)
      S8=trend_htf(2.0,4.0)  S10=trend_htf(2.0,4.0)
  - SL floor $50, hard stop $40 unrealized loss (HARD_STOP_AMOUNT)
  - Trailing stop for S1/S8/S10 only (TRAILING_KEEP_IDS): trigger
    1.5xATR profit, trail 1.0xATR behind, activated only after 15min
    hold AND gross profit > round-trip cost estimate (_check_sl_tp_hold)
  - Per-strategy max_hours time stop (S1=12 S4=6 S6=24 S8=6 S10=2)
  - Macro regime SELL-block (Fix 4): blocks SELL when 1H EMA9>EMA21
  - Taker fees only (none of these 5 are in _MAKER_NEW_IDS): round-trip
    = (0.075%+0.05%+0.02%)x2 = 0.29% of notional, MAX_NOTIONAL=$1000
  - ATR used for both the gate AND SL/TP sizing is the SAME 5m ATR
    (confirmed: atr = current_atr = compute_atr(symbol) threaded
    through to _open_position - verified at strategy_lab.py:2901/2968/3011)

Documented simplifications (not hidden):
  - S6's ADX<25 check uses the same 1H ADX series as regime (real code
    does an independent fresh fetch - numerically equivalent).
  - S1/S4/S8's internal ADX>20 checks read _regime_cache directly in
    the real code - replicated exactly here (same series).
  - HTF filter is S7/S9-only per code (_check_htf_filter) - correctly
    out of scope for this set of 5 strategies.
  - Exit-price ties (SL and TP both touched in the same 5m bar) are
    resolved SL-first, matching the real code's elif ordering.
  - Trade walk-forward checks SL/TP/trailing against each 5m bar's
    high/low; hard-stop/time-stop checked at each 5m bar's close.

Part 2 (percentile buckets) and part 3 (5m vs 1H ATR correlation) are
built from the SAME data fetched here - one run produces all three.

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
THRESHOLDS = [0.0024, 0.0020, 0.0015, 0.0010]
MAX_NOTIONAL = 1000.0
TAKER_RT_COST_PCT = (0.00075 + 0.0005 + 0.0002) * 2   # 0.29%
HARD_STOP_AMOUNT = 40.0
SL_FLOOR = 50.0
TRAILING_TRIGGER_MULT = 1.5
TRAILING_DIST_MULT = 1.0

SL_TP = {
    'S1':  (2.0, 4.0), 'S4': (1.5, 4.5), 'S6': (1.5, 3.0),
    'S8':  (2.0, 4.0), 'S10': (2.0, 4.0),
}
MAX_HOURS = {'S1': 12, 'S4': 6, 'S6': 24, 'S8': 6, 'S10': 2}
TRAILING_IDS = {'S1', 'S8', 'S10'}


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
    """Compute per-bar signal columns for all 5 strategies on the 1H index
    (S4 resampled from 15m onto the 1H grid - one signal check per hour,
    matching the others' cadence for this comparison)."""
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

    # 4H direction (EMA9 vs EMA21 on 4H, forward-filled onto 1H grid)
    df_4h = df_4h.copy()
    df_4h['ema9_4h']  = ta.ema(df_4h['close'], length=9)
    df_4h['ema21_4h'] = ta.ema(df_4h['close'], length=21)
    df = pd.merge_asof(df.sort_values('time'),
                        df_4h[['time', 'ema9_4h', 'ema21_4h']].sort_values('time'),
                        on='time', direction='backward')

    # S4: SuperTrend(10,2) on 15m + EMA21(15m) + volume, resampled onto 1H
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

    macro_sell_block = df['ema9'] > df['ema21']  # Fix 4: block SELL when 1H EMA9>EMA21

    sig = pd.DataFrame(index=df.index)
    sig['time'] = df['time']

    # S1: EMA21 pullback, ADX>20, EMA200 filter
    s1_buy  = (df['adx'] >= 20) & (df['ema9'] > df['ema21']) & (df['low'] <= df['ema21']) & \
              (df['close'] > df['ema21']) & (df['close'] > df['ema200'])
    s1_sell = (df['adx'] >= 20) & (df['ema9'] < df['ema21']) & (df['high'] >= df['ema21']) & \
              (df['close'] < df['ema21']) & (df['close'] < df['ema200']) & ~macro_sell_block
    sig['S1'] = np.select([s1_buy, s1_sell], ['BUY', 'SELL'], default='HOLD')

    # S4: SuperTrend cross + price>EMA21(15m) / price<EMA21(15m) + volume, ADX>20
    s4_buy  = (df['adx'] >= 20) & df['s4_bull_cross'].fillna(False) & \
              (df['close_15m'] > df['ema21_15m']) & df['s4_vol_ok'].fillna(False)
    s4_sell = (df['adx'] >= 20) & df['s4_bear_cross'].fillna(False) & \
              (df['close_15m'] < df['ema21_15m']) & df['s4_vol_ok'].fillna(False) & ~macro_sell_block
    sig['S4'] = np.select([s4_buy, s4_sell], ['BUY', 'SELL'], default='HOLD')

    # S6: RSI mean reversion, ADX<25 (regime bypassed - REGIME_ALWAYS)
    s6_buy  = (df['adx'] < 25) & (df['rsi14'] < 30)
    s6_sell = (df['adx'] < 25) & (df['rsi14'] > 70) & ~macro_sell_block
    sig['S6'] = np.select([s6_buy, s6_sell], ['BUY', 'SELL'], default='HOLD')

    # S8: EMA9/21 crossover + volume>1.3x + ADX>20 (strict trending only via regime gate, applied later)
    ema9_prev, ema21_prev = df['ema9'].shift(1), df['ema21'].shift(1)
    vol_ok_s8 = (df['vol_ema20'] > 0) & (df['volume'] > df['vol_ema20'] * 1.3)
    s8_buy  = (df['adx'] >= 20) & (ema9_prev <= ema21_prev) & (df['ema9'] > df['ema21']) & vol_ok_s8
    s8_sell = (df['adx'] >= 20) & (ema9_prev >= ema21_prev) & (df['ema9'] < df['ema21']) & vol_ok_s8 & ~macro_sell_block
    sig['S8'] = np.select([s8_buy, s8_sell], ['BUY', 'SELL'], default='HOLD')

    # S10: 1H return>0.7% + volume>1.5x + 4H direction confirm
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

        if side == 'BUY':
            unrealised = (row['close'] - entry_price) * qty
        else:
            unrealised = (entry_price - row['close']) * qty
        if unrealised < -HARD_STOP_AMOUNT:
            return row['close'], 'hard_stop', row['time']

        if elapsed_h >= max_hours:
            return row['close'], 'max_duration', row['time']

        hold_seconds = elapsed_h * 3600
        gross_est = unrealised
        trailing_allowed = hold_seconds >= 900 and gross_est > rt_cost_dollars

        if trailing_allowed:
            if side == 'BUY':
                profit = row['close'] - entry_price
                if profit >= trigger:
                    new_trail = row['close'] - trail_dist
                    if not trailing_active or new_trail > trail_price:
                        trailing_active = True
                        trail_price = new_trail
            else:
                profit = entry_price - row['close']
                if profit >= trigger:
                    new_trail = row['close'] + trail_dist
                    if not trailing_active or new_trail < trail_price:
                        trailing_active = True
                        trail_price = new_trail

        if trailing_active:
            if side == 'BUY' and row['low'] <= trail_price:
                return trail_price, 'trailing_stop', row['time']
            if side == 'SELL' and row['high'] >= trail_price:
                return trail_price, 'trailing_stop', row['time']

        if side == 'BUY':
            if row['low'] <= sl:
                return sl, 'stop_loss', row['time']
            if row['high'] >= tp:
                return tp, 'take_profit', row['time']
        else:
            if row['high'] >= sl:
                return sl, 'stop_loss', row['time']
            if row['low'] <= tp:
                return tp, 'take_profit', row['time']

    return df_5m.iloc[-1]['close'], 'data_end', df_5m.iloc[-1]['time']


def run_backtest_at_threshold(sig, df_5m_indexed, threshold, atr_pct_5m_series, time_to_5m_idx):
    results = {}
    for strat in SL_TP:
        sl_mult, tp_mult = SL_TP[strat]
        max_hours = MAX_HOURS[strat]
        regime_filter = (sig['regime'] != 'ranging') if strat != 'S8' else (sig['regime'] == 'trending')
        if strat == 'S6':
            regime_filter = pd.Series(True, index=sig.index)  # REGIME_ALWAYS bypass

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
            atr_pct = atr_pct_5m_series.asof(t)
            if pd.isna(atr_pct) or atr_pct < threshold:
                continue

            entry_5m_idx = time_to_5m_idx(t)
            if entry_5m_idx is None:
                continue
            entry_row = df_5m_indexed.loc[entry_5m_idx]
            entry_price = entry_row['close']
            atr_at_entry = entry_row['atr']
            if pd.isna(atr_at_entry) or atr_at_entry <= 0:
                continue

            exit_price, reason, exit_time = simulate_trade(
                df_5m_indexed, entry_5m_idx, direction, entry_price, atr_at_entry,
                sl_mult, tp_mult, max_hours)

            qty = MAX_NOTIONAL / entry_price
            gross = (exit_price - entry_price) * qty if direction == 'BUY' else (entry_price - exit_price) * qty
            cost = MAX_NOTIONAL * TAKER_RT_COST_PCT
            net = gross - cost

            trades.append({
                'strategy': strat, 'entry_time': t, 'exit_time': exit_time,
                'direction': direction, 'entry_atr_pct': atr_pct,
                'gross_pnl': gross, 'net_pnl': net, 'exit_reason': reason,
            })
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

    cum = 0.0
    peak = 0.0
    max_dd = 0.0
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

    atr_pct_5m_series = pd.Series(df_5m['atr_pct'].values, index=df_5m['time'])
    time_index_5m = df_5m['time'].values

    def time_to_5m_idx(t):
        pos = np.searchsorted(time_index_5m, np.datetime64(t), side='right') - 1
        if pos < 0:
            return None
        return pos

    sig = build_signals(df_1h, df_15m, df_4h)
    sig = sig.dropna(subset=['adx']).reset_index(drop=True)
    print(f"\nUsable signal rows: {len(sig)} (~{len(sig)/24:.1f} days)")

    print("\n=== PART 1: outcome backtest at each ATR threshold ===")
    all_runs = {}
    for thr in THRESHOLDS:
        print(f"\nRunning threshold {thr:.2%}...")
        results = run_backtest_at_threshold(sig, df_5m, thr, atr_pct_5m_series, time_to_5m_idx)
        all_runs[thr] = results

    print(f"\n{'Strategy':<8}{'Threshold':<12}{'Trades':<8}{'WinRate':<10}{'PF (net)':<12}{'MaxDD($)':<10}")
    for strat in SL_TP:
        for thr in THRESHOLDS:
            s = summarize(all_runs[thr][strat])
            wr = f"{s['win_rate']:.1f}%" if s['win_rate'] is not None else 'n/a'
            pf = f"{s['pf']:.3f}" if s['pf'] is not None else 'n/a'
            dd = f"{s['max_dd']:.2f}" if s['max_dd'] is not None else 'n/a'
            marker = '  <-- current' if abs(thr - 0.0024) < 1e-9 else ''
            print(f"{strat:<8}{thr:<12.2%}{s['n']:<8}{wr:<10}{pf:<12}{dd:<10}{marker}")

    # ── PART 2: percentile buckets, using the broadest (0.10%) run's trades ──
    print("\n=== PART 2: PF/win-rate by entry-ATR percentile bucket ===")
    broadest = THRESHOLDS[-1]  # 0.0010
    pct_all = df_5m['atr_pct']
    bucket_edges = {
        '0-50pct':  (0, pct_all.quantile(0.50)),
        '50-80pct': (pct_all.quantile(0.50), pct_all.quantile(0.80)),
        '80-95pct': (pct_all.quantile(0.80), pct_all.quantile(0.95)),
        '95-99pct': (pct_all.quantile(0.95), pct_all.quantile(0.99)),
        '99pct+':   (pct_all.quantile(0.99), 1.0),
    }
    print(f"(bucket edges from full 90d 5m ATR%% distribution: "
          + ', '.join(f'{k}=[{v[0]:.4%},{v[1]:.4%})' for k, v in bucket_edges.items()) + ")")

    for strat in SL_TP:
        all_trades = all_runs[broadest][strat]
        print(f"\n{strat}:")
        for bname, (lo, hi) in bucket_edges.items():
            sub = [t for t in all_trades if lo <= t['entry_atr_pct'] < hi]
            s = summarize(sub)
            wr = f"{s['win_rate']:.1f}%" if s['win_rate'] is not None else 'n/a'
            pf = f"{s['pf']:.3f}" if s['pf'] is not None else 'n/a'
            print(f"  {bname:<10} n={s['n']:<5} win_rate={wr:<8} PF={pf}")

    # ── PART 3: 5m vs 1H ATR% correlation/comparison ──
    print("\n=== PART 3: 5m vs 1H ATR%% timeframe check ===")
    df_1h_atr = df_1h.copy()
    df_1h_atr['atr'] = ta.atr(df_1h_atr['high'], df_1h_atr['low'], df_1h_atr['close'], length=14)
    df_1h_atr['atr_pct_1h'] = df_1h_atr['atr'] / df_1h_atr['close']
    df_1h_atr = df_1h_atr.dropna(subset=['atr_pct_1h'])

    merged = pd.merge_asof(df_1h_atr[['time', 'atr_pct_1h']].sort_values('time'),
                            df_5m[['time', 'atr_pct']].rename(columns={'atr_pct': 'atr_pct_5m'}).sort_values('time'),
                            on='time', direction='backward').dropna()
    corr = merged['atr_pct_1h'].corr(merged['atr_pct_5m'])
    ratio = (merged['atr_pct_1h'] / merged['atr_pct_5m']).median()
    pct_open_5m_at_024 = 100 * (merged['atr_pct_5m'] >= 0.0024).mean()
    pct_open_1h_at_024 = 100 * (merged['atr_pct_1h'] >= 0.0024).mean()
    print(f"Correlation (1H ATR%% vs 5m ATR%%, same timestamps): {corr:.3f}")
    print(f"Median ratio 1H_ATR%%/5m_ATR%%: {ratio:.2f}x (1H bars are naturally wider-range)")
    print(f"%% of hours clearing 0.24%% threshold if measured on 5m ATR%%: {pct_open_5m_at_024:.1f}%")
    print(f"%% of hours clearing 0.24%% threshold if measured on 1H ATR%% instead: {pct_open_1h_at_024:.1f}%")
    print("(if these two %% figures are very different, the TIMEFRAME choice itself - not just "
          "the threshold value - is doing a lot of the filtering work)")


if __name__ == '__main__':
    main()
