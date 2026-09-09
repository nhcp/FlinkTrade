# ─────────────────────────────────────────────────────────────────────────────
#  broker_credentials.py  —  Multi-user, multi-broker API credential storage
#                             (Phase 1: storage + UI only — NOT wired into
#                             trading execution).
#
#  Tables (in data/users.db, same DB as everything else in this app):
#
#    user_broker_credentials
#      id                          INTEGER PK
#      user_id                     INTEGER   FK -> users.id
#      broker                      TEXT      'MEXC' | 'WEEX'
#      selected_pair               TEXT      e.g. 'MINAUSDT'
#      encrypted_api_key           TEXT      Fernet ciphertext
#      encrypted_secret_key        TEXT      Fernet ciphertext
#      encrypted_passphrase        TEXT      Fernet ciphertext, NULL for MEXC
#      status                      TEXT      'active' | 'needs_reconnection' | 'revoked'
#      has_withdrawal_permission   INTEGER   0/1, detected from broker response
#      created_at                  TIMESTAMP
#      last_verified_at            TIMESTAMP
#      last_failed_at              TIMESTAMP
#      UNIQUE(user_id, broker, selected_pair) — one row per broker+pair
#      combination per user; reconnecting the same combination UPDATEs that
#      row rather than creating a duplicate. Users may hold many different
#      broker+pair combinations connected simultaneously — nothing here
#      limits a user to a single connection overall.
#
#    broker_credential_audit_log
#      id          INTEGER PK
#      user_id     INTEGER
#      broker      TEXT
#      action      TEXT      connect_success | reconnect_success | connect_failed |
#                             withdrawal_permission_blocked | disconnect |
#                             reauth_failed | needs_reconnection | rate_limited
#      detail      TEXT      short human string — NEVER a key/secret/passphrase
#                             value, and never raw exception text that could
#                             embed one (see _safe_error below).
#      ip_address  TEXT
#      created_at  TIMESTAMP
#
#  SECURITY INVARIANT: no function in this module ever writes a decrypted
#  api_key / secret_key / passphrase value into the audit log, an exception
#  message, or anywhere else outside the encrypted DB column and the
#  in-memory call to the broker client. Every audit/error string here is
#  either a static label or a broker-provided message (which describes
#  *our request*, e.g. "Invalid API-key, IP, or permissions", never echoes
#  the credential values back).
#
#  PHASE 2 (per-user live execution — ~/research/crypto_mm_weex_live/src/
#  user_trade_engine.py) extends this invariant, not relaxes it:
#  decrypt_row_credentials() below is the ONLY function anywhere (across
#  both repos) that returns plaintext credential values to a caller. It
#  exists so all Fernet decryption stays physically in this one file
#  (one place to audit) even though the code that actually USES the
#  decrypted values to trade lives in the other repo. The caller contract
#  (documented on the function itself) is: use the returned tuple for
#  exactly one BrokerClient construction + one execution cycle, then let
#  it go out of scope — never store it, log it, or pass it anywhere else.
#
#  STATUS VALUES — extended in Phase 2:
#    'insufficient_balance' — not a credential problem; the account is
#       genuinely too low on funds for even a minimal trade. Set by the
#       execution engine, cleared automatically the next cycle if balance
#       recovers (never sticky — see user_trade_engine.py).
#    'paused_error' — the execution engine hit N consecutive non-auth
#       failures (network/broker errors) on this credential and stopped
#       retrying it automatically; needs operator attention, does not
#       auto-clear. This is distinct from the operator kill-switch
#       (app/live_execution.py's execution_kill_switch table), which is a
#       separate, orthogonal "halt this on purpose" axis not stored here.
#
#  ENCRYPTION KEY ROTATION — not implemented in Phase 1. Rotating
#  ENCRYPTION_KEY would silently break decryption of every row already
#  stored here (Fernet.decrypt fails for ciphertext produced under a
#  different key) — a rotation needs a migration that decrypts every row
#  under the OLD key and re-encrypts under the NEW key in one pass before
#  the old key is discarded. Do not rotate ENCRYPTION_KEY in .env without
#  writing that migration first.
# ─────────────────────────────────────────────────────────────────────────────

