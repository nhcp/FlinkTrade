#!/bin/bash
# ─────────────────────────────────────────────
#  stop_bot.sh  —  Safely stop the trading bot
# ─────────────────────────────────────────────

cd "$(dirname "$0")"

if [ ! -f "data/bot.pid" ]; then
  echo "Bot is not running"
  exit 0
fi

PID=$(cat data/bot.pid)

if kill -0 "$PID" 2>/dev/null; then
  kill "$PID"
  rm data/bot.pid
  echo "Bot stopped (PID $PID)"
else
  rm data/bot.pid
  echo "Bot was not running (stale PID removed)"
fi
