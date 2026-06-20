"""
Full 90-day gate-eligibility backtest, all 10 strategies (June 2026).

Question: how often would each strategy's actual entry gates (ATR,
regime, ADX, and strategy-specific filters) have been open over the
last 90 days? Not whether the trade would have won - just eligibility.
Follow-up to scripts/gate_hours_rough_30d.py, which showed a stark
result on a 30-day BTC-only ATR+regime-only pass and was the trigger
for building this fuller version.

Explicit assumptions, flagged here and again in the output (not hidden):

1. S3's 24h cooldown is state-dependent (depends on simulated exit
   times). Faithfully simulating exact exit timing (TP/F&G-normalize/
   max-hold) is full trade simulation, not just eligibility. APPROXIMATED:
   every F&G-extreme+ATR-pass window is assumed to result in an entry,
   held for the documented max_hours=48 proxy, with the 24h cooldown
   starting at that assumed exit. This is a real simplification, not a
   faithful exit-logic replay.

2. S3's correlation filter (skip ETH/SOL entry if correlated with an
   open BTC position) is OUT OF SCOPE - not simulated.

3. S7/S9 ML eligibility replays the actual data/ml_model.pkl bundle
   (same one already confirmed 18.87% honest accuracy / unviable) at
   its native 5m resolution, using the same 15-feature pipeline as
   app/ml_model.py._build_features(). The funding-rate features
   (current_funding_rate, funding_rate_ma) are matched from
   data/oi_funding_history.csv where coverage exists; OUTSIDE that
   coverage window, funding is set to 0.0 as a fallback - the script
   prints exactly how much of the 90 days has real funding coverage
   so this isn't silently treated as uniform-quality data.

4. S6's ADX<25 check uses the same 1H ADX(14) BTC series as the
   regime calc (numerically equivalent to the real code's independent
   fresh fetch - same formula/window/symbol, just not re-fetched
   separately).

5. S1/S4/S8's internal ADX>20 checks are NOT computed separately -
   already proven redundant with the regime gate in the rough pass
   (same cached value). S10 has no ADX gate at all (uses return%/
   volume/4H-direction, none of which are computed here - this script
   reports REGIME+ATR eligibility for S10, not its full signal filter).

6. S5 is ungated by regime/ATR (dedicated tick path - confirmed in
   code). Reported as "not applicable" rather than computed.

Read-only against Kraken/alternative.me public APIs and the local
oi_funding_history.csv. Requires running on the server: needs
data/ml_model.pkl (gitignored, server-only) for the S7/S9 replay.
"""
import sys
sys.path.insert(0, '.')

import os
import time
from datetime import datetime, timedelta, timezone

import joblib
import numpy as np
import pandas as pd
import pandas_ta as ta
import requests

SYMBOL_BTC = 'PI_XBTUSD'
SYMBOL_ETH = 'PI_ETHUSD'
SYMBOL_SOL = 'PF_SOLUSD'
CHARTS_URL = 'https://futures.kraken.com/api/charts/v1/trade'
DAYS = 90
ATR_MIN_PCT = 0.0024
ML_CONFIDENCE_THRESHOLD_S7S9 = 0.58
S3_MAX_HOLD_HOURS = 48
S3_COOLDOWN_HOURS = 24
MODEL_PATH = 'data/ml_model.pkl'
FUNDING_CSV = 'data/oi_funding_history.csv'


