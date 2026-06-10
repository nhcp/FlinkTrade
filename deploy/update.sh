#!/bin/bash
# deploy/update.sh  —  Pull latest code and restart all services
# Run on the VPS: bash deploy/update.sh

set -euo pipefail
APP_DIR="/opt/cryptobot"

echo "=== CryptoBot Pro — Deploy Update ==="
cd "$APP_DIR"

echo "→ Pulling latest code..."
git pull origin main

echo "→ Installing dependencies..."
source venv/bin/activate
pip install -r requirements.txt --quiet

echo "→ Reloading systemd..."
systemctl daemon-reload

echo "→ Restarting services..."
systemctl restart cryptobot
sleep 2
systemctl restart cryptobot-bot

echo ""
echo "=== Status ==="
systemctl status cryptobot     --no-pager -l | grep -E 'Active|Main|Error' | head -3
systemctl status cryptobot-bot --no-pager -l | grep -E 'Active|Main|Error' | head -3

echo ""
echo "✓ Update complete."
echo "  Logs: journalctl -u cryptobot -f"
echo "        journalctl -u cryptobot-bot -f"
