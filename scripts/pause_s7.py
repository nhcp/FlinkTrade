"""
One-off: set S7 (Maker Orders ML) is_active=False, with an explicit
pause_reason, since the live system was not actually enforcing the
roadmap's "S7 paused, awaiting 1H retrain" decision (June 20 2026).

Confirmed before running this: app/strategy_lab.py run_tick() gates
solely on strategy_state.is_active (line ~3047) — no other pause
mechanism exists for S7. The only thing currently blocking S7 trades
is BTC's live ATR%, an unrelated, time-varying market condition.

Backs up state.db via sqlite3.backup() API (not cp - misses the WAL
file) before making any change, per CLAUDE.md convention. Verifies
the change by reading it back after the write.
"""
import sqlite3
from datetime import datetime, timezone

DB_PATH = 'data/strategy_lab/state.db'
BACKUP_PATH = f'data/strategy_lab/state_pre_pause_s7_{datetime.now().strftime("%Y%m%d_%H%M%S")}.db'
SID = 7
REASON = ('paused: awaiting Phase 0 1H ML retrain (current data/ml_model.pkl is '
           '18.87% honest accuracy, confirmed unviable). is_active was True in '
           'production despite the roadmap marking S7 Paused since June 15 2026 - '
           'no other pause mechanism enforced this. Set inactive June 20 2026.')

print(f"Backing up {DB_PATH} -> {BACKUP_PATH}")
src = sqlite3.connect(DB_PATH)
dst = sqlite3.connect(BACKUP_PATH)
with dst:
    src.backup(dst)
dst.close()
print("Backup complete.")

before = src.execute(
    'SELECT strategy_id, is_active, pause_reason FROM strategy_state WHERE strategy_id = ?', (SID,)
).fetchone()
print(f"Before: {before}")

src.execute(
    'UPDATE strategy_state SET is_active = 0, pause_reason = ? WHERE strategy_id = ?',
    (REASON, SID)
)
src.commit()

after = src.execute(
    'SELECT strategy_id, is_active, pause_reason FROM strategy_state WHERE strategy_id = ?', (SID,)
).fetchone()
print(f"After:  {after}")

assert after[1] == 0, "is_active did not actually flip to 0 - investigate before trusting this."
print("\nVerified: S7 is_active = 0. Will be skipped at the top of run_tick() on the next tick.")
print("No restart needed - run_tick() reads strategy_state fresh from the DB every tick.")

src.close()
