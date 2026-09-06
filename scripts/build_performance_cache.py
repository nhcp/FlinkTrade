#!/usr/bin/env python3
"""
build_performance_cache.py — precompute /api/performance's pooled
MEXC+WEEX trade stats and cache them to data/performance_cache.json.

Run every 5 minutes via cron (cwd = repo root, matching every other
scripts/*.py cron job):
  */5 * * * * cd /home/deploy/FlinkTrade && venv/bin/python scripts/build_performance_cache.py >> logs/performance_cache.log 2>&1

Why 5 minutes: the underlying data (paper_trade_events.csv /
paper_trade_adjustments.csv for both crypto_mm_mexc and crypto_mm_weex)
only changes once an hour, at :05, via those repos' own paper_trade.py
cron jobs (which also run the adjustment model). 5 minutes is a safety
margin under that cadence, not a freshness requirement — api_performance()
used to recompute this from scratch on every HTTP request (7-15+s, ~22k+
pooled round trips and growing), which is what this cache replaces.
"""
import sys

sys.path.insert(0, '.')

from datetime import datetime, timezone
from app.performance_data import write_performance_cache


def main():
    data = write_performance_cache()
    print(f"[{datetime.now(timezone.utc).isoformat()}] wrote performance cache: "
          f"{data['total_trades']} pooled trades, {data['adjusted_trades_n']} settled")


if __name__ == '__main__':
    main()
