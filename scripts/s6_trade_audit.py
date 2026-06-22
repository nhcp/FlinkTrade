"""
S6 full trade history audit (June 22 2026) - checking the claim that
old Stat Arb trades (pre-June-15 rename, old strategy_id 20) are
contaminating current S6 (RSI Mean Reversion) stats.

Read-only. Queries ALL trades with strategy_id=6, no date filter,
and inspects close_reason/data fields for old Stat Arb signatures.
"""
import sys
sys.path.insert(0, '.')

import json
import sqlite3

DB_PATH = 'data/strategy_lab/state.db'
RENAME_CUTOFF = '2026-06-15T00:00:00'

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

print("=== ALL trades for strategy_id=6, no date filter ===")
rows = conn.execute(
    '''SELECT id, entry_time, exit_time, side, entry_price, exit_price,
              pnl, exit_reason, data
       FROM trades WHERE strategy_id = 6 ORDER BY entry_time'''
).fetchall()

print(f"Total rows: {len(rows)}\n")
for r in rows:
    data_preview = (r['data'] or '')[:120]
    print(f"id={r['id']} entry={r['entry_time']} exit={r['exit_time']} "
          f"side={r['side']} pnl={r['pnl']} exit_reason={r['exit_reason']} "
          f"data={data_preview}")

print("\n=== Split: before vs after June 15 rename ===")
pre = [r for r in rows if r['entry_time'] and r['entry_time'] < RENAME_CUTOFF]
post = [r for r in rows if r['entry_time'] and r['entry_time'] >= RENAME_CUTOFF]
print(f"Pre-June-15 (old era, entry_time < {RENAME_CUTOFF}): {len(pre)} trades")
for r in pre:
    print(f"  id={r['id']} entry={r['entry_time']} exit_reason={r['exit_reason']} pnl={r['pnl']}")
print(f"\nPost-June-15 (current RSI Mean Reversion era): {len(post)} trades")
for r in post:
    print(f"  id={r['id']} entry={r['entry_time']} exit_reason={r['exit_reason']} pnl={r['pnl']}")

print("\n=== Check for stat_arb / old-id-20 signatures specifically ===")
suspect = [r for r in rows if (r['exit_reason'] and 'stat_arb' in r['exit_reason'].lower())
           or (r['data'] and ('"strategy_id": 20' in r['data'] or '"strategy_id":20' in r['data']))]
print(f"Rows matching 'stat_arb' in exit_reason OR strategy_id:20 in data: {len(suspect)}")
for r in suspect:
    print(f"  id={r['id']} entry={r['entry_time']} exit_reason={r['exit_reason']} data={r['data']}")

print("\n=== Aggregate stats: ALL S6 trades vs POST-June-15-only ===")
all_closed = [r for r in rows if r['exit_time']]
post_closed = [r for r in post if r['exit_time']]


def agg(label, trades):
    n = len(trades)
    total_pnl = sum(t['pnl'] or 0.0 for t in trades)
    wins = sum(1 for t in trades if (t['pnl'] or 0.0) > 0)
    wr = round(100 * wins / n, 1) if n else None
    print(f"{label}: n={n} total_pnl=${total_pnl:.2f} win_rate={wr}")


agg("ALL closed S6 trades (any era)", all_closed)
agg("POST-June-15 only (real RSI Mean Reversion)", post_closed)

conn.close()

print("\n=== Notifications table (data/users.db) - recent rows mentioning S6/stat_arb ===")
import os
users_db = os.path.join('data', 'users.db')
if os.path.exists(users_db):
    nconn = sqlite3.connect(users_db)
    nconn.row_factory = sqlite3.Row
    nrows = nconn.execute(
        '''SELECT id, created_at, type, title, body, link FROM notifications
           ORDER BY created_at DESC LIMIT 30'''
    ).fetchall()
    print(f"Most recent 30 notifications (any strategy):")
    for r in nrows:
        flag = ' <-- S6/stat_arb?' if ('stat_arb' in (r['body'] or '').lower()
                                        or '/6' in (r['link'] or '')
                                        or 'mean rev' in (r['body'] or '').lower()
                                        or 'rsi' in (r['body'] or '').lower()) else ''
        print(f"  id={r['id']} created_at={r['created_at']} type={r['type']} "
              f"title={r['title']!r} body={r['body']!r} link={r['link']}{flag}")
    nconn.close()
else:
    print(f"{users_db} does not exist")
