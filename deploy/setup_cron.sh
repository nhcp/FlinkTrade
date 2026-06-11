#!/bin/bash
# FlinkTrade cron setup — run once as the deploy user on the server.
# Removes any existing FlinkTrade cron entries and installs fresh ones.
set -e

PROJ="/home/deploy/FlinkTrade"
VENV="$PROJ/venv/bin/activate"
LOG="$PROJ/logs"

mkdir -p "$LOG"

(crontab -l 2>/dev/null | grep -v '# FlinkTrade' | grep -v "FlinkTrade/"; cat <<EOF
# FlinkTrade — ML retraining every Sunday 01:00 UTC
0 1 * * 0 cd $PROJ && source $VENV && python retrain.py >> $LOG/retrain.log 2>&1
# FlinkTrade — Monthly billing 1st of month 00:01 UTC
1 0 1 * * cd $PROJ && source $VENV && python billing.py >> $LOG/billing.log 2>&1
# FlinkTrade — Daily payment check 08:00 UTC
0 8 * * * cd $PROJ && source $VENV && python check_payments.py >> $LOG/payments.log 2>&1
# FlinkTrade — Daily database backup 03:00 UTC
0 3 * * * cd $PROJ && source $VENV && python backup_db.py >> $LOG/backup.log 2>&1
EOF
) | crontab -

echo "Cron jobs installed:"
crontab -l | grep -E '(FlinkTrade|retrain|billing|payments|backup)'
