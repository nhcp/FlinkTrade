"""
SQLite-backed state store for strategy_lab.
WAL mode + explicit BEGIN/COMMIT prevents write-race corruption.
"""

import json
import os
import sqlite3
import threading
from pathlib import Path

_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_LAB_DIR  = os.path.join(_BASE_DIR, 'data', 'strategy_lab')
DB_PATH   = os.path.join(_LAB_DIR, 'state.db')
JSON_PATH = os.path.join(_LAB_DIR, 'state.json')

_LOCAL = threading.local()


def _conn() -> sqlite3.Connection:
    """Per-thread connection in autocommit mode (isolation_level=None).
    We manage transactions explicitly with BEGIN/COMMIT so there is no
    ambiguity about when Python flushes DML to disk."""
    if not getattr(_LOCAL, 'conn', None):
        Path(_LAB_DIR).mkdir(parents=True, exist_ok=True)
        c = sqlite3.connect(
            DB_PATH, check_same_thread=False, timeout=30,
            isolation_level=None,   # autocommit — we issue BEGIN ourselves
        )
        c.execute('PRAGMA journal_mode=WAL')
        c.execute('PRAGMA synchronous=NORMAL')
        c.row_factory = sqlite3.Row
        _LOCAL.conn = c
    return _LOCAL.conn


def init_db():
    """Create tables if they don't exist. Safe to call multiple times."""
    c = _conn()
    # executescript always auto-commits its DDL; no UNIQUE on trades —
    # we use _db_id sentinel for dedup instead.
    c.executescript('''
        CREATE TABLE IF NOT EXISTS meta (
            key   TEXT PRIMARY KEY,
            value TEXT
        );

        CREATE TABLE IF NOT EXISTS strategy_state (
            strategy_id  INTEGER PRIMARY KEY,
            balance      REAL,
            is_active    INTEGER,
            pause_reason TEXT,
            peak_balance REAL,
            data         TEXT
        );

        CREATE TABLE IF NOT EXISTS trades (
            id                    INTEGER PRIMARY KEY AUTOINCREMENT,
            strategy_id           INTEGER NOT NULL,
            symbol                TEXT,
            side                  TEXT,
            entry_price           REAL,
            exit_price            REAL,
            quantity              REAL,
            stop_loss             REAL,
            take_profit           REAL,
            entry_time            TEXT,
            exit_time             TEXT,
            gross_pnl             REAL,
            fee_cost              REAL,
            slip_cost             REAL,
            spread_cost           REAL,
            funding_cost          REAL,
            total_cost            REAL,
            pnl                   REAL,
            exit_reason           TEXT,
            atr_at_entry          REAL,
            regime                TEXT,
            maker_entry           INTEGER,
            sl_multiplier         REAL,
            tp_multiplier         REAL,
            funding_rate_at_entry REAL,
            funding_received_usd  REAL,
            data                  TEXT
        );

        CREATE TABLE IF NOT EXISTS open_positions (
            strategy_id             INTEGER NOT NULL,
            symbol                  TEXT    NOT NULL,
            side                    TEXT,
            entry_price             REAL,
            quantity                REAL,
            stop_loss               REAL,
            take_profit             REAL,
            entry_time              TEXT,
            trailing_stop_activated INTEGER DEFAULT 0,
            trailing_stop_price     REAL,
            data                    TEXT,
            PRIMARY KEY (strategy_id, symbol)
        );

        CREATE INDEX IF NOT EXISTS idx_trades_sid ON trades(strategy_id);
    ''')


# ── Field sets ─────────────────────────────────────────────────────────────────

_STRAT_KNOWN = {
    'id', 'balance', 'is_active', 'pause_reason', 'peak_balance', 'positions', 'trades',
}

_POS_KNOWN = {
    'side', 'entry_price', 'quantity', 'stop_loss', 'take_profit',
    'entry_time', 'trailing_stop_activated', 'trailing_stop_price',
}

