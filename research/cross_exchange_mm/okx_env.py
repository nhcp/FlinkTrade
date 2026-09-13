"""Minimal .env loader for Bot 2's OKX credentials. No third-party
dependency, no credential ever leaves this directory or gets logged/printed
in full. THREE values required - OKX's auth scheme needs a passphrase set
at key-creation time, in addition to key/secret (verified in okx_rest.py's
docstring against OKX's own docs)."""
from pathlib import Path

HERE = Path(__file__).parent
ENV_FILE = HERE / ".env"


def load_credentials():
    if not ENV_FILE.exists():
        raise SystemExit(
            f"Missing {ENV_FILE}. Copy .env.example to .env in this directory and fill in "
            f"OKX_API_KEY / OKX_API_SECRET / OKX_PASSPHRASE before running anything here."
        )
    values = {}
    for line in ENV_FILE.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        values[k.strip()] = v.strip()
    api_key = values.get("OKX_API_KEY", "").strip()
    api_secret = values.get("OKX_API_SECRET", "").strip()
    passphrase = values.get("OKX_PASSPHRASE", "").strip()
    missing = [n for n, v in (("OKX_API_KEY", api_key), ("OKX_API_SECRET", api_secret),
                               ("OKX_PASSPHRASE", passphrase)) if not v]
    if missing:
        raise SystemExit(f"{ENV_FILE} exists but missing/empty: {', '.join(missing)}")
    return {"api_key": api_key, "api_secret": api_secret, "passphrase": passphrase}


def masked(value):
    if not value or len(value) < 8:
        return "****"
    return f"{value[:4]}...{value[-4:]}"
