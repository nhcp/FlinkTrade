#!/bin/bash
# FlinkTrade cron setup — wipes old FlinkTrade entries and installs clean ones.
# Run once as the deploy user: bash deploy/setup_cron.sh

PROJ="/home/deploy/FlinkTrade"
PY="$PROJ/venv/bin/python"
LOG="$PROJ/logs"

mkdir -p "$LOG"

echo "Removing old FlinkTrade cron entries..."
crontab -l 2>/dev/null | grep -v 'FlinkTrade' | crontab -

echo "Installing FlinkTrade cron jobs..."
(crontab -l 2>/dev/null; cat <<EOF
# FlinkTrade — ML retraining every Sunday 01:00 UTC
0 1 * * 0 cd $PROJ && $PY retrain.py >> $LOG/retrain.log 2>&1
# FlinkTrade — Monthly billing 1st of month 00:01 UTC
1 0 1 * * cd $PROJ && $PY billing_cron.py >> $LOG/billing.log 2>&1
# FlinkTrade — Daily payment check 08:00 UTC
0 8 * * * cd $PROJ && $PY check_payments.py >> $LOG/payments.log 2>&1
# FlinkTrade — Daily database backup 03:00 UTC
0 3 * * * cd $PROJ && $PY deploy/backup_db.py >> $LOG/backup.log 2>&1
EOF
) | crontab -

echo ""
echo "Current crontab:"
crontab -l
