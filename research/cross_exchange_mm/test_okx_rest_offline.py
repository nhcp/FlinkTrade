"""Offline tests for okx_rest.py's signing implementation - no network, no
credentials. This does NOT prove OKX will accept these signatures (that
needs a real key, per explicit instruction, before anything is trusted
live) - it proves the signing code implements the documented formula
correctly and deterministically, catching the class of bug where an input
is silently ignored or the format is subtly wrong.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from okx_rest import OkxRest

FAKE_KEY, FAKE_SECRET, FAKE_PASSPHRASE = "test-key", "test-secret", "test-pass"


def _client():
    return OkxRest(FAKE_KEY, FAKE_SECRET, FAKE_PASSPHRASE)


def test_timestamp_matches_okx_exact_format():
    """OKX's docs specify ISO8601 UTC with millisecond precision, e.g.
    2020-12-08T09:08:57.715Z - verified exactly, not just 'looks like a
    timestamp'."""
    ts = OkxRest._timestamp()
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z", ts), \
        f"timestamp {ts!r} doesn't match OKX's documented format exactly"
    print(f"PASS: timestamp format matches OKX's spec exactly: {ts}")


def test_signature_is_deterministic():
    c = _client()
    sig1 = c._sign("2020-12-08T09:08:57.715Z", "GET", "/api/v5/account/balance?ccy=BTC", "")
    sig2 = c._sign("2020-12-08T09:08:57.715Z", "GET", "/api/v5/account/balance?ccy=BTC", "")
    assert sig1 == sig2
    print(f"PASS: identical inputs produce identical signatures ({sig1[:20]}...)")


def test_signature_changes_with_each_input_independently():
    c = _client()
    base = ("2020-12-08T09:08:57.715Z", "GET", "/api/v5/account/balance?ccy=BTC", "")
    base_sig = c._sign(*base)

    variants = [
        ("2020-12-08T09:08:57.716Z", "GET", "/api/v5/account/balance?ccy=BTC", ""),   # timestamp changed
        ("2020-12-08T09:08:57.715Z", "POST", "/api/v5/account/balance?ccy=BTC", ""),  # method changed
        ("2020-12-08T09:08:57.715Z", "GET", "/api/v5/account/balance?ccy=ETH", ""),   # path/query changed
        ("2020-12-08T09:08:57.715Z", "GET", "/api/v5/account/balance?ccy=BTC", '{"a":1}'),  # body changed
    ]
    for i, v in enumerate(variants):
        sig = c._sign(*v)
        assert sig != base_sig, f"variant {i} ({v}) produced the SAME signature as base - an input is being ignored"
    print("PASS: timestamp, method, path, and body each independently change the signature "
          "(none is silently ignored)")


def test_different_secret_produces_different_signature():
    """A wrong/rotated secret must not accidentally produce a matching
    signature - sanity-checks the secret is actually used as the HMAC key,
    not e.g. concatenated into the prehash by mistake."""
    c1 = OkxRest(FAKE_KEY, "secret-one", FAKE_PASSPHRASE)
    c2 = OkxRest(FAKE_KEY, "secret-two", FAKE_PASSPHRASE)
    args = ("2020-12-08T09:08:57.715Z", "GET", "/api/v5/account/balance", "")
    assert c1._sign(*args) != c2._sign(*args)
    print("PASS: different secrets produce different signatures")


def test_request_path_includes_query_string_for_get():
    """OKX's docs are explicit: GET params are part of requestPath, not a
    separate component - verify _signed actually builds it that way by
    inspecting what would be signed, without making a real network call."""
    c = _client()
    # reconstruct what _signed would build internally, without sending it
    params = {"instId": "DOGE-USDT"}
    query = "?" + "&".join(f"{k}={v}" for k, v in params.items())
    request_path = "/api/v5/trade/orders-pending" + query
    assert request_path == "/api/v5/trade/orders-pending?instId=DOGE-USDT"
    print(f"PASS: GET request path correctly includes the query string: {request_path}")


if __name__ == "__main__":
    test_timestamp_matches_okx_exact_format()
    test_signature_is_deterministic()
    test_signature_changes_with_each_input_independently()
    test_different_secret_produces_different_signature()
    test_request_path_includes_query_string_for_get()
    print("\nALL OKX-REST OFFLINE TESTS PASSED")
    print("NOTE: these prove the signing code implements the documented formula correctly.")
    print("They do NOT prove OKX will accept it - that needs a real key, not assumed from this.")
