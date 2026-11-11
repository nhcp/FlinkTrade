# ─────────────────────────────────────────────────────────────────────────────
#  live_execution.py  —  Phase 2 per-user live-trading execution data layer
#
#  Owns everything the execution engine (~/research/crypto_mm_weex_live/src/
#  user_trade_engine.py) needs to read/write in this app's database, keyed
#  by user_broker_credentials.id ("credential_id" below). This module
#  contains NO trading logic and NO broker calls — it is pure state/ledger/
#  audit/kill-switch storage, exactly the same separation of concerns as
#  app/broker_credentials.py (storage) vs. the engine (logic).
#
#  Tables (in data/users.db, same DB as user_broker_credentials):
#
#    user_trade_state
#      One row per credential_id — the per-user equivalent of
#      live_trade.py's single global live_trade_state.json. A DB row
#      (not a per-user file) so multi-threaded execution can update it
#      with atomic SQL statements instead of file-locking, and so
#      idempotency (last_cycle_key) and the processing lock
#      (is_processing) live right next to the state they guard.
#        credential_id         INTEGER PRIMARY KEY
#        user_id               INTEGER NOT NULL
#        state_json            TEXT NOT NULL   -- open_orders/positions/totals,
#                                                  same shape as live_trade.py's state
#        last_check_utc        TEXT
#        last_cycle_key        TEXT            -- idempotency, see current_cycle_key()
#        is_processing         INTEGER NOT NULL DEFAULT 0
#        processing_started_at TEXT
#        consecutive_failures  INTEGER NOT NULL DEFAULT 0
#        created_at            TIMESTAMP DEFAULT CURRENT_TIMESTAMP
#        updated_at            TIMESTAMP DEFAULT CURRENT_TIMESTAMP
#
#    execution_audit_log
#      Parallel to broker_credential_audit_log but for execution-cycle
#      events specifically (kept separate so Phase 1's connect/disconnect
#      audit trail doesn't get diluted by a much higher-volume log).
#        id            INTEGER PK
#        credential_id INTEGER
#        user_id       INTEGER
#        broker        TEXT
#        cycle_key     TEXT
#        action        TEXT   -- see ACTIONS below
#        detail        TEXT   -- same "never a credential value" rule as
#                                 broker_credentials.py's audit log
#        created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
#
#    user_real_trades
#      Per-user ledger — same Gross/Fee/Slippage/Net schema as
#      crypto_mm_weex_live's data/real_trades.csv (LEDGER_HEADER there),
#      plus user_id/credential_id so multi-user rows are attributable and
#      queryable. A DB table rather than one-CSV-per-user or one-shared-
#      CSV: concurrent multi-threaded appends to a single CSV risk
#      interleaved writes without extra file locking, and per-user CSVs
#      don't support "all of user X's trades" or "all trades on
#      credential Y" queries without directory scanning. SQLite already
#      serializes concurrent writers safely as long as each writer uses
#      its own connection (every function below does, matching this
#      file's and broker_credentials.py's existing convention).
#        id               INTEGER PK
#        event_id         TEXT UNIQUE
#        user_id          INTEGER NOT NULL
#        credential_id    INTEGER NOT NULL
#        timestamp_utc    TEXT
#        broker           TEXT
#        symbol           TEXT
#        event_type       TEXT
#        side             TEXT
#        order_id         TEXT
#        client_order_id  TEXT
#        entry_price      REAL
#        exit_price       REAL
#        quantity         REAL
#        notional_usdt    REAL
#        gross_pct        REAL
#        fee_pct          REAL
#        fee_usdt         REAL
#        fee_rate_source  TEXT
#        slippage_pct     REAL
#        net_pct          REAL
#        hold_hours       REAL
#        dry_run          INTEGER
#        notes            TEXT
#
#    execution_kill_switch
#      Manual operator halt, independent of any automatic failure
#      detection (requirement: checkable/settable without a code deploy).
#      scope = 'global' halts every credential; scope = 'credential:<id>'
#      halts just one. Deliberately NOT the same column as
#      user_broker_credentials.status — that column describes "is this
#      user's broker key OK", this describes "did an operator turn this
#      off on purpose", and conflating them would make it impossible to
#      tell the two apart later (e.g. un-pausing after an operator
#      incident must not silently reactivate a credential status also
#      thinks is bad).
#        scope      TEXT PRIMARY KEY
#        halted     INTEGER NOT NULL DEFAULT 0
#        reason     TEXT
#        set_at     TIMESTAMP
#        set_by     TEXT
#
#  SECURITY INVARIANT (same as broker_credentials.py): nothing in this
#  module ever receives, stores, or logs a decrypted credential value —
#  every function here operates on credential_id (an opaque int) and
#  non-secret trade/state data only.
# ─────────────────────────────────────────────────────────────────────────────

