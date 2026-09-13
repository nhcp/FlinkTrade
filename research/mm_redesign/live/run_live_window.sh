#!/bin/bash
# Scheduled live-quoting window wrapper. Runs the SAME pre-flight checks done
# manually before every launch so far - fresh balance/open-orders/HALT state -
# and ABORTS rather than launching if anything looks off. Never clears a
# pre-existing HALT itself; that stays a human decision.
#
# Usage: run_live_window.sh <duration_seconds> <window_label>
set -euo pipefail
cd "$(dirname "$0")"

DURATION="${1:?duration_seconds required}"
LABEL="${2:?window_label required}"
TS=$(date -u +%Y%m%dT%H%M%SZ)
OUT="logs/window_${LABEL}_${TS}.log"
mkdir -p logs

{
  echo "=== scheduled window '$LABEL' preflight at $(date -u +%Y-%m-%dT%H:%M:%SZ) ==="

  if [ -f HALT ]; then
    echo "ABORT: HALT file present - not launching. Investigate and clear manually before the next window."
    exit 1
  fi

  ../.venv/bin/python3 - <<'PYEOF'
import sys
sys.path.insert(0, ".")
import mexc_env
from mexc_rest import MexcRest, MexcRestError

creds = mexc_env.load_credentials()
client = MexcRest(creds["api_key"], creds["api_secret"])

oo = client.open_orders("DOGEUSD1")
if oo:
    print(f"ABORT: unexpected pre-existing open orders: {oo}")
    sys.exit(1)

acct = client.account()
bal = {b["asset"]: float(b["free"]) for b in acct["balances"]}
usd1 = bal.get("USD1", 0.0)
print(f"preflight OK: open_orders=[] USD1_free={usd1}")
if usd1 < 2.0:
    print(f"ABORT: USD1 balance {usd1} below quote size - not launching.")
    sys.exit(1)
PYEOF

  echo "=== preflight passed, launching ${DURATION}s live window ==="
  exec ../.venv/bin/python3 quoter_live.py --live --duration "$DURATION"
} > "$OUT" 2>&1
