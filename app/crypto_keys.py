# ─────────────────────────────────────────────────────────────────────────────
#  crypto_keys.py  —  Fernet-encrypted storage of user Kraken API keys
#
#  Keys are encrypted at rest with a symmetric Fernet key stored in ENCRYPTION_KEY.
#  If ENCRYPTION_KEY is not set, keys are NOT stored — live trading won't work.
#
#  Usage:
#    save_api_keys(user_id, api_key, api_secret)  → {"ok": True}
#    get_api_keys(user_id)                        → {"api_key": str, "api_secret": str}
#    has_api_keys(user_id)                        → bool
#    delete_api_keys(user_id)                     → bool
# ─────────────────────────────────────────────────────────────────────────────

import sqlite3, os, sys, base64

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH  = os.path.join(BASE_DIR, 'data', 'users.db')


def _get_fernet():
    from cryptography.fernet import Fernet
    raw_key = os.getenv('ENCRYPTION_KEY', '')
    if not raw_key or raw_key in ('generate_with_fernet', 'your_key'):
        return None
    try:
        return Fernet(raw_key.encode())
    except Exception:
        return None


def generate_encryption_key() -> str:
    """Generate a new Fernet key. Run once, put in .env as ENCRYPTION_KEY."""
    from cryptography.fernet import Fernet
    return Fernet.generate_key().decode()


def _ensure_columns():
    """Add encrypted key columns to users table if not present."""
    conn = sqlite3.connect(DB_PATH)
    for col in ('encrypted_api_key TEXT', 'encrypted_api_secret TEXT'):
        try:
            conn.execute(f'ALTER TABLE users ADD COLUMN {col}')
            conn.commit()
        except sqlite3.OperationalError:
            pass
    conn.close()


def save_api_keys(user_id: int, api_key: str, api_secret: str) -> dict:
    """Encrypt and store the user's Kraken API keys."""
    _ensure_columns()
    fernet = _get_fernet()
    if not fernet:
        return {'ok': False, 'error': 'ENCRYPTION_KEY not configured in .env'}

    enc_key    = fernet.encrypt(api_key.encode()).decode()
    enc_secret = fernet.encrypt(api_secret.encode()).decode()

    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        'UPDATE users SET encrypted_api_key=?, encrypted_api_secret=? WHERE id=?',
        (enc_key, enc_secret, user_id)
    )
    conn.commit()
    conn.close()
    return {'ok': True}


def get_api_keys(user_id: int) -> dict:
    """Decrypt and return the user's stored API keys."""
    _ensure_columns()
    fernet = _get_fernet()
    if not fernet:
        return {'ok': False, 'error': 'ENCRYPTION_KEY not configured'}

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        'SELECT encrypted_api_key, encrypted_api_secret FROM users WHERE id=?',
        (user_id,)
    ).fetchone()
    conn.close()

    if not row or not row['encrypted_api_key']:
        return {'ok': False, 'error': 'No API keys stored'}

    try:
        api_key    = fernet.decrypt(row['encrypted_api_key'].encode()).decode()
        api_secret = fernet.decrypt(row['encrypted_api_secret'].encode()).decode()
        return {'ok': True, 'api_key': api_key, 'api_secret': api_secret}
    except Exception as e:
        return {'ok': False, 'error': f'Decryption failed: {e}'}


def has_api_keys(user_id: int) -> bool:
    """Return True if the user has stored (encrypted) API keys."""
    _ensure_columns()
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute(
        'SELECT encrypted_api_key FROM users WHERE id=?', (user_id,)
    ).fetchone()
    conn.close()
    return bool(row and row[0])


def delete_api_keys(user_id: int) -> bool:
    """Wipe stored keys for a user."""
    _ensure_columns()
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        'UPDATE users SET encrypted_api_key=NULL, encrypted_api_secret=NULL WHERE id=?',
        (user_id,)
    )
    conn.commit()
    conn.close()
    return True
