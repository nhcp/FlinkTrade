#!/bin/bash
# ─────────────────────────────────────────────
#  run_dashboard.sh  —  Start the web dashboard
#  Open http://localhost:5000 in your browser
# ─────────────────────────────────────────────

cd "$(dirname "$0")"

# Activate virtual environment
if [ -f "venv/bin/activate" ]; then
  source venv/bin/activate
else
  echo "ERROR: Run setup.sh first"
  exit 1
fi

echo "Starting CryptoBot Dashboard..."
echo "Open: http://localhost:5000"
echo "Press Ctrl+C to stop"
echo ""

python3 main.py
