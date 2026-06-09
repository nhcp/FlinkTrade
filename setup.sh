#!/bin/bash
# ─────────────────────────────────────────────
#  setup.sh  —  Run this ONCE to install everything
#  Usage: bash setup.sh
# ─────────────────────────────────────────────

set -e  # Stop if any command fails

echo "============================================"
echo "  CryptoBot Pro — Setup"
echo "============================================"

# 1. Check Python
echo "[1/4] Checking Python..."
if ! command -v python3 &>/dev/null; then
  echo "ERROR: Python3 not found. Install it first."
  exit 1
fi
python3 --version

# 2. Create virtual environment
echo "[2/4] Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
echo "[3/4] Installing Python packages..."
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "  ✓ flask, requests, pandas, numpy installed"

# 4. Create data directory
echo "[4/4] Setting up data directory..."
mkdir -p data
echo "  ✓ data/ directory ready"

echo ""
echo "============================================"
echo "  Setup complete!"
echo ""
echo "  Next steps:"
echo "  1. Run the dashboard:  bash run_dashboard.sh"
echo "  2. Run the bot:        bash run_bot.sh"
echo "  3. Open browser:       http://localhost:5000"
echo "============================================"
