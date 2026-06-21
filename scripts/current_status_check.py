"""
Real-time status check, all 10 strategies (June 22 2026).

Read-only: queries data/strategy_lab/state.db directly, imports
app.strategy_lab for live constants + a fresh _update_market_regime()
call (read via module attribute, not a pre-call `from ... import`,
to avoid the stale-binding false alarm from the June 20 deployment).

Answers:
1. Trade count + P&L per strategy since the ATR fix deploy (cutoff =
   actual bot restart timestamp, not an assumed date).
2. For low/zero-trade strategies: live eligibility (gate pass/fail)
   and the actual ATR%/regime reading driving that.
3. S7 is_active status; confirms commit 6308ec7 (S6 comment fix +
   ATR_1H_GATED_IDS) is actually present in this checkout.
4. Kraken-based OI/funding data freshness (data/oi_funding_history.csv)
   - NOT Hyperliquid, which doesn't exist anywhere in this codebase.
"""
import sys
sys.path.insert(0, '.')

import os
import sqlite3
import subprocess
from datetime import datetime, timezone

import app.strategy_lab as sl

DB_PATH = 'data/strategy_lab/state.db'
DEPLOY_CUTOFF = '2026-06-20T20:48:31'   # actual flinktrade-bot restart timestamp post-fix
FUNDING_CSV = 'data/oi_funding_history.csv'


def section(title):
    print(f"\n{'='*70}\n{title}\n{'='*70}")


# ── 0. Confirm the deployed commit is actually present ──────────────────────
section("0. Deployed commit confirmation")
try:
    log = subprocess.run(['git', 'log', '--oneline', '-3'], capture_output=True, text=True, check=True)
    print(log.stdout)
    show = subprocess.run(['git', 'show', '--stat', '6308ec7'], capture_output=True, text=True)
    print("commit 6308ec7 present:" , "YES" if show.returncode == 0 else "NO - " + show.stderr[:200])
except Exception as e:
    print(f"git check failed: {e}")

print(f"ATR_1H_GATED_IDS in running code: {sl.ATR_1H_GATED_IDS}")
print(f"ATR_MIN_PCT_1H: {sl.ATR_MIN_PCT_1H:.4%}")
print(f"ATR_MIN_PCT (5m, S3 only): {sl.ATR_MIN_PCT:.4%}")

# ── 1. Trade count + P&L per strategy since deploy ──────────────────────────
section("1. Trade count + P&L since ATR fix deploy (" + DEPLOY_CUTOFF + ")")
conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

rows = []
for s_def in sl.STRATEGY_DEFS:
    sid = s_def['id']
    r = conn.execute(
        '''SELECT COUNT(*) AS n_opened,
                  SUM(CASE WHEN exit_time IS NOT NULL THEN 1 ELSE 0 END) AS n_closed,
                  SUM(CASE WHEN exit_time IS NOT NULL THEN pnl ELSE 0 END) AS total_pnl,
                  SUM(CASE WHEN exit_time IS NOT NULL AND pnl > 0 THEN 1 ELSE 0 END) AS n_wins
           FROM trades WHERE strategy_id = ? AND entry_time >= ?''',
        (sid, DEPLOY_CUTOFF)
    ).fetchone()
    n_opened = r['n_opened'] or 0
    n_closed = r['n_closed'] or 0
    total_pnl = r['total_pnl'] or 0.0
    n_wins = r['n_wins'] or 0
    win_rate = round(100 * n_wins / n_closed, 1) if n_closed else None
    rows.append((sid, s_def['name'], n_opened, n_closed, win_rate, total_pnl))
    print(f"S{sid:<3} {s_def['name']:<24} opened={n_opened:<4} closed={n_closed:<4} "
          f"win_rate={win_rate if win_rate is not None else 'n/a':<6} net_pnl=${total_pnl:.2f}")

# ── 2. Live eligibility for low/zero-trade strategies ───────────────────────
section("2. Live regime/ATR + eligibility, right now")
sl._update_market_regime()
regime = sl._regime_cache['regime']
adx = sl._regime_cache['adx']
atr_1h_pct_btc = sl._regime_cache['atr_1h_pct_btc']
print(f"Live regime: {regime} (1H BTC ADX={adx})")
print(f"Live atr_1h_pct_btc: {atr_1h_pct_btc:.4%}  (gate threshold: {sl.ATR_MIN_PCT_1H:.4%})")
print(f"1H ATR gate currently: {'OPEN' if atr_1h_pct_btc >= sl.ATR_MIN_PCT_1H else 'CLOSED'}")

from app.fetcher import compute_atr, get_current_price
for s_def in sl.STRATEGY_DEFS:
    sid = s_def['id']
    coins = s_def['coins']
    if sid in (2, 5):
        print(f"S{sid}: not gated by ATR/regime (dedicated tick path)")
        continue
    if sid in sl.ATR_1H_GATED_IDS:
        gate_open = atr_1h_pct_btc >= sl.ATR_MIN_PCT_1H
        regime_member = (regime != 'ranging') if sid != 8 else (regime == 'trending')
        if sid == 6:
            regime_member = True  # REGIME_ALWAYS
        eligible = gate_open and regime_member
        print(f"S{sid}: 1H-gated. regime_ok={regime_member}, atr_gate_open={gate_open} "
              f"-> {'ELIGIBLE' if eligible else 'BLOCKED'}")
    else:
        # S3 (5m gate, multi-coin) and paused S7
        for c in coins:
            atr = compute_atr(c)
            price = get_current_price(c)
            if atr and price:
                pct = atr / price
                print(f"S{sid} ({c}): 5m atr_pct={pct:.4%} vs {sl.ATR_MIN_PCT:.4%} -> "
                      f"{'PASS' if pct >= sl.ATR_MIN_PCT else 'BLOCKED'}")
            else:
                print(f"S{sid} ({c}): could not compute ATR/price")

# ── 3. S7 status + S6 fix confirmation ───────────────────────────────────────
section("3. S7 active status, S6 fix confirmation")
for sid in (6, 7):
    r = conn.execute(
        'SELECT is_active, pause_reason FROM strategy_state WHERE strategy_id = ?', (sid,)
    ).fetchone()
    print(f"S{sid}: is_active={r['is_active'] if r else 'NO ROW'}, "
          f"pause_reason={r['pause_reason'] if r else 'N/A'}")

# Confirm the S6 comment fix text is actually present in the running file
with open('app/strategy_lab.py') as f:
    content = f.read()
print("S6 stale-comment fix present in app/strategy_lab.py:",
      "Fix 9 replaced its old Stat Arb logic" in content)

conn.close()

# ── 4. Kraken-based OI/funding data freshness (NOT Hyperliquid) ────────────
section("4. OI/funding data freshness (Kraken Futures, data/oi_funding_history.csv)")
if os.path.exists(FUNDING_CSV):
    mtime = os.path.getmtime(FUNDING_CSV)
    age_min = (datetime.now(timezone.utc).timestamp() - mtime) / 60
    with open(FUNDING_CSV) as f:
        lines = f.readlines()
    print(f"File exists. Last modified: {age_min:.1f} minutes ago.")
    print(f"Total rows (incl header): {len(lines)}")
    print("Last 3 rows:")
    for line in lines[-3:]:
        print(" ", line.strip())
else:
    print(f"{FUNDING_CSV} does NOT exist.")
