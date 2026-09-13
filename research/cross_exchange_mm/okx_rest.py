#!/usr/bin/env python3
"""Minimal signed OKX v5 REST client for Bot 2.

Signing scheme verified against OKX's own docs before writing this (not
assumed): pre-hash string = timestamp + METHOD(uppercase) + requestPath
(query string included for GET) + body (JSON string, empty for POST-less
GET), signed as base64(HMAC-SHA256(secret, prehash)). Required headers:
OK-ACCESS-KEY, OK-ACCESS-SIGN, OK-ACCESS-TIMESTAMP (ISO8601 UTC with
milliseconds, e.g. 2020-12-08T09:08:57.715Z), OK-ACCESS-PASSPHRASE - OKX
requires a passphrase set at key-creation time as a THIRD credential
alongside key/secret, unlike MEXC's two-value scheme. Server rejects a
request if the timestamp is off by more than 30s from OKX's clock.

Endpoints used here, each a standard, well-documented OKX v5 path:
  GET  /api/v5/public/time           - unsigned, clock-skew check
  GET  /api/v5/public/instruments    - unsigned, min size / tick size (already used, no client needed)
  GET  /api/v5/account/balance       - signed, balances (connectivity + auth check)
  GET  /api/v5/trade/orders-pending  - signed, open orders for an instrument
  POST /api/v5/trade/order           - signed, place an order
  GET  /api/v5/trade/order           - signed, order details/status
  POST /api/v5/trade/cancel-order    - signed, cancel one order

NOT YET VERIFIED LIVE: this file has never made a real authenticated call -
there is no OKX API key yet. Signing is implemented per the documented
formula and is internally testable (determinism, header shape) but a real
auth success/failure has not been observed. Do not treat this as
functionally proven until it's run once against the real API, same
standard MEXC's client was held to.
"""
import time
import hmac
import hashlib
import base64
import json
from datetime import datetime, timezone
import requests

BASE_URL = "https://www.okx.com"


class OkxRestError(Exception):
    pass


class OkxRest:
    def __init__(self, api_key, api_secret, passphrase, timeout=10):
        self.api_key = api_key
        self.api_secret = api_secret.encode()
        self.passphrase = passphrase
        self.timeout = timeout
        self.session = requests.Session()

    @staticmethod
    def _timestamp():
        # ISO8601 UTC, millisecond precision, exact format OKX's docs specify
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + \
            f"{datetime.now(timezone.utc).microsecond // 1000:03d}Z"

    def _sign(self, timestamp, method, request_path, body_str):
        prehash = timestamp + method.upper() + request_path + body_str
        digest = hmac.new(self.api_secret, prehash.encode(), hashlib.sha256).digest()
        return base64.b64encode(digest).decode()

    def _signed(self, method, path, params=None, body=None):
        query = ""
        if params:
            query = "?" + "&".join(f"{k}={v}" for k, v in params.items())
        request_path = path + query
        body_str = json.dumps(body) if body else ""
        timestamp = self._timestamp()
        signature = self._sign(timestamp, method, request_path, body_str)
        headers = {
            "OK-ACCESS-KEY": self.api_key,
            "OK-ACCESS-SIGN": signature,
            "OK-ACCESS-TIMESTAMP": timestamp,
            "OK-ACCESS-PASSPHRASE": self.passphrase,
            "Content-Type": "application/json",
        }
        url = f"{BASE_URL}{request_path}"
        resp = self.session.request(method, url, headers=headers,
                                     data=body_str if body_str else None, timeout=self.timeout)
        try:
            data = resp.json()
        except ValueError:
            raise OkxRestError(f"non-JSON response, HTTP {resp.status_code}: {resp.text[:300]}")
        if resp.status_code != 200 or data.get("code") not in ("0", None):
            raise OkxRestError(f"HTTP {resp.status_code} code={data.get('code')}: {data}")
        return data

    # --- unsigned ---
    def server_time(self):
        r = self.session.get(f"{BASE_URL}/api/v5/public/time", timeout=self.timeout)
        return r.json()

    def clock_skew_ms(self):
        local_before = int(time.time() * 1000)
        server = int(self.server_time()["data"][0]["ts"])
        local_after = int(time.time() * 1000)
        local_mid = (local_before + local_after) // 2
        return server - local_mid

    # --- signed, read ---
    def balance(self, ccy=None):
        params = {"ccy": ccy} if ccy else None
        return self._signed("GET", "/api/v5/account/balance", params)

    def open_orders(self, inst_id):
        return self._signed("GET", "/api/v5/trade/orders-pending", {"instId": inst_id})

    def order_status(self, inst_id, ord_id=None, cl_ord_id=None):
        params = {"instId": inst_id}
        if ord_id:
            params["ordId"] = ord_id
        elif cl_ord_id:
            params["clOrdId"] = cl_ord_id
        else:
            raise ValueError("need ord_id or cl_ord_id")
        return self._signed("GET", "/api/v5/trade/order", params)

    # --- signed, write ---
    def place_order(self, inst_id, side, ord_type, sz, px=None, td_mode="cash", cl_ord_id=None):
        """ord_type: 'limit' | 'market' | 'post_only' etc. td_mode='cash' for spot."""
        body = {"instId": inst_id, "tdMode": td_mode, "side": side, "ordType": ord_type, "sz": str(sz)}
        if px is not None:
            body["px"] = str(px)
        if cl_ord_id:
            body["clOrdId"] = cl_ord_id
        return self._signed("POST", "/api/v5/trade/order", body=body)

    def cancel_order(self, inst_id, ord_id=None, cl_ord_id=None):
        body = {"instId": inst_id}
        if ord_id:
            body["ordId"] = ord_id
        elif cl_ord_id:
            body["clOrdId"] = cl_ord_id
        else:
            raise ValueError("need ord_id or cl_ord_id")
        return self._signed("POST", "/api/v5/trade/cancel-order", body=body)


if __name__ == "__main__":
    # Connectivity smoke test - read-only, places nothing. Run once the
    # .env key exists to confirm signing/auth work before anything else.
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    import okx_env
    creds = okx_env.load_credentials()
    print(f"Using key {okx_env.masked(creds['api_key'])}")
    client = OkxRest(creds["api_key"], creds["api_secret"], creds["passphrase"])
    skew = client.clock_skew_ms()
    print(f"clock skew vs OKX server: {skew}ms (30000ms tolerance)")
    bal = client.balance()
    print(f"balance fetch OK: {bal}")
    oo = client.open_orders("DOGE-USDT")
    print(f"open orders on DOGE-USDT right now: {oo}")
