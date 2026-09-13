"""Minimal .env loader for Bot 1 live v3. No third-party dependency, no
credential ever leaves this directory or gets logged/printed in full."""
from pathlib import Path

HERE = Path(__file__).parent
ENV_FILE = HERE / ".env"


def load_credentials():
    if not ENV_FILE.exists():
        raise SystemExit(
            f"Missing {ENV_FILE}. Copy .env.example to .env in this directory and fill in "
            f"MEXC_LIVE_API_KEY / MEXC_LIVE_API_SECRET before running anything here."
        )
    values = {}
    for line in ENV_FILE.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        values[k.strip()] = v.strip()
    api_key = values.get("MEXC_LIVE_API_KEY", "").strip()
    api_secret = values.get("MEXC_LIVE_API_SECRET", "").strip()
    if not api_key or not api_secret:
        raise SystemExit(
            f"{ENV_FILE} exists but MEXC_LIVE_API_KEY / MEXC_LIVE_API_SECRET are missing or empty."
        )
    return {"api_key": api_key, "api_secret": api_secret}


def masked(value):
    """For logging/printing only — never the full key/secret."""
    if not value or len(value) < 8:
        return "****"
    return f"{value[:4]}...{value[-4:]}"