def fetch(symbol, interval, days, chunk_days):
    now_s = int(datetime.now(timezone.utc).timestamp())
    start_s = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())
    chunk_s = chunk_days * 24 * 60 * 60
    frames = []
    t = start_s
    while t < now_s - 60:
        t_end = min(t + chunk_s, now_s)
        r = requests.get(f"{CHARTS_URL}/{symbol}/{interval}",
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
        time.sleep(0.25)
    df = (pd.concat(frames, ignore_index=True).drop_duplicates(subset="time")
            .sort_values("time").reset_index(drop=True)
            .dropna(subset=["open", "high", "low", "close", "volume"]))
    return df


def fetch_fng(days):
    r = requests.get("https://api.alternative.me/fng/", params={"limit": days + 5}, timeout=15)
    r.raise_for_status()
    data = r.json().get("data", [])
    df = pd.DataFrame(data)
    df["time"] = pd.to_datetime(df["timestamp"].astype(int), unit="s").astype('datetime64[ns]')
    df["value"] = df["value"].astype(int)
    return df[["time", "value"]].sort_values("time").reset_index(drop=True)


def print_atr_distribution(df_5m_btc):
    pct = df_5m_btc['atr_pct'].dropna()
    print(f"\n=== BTC 5m ATR%% distribution over {DAYS} days ({len(pct)} candles) ===")
    print(f"min={pct.min():.4%}  p5={pct.quantile(.05):.4%}  p10={pct.quantile(.10):.4%}  "
          f"p25={pct.quantile(.25):.4%}  median={pct.median():.4%}")
    print(f"p75={pct.quantile(.75):.4%}  p90={pct.quantile(.90):.4%}  p95={pct.quantile(.95):.4%}  "
          f"max={pct.max():.4%}  mean={pct.mean():.4%}")
    pct_below = 100 * (pct < ATR_MIN_PCT).mean()
    print(f"\n{pct_below:.1f}% of all 5m candles in the last {DAYS}d had ATR%% BELOW the "
          f"{ATR_MIN_PCT:.2%} gate threshold.")

    bins = [0, 0.0006, 0.0012, 0.0018, ATR_MIN_PCT, 0.003, 0.004, 0.006, 0.01, 0.02, 1.0]
    labels = []
    for i in range(len(bins) - 1):
        marker = '  <-- threshold' if bins[i] == ATR_MIN_PCT else ''
        labels.append(f"[{bins[i]:.3%}-{bins[i+1]:.3%})" + marker)
    counts = pd.cut(pct, bins=bins, right=False).value_counts(sort=False)
    print("\nHistogram (5m candles per bucket):")
    total = len(pct)
    for label, count in zip(labels, counts):
        bar = '#' * int(60 * count / total)
        print(f"  {label:<32} {count:>6} ({100*count/total:5.1f}%) {bar}")


def main():
    print(f"Fetching {DAYS}d of candles: BTC 1H/4H/5m, ETH 5m, SOL 5m...")
    df_1h_btc = fetch(SYMBOL_BTC, '1h', DAYS, 25)
    df_4h_btc = fetch(SYMBOL_BTC, '4h', DAYS, 25)
    df_5m_btc = fetch(SYMBOL_BTC, '5m', DAYS, 6)
    df_5m_eth = fetch(SYMBOL_ETH, '5m', DAYS, 6)
    df_5m_sol = fetch(SYMBOL_SOL, '5m', DAYS, 6)
    print(f"  1H BTC: {len(df_1h_btc)}  4H BTC: {len(df_4h_btc)}  "
          f"5m BTC/ETH/SOL: {len(df_5m_btc)}/{len(df_5m_eth)}/{len(df_5m_sol)}")

    print("Fetching Fear & Greed Index history...")
    df_fng = fetch_fng(DAYS)
    print(f"  F&G: {len(df_fng)} daily readings, "
          f"{df_fng['time'].min().date()} -> {df_fng['time'].max().date()}")

    # ── Indicators (all causal/trailing - no lookahead) ─────────────────────
    adx_1h = ta.adx(df_1h_btc['high'], df_1h_btc['low'], df_1h_btc['close'], length=14)
    df_1h_btc['adx'] = adx_1h[next(c for c in adx_1h.columns if c.startswith('ADX_'))]
    df_1h_btc['regime'] = df_1h_btc['adx'].apply(
        lambda v: 'trending' if v > 25 else ('ranging' if v < 20 else 'transition') if pd.notna(v) else 'unknown')

    adx_4h = ta.adx(df_4h_btc['high'], df_4h_btc['low'], df_4h_btc['close'], length=14)
    df_4h_btc['adx_4h'] = adx_4h[next(c for c in adx_4h.columns if c.startswith('ADX_'))]

    for df_5m, name in ((df_5m_btc, 'BTC'), (df_5m_eth, 'ETH'), (df_5m_sol, 'SOL')):
        df_5m['atr'] = ta.atr(df_5m['high'], df_5m['low'], df_5m['close'], length=14)
        df_5m['atr_pct'] = df_5m['atr'] / df_5m['close']
        df_5m['atr_pass'] = df_5m['atr_pct'] >= ATR_MIN_PCT

    print_atr_distribution(df_5m_btc)

    # ── Build 1H master timeline ──────────────────────────────────────────
    master = df_1h_btc[['time', 'adx', 'regime']].sort_values('time').copy()
    master = pd.merge_asof(master, df_4h_btc[['time', 'adx_4h']].sort_values('time'),
                            on='time', direction='backward')
    master = pd.merge_asof(master, df_5m_btc[['time', 'atr_pct', 'atr_pass']].sort_values('time'),
                            on='time', direction='backward').rename(
        columns={'atr_pct': 'atr_pct_btc', 'atr_pass': 'atr_pass_btc'})
    master = pd.merge_asof(master, df_5m_eth[['time', 'atr_pct', 'atr_pass']].sort_values('time'),
                            on='time', direction='backward').rename(
        columns={'atr_pct': 'atr_pct_eth', 'atr_pass': 'atr_pass_eth'})
    master = pd.merge_asof(master, df_5m_sol[['time', 'atr_pct', 'atr_pass']].sort_values('time'),
                            on='time', direction='backward').rename(
        columns={'atr_pct': 'atr_pct_sol', 'atr_pass': 'atr_pass_sol'})
    master = master.dropna(subset=['adx', 'adx_4h', 'atr_pct_btc']).reset_index(drop=True)
    total_hours = len(master)
    print(f"\nUsable 1H rows after warmup drop: {total_hours} (~{total_hours/24:.1f} days)")

    regime_open = master['regime'].isin(['trending', 'transition'])

    results_hours = {
        'S1': regime_open & master['atr_pass_btc'],
        'S4': regime_open & master['atr_pass_btc'],
        'S8': (master['regime'] == 'trending') & master['atr_pass_btc'],
        'S10': regime_open & master['atr_pass_btc'],
        'S6': (master['adx'] < 25.0) & master['atr_pass_btc'],
        'S2': master['adx_4h'] <= 25.0,
    }

    # ── S3: F&G extreme + ATR(per coin) + simulated 24h cooldown ────────────
    fng_daily = df_fng.set_index('time')['value']
    master_day = master['time'].dt.floor('D')
    master['fng'] = master_day.map(fng_daily).ffill()
    master['fng_extreme'] = (master['fng'] < 20) | (master['fng'] > 80)

    for coin, atr_col in (('BTC', 'atr_pass_btc'), ('ETH', 'atr_pass_eth'), ('SOL', 'atr_pass_sol')):
        eligible = master['fng_extreme'] & master[atr_col]
        cooldown_until = None
        elig_mask = []
        for i, row in master.iterrows():
            t = row['time']
            is_elig = bool(eligible.iloc[i]) and (cooldown_until is None or t >= cooldown_until)
            elig_mask.append(is_elig)
            if is_elig:
                exit_time = t + timedelta(hours=S3_MAX_HOLD_HOURS)
                cooldown_until = exit_time + timedelta(hours=S3_COOLDOWN_HOURS)
        results_hours[f'S3_{coin}'] = pd.Series(elig_mask, index=master.index)

    # ── S7/S9: ML confidence replay at native 5m resolution ─────────────────
    ml_available = os.path.exists(MODEL_PATH)
    if ml_available:
        print(f"\nReplaying {MODEL_PATH} over {len(df_5m_btc)} 5m BTC candles...")
        bundle = joblib.load(MODEL_PATH)
        model, feat_cols = bundle['model'], bundle['features']

        funding_coverage_note = "no funding history file found - using 0.0 fallback for all of it"
        df_fund = None
        if os.path.exists(FUNDING_CSV):
            df_fund = pd.read_csv(FUNDING_CSV)
            df_fund['time'] = pd.to_datetime(df_fund['timestamp_utc'], utc=True).dt.tz_localize(None)
            df_fund = df_fund[['time', 'funding_rate']].sort_values('time')
            cov_start, cov_end = df_fund['time'].min(), df_fund['time'].max()
            cov_days = (cov_end - cov_start).total_seconds() / 86400
            funding_coverage_note = (f"real funding data covers {cov_start} -> {cov_end} "
                                      f"({cov_days:.1f} of {DAYS} days) - 0.0 fallback used outside that range")
        print(f"  Funding coverage: {funding_coverage_note}")

        feat = df_5m_btc.copy()
        feat['rsi']    = ta.rsi(feat['close'], length=14)
        feat['ema9']   = ta.ema(feat['close'], length=9)
        feat['ema21']  = ta.ema(feat['close'], length=21)
        feat['ema50']  = ta.ema(feat['close'], length=50)
        feat['ema200'] = ta.ema(feat['close'], length=200)
        macd = ta.macd(feat['close'], fast=12, slow=26, signal=9)
        feat['macd']      = macd['MACD_12_26_9']
        feat['macd_sig']  = macd['MACDs_12_26_9']
        feat['macd_hist'] = macd['MACDh_12_26_9']
        feat['vol_ma']    = feat['volume'].rolling(20).mean()
        feat['vol_ratio'] = feat['volume'] / feat['vol_ma']
        feat['price_chg']   = (feat['close'] - feat['open']) / feat['open']
        feat['price_chg_3'] = feat['close'].pct_change(3)
        feat['hour']        = feat['time'].dt.hour
        feat['day_of_week'] = feat['time'].dt.dayofweek

        if df_fund is not None:
            feat = feat.copy()
            feat['time'] = feat['time'].astype('datetime64[ns]')
            df_fund = df_fund.copy()
            df_fund['time'] = df_fund['time'].astype('datetime64[ns]')
            feat = pd.merge_asof(feat.sort_values('time'), df_fund, on='time', direction='backward')
            feat['current_funding_rate'] = feat['funding_rate'].fillna(0.0)
        else:
            feat['current_funding_rate'] = 0.0
        feat['funding_rate_ma'] = feat['current_funding_rate'].rolling(5, min_periods=1).mean()

        valid = feat.dropna(subset=feat_cols).reset_index(drop=True)
        X = valid[feat_cols].values
        proba = model.predict_proba(X)
        pred_class = proba.argmax(axis=1)
        confidence = proba[np.arange(len(proba)), pred_class]
        label_names = {0: 'SELL', 1: 'HOLD', 2: 'BUY'}
        valid['raw_signal'] = [label_names[c] for c in pred_class]
        valid['confidence'] = confidence
        valid['ml_eligible'] = (valid['raw_signal'] != 'HOLD') & (valid['confidence'] >= ML_CONFIDENCE_THRESHOLD_S7S9)

        # Combine with regime+ATR(BTC), at 5m resolution
        master_5m_gate = pd.merge_asof(
            valid[['time', 'ml_eligible']].sort_values('time'),
            master[['time', 'regime', 'atr_pass_btc']].sort_values('time'),
            on='time', direction='backward')
        master_5m_gate['full_eligible'] = (
            master_5m_gate['regime'].isin(['trending', 'transition']) &
            master_5m_gate['atr_pass_btc'] & master_5m_gate['ml_eligible']
        )
        n_5m_total = len(master_5m_gate)
        n_5m_elig = int(master_5m_gate['full_eligible'].sum())
        s7s9_pct = 100 * n_5m_elig / n_5m_total if n_5m_total else 0.0
        s7s9_hours_equiv = n_5m_elig / 12.0
    else:
        print(f"\n{MODEL_PATH} not found - skipping S7/S9 ML replay entirely.")
        n_5m_total = n_5m_elig = 0
        s7s9_pct = 0.0
        s7s9_hours_equiv = 0.0

    # ── Report ────────────────────────────────────────────────────────────
    print(f"\n{'Strategy':<10} {'Hours/units open':<18} {'% of period':<14} {'Avg/day':<10}")
    for name, mask in results_hours.items():
        n = int(mask.sum())
        pct = 100 * n / total_hours
        per_day = n / (total_hours / 24)
        print(f"{name:<10} {n:<18} {pct:<14.1f} {per_day:<10.2f}")

    if ml_available:
        print(f"{'S7/S9':<10} {n_5m_elig:<18} {s7s9_pct:<14.1f} {s7s9_hours_equiv/(DAYS):<10.2f}  "
              f"(5m bars, n={n_5m_total}; last col is hours/day-equivalent)")
    else:
        print(f"{'S7/S9':<10} N/A - model file not found on this machine")

    print(f"\n{'S5':<10} not applicable - ungated by regime/ATR (time-interval + drawdown gated only)")
    print(f"\nNOTE on S3: cooldown uses the {S3_MAX_HOLD_HOURS}h max-hold proxy for assumed exit "
          f"timing (see docstring) - not a faithful exit-logic replay. Correlation filter not simulated.")


if __name__ == '__main__':
    main()