_TRADE_KNOWN = {
    '_db_id', 'symbol', 'side', 'entry_price', 'exit_price', 'quantity',
    'stop_loss', 'take_profit', 'entry_time', 'exit_time', 'gross_pnl',
    'fee_cost', 'slip_cost', 'spread_cost', 'funding_cost', 'total_cost',
    'pnl', 'exit_reason', 'atr_at_entry', 'regime', 'maker_entry',
    'sl_multiplier', 'tp_multiplier', 'funding_rate_at_entry', 'funding_received_usd',
}


# ── Public API ─────────────────────────────────────────────────────────────────

def load_state() -> dict:
    """Return dict matching old state.json structure, loaded from SQLite."""
    init_db()
    _maybe_migrate_json()

    c    = _conn()
    state: dict = {}

    for row in c.execute('SELECT key, value FROM meta'):
        try:
            state[row['key']] = json.loads(row['value'])
        except Exception:
            state[row['key']] = row['value']

    for row in c.execute('SELECT * FROM strategy_state'):
        sid   = str(row['strategy_id'])
        extra = json.loads(row['data'] or '{}')
        state[sid] = {
            'id':           row['strategy_id'],
            'balance':      row['balance'],
            'is_active':    bool(row['is_active']),
            'pause_reason': row['pause_reason'],
            'peak_balance': row['peak_balance'],
            'positions':    {},
            'trades':       [],
            **extra,
        }

    for row in c.execute('SELECT * FROM open_positions'):
        sid = str(row['strategy_id'])
        if sid not in state:
            continue
        extra = json.loads(row['data'] or '{}')
        state[sid]['positions'][row['symbol']] = {
            'side':                    row['side'],
            'entry_price':             row['entry_price'],
            'quantity':                row['quantity'],
            'stop_loss':               row['stop_loss'],
            'take_profit':             row['take_profit'],
            'entry_time':              row['entry_time'],
            'trailing_stop_activated': bool(row['trailing_stop_activated']),
            'trailing_stop_price':     row['trailing_stop_price'],
            **extra,
        }

    for row in c.execute('SELECT * FROM trades ORDER BY id'):
        sid = str(row['strategy_id'])
        if sid not in state:
            continue
        extra = json.loads(row['data'] or '{}')
        state[sid]['trades'].append({
            '_db_id':                row['id'],
            'symbol':                row['symbol'],
            'side':                  row['side'],
            'entry_price':           row['entry_price'],
            'exit_price':            row['exit_price'],
            'quantity':              row['quantity'],
            'stop_loss':             row['stop_loss'],
            'take_profit':           row['take_profit'],
            'entry_time':            row['entry_time'],
            'exit_time':             row['exit_time'],
            'gross_pnl':             row['gross_pnl'],
            'fee_cost':              row['fee_cost'],
            'slip_cost':             row['slip_cost'],
            'spread_cost':           row['spread_cost'],
            'funding_cost':          row['funding_cost'],
            'total_cost':            row['total_cost'],
            'pnl':                   row['pnl'],
            'exit_reason':           row['exit_reason'],
            'atr_at_entry':          row['atr_at_entry'],
            'regime':                row['regime'],
            'maker_entry':           bool(row['maker_entry']) if row['maker_entry'] is not None else None,
            'sl_multiplier':         row['sl_multiplier'],
            'tp_multiplier':         row['tp_multiplier'],
            'funding_rate_at_entry': row['funding_rate_at_entry'],
            'funding_received_usd':  row['funding_received_usd'],
            **extra,
        })

    return state


