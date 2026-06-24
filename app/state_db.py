"""
SQLite-backed state store for strategy_lab.
WAL mode prevents write-race corruption that destroyed state.json three times.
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
    """Per-thread connection. Default isolation_level so c.commit() / c.rollback()
    work correctly across all Python 3.x versions."""
    if not getattr(_LOCAL, 'conn', None):
        Path(_LAB_DIR).mkdir(parents=True, exist_ok=True)
        c = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=30)
        c.execute('PRAGMA journal_mode=WAL')
        c.execute('PRAGMA synchronous=NORMAL')
        c.row_factory = sqlite3.Row
        _LOCAL.conn = c
    return _LOCAL.conn


def init_db():
    """Create tables if they don't exist. executescript() auto-commits its DDL."""
    c = _conn()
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

        -- Guards against duplicate close-writes from two racing bot.py instances
        -- (incident June 23-24 2026, S2/S3/S5). entry_time is microsecond-precision
        -- isoformat(), so a genuine second buy/close colliding on all four columns
        -- is not realistically possible.
        CREATE UNIQUE INDEX IF NOT EXISTS idx_trades_unique_close
            ON trades(strategy_id, symbol, entry_time, entry_price, quantity);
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

_TRADE_INSERT_SQL = (
    'INSERT INTO trades'
    ' (strategy_id, symbol, side, entry_price, exit_price, quantity,'
    '  stop_loss, take_profit, entry_time, exit_time, gross_pnl,'
    '  fee_cost, slip_cost, spread_cost, funding_cost, total_cost,'
    '  pnl, exit_reason, atr_at_entry, regime, maker_entry,'
    '  sl_multiplier, tp_multiplier, funding_rate_at_entry,'
    '  funding_received_usd, data)'
    ' VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)'
)


def _trade_params(sid: int, t: dict, extra_j: str) -> tuple:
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
        extra_j,
    )


# ── Public API ─────────────────────────────────────────────────────────────────

def load_state() -> dict:
    """Return dict matching old state.json structure, loaded from SQLite."""
    init_db()
    _maybe_migrate_json()

    c     = _conn()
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
        # extra comes first — explicit DB column values always win
        state[sid]['trades'].append({
            **extra,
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
        })

    return state


def save_state(state: dict):
    """Persist state dict. c.commit() / c.rollback() are reliable across Python versions."""
    c = _conn()
    try:
        for key, val in state.items():
            if not key.isdigit():
                c.execute(
                    'INSERT OR REPLACE INTO meta (key, value) VALUES (?,?)',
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
                ' VALUES (?,?,?,?,?,?)',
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
                    ' VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                    (sid, symbol,
                     pos.get('side'), pos.get('entry_price'), pos.get('quantity'),
                     pos.get('stop_loss'), pos.get('take_profit'), pos.get('entry_time'),
                     1 if pos.get('trailing_stop_activated') else 0,
                     pos.get('trailing_stop_price'), pos_j),
                )

            for t in s.get('trades', []):
                if '_db_id' in t:
                    # Persist cost backfill for pre-June-14 trades: only runs once
                    # (the WHERE gross_pnl IS NULL guard prevents double-writes)
                    if t.get('gross_pnl') is not None:
                        c.execute(
                            '''UPDATE trades SET gross_pnl=?, fee_cost=?, slip_cost=?,
                               spread_cost=?, funding_cost=?, total_cost=?,
                               exit_reason=?, funding_received_usd=?
                               WHERE id=? AND gross_pnl IS NULL''',
                            (t.get('gross_pnl'), t.get('fee_cost'), t.get('slip_cost'),
                             t.get('spread_cost'), t.get('funding_cost'), t.get('total_cost'),
                             t.get('exit_reason'), t.get('funding_received_usd'),
                             t['_db_id'])
                        )
                    continue
                extra_j = json.dumps(
                    {k: v for k, v in t.items() if k not in _TRADE_KNOWN}, default=str
                )
                try:
                    cur = c.execute(_TRADE_INSERT_SQL, _trade_params(sid, t, extra_j))
                    t['_db_id'] = cur.lastrowid
                except sqlite3.IntegrityError:
                    # idx_trades_unique_close rejected this — another writer already
                    # persisted the same close. Adopt its row id instead of retrying
                    # the insert every tick.
                    existing = c.execute(
                        'SELECT id FROM trades WHERE strategy_id=? AND symbol=? AND '
                        'entry_time=? AND entry_price=? AND quantity=?',
                        (sid, t.get('symbol'), t.get('entry_time'),
                         t.get('entry_price'), t.get('quantity')),
                    ).fetchone()
                    if existing:
                        t['_db_id'] = existing['id']
                    print(f'[StateDB] Duplicate close rejected for S{sid} '
                          f'(entry_time={t.get("entry_time")}) — adopted existing row')

        c.commit()
    except Exception:
        c.rollback()
        raise


