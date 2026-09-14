"""Minimal signed MEXC Spot v3 REST client for Bot 1 live v3.

Built fresh for this experiment — does NOT import, wrap, or reuse
user_trade_engine.py or anything from the crypto_mm_weex_live repo, and
does NOT touch app/broker_credentials.py or data/users.db. Credentials
come only from mexc_env.load_credentials() (this directory's own .env).

Signing scheme, verified against MEXC's own docs before writing this
(not assumed): concatenate the query-string params (insertion order) into
one string, HMAC-SHA256 it with the secret key, append as `signature`.
Auth header is `X-MEXC-APIKEY`. Every signed request carries `timestamp`
(ms) and `recvWindow`.

Endpoints used here, each confirmed against MEXC's docs before use:
  GET    /api/v3/time         - unsigned, clock-skew / connectivity check
  GET    /api/v3/account      - signed, balances (connectivity + sanity check)
  GET    /api/v3/openOrders   - signed, list open orders for a symbol
  POST   /api/v3/order        - signed, place an order
  DELETE /api/v3/order        - signed, cancel one order
  DELETE /api/v3/openOrders   - signed, cancel ALL open orders for a symbol
                                 (up to 5 comma-separated symbols per call) -
                                 this is the one the kill switch depends on.
"""
import time
import hmac
import hashlib
import requests

BASE_URL = "https://api.mexc.com"


class MexcRestError(Exception):
    pass


