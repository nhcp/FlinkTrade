# FlinkTrade — Claude Code Instructions

## CRITICAL: Bot restarts
NEVER run `sudo systemctl restart flinktrade-bot` directly.
Always use:
```
bash scripts/safe_restart.sh
```
This creates a timestamped backup of state.json before every restart.
Direct restarts have caused state.json to be overwritten, losing hundreds of trades.

## CRITICAL: After git pull on server
Always restart BOTH services:
```
sudo systemctl restart flinktrade-bot flinktrade.service
```
Gunicorn (flinktrade.service) keeps old code in memory until restarted.
Restarting only flinktrade-bot leaves the web UI serving stale code.

## State.json is not in git
`data/` is gitignored — state.json cannot be recovered from git.
Only protection is `/home/deploy/backups/` (runs every 6 hours via cron).
If state.json is lost, restore with:
```
cp /home/deploy/backups/state_YYYYMMDD_HHMMSS.json data/strategy_lab/state.json
sudo systemctl restart flinktrade-bot
```

## Server
- Host: deploy@167.233.85.154
- Path: /home/deploy/FlinkTrade
- Services: flinktrade-bot (bot), flinktrade.service (gunicorn/web)
- Backups: /home/deploy/backups/ (every 6h, 7 days kept)
