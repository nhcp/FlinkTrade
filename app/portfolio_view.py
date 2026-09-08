# ─────────────────────────────────────────────────────────────────────────────
#  portfolio_view.py  —  Phase 3 client portfolio dashboard (/live-portfolio)
#
#  Read-only aggregation layer. Owns nothing that Phase 1
#  (app.broker_credentials) or Phase 2 (app.live_execution) already own —
#  this module only:
#    - rate-limits + caches the LIVE broker balance/price calls the
#      dashboard triggers on every page load (a real network call, unlike
#      everything else the dashboard shows, which is a local DB read), and
#    - assembles the per-connection + summary view models the page/API
#      need out of list_connections()/get_state()/list_user_trades() calls
#      that already exist.
#
#  Every function here takes user_id from the caller (routes.py passes
#  current_user_id() — the SESSION's user, never a client-supplied value)
#  and every DB query is scoped WHERE user_id=? — same IDOR discipline as
#  broker_credentials.py/live_execution.py. There is no code path anywhere
#  in this module that looks up a credential by id alone.
#
#  Table (data/users.db):
#    portfolio_live_cache
#      One row per credential_id — the last live (or attempted) broker
#      call's result, used purely to answer "is a fresh call needed yet"
#      and to serve a cached result instantly when not. Deliberately a
#      SEPARATE table from user_trade_state (app.live_execution): that
#      table is the EXECUTION ENGINE's authoritative state (idempotency
#      key, processing lock, consecutive-failure count) — a dashboard page
#      load must never write into it, or a page reload could race the
#      engine's own cycle bookkeeping. This cache is purely a dashboard
#      concern and the execution engine never reads it.
#        credential_id   INTEGER PRIMARY KEY
#        user_id         INTEGER NOT NULL
#        fetched_at      TEXT
#        ok              INTEGER
#        balances_json   TEXT
#        price           REAL
#        error           TEXT
#        status_at_fetch TEXT
# ─────────────────────────────────────────────────────────────────────────────

import json
import os
import sqlite3
from datetime import datetime, timezone

import app.broker_credentials as bc
import app.live_execution as ex
from app.brokers import get_account_balance, get_symbol_price, BrokerNotSupported

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, 'data', 'users.db')

# Minimum time between LIVE broker calls for the same credential, no matter
# how many times the dashboard is reloaded in that window — protects the
# broker's own per-account rate limits (see
# ~/research/crypto_mm_weex_live/src/user_trade_engine.py's RateLimiter
# docstring for WEEX's documented ceilings) from a user mashing refresh.
# Within this window a reload gets the cached result plus its age, never a
# blocked request or an error.
MIN_FETCH_INTERVAL_SECONDS = 8

# Statuses where the API key is already known to be broker-side unusable —
# attempting a live call would just fail, and would burn
# broker_credentials.py's own 5/hour verification-attempt budget (shared
# with the connect/reconnect wizard) for no benefit. insufficient_balance
# and paused_error are deliberately NOT in this set: the key itself is
# still believed valid in both cases, so a live balance read is exactly
# what a user watching for funds to arrive / an error to clear needs.
_NO_FETCH_STATUSES = {'needs_reconnection', 'revoked'}

_AUTH_ERROR_KEYWORDS = ('invalid api', 'signature', 'permission', 'ip address',
                         'unauthorized', 'api-key', 'invalid ip')


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.execute('PRAGMA journal_mode=WAL')
    conn.row_factory = sqlite3.Row
    return conn


def init_tables():
    conn = _conn()
    conn.execute('''CREATE TABLE IF NOT EXISTS portfolio_live_cache (
        credential_id   INTEGER PRIMARY KEY,
        user_id         INTEGER NOT NULL,
        fetched_at      TEXT NOT NULL,
        ok              INTEGER NOT NULL,
        balances_json   TEXT,
        price           REAL,
        error           TEXT,
        status_at_fetch TEXT
    )''')
    conn.commit()
    conn.close()


def _now():
    return datetime.now(timezone.utc)