def save_state(state: dict):
    """Persist state dict to SQLite. Explicit BEGIN/COMMIT — no implicit magic."""
    c = _conn()
    c.execute('BEGIN')
    try:
        for key, val in state.items():
            if not key.isdigit():
                c.execute(
                    'INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)',
                    (key, json.dumps(val, default=str)),
                )

        for sid_str, s in state.items():
            if not sid_str.isdigit():
                continue
            sid    = int(sid_str)
            data_j = json.dumps(
                {k: v for k, v in s.items() if k not in _STRAT_KNOWN}, default=str
            )
            c.execute(
                'INSERT OR REPLACE INTO strategy_state'
                ' (strategy_id, balance, is_active, pause_reason, peak_balance, data)'
                ' VALUES (?, ?, ?, ?, ?, ?)',
                (sid, s.get('balance'), 1 if s.get('is_active') else 0,
                 s.get('pause_reason'), s.get('peak_balance'), data_j),
            )

            c.execute('DELETE FROM open_positions WHERE strategy_id=?', (sid,))
            for symbol, pos in s.get('positions', {}).items():
                pos_j = json.dumps(
                    {k: v for k, v in pos.items() if k not in _POS_KNOWN}, default=str
                )
                c.execute(
                    'INSERT OR REPLACE INTO open_positions'
                    ' (strategy_id, symbol, side, entry_price, quantity,'
                    '  stop_loss, take_profit, entry_time,'
                    '  trailing_stop_activated, trailing_stop_price, data)'
                    ' VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                    (sid, symbol,
                     pos.get('side'), pos.get('entry_price'), pos.get('quantity'),
                     pos.get('stop_loss'), pos.get('take_profit'), pos.get('entry_time'),
                     1 if pos.get('trailing_stop_activated') else 0,
                     pos.get('trailing_stop_price'), pos_j),
                )

            # INSERT only new trades (no _db_id = not yet persisted this session)
            for t in s.get('trades', []):
                if '_db_id' in t:
                    continue
                trade_j = json.dumps(
                    {k: v for k, v in t.items() if k not in _TRADE_KNOWN}, default=str
                )
                c.execute(_TRADE_INSERT_SQL, _trade_params(sid, t, trade_j))
                t['_db_id'] = c.lastrowid

        c.execute('COMMIT')
    except Exception:
        try:
            c.execute('ROLLBACK')
        except Exception:
            pass
        raise


# ── Migration ──────────────────────────────────────────────────────────────────

def _maybe_migrate_json():
    """One-time import of state.json → SQLite. Uses a meta flag to track completion."""
    migrated = JSON_PATH + '.migrated'

    # Skip if migration marker exists or source file is gone
    if os.path.exists(migrated) or not os.path.exists(JSON_PATH):
        return

    c = _conn()

    # If _db_migrated flag is set, migration already completed
    row = c.execute("SELECT value FROM meta WHERE key='_db_migrated'").fetchone()
    if row:
        try:
            os.rename(JSON_PATH, migrated)
        except Exception:
            pass
        return

    print('[StateDB] Starting migration: state.json → state.db')
    try:
        with open(JSON_PATH) as f:
            old = json.load(f)

        expected = sum(
            len(old.get(str(i), {}).get('trades', []))
            for i in range(1, 59)
        )
        print(f'[StateDB] state.json contains {expected} trades across strategies')

        n_s, n_t = _bulk_import(c, old)

        # Verify the counts match what was in the JSON
        db_s = c.execute('SELECT COUNT(*) FROM strategy_state').fetchone()[0]
        db_t = c.execute('SELECT COUNT(*) FROM trades').fetchone()[0]
        print(f'[StateDB] DB after migration: {db_s} strategies, {db_t} trades')

        if db_t != expected:
            raise RuntimeError(
                f'Trade count mismatch: expected {expected}, got {db_t} in DB'
            )

        # Mark migration complete
        c.execute(
            "INSERT OR REPLACE INTO meta (key, value) VALUES ('_db_migrated', '1')"
        )
        c.execute('COMMIT')

        os.rename(JSON_PATH, migrated)
        print(f'[StateDB] Migration complete. state.json → state.json.migrated')

    except Exception as e:
        print(f'[StateDB] Migration failed: {e}')
        import traceback
        traceback.print_exc()


