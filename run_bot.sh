#!/bin/bash
# ─────────────────────────────────────────────
#  run_bot.sh  —  Start the auto-trading bot
#  Runs in background, logs to data/bot.log
# ─────────────────────────────────────────────

cd "$(dirname "$0")"

if [ -f "venv/bin/activate" ]; then
  source venv/bin/activate
else
  echo "ERROR: Run setup.sh first"
  exit 1
fi

# Don't start if already running
if [ -f "data/bot.pid" ]; then
  PID=$(cat data/bot.pid)
  if kill -0 "$PID" 2>/dev/null; then
    echo "Bot is already running (PID $PID)"
    echo "Run stop_bot.sh to stop it first"
    exit 1
  else
    rm data/bot.pid  # stale PID file
  fi
fi

echo "Starting CryptoBot auto-trader..."
echo "Logs: data/bot.log"
echo "Stop: bash stop_bot.sh"
echo ""

# Run in background, redirect output to log
nohup python3 bot.py >> data/bot.log 2>&1 &
echo $! > data/bot.pid

echo "Bot started (PID $!)"
echo "Watch logs: tail -f data/bot.log"