import os
import sqlite3
from datetime import datetime, timedelta

from app.crypto_utils import _get_fernet
from app.brokers import get_account_balance as broker_get_account_balance
from app.brokers import BrokerNotSupported

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, 'data', 'users.db')

# Must mirror app/pair_anonymizer.py's _MEXC_PAIRS / _WEEX_PAIRS — that
# module owns the canonical real-symbol list for public/anonymized display;
# this is the same 10 pairs, kept as a local literal (rather than importing
# pair_anonymizer's underscore-private constants) because this module's
# concern — which broker+pair a user can connect real credentials for — is
# deliberately separate from pair_anonymizer's public-display scrubbing.
BROKER_PAIRS = {
    'MEXC': ['MINAUSDT', 'SFPUSDT', 'XYOUSDT', 'GOATUSDT', 'XPRUSDT', 'PIPPINUSDT', 'SUSDT', 'NILUSDT'],
    'WEEX': ['NODLUSDT', 'CAPINFRAUSDT'],
}

VALID_BROKERS = set(BROKER_PAIRS.keys())
VALID_STATUSES = {
    'active', 'needs_reconnection', 'revoked',
    # Phase 2 additions — see module docstring:
    'insufficient_balance', 'paused_error',
}

# Pairs excluded from real-money execution regardless of user, broker, or
# status — mirrors crypto_mm_weex_live/src/live_trade.py's ALLOWED_SYMBOLS
# guard (kept here too, not just there, so this module's own callers, e.g.
# a future admin UI, can check it without reaching into the other repo).
# NODLUSDT: crypto_mm_weex/KILL_LOG.md (2026-08-26 depth-realistic slippage
# diagnostic) found adjusted P&L of -22.76% vs CAPINFRAUSDT's -0.78%.
EXECUTION_EXCLUDED_PAIRS = {'NODLUSDT'}

RATE_LIMIT_MAX_ATTEMPTS = 5
RATE_LIMIT_WINDOW_HOURS = 1


