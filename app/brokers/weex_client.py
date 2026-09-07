# ─────────────────────────────────────────────────────────────────────────────
#  weex_client.py  —  WEEX Spot v3 authenticated account lookup
#
#  Signing scheme confirmed against WEEX's official API docs
#  (https://www.weex.com/api-doc/spot/QuickStart/Signature) and verified
#  live in ~/research/crypto_mm_weex_live/src/brokers/weex.py (that
#  module's docstring has the verification history — deterministic HMAC
#  self-test + live GET /api/v3/account against a real WEEX account). This
#  client ports that same signing logic:
#
#    string_to_sign = timestamp + METHOD + request_path [+ "?" + query_string] + body
#    signature      = base64( HMAC_SHA256(secret_key, string_to_sign) )
#
#  Headers on every private request:
#    ACCESS-KEY        api key
#    ACCESS-SIGN       the signature above
#    ACCESS-PASSPHRASE the account passphrase
#    ACCESS-TIMESTAMP  same timestamp (ms since epoch) used in the signed string
#
#  Base URL: the general documented host (api-spot.weex.com) returns
#  -1056 "Invalid IP address" for our accounts regardless of source IP —
#  confirmed 2026-09-06 by WEEX support, who pointed both WEEX_LIVE and
#  WEEX_WIFE at a dedicated customer-API host instead (self-signed cert,
#  hence VERIFY_SSL defaulting to False). This mirrors DEFAULT_BASE_URL /
#  DEFAULT_VERIFY_SSL in ~/research/crypto_mm_weex_live/src/brokers/weex.py,
#  where that host was first verified live (GET /api/v3/time and GET
#  /api/v3/account for both accounts). Per WEEX support's own wording: "if
#  the service later changes IPs, ports, paths, or certificates, use the
#  latest official access information." If that happens, do NOT edit the
#  defaults below — instead set WEEX_API_BASE_URL (and, if a properly-signed
#  cert is ever issued, WEEX_API_VERIFY_SSL=true) in .env, which overrides
#  these defaults without touching this file.
# ─────────────────────────────────────────────────────────────────────────────

import base64
import hashlib
import hmac
import os
import time

import requests

DEFAULT_BASE_URL = 'https://180.163.65.58:7036'
DEFAULT_VERIFY_SSL = False

BASE_URL = os.getenv('WEEX_API_BASE_URL', DEFAULT_BASE_URL)
VERIFY_SSL = os.getenv('WEEX_API_VERIFY_SSL', str(DEFAULT_VERIFY_SSL)).strip().lower() not in ('false', '0', 'no')
TIMEOUT_S = 15


def _sign(secret_key: str, timestamp: str, method: str, path: str,
          query_string: str, body: str) -> str:
    if query_string:
        message = f"{timestamp}{method}{path}?{query_string}{body}"
    else:
        message = f"{timestamp}{method}{path}{body}"
    digest = hmac.new(secret_key.encode(), message.encode(), hashlib.sha256).digest()
    return base64.b64encode(digest).decode()


def get_account_balance(api_key: str, secret_key: str, passphrase: str | None = None) -> dict:
    if not api_key or not secret_key or not passphrase:
        return {'ok': False, 'error': 'API key, secret key, and passphrase are required'}

    method, path = 'GET', '/api/v3/account'
    timestamp = str(int(time.time() * 1000))
    signature = _sign(secret_key, timestamp, method, path, '', '')

    headers = {
        'ACCESS-KEY': api_key,
        'ACCESS-SIGN': signature,
        'ACCESS-PASSPHRASE': passphrase,
        'ACCESS-TIMESTAMP': timestamp,
        'Content-Type': 'application/json',
    }

    try:
        resp = requests.get(f"{BASE_URL}{path}", headers=headers, timeout=TIMEOUT_S, verify=VERIFY_SSL)
    except requests.RequestException:
        return {'ok': False, 'error': 'Could not reach WEEX — network error or timeout. Please try again.'}

    try:
        data = resp.json()
    except ValueError:
        return {'ok': False, 'error': f'WEEX returned an unreadable response (HTTP {resp.status_code}).'}

    if resp.status_code != 200 or (isinstance(data, dict) and data.get('code') not in (None, 0, '0', 200, '200')):
        msg = data.get('msg') if isinstance(data, dict) else None
        return {'ok': False, 'error': msg or f'WEEX rejected the request (HTTP {resp.status_code}).'}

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
    """Public (unauthenticated) 24hr-ticker lookup — GET
    /api/v3/market/ticker/24hr, confirmed live against api-spot.weex.com
    (WEEX has no bare /api/v3/ticker/price like MEXC's). Mid of
    bidPrice/askPrice, same definition
    ~/research/crypto_mm_weex_live/src/brokers/weex.py's get_mid_price()
    uses. Used by the client portfolio dashboard to value open positions;
    no API-key/secret involved, so it carries none of
    get_account_balance()'s signing or rate-limit-budget concerns."""
    try:
        resp = requests.get(f"{BASE_URL}/api/v3/market/ticker/24hr", params={'symbol': symbol},
                             timeout=TIMEOUT_S, verify=VERIFY_SSL)
    except requests.RequestException:
        return {'ok': False, 'error': 'Could not reach WEEX — network error or timeout.'}
    try:
        data = resp.json()
        if isinstance(data, list):
            data = data[0] if data else {}
    except (ValueError, IndexError):
        return {'ok': False, 'error': f'WEEX returned an unreadable response (HTTP {resp.status_code}).'}
    if resp.status_code != 200 or not isinstance(data, dict) or 'bidPrice' not in data or 'askPrice' not in data:
        msg = data.get('msg') if isinstance(data, dict) else None
        return {'ok': False, 'error': msg or f'WEEX price lookup failed (HTTP {resp.status_code}).'}
    try:
        bid, ask = float(data['bidPrice']), float(data['askPrice'])
        if bid <= 0 or ask <= 0:
            return {'ok': False, 'error': f'WEEX returned an implausible ticker for {symbol}.'}
        return {'ok': True, 'price': (bid + ask) / 2.0}
    except (TypeError, ValueError):
        return {'ok': False, 'error': 'WEEX returned an unparseable price.'}