def _cache_row(cred_id: int) -> dict | None:
    conn = _conn()
    row = conn.execute('SELECT * FROM portfolio_live_cache WHERE credential_id=?', (cred_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def _save_cache(cred_id: int, user_id: int, ok: bool, balances, price, error, status_at_fetch: str):
    conn = _conn()
    conn.execute(
        '''INSERT INTO portfolio_live_cache
             (credential_id, user_id, fetched_at, ok, balances_json, price, error, status_at_fetch)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(credential_id) DO UPDATE SET
             fetched_at=excluded.fetched_at, ok=excluded.ok, balances_json=excluded.balances_json,
             price=excluded.price, error=excluded.error, status_at_fetch=excluded.status_at_fetch''',
        (cred_id, user_id, _now().isoformat(timespec='seconds'), int(ok),
         json.dumps(balances) if balances is not None else None, price, error, status_at_fetch)
    )
    conn.commit()
    conn.close()


def _age_seconds(fetched_at_iso: str | None) -> int | None:
    if not fetched_at_iso:
        return None
    try:
        fetched = datetime.fromisoformat(fetched_at_iso)
        if fetched.tzinfo is None:
            fetched = fetched.replace(tzinfo=timezone.utc)
        return max(0, int((_now() - fetched).total_seconds()))
    except Exception:
        return None


def _fetch_price(broker: str, pair: str) -> float | None:
    """Public (unauthenticated) last-price lookup — no credential involved,
    so this is safe to call even for a needs_reconnection/revoked
    connection (an open position's current price/unrealized P&L is exchange
    -wide public data, independent of whether THIS key can still
    authenticate). Best-effort: returns None on any failure, never raises."""
    try:
        result = get_symbol_price(broker, pair)
        return result['price'] if result.get('ok') else None
    except Exception:
        return None


def _do_balance_fetch(cred_id: int, user_id: int, broker: str) -> dict:
    """The authenticated balance call for one connection — reuses
    app.brokers.get_account_balance, the exact same function
    broker_credentials.py's connect_or_reconnect()/reverify() call; not
    reimplemented here. Never raises — every branch returns a plain
    {'ok': ...} dict, matching app.brokers' own contract.

    Credential decrypt-use-discard discipline matches
    broker_credentials.decrypt_row_credentials()'s documented caller
    contract and user_trade_engine.py's _run_one_credential: the plaintext
    triple lives only inside this function's try/finally and is never
    passed anywhere else or held past this one call."""
    creds = bc.decrypt_row_credentials(cred_id, user_id)
    if not creds['ok']:
        return {'ok': False, 'error': creds['error'], 'balances': None}

    api_key, secret_key, passphrase = creds['api_key'], creds['secret_key'], creds['passphrase']
    del creds
    try:
        try:
            bal = get_account_balance(broker, api_key, secret_key, passphrase)
        except BrokerNotSupported:
            bal = {'ok': False, 'error': 'Unsupported broker'}
        except Exception as e:
            bal = {'ok': False, 'error': f'Unexpected error contacting {broker} ({type(e).__name__}). Please try again.'}
    finally:
        api_key = secret_key = passphrase = ''
        del api_key, secret_key, passphrase

    if not bal.get('ok'):
        error_msg = bal.get('error') or 'Balance check failed'
        # Same auth-vs-transient classification as broker_credentials.reverify()
        # — a live-fetch auth failure means the key itself is bad, so the
        # dashboard and /broker-keys must agree on that (never show a
        # live-looking balance card next to a connection /broker-keys still
        # calls "active").
        if any(kw in error_msg.lower() for kw in _AUTH_ERROR_KEYWORDS):
            bc.mark_needs_reconnection(cred_id, user_id, error_msg)
        return {'ok': False, 'error': error_msg, 'balances': None}

    return {'ok': True, 'error': None, 'balances': bal.get('balances') or {}}


def get_live_snapshot(cred_id: int, user_id: int, broker: str, pair: str, status: str,
                       force: bool = False) -> dict:
    """Rate-limited live-or-cached balance+price snapshot for ONE
    connection. Never raises, never blocks past a normal HTTP call, never
    silently relabels a cached (possibly stale) result as fresh.

    Balance and price are gated independently: balance requires a valid,
    authenticated credential (skipped entirely for a known-bad one — see
    _NO_FETCH_STATUSES), but price is public exchange data and is always
    attempted, even for a needs_reconnection/revoked connection, so an
    already-open position still gets a current price/unrealized P&L while
    its owner works through reconnecting the key. Both share the same
    MIN_FETCH_INTERVAL_SECONDS cache row/window, so a reload still never
    triggers more than one round of network calls per window regardless of
    which parts run.

    Return shape:
      is_live       — True iff this call actually hit the broker just now
      age_seconds   — how old the returned data is (0 when is_live)
      ok / error    — the balance-fetch outcome (or the cached one, if reused)
      balances/price — the data itself, or None on failure/skip
      skipped_reason — set (to the credential's status) when the BALANCE
                        call specifically was skipped because the key is
                        known-bad; distinct from ok=False (a balance call
                        that was ATTEMPTED and failed) so the UI can show a
                        different message ("reconnect this key") vs.
                        ("broker unreachable"). price may still be present
                        even when this is set.
    """
    cached = _cache_row(cred_id)
    age = _age_seconds(cached['fetched_at']) if cached else None
    within_window = cached is not None and not force and age is not None and age < MIN_FETCH_INTERVAL_SECONDS

    if within_window:
        price = cached['price']
        if status in _NO_FETCH_STATUSES:
            return {'is_live': False, 'age_seconds': age, 'ok': False, 'error': None,
                    'skipped_reason': status, 'balances': None, 'price': price}
        return {
            'is_live': False, 'age_seconds': age,
            'ok': bool(cached['ok']), 'error': cached['error'],
            'balances': json.loads(cached['balances_json']) if cached['balances_json'] else None,
            'price': price, 'skipped_reason': None,
        }

    price = _fetch_price(broker, pair)

    if status in _NO_FETCH_STATUSES:
        _save_cache(cred_id, user_id, False, None, price, None, status)
        return {'is_live': True, 'age_seconds': 0, 'ok': False, 'error': None,
                'skipped_reason': status, 'balances': None, 'price': price}

    bal = _do_balance_fetch(cred_id, user_id, broker)
    _save_cache(cred_id, user_id, bal['ok'], bal.get('balances'), price, bal.get('error'), status)
    return {
        'is_live': True, 'age_seconds': 0,
        'ok': bal['ok'], 'error': bal.get('error'),
        'balances': bal.get('balances'), 'price': price,
        'skipped_reason': None,
    }


def _position_view(state_json: dict | None, price: float | None) -> dict | None:
    """One open leg (bid=long or ask=short) rendered for the dashboard, or
    None if flat. Reads app.live_execution's own position-tracking state
    (the execution engine's positions, already maintained per Phase 2) —
    this function does not fetch or derive positions itself, only formats
    what is already there. Sign convention for unrealized P&L mirrors
    user_trade_engine.py's _maybe_forced_close (bid leg is long the base
    asset; ask leg is short it)."""
    if not state_json:
        return None
    positions = state_json.get('positions', {})
    for side in ('bid', 'ask'):
        pos = positions.get(side)
        if pos is None:
            continue
        entry = pos.get('fill_price')
        qty = pos.get('quantity')
        unrealized_pct = unrealized_usd = None
        if price and entry:
            if side == 'bid':
                unrealized_pct = (price - entry) / entry * 100
            else:
                unrealized_pct = (entry - price) / entry * 100
            unrealized_usd = unrealized_pct / 100 * entry * qty
        return {
            'direction': 'LONG' if side == 'bid' else 'SHORT',
            'entry_price': entry,
            'quantity': qty,
            'current_price': price,
            'unrealized_pct': round(unrealized_pct, 4) if unrealized_pct is not None else None,
            'unrealized_usd': round(unrealized_usd, 2) if unrealized_usd is not None else None,
            'opened_at': pos.get('fill_time_utc'),
        }
    return None


def _pending_order_view(state_json: dict | None) -> dict | None:
    """One resting/unfilled leg for the dashboard, or None if nothing is
    resting. Mirrors _position_view's shape and bid/ask-side convention,
    but reads state_json['open_orders'] instead of ['positions'] — the
    execution engine writes an open_orders entry the moment an order is
    placed, before any fill is confirmed (see user_trade_engine.py), so
    this can be non-None while _position_view for the same state_json is
    still None. Purely additive: does not change what _position_view
    reads or returns."""
    if not state_json:
        return None
    orders = state_json.get('open_orders', {})
    for side in ('bid', 'ask'):
        order = orders.get(side)
        if order is None:
            continue
        return {
            'side': 'BUY' if side == 'bid' else 'SELL',
            'price': order.get('price'),
            'quantity': order.get('quantity'),
            'placed_at': order.get('placed_utc'),
        }
    return None


def get_portfolio_overview(user_id: int, force: bool = False) -> list[dict]:
    """Every one of this user's connections, each with a live (or cached,
    rate-limited) balance/price snapshot and its current open position, if
    any. `user_id` must be the SESSION's user — bc.list_connections()
    already scopes everything to it, so there is no id a caller could pass
    to see another user's data even in principle."""
    connections = bc.list_connections(user_id)
    out = []
    for c in connections:
        snap = get_live_snapshot(c['id'], user_id, c['broker'], c['selected_pair'], c['status'], force=force)
        state_row = ex.get_state(c['id'])
        state_json = json.loads(state_row['state_json']) if state_row else None
        out.append({
            'id': c['id'],
            'broker': c['broker'],
            'pair': c['selected_pair'],
            'status': c['status'],
            'connected_since': c['created_at'],
            'last_verified_at': c['last_verified_at'],
            'live': snap,
            'position': _position_view(state_json, snap.get('price')),
            'pending_order': _pending_order_view(state_json),
        })
    return out


def get_closed_trades(user_id: int, limit: int = 200) -> list[dict]:
    """Only actually-settled round trips (COMPLETE_RT / FORCED_CLOSE_BID /
    FORCED_CLOSE_ASK — the rows with a net_pct); one-sided FILL_BID/
    FILL_ASK ledger rows aren't a 'closed trade' yet."""
    return [t for t in ex.list_user_trades(user_id, limit=limit) if t.get('net_pct') is not None]


def get_user_summary(user_id: int) -> dict:
    connections = bc.list_connections(user_id)
    perf = ex.get_user_performance_summary(user_id)
    first_connected = min((c['created_at'] for c in connections), default=None)
    return {**perf, 'first_connected_at': first_connected, 'num_connections': len(connections)}
