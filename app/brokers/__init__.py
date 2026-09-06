# Broker API clients for the credential-verification flow (Phase 1).
#
# Each client module exposes one function:
#     get_account_balance(api_key, secret_key, passphrase=None) -> dict
#
# Return shape on success:
#     {'ok': True, 'balances': {asset: {'free': float, 'locked': float}, ...},
#      'can_trade': bool | None, 'can_withdraw': bool | None}
# Return shape on failure:
#     {'ok': False, 'error': '<broker-provided message, safe to show the user>'}
#
# These functions must NEVER raise on a bad-credential/network response —
# always return the {'ok': False, ...} shape so callers can surface a
# specific message without needing broker-specific exception handling.
# They must NEVER include api_key/secret_key/passphrase values in any
# returned string (error messages come from the broker's own JSON body).
from .dispatch import get_account_balance, BrokerNotSupported

__all__ = ["get_account_balance", "BrokerNotSupported"]