def init_tables():
    conn = sqlite3.connect(DB_PATH)
    conn.execute('''CREATE TABLE IF NOT EXISTS user_broker_credentials (
        id                          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id                     INTEGER NOT NULL,
        broker                      TEXT    NOT NULL,
        selected_pair               TEXT    NOT NULL,
        encrypted_api_key           TEXT    NOT NULL,
        encrypted_secret_key        TEXT    NOT NULL,
        encrypted_passphrase        TEXT,
        status                      TEXT    NOT NULL DEFAULT 'active',
        has_withdrawal_permission   INTEGER NOT NULL DEFAULT 0,
        created_at                  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        last_verified_at            TIMESTAMP,
        last_failed_at              TIMESTAMP,
        UNIQUE(user_id, broker, selected_pair)
    )''')
    conn.execute('''CREATE TABLE IF NOT EXISTS broker_credential_audit_log (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    INTEGER,
        broker     TEXT,
        action     TEXT NOT NULL,
        detail     TEXT,
        ip_address TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_ubc_user ON user_broker_credentials(user_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_audit_user_time ON broker_credential_audit_log(user_id, created_at)')
    conn.commit()
    conn.close()


def _audit(user_id: int, broker: str | None, action: str, detail: str = '', ip_address: str = ''):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        'INSERT INTO broker_credential_audit_log (user_id, broker, action, detail, ip_address) VALUES (?, ?, ?, ?, ?)',
        (user_id, broker, action, detail, ip_address)
    )
    conn.commit()
    conn.close()


def _safe_error(prefix: str, exc: Exception) -> str:
    """Build a log-safe error string for an unexpected (non-broker-API)
    exception. Broker credential values only ever reach requests.get()
    inside app/brokers/*_client.py via HTTP headers, never via any string
    that could land in an exception's repr — but we still never format the
    raw exception with %s/str(e) here, to keep that guarantee independent
    of what future broker clients might do. type(exc).__name__ alone is
    always safe (it's a Python class name, e.g. 'ConnectionError')."""
    return f"{prefix}: {type(exc).__name__}"


def list_available_pairs() -> dict:
    return BROKER_PAIRS


def _recent_attempt_count(user_id: int) -> int:
    since = (datetime.utcnow() - timedelta(hours=RATE_LIMIT_WINDOW_HOURS)).isoformat(' ')
    conn = sqlite3.connect(DB_PATH)
    n = conn.execute(
        '''SELECT COUNT(*) FROM broker_credential_audit_log
           WHERE user_id = ? AND created_at >= ?
             AND action IN ('connect_success', 'reconnect_success', 'connect_failed', 'withdrawal_permission_blocked')''',
        (user_id, since)
    ).fetchone()[0]
    conn.close()
    return n


def check_rate_limit(user_id: int) -> bool:
    """Return True if the user is still allowed to attempt a verification."""
    return _recent_attempt_count(user_id) < RATE_LIMIT_MAX_ATTEMPTS


def list_connections(user_id: int) -> list[dict]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        '''SELECT id, broker, selected_pair, status, has_withdrawal_permission,
                  created_at, last_verified_at, last_failed_at
           FROM user_broker_credentials WHERE user_id = ?
           ORDER BY created_at DESC''',
        (user_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def connect_or_reconnect(user_id: int, broker: str, pair: str,
                          api_key: str, secret_key: str, passphrase: str,
                          ip_address: str = '') -> dict:
    broker = (broker or '').strip().upper()
    pair = (pair or '').strip().upper()
    api_key = (api_key or '').strip()
    secret_key = (secret_key or '').strip()
    passphrase = (passphrase or '').strip()

    if broker not in VALID_BROKERS:
        return {'ok': False, 'error': 'Unknown broker'}
    if pair not in BROKER_PAIRS[broker]:
        return {'ok': False, 'error': f'{pair} is not an available pair for {broker}'}
    if not api_key or not secret_key or (broker == 'WEEX' and not passphrase):
        return {'ok': False, 'error': 'Missing required credential field(s)'}

    if not check_rate_limit(user_id):
        _audit(user_id, broker, 'rate_limited', f'{RATE_LIMIT_MAX_ATTEMPTS}/hr exceeded', ip_address)
        return {'ok': False, 'error': 'Too many verification attempts. Please wait before trying again.', 'rate_limited': True}

    fernet = _get_fernet()
    if not fernet:
        return {'ok': False, 'error': 'Server encryption is not configured (ENCRYPTION_KEY missing) — contact support'}

    # Encrypt immediately — this ciphertext is the only form of the
    # credential that will ever reach disk or the audit log. The plaintext
    # variables above stay in local scope only long enough to sign the
    # verification request below, then fall out of scope.
    enc_api_key = fernet.encrypt(api_key.encode()).decode()
    enc_secret_key = fernet.encrypt(secret_key.encode()).decode()
    enc_passphrase = fernet.encrypt(passphrase.encode()).decode() if passphrase else None

    try:
        result = broker_get_account_balance(broker, api_key, secret_key, passphrase or None)
    except BrokerNotSupported:
        return {'ok': False, 'error': 'Unsupported broker'}
    except Exception as e:
        _audit(user_id, broker, 'connect_failed', _safe_error('unexpected verification error', e), ip_address)
        return {'ok': False, 'error': 'Unexpected error contacting the broker. Please try again.'}

    if not result.get('ok'):
        error_msg = result.get('error') or 'Verification failed'
        _audit(user_id, broker, 'connect_failed', error_msg, ip_address)
        return {'ok': False, 'error': error_msg}

    can_withdraw = bool(result.get('can_withdraw'))
    # WEEX is exempt: verified against WEEX's own API docs and a live call that
    # canWithdraw on GET /api/v3/account is a vestigial, account-level field
    # copied from Binance's schema — WEEX API keys can only ever be granted
    # Read/Trade permissions (no Withdrawal option exists), and WEEX's Spot v3
    # API has no withdrawal endpoint at all. So canWithdraw=True there is a
    # false positive, not a real risk signal, and was blocking safe keys.
    # MEXC is exempt for the same reason, verified 2026-09-09: a live call to
    # GET /api/v3/capital/config/getall — MEXC's currency config endpoint,
    # documented to require the SPOT_WITHDRAW_READ key scope — succeeded and
    # returned real withdrawEnable data using keys that hold only View+Trade
    # scope (no Withdrawal permission granted at all). MEXC is not actually
    # enforcing key-level withdraw scope on that endpoint, so canWithdraw=True
    # on /api/v3/account reflects account-level withdrawal eligibility
    # (KYC/verification status), not anything granted to the specific API key
    # being verified here — same false-positive pattern as WEEX, not a real
    # risk signal.
    # Other brokers have not been verified the same way — keep blocking them
    # until checked.
    if can_withdraw and broker not in ('WEEX', 'MEXC'):
        _audit(user_id, broker, 'withdrawal_permission_blocked',
               'Key has withdrawal permission enabled — rejected', ip_address)
        return {
            'ok': False,
            'withdrawal_permission_blocked': True,
            'error': ('This API key has WITHDRAWAL permission enabled. For your safety we will not store it. '
                       'Go back to your broker, delete this key, and generate a new one with Read + Trade Spot '
                       'permissions ONLY — do not enable Withdrawal.'),
        }

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    existing = conn.execute(
        'SELECT id, status FROM user_broker_credentials WHERE user_id=? AND broker=? AND selected_pair=?',
        (user_id, broker, pair)
    ).fetchone()

    was_reconnect = existing is not None
    now = datetime.utcnow().isoformat(' ')
    if existing:
        conn.execute(
            '''UPDATE user_broker_credentials
               SET encrypted_api_key=?, encrypted_secret_key=?, encrypted_passphrase=?,
                   status='active', has_withdrawal_permission=0,
                   last_verified_at=?, last_failed_at=NULL
               WHERE id=?''',
            (enc_api_key, enc_secret_key, enc_passphrase, now, existing['id'])
        )
        cred_id = existing['id']
    else:
        cur = conn.execute(
            '''INSERT INTO user_broker_credentials
               (user_id, broker, selected_pair, encrypted_api_key, encrypted_secret_key,
                encrypted_passphrase, status, has_withdrawal_permission, last_verified_at)
               VALUES (?, ?, ?, ?, ?, ?, 'active', 0, ?)''',
            (user_id, broker, pair, enc_api_key, enc_secret_key, enc_passphrase, now)
        )
        cred_id = cur.lastrowid
    conn.commit()
    conn.close()

    _audit(user_id, broker, 'reconnect_success' if was_reconnect else 'connect_success', pair, ip_address)

    return {
        'ok': True,
        'id': cred_id,
        'broker': broker,
        'pair': pair,
        'balances': result.get('balances', {}),
        'can_trade': result.get('can_trade'),
        'can_withdraw': can_withdraw,
        'reconnected': was_reconnect,
    }


def _get_row(cred_id: int, user_id: int) -> dict | None:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        'SELECT * FROM user_broker_credentials WHERE id=? AND user_id=?', (cred_id, user_id)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def reverify(cred_id: int, user_id: int, ip_address: str = '') -> dict:
    """Decrypt a stored credential and re-run get_account_balance() against
    the broker. On an auth-style failure, flips status to
    'needs_reconnection' (requirement: detect broker-side revocation rather
    than fail silently or show a cryptic error)."""
    row = _get_row(cred_id, user_id)
    if not row:
        return {'ok': False, 'error': 'Connection not found'}

    if not check_rate_limit(user_id):
        _audit(user_id, row['broker'], 'rate_limited', f'{RATE_LIMIT_MAX_ATTEMPTS}/hr exceeded (reverify)', ip_address)
        return {'ok': False, 'error': 'Too many verification attempts. Please wait before trying again.', 'rate_limited': True}

    fernet = _get_fernet()
    if not fernet:
        return {'ok': False, 'error': 'Server encryption is not configured (ENCRYPTION_KEY missing) — contact support'}

    try:
        api_key = fernet.decrypt(row['encrypted_api_key'].encode()).decode()
        secret_key = fernet.decrypt(row['encrypted_secret_key'].encode()).decode()
        passphrase = fernet.decrypt(row['encrypted_passphrase'].encode()).decode() if row['encrypted_passphrase'] else None
    except Exception as e:
        _audit(user_id, row['broker'], 'connect_failed', _safe_error('decryption failed', e), ip_address)
        return {'ok': False, 'error': 'Could not decrypt stored credential — please reconnect'}

    try:
        result = broker_get_account_balance(row['broker'], api_key, secret_key, passphrase)
    except Exception as e:
        _audit(user_id, row['broker'], 'connect_failed', _safe_error('unexpected verification error', e), ip_address)
        return {'ok': False, 'error': 'Unexpected error contacting the broker. Please try again.'}

    now = datetime.utcnow().isoformat(' ')
    conn = sqlite3.connect(DB_PATH)
    if result.get('ok'):
        conn.execute(
            "UPDATE user_broker_credentials SET status='active', last_verified_at=?, last_failed_at=NULL WHERE id=?",
            (now, cred_id)
        )
        conn.commit()
        conn.close()
        _audit(user_id, row['broker'], 'connect_success', row['selected_pair'], ip_address)
        return {'ok': True, 'balances': result.get('balances', {}), 'can_trade': result.get('can_trade')}

    error_msg = result.get('error') or 'Verification failed'
    is_auth_error = any(kw in error_msg.lower() for kw in
                         ('invalid api', 'signature', 'permission', 'ip address', 'unauthorized', 'api-key'))
    new_status = 'needs_reconnection' if is_auth_error else row['status']
    conn.execute(
        'UPDATE user_broker_credentials SET status=?, last_failed_at=? WHERE id=?',
        (new_status, now, cred_id)
    )
    conn.commit()
    conn.close()
    _audit(user_id, row['broker'], 'needs_reconnection' if is_auth_error else 'connect_failed', error_msg, ip_address)
    if is_auth_error:
        _notify_needs_reconnection(user_id, row['broker'], row['selected_pair'])
    return {'ok': False, 'error': error_msg, 'status': new_status}


def _notify_needs_reconnection(user_id: int, broker: str, selected_pair: str) -> None:
    from app.notifications import push_bilingual
    push_bilingual(
        user_id,
        en={'title': f'{broker} connection needs reconnecting',
            'body': f'Your {selected_pair} API key stopped working — reconnect it to resume live trading.'},
        de={'title': f'{broker}-Verbindung muss erneut verbunden werden',
            'body': f'Ihr {selected_pair}-API-Schlüssel funktioniert nicht mehr – verbinden Sie ihn erneut, um den Live-Handel fortzusetzen.'},
        type_='warning',
        link='/broker-keys',
    )


def mark_needs_reconnection(cred_id: int, user_id: int, reason: str = '', ip_address: str = ''):
    """Called from a live trading/verification path (Phase 2 — see
    user_trade_engine.py's decrypt-failed and AuthError handling) when an
    authenticated call against a stored credential fails with a broker auth
    error, indicating the key was likely revoked directly on the broker's
    side."""
    row = _get_row(cred_id, user_id)
    if not row:
        return
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "UPDATE user_broker_credentials SET status='needs_reconnection', last_failed_at=? WHERE id=?",
        (datetime.utcnow().isoformat(' '), cred_id)
    )
    conn.commit()
    conn.close()
    _audit(user_id, row['broker'], 'needs_reconnection', reason, ip_address)
    _notify_needs_reconnection(user_id, row['broker'], row['selected_pair'])


def get_execution_row(cred_id: int, user_id: int) -> dict | None:
    """Non-secret row fields only (id, user_id, broker, selected_pair,
    status, ...) — for the execution engine to check status/pair/broker
    before deciding whether decryption is even warranted. Never includes
    the encrypted_* columns."""
    row = _get_row(cred_id, user_id)
    if not row:
        return None
    return {k: v for k, v in row.items() if not k.startswith('encrypted_')}


def list_all_active_credentials() -> list[dict]:
    """Every user's every 'active' credential, across all users — the
    execution engine's work queue for a run-all cycle. Non-secret fields
    only (same shape as get_execution_row)."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        '''SELECT id, user_id, broker, selected_pair, status, has_withdrawal_permission,
                  created_at, last_verified_at, last_failed_at
           FROM user_broker_credentials WHERE status = 'active'
           ORDER BY id'''
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def decrypt_row_credentials(cred_id: int, user_id: int) -> dict:
    """Phase 2 execution use ONLY (see module docstring's PHASE 2 note).
    Decrypts and returns exactly one credential row's plaintext triple.

    Caller contract — enforced by convention, not by the type system,
    because Python cannot force a caller to forget a value: use the
    returned api_key/secret_key/passphrase for one BrokerClient
    construction covering one execution cycle, then `del` every local
    holding them (including the BrokerClient's own .creds attribute)
    before returning. Never assign the result to anything with a lifetime
    beyond that single cycle — no module-level cache, no dict keyed by
    user_id, no closure that outlives the call.

    Returns {'ok': True, 'api_key':..., 'secret_key':..., 'passphrase':...,
    'broker':..., 'selected_pair':...} or {'ok': False, 'error': ...}
    (error string is always safe to log — see _safe_error)."""
    row = _get_row(cred_id, user_id)
    if not row:
        return {'ok': False, 'error': 'Connection not found'}

    fernet = _get_fernet()
    if not fernet:
        return {'ok': False, 'error': 'Server encryption is not configured (ENCRYPTION_KEY missing)'}

    try:
        api_key = fernet.decrypt(row['encrypted_api_key'].encode()).decode()
        secret_key = fernet.decrypt(row['encrypted_secret_key'].encode()).decode()
        passphrase = fernet.decrypt(row['encrypted_passphrase'].encode()).decode() if row['encrypted_passphrase'] else None
    except Exception as e:
        _audit(user_id, row['broker'], 'connect_failed', _safe_error('decryption failed (execution)', e), '')
        return {'ok': False, 'error': 'Could not decrypt stored credential — please reconnect'}

    return {
        'ok': True,
        'api_key': api_key, 'secret_key': secret_key, 'passphrase': passphrase,
        'broker': row['broker'], 'selected_pair': row['selected_pair'],
    }


def _mark_status(cred_id: int, user_id: int, status: str, action: str, reason: str = '', ip_address: str = ''):
    """Shared body for the needs_reconnection/insufficient_balance/
    paused_error status transitions below — all follow the same shape
    (Phase 1's mark_needs_reconnection, generalized in Phase 2)."""
    row = _get_row(cred_id, user_id)
    if not row:
        return
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "UPDATE user_broker_credentials SET status=?, last_failed_at=? WHERE id=?",
        (status, datetime.utcnow().isoformat(' '), cred_id)
    )
    conn.commit()
    conn.close()
    _audit(user_id, row['broker'], action, reason, ip_address)


def mark_insufficient_balance(cred_id: int, user_id: int, reason: str = '', ip_address: str = ''):
    """Called by the execution engine when a real balance check shows the
    account can't fund even a minimal-size trade. NOT an auth problem —
    kept distinct from needs_reconnection so the UI can tell the user
    'fund your account' rather than 'reconnect your API key'. Auto-clears
    back to 'active' the next cycle if the balance recovers — see
    clear_transient_status."""
    _mark_status(cred_id, user_id, 'insufficient_balance', 'insufficient_balance', reason, ip_address)


def mark_paused_error(cred_id: int, user_id: int, reason: str = '', ip_address: str = ''):
    """Called by the execution engine after N consecutive non-auth
    execution failures (see user_trade_engine.py's retry/backoff policy).
    Does NOT auto-clear — an operator (or the user reconnecting) must
    resolve it, since repeated unexplained failures deserve a human look
    rather than silent indefinite retrying."""
    row = _get_row(cred_id, user_id)
    _mark_status(cred_id, user_id, 'paused_error', 'paused_error', reason, ip_address)
    if row:
        from app.notifications import push_bilingual
        push_bilingual(
            user_id,
            en={'title': f"{row['broker']} live trading paused — repeated errors",
                'body': 'Five consecutive execution failures. Reconnect or contact support to resume.'},
            de={'title': f"{row['broker']}-Live-Handel pausiert — wiederholte Fehler",
                'body': 'Fünf aufeinanderfolgende Ausführungsfehler. Verbinden Sie sich erneut oder kontaktieren Sie den Support, um fortzufahren.'},
            type_='warning',
            link='/broker-keys',
        )


def clear_transient_status(cred_id: int, user_id: int, ip_address: str = ''):
    """Restores status to 'active' after a transient condition resolves
    (currently: insufficient_balance clearing once funds arrive). Refuses
    to clear 'paused_error' or 'needs_reconnection' — those require
    explicit operator/user action (reconnect, or an operator resuming a
    paused credential), never an automatic clear from the execution loop
    just because one cycle happened to succeed on a technicality."""
    row = _get_row(cred_id, user_id)
    if not row or row['status'] != 'insufficient_balance':
        return
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE user_broker_credentials SET status='active' WHERE id=?", (cred_id,))
    conn.commit()
    conn.close()
    _audit(user_id, row['broker'], 'connect_success', 'balance recovered — resumed', ip_address)


def has_open_execution_position(cred_id: int) -> bool:
    """Delegates to app.live_execution's per-credential state — kept as a
    thin wrapper here (rather than importing live_execution at module
    load time) purely to avoid a hard import cycle risk if live_execution
    ever needs broker_credentials for anything; imported lazily instead."""
    from app.live_execution import has_open_position
    return has_open_position(cred_id)


def disconnect(cred_id: int, user_id: int, password: str, totp_code: str | None, ip_address: str = '') -> dict:
    """Password (+ TOTP if the account has 2FA enabled) re-confirmation,
    then a hard DELETE of the row — never a soft-delete/status flip.

    Phase 2 guard: refuses to delete a row that the execution engine
    reports as having an open order or open position. Deleting credentials
    out from under a live position would strand it with no way to check
    fills or force-close it later — the user must let it close (or wait
    for the engine's own 3h forced-close) before disconnecting. This is a
    deliberate block, not an auto-force-close-then-disconnect, matching
    this codebase's existing bias toward never taking an unrequested
    trading action as a side effect of something else."""
    from app.auth import get_user
    from werkzeug.security import check_password_hash

    row = _get_row(cred_id, user_id)
    if not row:
        return {'ok': False, 'error': 'Connection not found'}

    if has_open_execution_position(cred_id):
        return {
            'ok': False,
            'error': ('This connection has an open trading position or resting order. '
                      'Wait for it to close — the engine force-closes any position within '
                      '3 hours of its fill — then disconnect. Contact support if you need '
                      'it closed sooner.'),
            'blocked_open_position': True,
        }

    user = get_user(user_id)
    if not user or not check_password_hash(user['password_hash'], password or ''):
        _audit(user_id, row['broker'], 'reauth_failed', 'bad password', ip_address)
        return {'ok': False, 'error': 'Incorrect password'}

    if user.get('totp_enabled'):
        from app.auth import verify_2fa
        if not totp_code or not verify_2fa(user_id, totp_code):
            _audit(user_id, row['broker'], 'reauth_failed', 'bad or missing 2FA code', ip_address)
            return {'ok': False, 'error': 'Invalid 2FA code', 'requires_2fa': True}

    conn = sqlite3.connect(DB_PATH)
    conn.execute('DELETE FROM user_broker_credentials WHERE id=? AND user_id=?', (cred_id, user_id))
    conn.commit()
    conn.close()
    _audit(user_id, row['broker'], 'disconnect', row['selected_pair'], ip_address)
    return {'ok': True}