# ── Migration ──────────────────────────────────────────────────────────────────

def _maybe_migrate_json():
    """One-time import: state.json → SQLite. Idempotent — safe to call every tick."""
    migrated = JSON_PATH + '.migrated'

    # Already done if marker file exists OR source is gone
    if os.path.exists(migrated) or not os.path.exists(JSON_PATH):
        return

    c = _conn()

    # _db_migrated in meta means a previous run succeeded
    if c.execute("SELECT 1 FROM meta WHERE key='_db_migrated'").fetchone():
        try:
            os.rename(JSON_PATH, migrated)
        except Exception:
            pass
        return

    print('[StateDB] Starting migration: state.json → state.db', flush=True)
    try:
        with open(JSON_PATH) as f:
            old = json.load(f)

        expected = sum(
            len(old.get(str(i), {}).get('trades', []))
            for i in range(1, 59)
        )
        print(f'[StateDB] state.json has {expected} trades to import', flush=True)

        _bulk_import(c, old, expected)

        # Verify
        db_t = c.execute('SELECT COUNT(*) FROM trades').fetchone()[0]
        db_s = c.execute('SELECT COUNT(*) FROM strategy_state').fetchone()[0]
        print(f'[StateDB] Verified in DB: {db_s} strategies, {db_t} trades', flush=True)

        if db_t < expected:
            raise RuntimeError(f'Trade count mismatch: expected {expected}, got {db_t}')

        os.rename(JSON_PATH, migrated)
        print('[StateDB] state.json → state.json.migrated', flush=True)
        print('[StateDB] Migration complete', flush=True)

    except Exception as e:
        import traceback
        print(f'[StateDB] Migration FAILED: {e}', flush=True)
        traceback.print_exc()


def _bulk_import(c: sqlite3.Connection, state: dict, expected: int):
    """Bulk-insert all strategies + trades from a state dict in one transaction.
    Uses c.commit() / c.rollback() (Python methods, not SQL strings)."""
    n_s = 0
    n_t = 0

    try:
        for key, val in state.items():
            if not key.isdigit():
                c.execute(
                    'INSERT OR REPLACE INTO meta (key, value) VALUES (?,?)',
                    (key, json.dumps(val, default=str)),
                )

        # Mark migration done inside this transaction so it commits atomically
        c.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('_db_migrated','1')")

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
                ' VALUES (?,?,?,?,?,?)',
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
                    ' VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                    (sid, symbol,
                     pos.get('side'), pos.get('entry_price'), pos.get('quantity'),
                     pos.get('stop_loss'), pos.get('take_profit'), pos.get('entry_time'),
                     1 if pos.get('trailing_stop_activated') else 0,
                     pos.get('trailing_stop_price'), pos_j),
                )

            trades = s.get('trades', [])
            for t in trades:
                extra_j = json.dumps(
                    {k: v for k, v in t.items() if k not in _TRADE_KNOWN}, default=str
                )
                c.execute(_TRADE_INSERT_SQL, _trade_params(sid, t, extra_j))
                n_t += 1

            if trades:
                print(f'[StateDB]   S{sid}: {len(trades)} trades', flush=True)

        c.commit()
        print(f'[StateDB] Committed: {n_s} strategies, {n_t}/{expected} trades', flush=True)

    except Exception:
        c.rollback()
        raise
