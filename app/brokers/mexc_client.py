# ─────────────────────────────────────────────────────────────────────────────
#  mexc_client.py  —  MEXC Spot v3 authenticated account lookup
#
#  Signing (MEXC Spot API v3, Binance-compatible):
#    query_string = urlencode({..., timestamp})
#    signature    = HMAC_SHA256(secret_key, query_string).hexdigest()
#    request      = GET {BASE}/api/v3/account?{query_string}&signature={signature}
#                   header X-MEXC-APIKEY: {api_key}
#
#  No passphrase is used by MEXC spot — the passphrase parameter is accepted
#  for interface symmetry with WEEX and always ignored.
# ─────────────────────────────────────────────────────────────────────────────

import hashlib
import hmac
import time
import urllib.parse

import requests

BASE_URL = "https://api.mexc.com"
TIMEOUT_S = 15


def _sign(secret_key: str, query_string: str) -> str:
    return hmac.new(secret_key.encode(), query_string.encode(), hashlib.sha256).hexdigest()


def get_account_balance(api_key: str, secret_key: str, passphrase: str | None = None) -> dict:
    if not api_key or not secret_key:
        return {'ok': False, 'error': 'API key and secret key are required'}

    params = {'timestamp': str(int(time.time() * 1000)), 'recvWindow': '5000'}
    query = urllib.parse.urlencode(params)
    signature = _sign(secret_key, query)
    url = f"{BASE_URL}/api/v3/account?{query}&signature={signature}"

    try:
        resp = requests.get(url, headers={'X-MEXC-APIKEY': api_key}, timeout=TIMEOUT_S)
    except requests.RequestException:
        return {'ok': False, 'error': 'Could not reach MEXC — network error or timeout. Please try again.'}

    try:
        data = resp.json()
    except ValueError:
        return {'ok': False, 'error': f'MEXC returned an unreadable response (HTTP {resp.status_code}).'}

    if resp.status_code != 200 or (isinstance(data, dict) and data.get('code') not in (None, 0, 200)):
        msg = data.get('msg') if isinstance(data, dict) else None
        return {'ok': False, 'error': msg or f'MEXC rejected the request (HTTP {resp.status_code}).'}

    balances = {}
    for b in data.get('balances', []):
        free = float(b.get('free', 0) or 0)
        locked = float(b.get('locked', 0) or 0)
        if free or locked:
            balances[b.get('asset')] = {'free': free, 'locked': locked}

    return {
        'ok': True,
        'balances': balances,
        'can_trade': data.get('canTrade'),
        'can_withdraw': data.get('canWithdraw'),
    }


def get_symbol_price(symbol: str) -> dict:
    """Public (unauthenticated) last-price lookup — GET /api/v3/ticker/price,
    confirmed live against api.mexc.com. Used by the client portfolio
    dashboard to value open positions; never touches API-key/secret, so it
    carries none of get_account_balance()'s signing or rate-limit-budget
    concerns."""
    try:
        resp = requests.get(f"{BASE_URL}/api/v3/ticker/price", params={'symbol': symbol}, timeout=TIMEOUT_S)
    except requests.RequestException:
        return {'ok': False, 'error': 'Could not reach MEXC — network error or timeout.'}
    try:
        data = resp.json()
    except ValueError:
        return {'ok': False, 'error': f'MEXC returned an unreadable response (HTTP {resp.status_code}).'}
    if resp.status_code != 200 or not isinstance(data, dict) or 'price' not in data:
        msg = data.get('msg') if isinstance(data, dict) else None
        return {'ok': False, 'error': msg or f'MEXC price lookup failed (HTTP {resp.status_code}).'}
    try:
        return {'ok': True, 'price': float(data['price'])}
    except (TypeError, ValueError):
        return {'ok': False, 'error': 'MEXC returned an unparseable price.'}
