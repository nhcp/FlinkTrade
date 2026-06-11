#!/bin/bash
# FlinkTrade cron setup — installs jobs safely, no duplicates.
# Run once as the deploy user: bash deploy/setup_cron.sh

PROJ="/home/deploy/FlinkTrade"
PY="$PROJ/venv/bin/python"
LOG="$PROJ/logs"

mkdir -p "$LOG"

# Add a cron job only if that exact command is not already scheduled
add_if_missing() {
    local schedule="$1"
    local cmd="$2"
    local label="$3"
    if crontab -l 2>/dev/null | grep -qF "$cmd"; then
        echo "  already installed: $label"
    else
        (crontab -l 2>/dev/null; echo "# FlinkTrade — $label"; echo "$schedule $cmd") | crontab -
        echo "  added: $label"
    fi
}

echo "Installing FlinkTrade cron jobs..."

add_if_missing "0 1 * * 0" \
    "cd $PROJ && $PY retrain.py >> $LOG/retrain.log 2>&1" \
    "ML retraining — every Sunday 01:00 UTC"

add_if_missing "1 0 1 * *" \
    "cd $PROJ && $PY billing_cron.py >> $LOG/billing.log 2>&1" \
    "Monthly billing — 1st of month 00:01 UTC"

add_if_missing "0 8 * * *" \
    "cd $PROJ && $PY check_payments.py >> $LOG/payments.log 2>&1" \
    "Daily payment check — 08:00 UTC"

add_if_missing "0 3 * * *" \
    "cd $PROJ && $PY deploy/backup_db.py >> $LOG/backup.log 2>&1" \
    "Daily database backup — 03:00 UTC"

echo ""
echo "Current crontab:"
crontab -l
