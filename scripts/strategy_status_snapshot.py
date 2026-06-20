"""
Strategy status snapshot — trade counts, win rate, live gate status (June 2026).

Read-only: queries data/strategy_lab/state.db directly (no writes) and
imports app.strategy_lab only for its constants/regime calc (no run_tick()
call, no state mutation).

Counts only trades opened on/after CUTOFF (the fixes landed June 19 2026,
post-Incident 10) so pre-fix data doesn't muddy the picture, per request.
Win rate is informational only — NOT a kill/promote signal at this sample
size, per the roadmap's own 30/100-trade rule (Part 9).
"""
import sys
sys.path.insert(0, '.')

import json
import sqlite3
from datetime import datetime, timezone

import pandas as pd
import pandas_ta as ta

from app.fetcher import get_candles, compute_atr
from app.strategy_lab import (
    STRATEGY_DEFS, REGIME_TRENDING, REGIME_RANGING, REGIME_TRANSITION,
    REGIME_ALWAYS, _EXCLUDED_IDS, ATR_MIN_PCT,
)

CUTOFF = '2026-06-19T00:00:00'
DB_PATH = 'data/strategy_lab/state.db'

# S2 (Grid) and S5 (DCA) have dedicated tick paths that `continue` before
# the regime/ATR gate block — confirmed in strategy_lab.py around line
# 2860-2869. They are never blocked by regime or ATR.
UNGATED_IDS = {2, 5}


def get_live_regime():
    df = get_candles('PI_XBTUSD', '1h', 50)
    if df is None or len(df) < 20:
        return 'unknown', None
    adx_df = ta.adx(df['high'], df['low'], df['close'], length=14)
    col = next((c for c in adx_df.columns if c.startswith('ADX_')), None)
    if not col:
        return 'unknown', None
    v = float(adx_df[col].iloc[-1])
    if pd.isna(v):
        return 'unknown', None
    regime = 'trending' if v > 25 else ('ranging' if v < 20 else 'transition')
    return regime, v


def get_live_atr_pct(symbol):
    atr = compute_atr(symbol)
    df = get_candles(symbol, '5m', 5)
    price = float(df['close'].iloc[-1]) if df is not None and len(df) else None
    if atr is None or not price:
        return None
    return atr / price


def gate_status_for_strategy(sid, coins, regime):
    if sid in UNGATED_IDS:
        return 'NOT GATED (dedicated tick path, no regime/ATR check)'

    # Regime gate
    if sid not in REGIME_ALWAYS:
        if regime == 'trending' and sid not in REGIME_TRENDING:
            return f'BLOCKED by regime gate (regime={regime})'
        if regime == 'ranging' and sid not in REGIME_RANGING:
            return f'BLOCKED by regime gate (regime={regime})'
        if regime == 'transition' and sid not in REGIME_TRANSITION:
            return f'BLOCKED by regime gate (regime={regime})'

    # ATR gate, per coin
    if sid in _EXCLUDED_IDS:
        return f'passes regime (regime={regime}); exempt from ATR gate'

    per_coin = {}
    any_pass = False
    for c in coins:
        pct = get_live_atr_pct(c)
        if pct is None:
            per_coin[c] = 'no data'
            continue
        passed = pct >= ATR_MIN_PCT
        per_coin[c] = f'{pct:.4%} {"PASS" if passed else "BLOCKED"}'
        any_pass = any_pass or passed

    detail = ', '.join(f'{c}: {v}' for c, v in per_coin.items())
    overall = 'passing on at least one coin' if any_pass else 'BLOCKED on all coins (ATR gate)'
    return f'regime OK (regime={regime}); ATR check — {detail} -> {overall}'


def main():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    results = []
    regime, adx = get_live_regime()
    print(f"Live regime: {regime} (1H BTC ADX={adx})\n")

    for s_def in STRATEGY_DEFS:
        sid = s_def['id']
        name = s_def['name']
        coins = s_def['coins']

        row = conn.execute(
            '''SELECT COUNT(*) AS n_opened,
                      SUM(CASE WHEN exit_time IS NOT NULL THEN 1 ELSE 0 END) AS n_closed,
                      SUM(CASE WHEN exit_time IS NOT NULL AND pnl > 0 THEN 1 ELSE 0 END) AS n_wins
               FROM trades WHERE strategy_id = ? AND entry_time >= ?''',
            (sid, CUTOFF)
        ).fetchone()
        n_opened = row['n_opened'] or 0
        n_closed = row['n_closed'] or 0
        n_wins = row['n_wins'] or 0
        win_rate = round(100 * n_wins / n_closed, 1) if n_closed else None

        strat_row = conn.execute(
            'SELECT is_active, pause_reason FROM strategy_state WHERE strategy_id = ?',
            (sid,)
        ).fetchone()
        if strat_row:
            active_status = 'Active' if strat_row['is_active'] else f"Paused ({strat_row['pause_reason'] or 'no reason recorded'})"
        else:
            active_status = 'no strategy_state row found'

        gate = gate_status_for_strategy(sid, coins, regime)

        result = {
            'id': sid, 'name': name,
            'trades_opened_since_cutoff': n_opened,
            'trades_closed_since_cutoff': n_closed,
            'win_rate_pct': win_rate,
            'status': active_status,
            'live_gate_status': gate,
        }
        results.append(result)
        print(f"S{sid} ({name}):")
        print(f"  trades since {CUTOFF}: opened={n_opened}, closed={n_closed}, "
              f"win_rate={win_rate if win_rate is not None else 'n/a (0 closed)'}%")
        print(f"  status: {active_status}")
        print(f"  live gate: {gate}")
        print()

    conn.close()

    with open('data/strategy_status_snapshot.json', 'w') as f:
        json.dump({'generated_at': datetime.now(timezone.utc).isoformat(),
                   'cutoff': CUTOFF, 'live_regime': regime, 'live_adx': adx,
                   'strategies': results}, f, indent=2, default=str)
    print("Wrote data/strategy_status_snapshot.json")


if __name__ == '__main__':
    main()
