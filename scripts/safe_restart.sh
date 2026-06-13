#!/bin/bash
# Safe restart — always backs up state.json first
# Usage: bash scripts/safe_restart.sh

echo "=== FlinkTrade Safe Restart ==="
echo "Step 1: Backing up state.json..."

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_PATH="data/strategy_lab/state_backup_${TIMESTAMP}.json"

cp data/strategy_lab/state.json "$BACKUP_PATH"

if [ $? -eq 0 ]; then
    echo "Backup created: $BACKUP_PATH"
else
    echo "ERROR: Backup failed. Aborting restart."
    exit 1
fi

echo "Step 2: Restarting bot..."
sudo systemctl restart flinktrade-bot

echo "Step 3: Verifying restart..."
sleep 3
sudo systemctl status flinktrade-bot --no-pager | head -5

echo "=== Restart complete. State backed up at $BACKUP_PATH ==="