import json
import os
import sqlite3
from datetime import datetime, timedelta, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, 'data', 'users.db')

# A stale processing lock (engine crashed mid-cycle, never released) auto-
# clears after this long so a credential can't be wedged "processing"
# forever. Well above any single cycle's realistic duration (a handful of
# HTTP calls with 20s socket timeouts each) but short enough that a real
# crash recovers within the next hourly cron tick.
STALE_LOCK_SECONDS = 900

# Consecutive non-auth execution failures before the engine stops retrying
# a credential automatically and marks it 'paused_error' (see
# broker_credentials.mark_paused_error). Chosen so a single bad hour
# (one transient broker outage) never pauses anyone, but a credential
# that has been failing all day stops burning cycles/API calls silently.
CONSECUTIVE_FAILURE_PAUSE_THRESHOLD = 5


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.execute('PRAGMA journal_mode=WAL')
    conn.row_factory = sqlite3.Row
    return conn


def init_tables():
    conn = _conn()
    conn.execute('''CREATE TABLE IF NOT EXISTS user_trade_state (
        credential_id         INTEGER PRIMARY KEY,
        user_id               INTEGER NOT NULL,
        state_json            TEXT NOT NULL,
        last_check_utc        TEXT,
        last_cycle_key        TEXT,
        is_processing         INTEGER NOT NULL DEFAULT 0,
        processing_started_at TEXT,
        consecutive_failures  INTEGER NOT NULL DEFAULT 0,
        created_at            TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at            TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    conn.execute('''CREATE TABLE IF NOT EXISTS execution_audit_log (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        credential_id INTEGER,
        user_id       INTEGER,
        broker        TEXT,
        cycle_key     TEXT,
        action        TEXT NOT NULL,
        detail        TEXT,
        created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    conn.execute('''CREATE TABLE IF NOT EXISTS user_real_trades (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id         TEXT UNIQUE,
        user_id          INTEGER NOT NULL,
        credential_id    INTEGER NOT NULL,
        timestamp_utc    TEXT,
        broker           TEXT,
        symbol           TEXT,
        event_type       TEXT,
        side             TEXT,
        order_id         TEXT,
        client_order_id  TEXT,
        entry_price      REAL,
        exit_price       REAL,
        quantity         REAL,
        notional_usdt    REAL,
        gross_pct        REAL,
        fee_pct          REAL,
        fee_usdt         REAL,
        fee_rate_source  TEXT,
        slippage_pct     REAL,
        net_pct          REAL,
        hold_hours       REAL,
        dry_run          INTEGER,
        notes            TEXT
    )''')
    conn.execute('''CREATE TABLE IF NOT EXISTS execution_kill_switch (
        scope      TEXT PRIMARY KEY,
        halted     INTEGER NOT NULL DEFAULT 0,
        reason     TEXT,
        set_at     TIMESTAMP,
        set_by     TEXT
    )''')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_exec_audit_cred_time ON execution_audit_log(credential_id, created_at)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_real_trades_user ON user_real_trades(user_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_real_trades_cred ON user_real_trades(credential_id)')
    conn.commit()
    conn.close()


def current_cycle_key(now: datetime | None = None) -> str:
    """Hourly bucket, matching this app's existing hourly-cron cadence
    (see README's 'Not done here' note — Phase 2 core only, cron wiring
    is a later phase, but idempotency is defined against that eventual
    cadence now). Two invocations within the same UTC hour for the same
    credential share a cycle key and are treated as 'the same check'."""
    now = now or datetime.now(timezone.utc)
    return now.strftime('%Y-%m-%dT%H')


# ── State ────────────────────────────────────────────────────────────────

def _blank_state(broker: str, symbol: str) -> dict:
    return {
        "broker": broker,
        "symbol": symbol,
        "open_orders": {"bid": None, "ask": None},
        "positions": {"bid": None, "ask": None},
        "totals": {"fills": 0, "complete_rts": 0, "forced_closes": 0},
    }


def get_state(credential_id: int) -> dict | None:
    conn = _conn()
    row = conn.execute(
        'SELECT * FROM user_trade_state WHERE credential_id=?', (credential_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_or_create_state(credential_id: int, user_id: int, broker: str, symbol: str) -> dict:
    row = get_state(credential_id)
    if row:
        state = json.loads(row['state_json'])
        state['_meta'] = {
            'last_check_utc': row['last_check_utc'],
            'last_cycle_key': row['last_cycle_key'],
            'consecutive_failures': row['consecutive_failures'],
        }
        return state

    state = _blank_state(broker, symbol)
    conn = _conn()
    conn.execute(
        'INSERT INTO user_trade_state (credential_id, user_id, state_json) VALUES (?, ?, ?)',
        (credential_id, user_id, json.dumps(state))
    )
    conn.commit()
    conn.close()
    state['_meta'] = {'last_check_utc': None, 'last_cycle_key': None, 'consecutive_failures': 0}
    return state


def save_state(credential_id: int, state: dict, cycle_key: str) -> None:
    """Persists state + marks this cycle as done for this credential —
    done in one UPDATE so a save always implies the cycle it belongs to is
    recorded (no window where state is saved but last_cycle_key isn't, or
    vice versa)."""
    state_to_store = {k: v for k, v in state.items() if k != '_meta'}
    conn = _conn()
    conn.execute(
        '''UPDATE user_trade_state
           SET state_json=?, last_check_utc=?, last_cycle_key=?, updated_at=CURRENT_TIMESTAMP
           WHERE credential_id=?''',
        (json.dumps(state_to_store), datetime.now(timezone.utc).isoformat(timespec='seconds'),
         cycle_key, credential_id)
    )
    conn.commit()
    conn.close()


def has_open_position(credential_id: int) -> bool:
    row = get_state(credential_id)
    if not row:
        return False
    state = json.loads(row['state_json'])
    oo = state.get('open_orders', {})
    pos = state.get('positions', {})
    return any(oo.get(s) is not None for s in ('bid', 'ask')) or \
        any(pos.get(s) is not None for s in ('bid', 'ask'))


# ── Idempotency / processing lock ───────────────────────────────────────

def already_processed_cycle(credential_id: int, cycle_key: str) -> bool:
    row = get_state(credential_id)
    return bool(row and row['last_cycle_key'] == cycle_key)


def try_acquire_lock(credential_id: int, user_id: int, broker: str, symbol: str) -> bool:
    """Atomic claim: succeeds only if no other thread/process currently
    holds this credential's lock, OR the existing lock is stale (crashed
    holder). Returns True iff the caller now owns the lock and must call
    release_lock() when done (a `finally` block — see user_trade_engine.py).

    This guards against CONCURRENT double-processing (e.g. a cron overlap
    firing two runs of the same cycle at once); already_processed_cycle()
    above guards against SEQUENTIAL double-processing (a retry after the
    first run already completed and saved state) — the two are
    complementary, not redundant, because a crash between "lock acquired"
    and "state saved" needs the sequential guard, while two well-behaved
    processes racing to start at the same instant needs this one.

    user_id/broker/symbol are only used to create the state row on this
    credential's very first-ever cycle (INSERT OR IGNORE — a no-op if the
    row already exists); the lock and the state it guards must exist
    atomically together, otherwise a brand-new credential's first call
    would find no row to UPDATE and the lock would always be reported as
    unavailable."""
    conn = _conn()
    conn.execute(
        'INSERT OR IGNORE INTO user_trade_state (credential_id, user_id, state_json) VALUES (?, ?, ?)',
        (credential_id, user_id, json.dumps(_blank_state(broker, symbol)))
    )
    stale_cutoff = (datetime.now(timezone.utc) - timedelta(seconds=STALE_LOCK_SECONDS)).isoformat(timespec='seconds')
    cur = conn.execute(
        '''UPDATE user_trade_state
           SET is_processing=1, processing_started_at=?
           WHERE credential_id=? AND (is_processing=0 OR processing_started_at < ? OR processing_started_at IS NULL)''',
        (datetime.now(timezone.utc).isoformat(timespec='seconds'), credential_id, stale_cutoff)
    )
    conn.commit()
    acquired = cur.rowcount > 0
    conn.close()
    return acquired


def release_lock(credential_id: int) -> None:
    conn = _conn()
    conn.execute(
        'UPDATE user_trade_state SET is_processing=0, processing_started_at=NULL WHERE credential_id=?',
        (credential_id,)
    )
    conn.commit()
    conn.close()


# ── Consecutive-failure tracking (retry/backoff policy support) ─────────

def record_failure(credential_id: int) -> int:
    """Increments and returns the new consecutive-failure count. Caller
    (user_trade_engine.py) compares against CONSECUTIVE_FAILURE_PAUSE_THRESHOLD
    to decide whether to pause the credential."""
    conn = _conn()
    conn.execute(
        'UPDATE user_trade_state SET consecutive_failures = consecutive_failures + 1 WHERE credential_id=?',
        (credential_id,)
    )
    conn.commit()
    row = conn.execute(
        'SELECT consecutive_failures FROM user_trade_state WHERE credential_id=?', (credential_id,)
    ).fetchone()
    conn.close()
    return row['consecutive_failures'] if row else 0


def reset_failures(credential_id: int) -> None:
    conn = _conn()
    conn.execute('UPDATE user_trade_state SET consecutive_failures=0 WHERE credential_id=?', (credential_id,))
    conn.commit()
    conn.close()


# ── Audit log ─────────────────────────────────────────────────────────────

def record_execution_audit(credential_id: int | None, user_id: int | None, broker: str | None,
                            action: str, detail: str = '', cycle_key: str = '') -> None:
    conn = _conn()
    conn.execute(
        '''INSERT INTO execution_audit_log (credential_id, user_id, broker, cycle_key, action, detail)
           VALUES (?, ?, ?, ?, ?, ?)''',
        (credential_id, user_id, broker, cycle_key, action, detail)
    )
    conn.commit()
    conn.close()


def list_execution_audit(credential_id: int, since: str | None = None, limit: int = 1000) -> list[dict]:
    """Every execution_audit_log row for this credential, most recent
    first, optionally scoped to created_at >= since ('YYYY-MM-DDTHH:MM:SS'
    UTC) — read-only reporting helper, same connection-open/query/close
    shape as list_user_trades below. Added for
    crypto_mm_weex_live/src/live_credential_report.py's weekly summary;
    does not change how audit rows are written."""
    conn = _conn()
    query = 'SELECT * FROM execution_audit_log WHERE credential_id=?'
    params: list = [credential_id]
    if since is not None:
        query += ' AND created_at >= ?'
        params.append(since)
    query += ' ORDER BY created_at DESC, id DESC LIMIT ?'
    params.append(limit)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Ledger ────────────────────────────────────────────────────────────────

LEDGER_COLUMNS = [
    "event_id", "user_id", "credential_id", "timestamp_utc", "broker", "symbol",
    "event_type", "side", "order_id", "client_order_id",
    "entry_price", "exit_price", "quantity", "notional_usdt",
    "gross_pct", "fee_pct", "fee_usdt", "fee_rate_source",
    "slippage_pct", "net_pct", "hold_hours", "dry_run", "notes",
]


def list_user_trades(user_id: int, limit: int = 500, since: str | None = None,
                      until: str | None = None) -> list[dict]:
    """Every ledger row for this user, most recent first — the per-user
    equivalent of crypto_mm_weex_live's real_trades.csv, scoped with the
    same WHERE user_id=? discipline as every other per-user query in this
    module/broker_credentials.py (no cross-user IDOR surface: callers pass
    the SESSION's user_id, never a client-supplied one).

    since/until optionally scope to a [since, until) timestamp_utc range —
    same string-compare convention as get_user_realized_pnl below (pass in
    the same 'YYYY-MM-DDTHH:MM:SSZ' shape). Added for the PDF report
    (app.report_pdf), which needs a specific period's rows rather than
    "most recent N"; every existing caller omits both and is unaffected."""
    conn = _conn()
    query = 'SELECT * FROM user_real_trades WHERE user_id=?'
    params: list = [user_id]
    if since is not None:
        query += ' AND timestamp_utc >= ?'
        params.append(since)
    if until is not None:
        query += ' AND timestamp_utc < ?'
        params.append(until)
    query += ' ORDER BY timestamp_utc DESC, id DESC LIMIT ?'
    params.append(limit)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_user_performance_summary(user_id: int, since: str | None = None,
                                  until: str | None = None) -> dict:
    """Realized-P&L summary from this user's own closed round trips only
    (event_type COMPLETE_RT / FORCED_CLOSE_BID / FORCED_CLOSE_ASK — the
    only rows with a net_pct, i.e. an actual settled trade; FILL_BID/
    FILL_ASK rows are one-sided leg fills, not closed trades). Dollar P&L
    is net_pct applied to that trade's OWN notional_usdt (dollar-weighted,
    not a naive average of percentages — same methodology fix as
    app.performance_data's pooled headline stat, see that module's
    'Fix inflated pooled headline stat' commit).

    since/until optionally scope to a [since, until) timestamp_utc range,
    same convention as get_user_realized_pnl/list_user_trades — added for
    the PDF report (app.report_pdf); existing callers omit both and get
    the unscoped all-time summary exactly as before."""
    conn = _conn()
    query = 'SELECT net_pct, notional_usdt FROM user_real_trades WHERE user_id=? AND net_pct IS NOT NULL'
    params: list = [user_id]
    if since is not None:
        query += ' AND timestamp_utc >= ?'
        params.append(since)
    if until is not None:
        query += ' AND timestamp_utc < ?'
        params.append(until)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    closed = [dict(r) for r in rows]
    total_pnl_usd = sum((r['net_pct'] or 0) / 100 * (r['notional_usdt'] or 0) for r in closed)
    wins = sum(1 for r in closed if (r['net_pct'] or 0) > 0)
    losses = sum(1 for r in closed if (r['net_pct'] or 0) <= 0)
    num_trades = len(closed)
    return {
        'total_pnl_usd': round(total_pnl_usd, 2),
        'num_trades': num_trades,
        'wins': wins,
        'losses': losses,
        'win_rate': round(wins / num_trades * 100, 1) if num_trades else None,
    }


def get_user_equity_curve(user_id: int, since: str | None = None,
                           until: str | None = None) -> list[dict]:
    """Cumulative dollar-P&L series for this user's closed real trades, in
    chronological order — the per-user equivalent of app.performance_data's
    pooled equity curve, same dollar-weighted methodology (each point is
    net_pct applied to THAT trade's own notional_usdt, running total; see
    get_user_performance_summary's docstring and performance_data.py's
    'Pooled equity curve' comment). Returns
    [{'timestamp_utc': ..., 'cumulative_pnl_usd': ...}, ...], oldest first.
    Built for app.report_pdf's equity-curve chart; not used by the
    dashboard (which only needs the single total_pnl_usd figure)."""
    conn = _conn()
    query = 'SELECT timestamp_utc, net_pct, notional_usdt FROM user_real_trades WHERE user_id=? AND net_pct IS NOT NULL'
    params: list = [user_id]
    if since is not None:
        query += ' AND timestamp_utc >= ?'
        params.append(since)
    if until is not None:
        query += ' AND timestamp_utc < ?'
        params.append(until)
    query += ' ORDER BY timestamp_utc ASC, id ASC'
    rows = conn.execute(query, params).fetchall()
    conn.close()
    running = 0.0
    curve = []
    for r in rows:
        running = round(running + (r['net_pct'] or 0) / 100 * (r['notional_usdt'] or 0), 4)
        curve.append({'timestamp_utc': r['timestamp_utc'], 'cumulative_pnl_usd': running})
    return curve


def get_user_realized_pnl(user_id: int, since: str | None = None, until: str | None = None) -> float:
    """Dollar-weighted realized P&L for this user's closed real trades
    (net_pct applied to each trade's own notional_usdt — same methodology
    as get_user_performance_summary's total_pnl_usd), optionally scoped to
    a [since, until) timestamp_utc range for period-based billing. Bounds
    are compared as strings, so pass them in the same 'YYYY-MM-DDTHH:MM:SSZ'
    shape produced by live_trade.py's now_utc()."""
    conn = _conn()
    query = 'SELECT net_pct, notional_usdt FROM user_real_trades WHERE user_id=? AND net_pct IS NOT NULL'
    params: list = [user_id]
    if since is not None:
        query += ' AND timestamp_utc >= ?'
        params.append(since)
    if until is not None:
        query += ' AND timestamp_utc < ?'
        params.append(until)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return round(sum((r['net_pct'] or 0) / 100 * (r['notional_usdt'] or 0) for r in rows), 2)


def append_trade_ledger(row: dict) -> None:
    """`row` must include user_id and credential_id plus whatever subset
    of LEDGER_COLUMNS applies to this event_type (missing keys stored as
    NULL) — same permissive shape as live_trade.py's append_ledger_row.
    event_id has a UNIQUE constraint: a retried write with the same
    event_id (shouldn't happen since make_eid() is called once per real
    event, but cheap insurance) is ignored rather than duplicated."""
    conn = _conn()
    cols = [c for c in LEDGER_COLUMNS if c in row]
    placeholders = ', '.join(['?'] * len(cols))
    conn.execute(
        f'INSERT OR IGNORE INTO user_real_trades ({", ".join(cols)}) VALUES ({placeholders})',
        [row[c] for c in cols]
    )
    conn.commit()
    conn.close()


# ── Kill switch ───────────────────────────────────────────────────────────

def is_halted(scope: str) -> tuple[bool, str]:
    conn = _conn()
    row = conn.execute('SELECT halted, reason FROM execution_kill_switch WHERE scope=?', (scope,)).fetchone()
    conn.close()
    if not row:
        return False, ''
    return bool(row['halted']), row['reason'] or ''


def is_execution_halted(credential_id: int) -> tuple[bool, str]:
    """Checked at the very start of a credential's cycle, before any
    decryption happens — global kill switch takes priority over the
    per-credential one for the returned reason (both are checked; either
    being set halts execution)."""
    halted, reason = is_halted('global')
    if halted:
        return True, f'global kill switch: {reason}' if reason else 'global kill switch'
    halted, reason = is_halted(f'credential:{credential_id}')
    if halted:
        return True, f'credential kill switch: {reason}' if reason else 'credential kill switch'
    return False, ''


def _affected_user_ids(scope: str) -> list[int]:
    """user_id(s) whose real trading is affected by a kill-switch flip at
    this scope — queried directly against user_broker_credentials (same
    DB file, same as broker_credentials.py's own tables) rather than
    importing app.broker_credentials, mirroring that module's own lazy-
    import discipline for avoiding a hard import cycle risk (see its
    has_open_execution_position)."""
    conn = _conn()
    if scope == 'global':
        rows = conn.execute(
            "SELECT DISTINCT user_id FROM user_broker_credentials WHERE status='active'"
        ).fetchall()
    else:
        cred_id = scope.split(':', 1)[1] if scope.startswith('credential:') else None
        if not cred_id or not cred_id.isdigit():
            conn.close()
            return []
        rows = conn.execute(
            'SELECT user_id FROM user_broker_credentials WHERE id=?', (int(cred_id),)
        ).fetchall()
    conn.close()
    return [r['user_id'] for r in rows]


def _notify_kill_switch_fired(scope: str, reason: str) -> None:
    try:
        from app.notifications import push_bilingual
        for uid in _affected_user_ids(scope):
            push_bilingual(
                uid,
                en={'title': 'Live trading paused',
                    'body': f'An operator has halted your live trading.{f" Reason: {reason}" if reason else ""}'},
                de={'title': 'Live-Handel pausiert',
                    'body': f'Ein Betreiber hat Ihren Live-Handel angehalten.{f" Grund: {reason}" if reason else ""}'},
                type_='warning',
                link='/broker-keys',
            )
    except Exception:
        pass


def set_kill_switch(scope: str, halted: bool, reason: str = '', set_by: str = 'operator') -> None:
    """scope: 'global' or f'credential:{credential_id}'. No auth check
    here by design — this module has no concept of an operator session;
    whatever calls this (an admin CLI/route) is responsible for making
    sure only an operator can reach it. Settable/checkable without a code
    deploy, per the requirement this exists for."""
    was_halted, _ = is_halted(scope)
    conn = _conn()
    conn.execute(
        '''INSERT INTO execution_kill_switch (scope, halted, reason, set_at, set_by)
           VALUES (?, ?, ?, ?, ?)
           ON CONFLICT(scope) DO UPDATE SET halted=excluded.halted, reason=excluded.reason,
                                             set_at=excluded.set_at, set_by=excluded.set_by''',
        (scope, int(halted), reason, datetime.now(timezone.utc).isoformat(timespec='seconds'), set_by)
    )
    conn.commit()
    conn.close()
    if halted and not was_halted:
        _notify_kill_switch_fired(scope, reason)


def list_kill_switches() -> list[dict]:
    conn = _conn()
    rows = conn.execute('SELECT * FROM execution_kill_switch ORDER BY scope').fetchall()
    conn.close()
    return [dict(r) for r in rows]
