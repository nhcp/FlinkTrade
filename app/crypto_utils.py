# ─────────────────────────────────────────────────────────────────────────────
#  crypto_utils.py  —  Shared Fernet encryption helper for credential storage.
#  Extracted from the old crypto_keys.py (Kraken-only key storage, removed)
#  so app/broker_credentials.py (WEEX/MEXC) keeps a home for this that isn't
#  Kraken-specific.
# ─────────────────────────────────────────────────────────────────────────────

import os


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