class MexcRest:
    def __init__(self, api_key, api_secret, recv_window=5000, timeout=10):
        self.api_key = api_key
        self.api_secret = api_secret.encode()
        self.recv_window = recv_window
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"X-MEXC-APIKEY": api_key})

    def _signed(self, method, path, params=None):
        params = dict(params or {})
        params["timestamp"] = int(time.time() * 1000)
        params.setdefault("recvWindow", self.recv_window)
        query = "&".join(f"{k}={params[k]}" for k in params)
        signature = hmac.new(self.api_secret, query.encode(), hashlib.sha256).hexdigest()
        url = f"{BASE_URL}{path}?{query}&signature={signature}"
        resp = self.session.request(method, url, timeout=self.timeout)
        try:
            data = resp.json()
        except ValueError:
            raise MexcRestError(f"non-JSON response, HTTP {resp.status_code}: {resp.text[:300]}")
        if resp.status_code != 200:
            raise MexcRestError(f"HTTP {resp.status_code}: {data}")
        return data

    # --- unsigned ---
    def server_time(self):
        r = self.session.get(f"{BASE_URL}/api/v3/time", timeout=self.timeout)
        return r.json()

    def clock_skew_ms(self):
        local_before = int(time.time() * 1000)
        server = self.server_time()["serverTime"]
        local_after = int(time.time() * 1000)
        local_mid = (local_before + local_after) // 2
        return server - local_mid

    # --- signed, read ---
    def account(self):
        return self._signed("GET", "/api/v3/account")

    def open_orders(self, symbol):
        return self._signed("GET", "/api/v3/openOrders", {"symbol": symbol})

    def all_orders(self, symbol, start_time=None, end_time=None, limit=500):
        """GET /api/v3/allOrders - signed, full order history (any status)
        for a symbol, not just currently-open ones. Confirmed in MEXC's
        Spot v3 docs before use."""
        params = {"symbol": symbol, "limit": limit}
        if start_time is not None:
            params["startTime"] = start_time
        if end_time is not None:
            params["endTime"] = end_time
        return self._signed("GET", "/api/v3/allOrders", params)

    def my_trades(self, symbol, start_time=None, end_time=None, limit=500):
        """GET /api/v3/myTrades - signed, executed fills for a symbol.
        Confirmed in MEXC's Spot v3 docs before use."""
        params = {"symbol": symbol, "limit": limit}
        if start_time is not None:
            params["startTime"] = start_time
        if end_time is not None:
            params["endTime"] = end_time
        return self._signed("GET", "/api/v3/myTrades", params)

    def deposit_history(self, coin=None, start_time=None, end_time=None, limit=500):
        """GET /api/v3/capital/deposit/hisrec - signed, deposit records.
        Read-only; works with View permission, no Withdrawal scope needed.
        Confirmed in MEXC's Spot v3 docs before use."""
        params = {"limit": limit}
        if coin is not None:
            params["coin"] = coin
        if start_time is not None:
            params["startTime"] = start_time
        if end_time is not None:
            params["endTime"] = end_time
        return self._signed("GET", "/api/v3/capital/deposit/hisrec", params)

    def withdraw_history(self, coin=None, start_time=None, end_time=None, limit=500):
        """GET /api/v3/capital/withdraw/history - signed, withdrawal records.
        Read-only; queried here purely to rule withdrawals out, not to act."""
        params = {"limit": limit}
        if coin is not None:
            params["coin"] = coin
        if start_time is not None:
            params["startTime"] = start_time
        if end_time is not None:
            params["endTime"] = end_time
        return self._signed("GET", "/api/v3/capital/withdraw/history", params)

    def order_status(self, symbol, order_id=None, client_order_id=None):
        params = {"symbol": symbol}
        if order_id:
            params["orderId"] = order_id
        elif client_order_id:
            params["origClientOrderId"] = client_order_id
        else:
            raise ValueError("need order_id or client_order_id")
        return self._signed("GET", "/api/v3/order", params)

    # --- signed, write ---
    def place_limit_order(self, symbol, side, quantity, price, client_order_id=None,
                           order_type="LIMIT_MAKER"):
        """order_type defaults to LIMIT_MAKER (post-only): rejected outright
        if it would cross the spread and take, instead of silently paying
        taker fees - the correct default for a resting maker quote."""
        params = {
            "symbol": symbol,
            "side": side,            # 'BUY' or 'SELL'
            "type": order_type,
            "quantity": quantity,    # string, already rounded to baseAssetPrecision
            "price": price,          # string, already rounded to quote precision
        }
        if client_order_id:
            params["newClientOrderId"] = client_order_id
        return self._signed("POST", "/api/v3/order", params)

    def place_market_order_by_quote(self, symbol, side, quote_order_qty, client_order_id=None):
        """MARKET order sized by quote-asset spend (quoteOrderQty), not base
        quantity - exact spend amount, no price/slippage guessing needed.
        Verified against MEXC's docs before use: 'quoteOrderQty specifies
        the amount the user wants to spend (when buying) the quote asset;
        the correct quantity will be determined based on market liquidity.'
        Used here for one-off USDT->USD1 funding conversions, not part of
        the DOGEUSD1 quoting loop."""
        params = {"symbol": symbol, "side": side, "type": "MARKET", "quoteOrderQty": quote_order_qty}
        if client_order_id:
            params["newClientOrderId"] = client_order_id
        return self._signed("POST", "/api/v3/order", params)

    def place_market_order_by_qty(self, symbol, side, quantity, client_order_id=None):
        """MARKET order sized by BASE-asset quantity. quoteOrderQty (above)
        only sizes a spend amount for BUY orders; a SELL needs to specify
        exactly how much of what you hold you're selling, which is this.
        Used by hedge_execution.py's leg 1 (selling the exact DOGE qty a
        DOGEUSD1 fill just handed us)."""
        params = {"symbol": symbol, "side": side, "type": "MARKET", "quantity": quantity}
        if client_order_id:
            params["newClientOrderId"] = client_order_id
        return self._signed("POST", "/api/v3/order", params)

    def cancel_order(self, symbol, order_id=None, client_order_id=None):
        params = {"symbol": symbol}
        if order_id:
            params["orderId"] = order_id
        elif client_order_id:
            params["origClientOrderId"] = client_order_id
        else:
            raise ValueError("need order_id or client_order_id")
        return self._signed("DELETE", "/api/v3/order", params)

    def cancel_all_open_orders(self, symbol):
        return self._signed("DELETE", "/api/v3/openOrders", {"symbol": symbol})


if __name__ == "__main__":
    # Connectivity smoke test only - read-only calls, places nothing, cancels
    # nothing. Run this once the .env key is in place to confirm signing and
    # auth work before anything else touches the live path.
    import mexc_env
    creds = mexc_env.load_credentials()
    print(f"Using key {mexc_env.masked(creds['api_key'])}")
    client = MexcRest(creds["api_key"], creds["api_secret"])
    skew = client.clock_skew_ms()
    print(f"clock skew vs MEXC server: {skew}ms (should be small; recvWindow is 5000ms)")
    acct = client.account()
    balances = [b for b in acct.get("balances", []) if float(b["free"]) > 0 or float(b["locked"]) > 0]
    print(f"account fetch OK. canTrade={acct.get('canTrade')} accountType={acct.get('accountType')}")
    print(f"non-zero balances: {balances}")
    open_orders = client.open_orders("DOGEUSD1")
    print(f"open orders on DOGEUSD1 right now: {open_orders}")
