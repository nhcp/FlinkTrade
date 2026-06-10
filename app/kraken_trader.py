# ─────────────────────────────────────────────────────────────────────────────
#  kraken_trader.py  —  Kraken Futures live order execution
#
#  Only called when TRADING_MODE=live in .env.
#  Paper trading state is ALWAYS updated first — live orders are the side effect.
#
#  Auth: SHA256(postData + nonce + endpoint) → HMAC-SHA512(secret) → base64
#
#  Key functions:
#    place_order(symbol, side, contracts)  — market order
#    close_position(symbol)               — fetch open pos, place opposite order
#    get_account_balance()                — collateral + margin info
#    btc_qty_to_contracts(qty, price)     — convert BTC qty → contract count
# ─────────────────────────────────────────────────────────────────────────────

import hashlib
import hmac
import base64
import time
import requests
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

BASE = "https://futures.kraken.com/derivatives/api/v3"


# ── Auth ──────────────────────────────────────────────────────────────────────

def _nonce() -> str:
    return str(int(time.time() * 1000))


def _sign(endpoint: str, post_data: str, nonce: str) -> str:
    """
    Kraken Futures REST signature:
      message    = SHA256(postData + nonce + endpoint_path)
      Authent    = base64( HMAC-SHA512(message, base64_decode(secret)) )
    """
    concat       = (post_data + nonce + endpoint).encode('utf-8')
    sha256_hash  = hashlib.sha256(concat).digest()
    secret_bytes = base64.b64decode(config.KRAKEN_API_SECRET)
    mac          = hmac.new(secret_bytes, sha256_hash, hashlib.sha512)
    return base64.b64encode(mac.digest()).decode('utf-8')


def _get(endpoint: str) -> dict:
    if not config.KRAKEN_API_KEY or not config.KRAKEN_API_SECRET:
        return {'result': 'error', 'error': 'API credentials not configured'}
    nonce = _nonce()
    headers = {
        'APIKey':  config.KRAKEN_API_KEY,
        'Nonce':   nonce,
        'Authent': _sign(endpoint, '', nonce),
    }
    try:
        r = requests.get(BASE + endpoint, headers=headers, timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {'result': 'error', 'error': str(e)}


def _post(endpoint: str, data: dict) -> dict:
    if not config.KRAKEN_API_KEY or not config.KRAKEN_API_SECRET:
        return {'result': 'error', 'error': 'API credentials not configured'}
    nonce     = _nonce()
    # Sort params alphabetically for deterministic post_data string
    post_data = '&'.join(f"{k}={v}" for k, v in sorted(data.items()))
    headers   = {
        'APIKey':       config.KRAKEN_API_KEY,
        'Nonce':        nonce,
        'Authent':      _sign(endpoint, post_data, nonce),
        'Content-Type': 'application/x-www-form-urlencoded',
    }
    try:
        r = requests.post(BASE + endpoint, data=data, headers=headers, timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {'result': 'error', 'error': str(e)}


# ── Public helpers ─────────────────────────────────────────────────────────────

def btc_qty_to_contracts(qty_btc: float, price: float) -> int:
    """
    PI_XBTUSD: 1 contract = $1 USD of BTC.
    qty_btc × price = USD notional = number of contracts.
    """
    return max(1, round(qty_btc * price))


# ── Account ────────────────────────────────────────────────────────────────────

def get_account_balance() -> dict:
    """Return available collateral and margin info from Kraken Futures account."""
    result = _get('/accounts')
    if result.get('result') != 'success':
        return {'status': 'error', 'message': result.get('error', 'Unknown error')}

    accounts = result.get('accounts', {})
    # PI_XBTUSD uses the fi_xbtusd (fixed income) margin account
    fi = accounts.get('fi_xbtusd', accounts.get('cash', {}))
    return {
        'status':            'ok',
        'available_balance': round(float(fi.get('availableMargin', 0)), 4),
        'pnl':               round(float(fi.get('pnl', 0)), 4),
        'margin_used':       round(float(fi.get('initialMargin', 0)), 4),
        'balance':           round(float(fi.get('balanceValue', 0)), 4),
    }


# ── Positions ──────────────────────────────────────────────────────────────────

def get_open_positions() -> list:
    """Return all open positions from Kraken Futures."""
    result = _get('/openpositions')
    if result.get('result') != 'success':
        return []
    return result.get('openPositions', [])


# ── Orders ─────────────────────────────────────────────────────────────────────

def place_order(symbol: str, side: str, contracts: int,
                order_type: str = 'mkt') -> dict:
    """
    Place a market order on Kraken Futures.

    symbol:     "PI_XBTUSD"
    side:       "buy" (go LONG) or "sell" (go SHORT)
    contracts:  number of $1 contracts  (use btc_qty_to_contracts() to convert)
    order_type: "mkt" (default) or "lmt"

    Returns: {"status": "ok"/"error", "order_id": str, "message": str}
    """
    data = {
        'orderType': order_type,
        'symbol':    symbol,
        'side':      side.lower(),
        'size':      str(contracts),
    }
    result = _post('/sendorder', data)
    if result.get('result') == 'success':
        send_status = result.get('sendStatus', {})
        return {
            'status':    'ok',
            'order_id':  send_status.get('order_id', ''),
            'message':   send_status.get('status', 'placed'),
        }
    return {
        'status':  'error',
        'message': result.get('error', str(result)),
    }


def close_position(symbol: str) -> dict:
    """
    Close an open Kraken Futures position by placing the opposite market order.
    Fetches current position size from the exchange.
    """
    positions = get_open_positions()
    for p in positions:
        if p.get('symbol') == symbol:
            size       = abs(int(p.get('size', 0)))
            close_side = 'buy' if p.get('side') == 'short' else 'sell'
            return place_order(symbol, close_side, size)
    return {'status': 'error', 'message': f'No open Kraken position for {symbol}'}