def _bulk_import(c, state: dict):
    """Insert all strategies + trades from a state dict. No _db_id check.
    Called only from migration — trades list from JSON never has _db_id."""
    c.execute('BEGIN')
    try:
        n_s = 0
        n_t = 0

        for key, val in state.items():
            if not key.isdigit():
                c.execute(
                    'INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)',
                    (key, json.dumps(val, default=str)),
                )

        for sid_str, s in state.items():
            if not sid_str.isdigit():
                continue
            sid    = int(sid_str)
            data_j = json.dumps(
                {k: v for k, v in s.items() if k not in _STRAT_KNOWN}, default=str
            )
            c.execute(
                'INSERT OR REPLACE INTO strategy_state'
                ' (strategy_id, balance, is_active, pause_reason, peak_balance, data)'
                ' VALUES (?, ?, ?, ?, ?, ?)',
                (sid, s.get('balance'), 1 if s.get('is_active') else 0,
                 s.get('pause_reason'), s.get('peak_balance'), data_j),
            )
            n_s += 1

            c.execute('DELETE FROM open_positions WHERE strategy_id=?', (sid,))
            for symbol, pos in s.get('positions', {}).items():
                pos_j = json.dumps(
                    {k: v for k, v in pos.items() if k not in _POS_KNOWN}, default=str
                )
                c.execute(
                    'INSERT OR REPLACE INTO open_positions'
                    ' (strategy_id, symbol, side, entry_price, quantity,'
                    '  stop_loss, take_profit, entry_time,'
                    '  trailing_stop_activated, trailing_stop_price, data)'
                    ' VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                    (sid, symbol,
                     pos.get('side'), pos.get('entry_price'), pos.get('quantity'),
                     pos.get('stop_loss'), pos.get('take_profit'), pos.get('entry_time'),
                     1 if pos.get('trailing_stop_activated') else 0,
                     pos.get('trailing_stop_price'), pos_j),
                )

            trades = s.get('trades', [])
            for t in trades:
                trade_j = json.dumps(
                    {k: v for k, v in t.items() if k not in _TRADE_KNOWN}, default=str
                )
                c.execute(_TRADE_INSERT_SQL, _trade_params(sid, t, trade_j))
                n_t += 1

            if trades:
                print(f'[StateDB]   S{sid}: {len(trades)} trades inserted')

        c.execute('COMMIT')
        print(f'[StateDB] Bulk import committed: {n_s} strategies, {n_t} trades')
        return n_s, n_t

    except Exception:
        try:
            c.execute('ROLLBACK')
        except Exception:
            pass
        raise


# ── Shared SQL helpers ─────────────────────────────────────────────────────────

_TRADE_INSERT_SQL = (
    'INSERT INTO trades'
    ' (strategy_id, symbol, side, entry_price, exit_price, quantity,'
    '  stop_loss, take_profit, entry_time, exit_time, gross_pnl,'
    '  fee_cost, slip_cost, spread_cost, funding_cost, total_cost,'
    '  pnl, exit_reason, atr_at_entry, regime, maker_entry,'
    '  sl_multiplier, tp_multiplier, funding_rate_at_entry,'
    '  funding_received_usd, data)'
    ' VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)'
)


def _trade_params(sid: int, t: dict, trade_j: str) -> tuple:
    return (
        sid, t.get('symbol'), t.get('side'),
        t.get('entry_price'), t.get('exit_price'), t.get('quantity'),
        t.get('stop_loss'), t.get('take_profit'),
        t.get('entry_time'), t.get('exit_time'),
        t.get('gross_pnl'), t.get('fee_cost'), t.get('slip_cost'),
        t.get('spread_cost'), t.get('funding_cost'), t.get('total_cost'),
        t.get('pnl'), t.get('exit_reason'), t.get('atr_at_entry'),
        t.get('regime'), 1 if t.get('maker_entry') else 0,
        t.get('sl_multiplier'), t.get('tp_multiplier'),
        t.get('funding_rate_at_entry'), t.get('funding_received_usd'),
        trade_j,
    )
