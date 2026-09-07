# Broker API clients for the credential-verification flow (Phase 1) and the
# client portfolio dashboard (Phase 3).
#
# Each client module exposes two functions:
#     get_account_balance(api_key, secret_key, passphrase=None) -> dict
#         Authenticated, credential-scoped.
#         Success: {'ok': True, 'balances': {asset: {'free': float, 'locked': float}, ...},
#                    'can_trade': bool | None, 'can_withdraw': bool | None}
#     get_symbol_price(symbol) -> dict
#         Public, unauthenticated (no credentials involved at all).
#         Success: {'ok': True, 'price': float}
# Both share the same failure shape:
#     {'ok': False, 'error': '<broker-provided message, safe to show the user>'}
#
# These functions must NEVER raise on a bad-credential/network response —
# always return the {'ok': False, ...} shape so callers can surface a
# specific message without needing broker-specific exception handling.
# They must NEVER include api_key/secret_key/passphrase values in any
# returned string (error messages come from the broker's own JSON body).
from .dispatch import get_account_balance, get_symbol_price, BrokerNotSupported

__all__ = ["get_account_balance", "get_symbol_price", "BrokerNotSupported"]
