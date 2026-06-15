#!/bin/bash
# Safe restart — always backs up state.db (or state.json during migration) first.
# Usage: bash scripts/safe_restart.sh

echo "=== FlinkTrade Safe Restart ==="
echo "Step 1: Backing up state..."

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
DB_FILE="data/strategy_lab/state.db"
JSON_FILE="data/strategy_lab/state.json"

if [ -f "$DB_FILE" ]; then
    BACKUP_PATH="data/strategy_lab/state_backup_${TIMESTAMP}.db"
    python3 -c "
import sqlite3, sys
src = sqlite3.connect('$DB_FILE', timeout=30)
dst = sqlite3.connect('$BACKUP_PATH')
src.backup(dst)
dst.close(); src.close()
print('Backup OK')
"
    if [ $? -ne 0 ]; then
        echo "ERROR: SQLite backup failed. Aborting restart."
        exit 1
    fi
    echo "Backup created: $BACKUP_PATH"
elif [ -f "$JSON_FILE" ]; then
    BACKUP_PATH="data/strategy_lab/state_backup_${TIMESTAMP}.json"
    cp "$JSON_FILE" "$BACKUP_PATH"
    if [ $? -ne 0 ]; then
        echo "ERROR: JSON backup failed. Aborting restart."
        exit 1
    fi
    echo "Backup created: $BACKUP_PATH"
else
    echo "No state file found — fresh install, proceeding."
fi

echo "Step 2: Restarting bot..."
sudo systemctl restart flinktrade-bot

echo "Step 3: Verifying restart..."
sleep 3
sudo systemctl status flinktrade-bot --no-pager | head -5

echo "=== Restart complete. State backed up at ${BACKUP_PATH:-none} ==="
