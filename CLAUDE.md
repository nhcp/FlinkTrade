# FlinkTrade — Claude Code Instructions

## CRITICAL: Bot restarts
NEVER run `sudo systemctl restart flinktrade-bot` directly.
Always use:
```bash
bash scripts/safe_restart.sh
```
This creates a timestamped backup of state.json before every restart.
Skipping this caused loss of ~100 trades (Incident 1, June 13 2026).

## CRITICAL: After any code change — restart BOTH services
```bash
sudo systemctl restart flinktrade-bot flinktrade.service
```
`safe_restart.sh` only restarts `flinktrade-bot`. Gunicorn (flinktrade.service) keeps old
code in memory until restarted. Failing to restart Flask caused Incident 2 (June 14 2026):
dashboard showed 0 trades even though state.json was intact throughout.

## Deploy sequence — always follow this order
```bash
# Step 1: manual backup first
cp data/strategy_lab/state.json data/strategy_lab/state_pre_deploy_$(date +%Y%m%d_%H%M%S).json
# Step 2: pull code
git pull origin main
# Step 3: restart bot (backs up again automatically)
bash scripts/safe_restart.sh
# Step 4: restart Flask — DO NOT SKIP
sudo systemctl restart flinktrade.service
```

## State.json is not in git
`data/` is gitignored — state.json cannot be recovered from git.
Backups: `data/strategy_lab/state_backup_YYYYMMDD_HHMMSS.json` (auto every 6 hours via cron).
If state.json is lost:
```bash
cp data/strategy_lab/state_backup_YYYYMMDD_HHMMSS.json data/strategy_lab/state.json
bash scripts/safe_restart.sh
```
Backup system confirmed working June 14 2026 — 12 backups found spanning Jun 13–14.

## Server
- Host: deploy@167.233.85.154
- Path: /home/deploy/FlinkTrade
- Services: flinktrade-bot (bot), flinktrade.service (gunicorn/web)
- Backups: data/strategy_lab/state_backup_*.json (every 6h, 7 days kept)
- Bot logs: `sudo journalctl -u flinktrade-bot -f`

---

## Strategy Lab — current state (June 14 2026)
- **58 paper strategies** running (was 20 before June 14 expansion)
- **$1,000 MAX_NOTIONAL** per strategy (fixed June 14 — was $3,000 for most)
- State file: `data/strategy_lab/state.json`

### Strategy status
- Active (all 10 fixes applied): 46 strategies
- Excluded (skipped all fixes): S6, S9, S18, S20, S27, S28
- Auto-paused (model not ready): S33, S34, S43, S51
  - S33/S34: trained on broken pipeline, not production-ready
  - S43: LightGBM model missing (data/ml_model_lgbm.pkl never trained)
  - S51: 1H model missing (data/ml_model_1h.pkl never created)
- Trailing stop active: S3, S36, S57 ONLY (1H signal strategies)

### Key constants in strategy_lab.py (as of June 14 2026)
- `TRAILING_KEEP_IDS = {3, 36, 57}` — trailing ON only for these; all 5m strategies: OFF
- `ATR_MIN_ENTRY = 150.0` — skip entry when 5m ATR < $150
- `TIME_STOP_CANDLES = 6` — ML strategies force-close after 30 minutes
- `ML_STRATEGY_IDS` — all XGBoost/RF/GB strategy IDs (34 strategies)
- `_MAKER_NEW_IDS` — 52 strategies using maker limit-order entry
- `_EXCLUDED_IDS = {6, 9, 18, 20, 27, 28}` — skip regime + ATR filters
- `SL_TP_BY_TYPE` — ml:1.2/2.4, trend:1.5/4.5, mean_rev:1.0/1.5, breakout:1.5/3.0, htf:2.0/4.0
- SL floor: max(atr × multiplier, $50) — was $0.50 before June 14

### strategy_lab.py line count: 3,079 (was 2,951). Syntax verified OK.

---

## 10 fixes deployed June 14 2026 — all verified live on server

| Fix | What changed |
|-----|-------------|
| Fix 1 | Type-based SL/TP via STRATEGY_TYPE + SL_TP_BY_TYPE dicts. SL floor $0.50→$50. Trailing removed from all 5m strategies (TRAILING_SKIP_IDS → TRAILING_KEEP_IDS). |
| Fix 2 | Maker limit-order entry for 52 strategies (_MAKER_NEW_IDS). S5 stays taker. S30/S40 unchanged (existing maker). |
| Fix 3 | qty = MAX_NOTIONAL/price directly. Dead risk_amt/sl_dist formula removed. |
| Fix 4 | Macro regime filter: block SELL when 1H EMA9 > EMA21 (from _regime_cache). BUY always passes. |
| Fix 5 | ATR entry filter: skip signal when ATR < $150 for non-excluded strategies. |
| Fix 6 | Enhanced trade logging: atr_at_entry, sl/tp_multiplier, maker_entry, regime, ema9/21_1h_at_entry, funding_rate_at_entry stored on every trade open. |
| Fix 7 | ML time stop: positions in ML_STRATEGY_IDS force-close after 6 candles (30 min). |
| Fix 8 | Maker fill check (_check_and_fill_maker_order) runs before SL/TP check each tick for all _MAKER_NEW_IDS. |
| Fix 9 | Funding direction bug fixed: removed abs(). LONG pays when rate>0; SHORT receives. Rate stored at entry, used at exit. funding_received_usd field added to closed trades. |
| Fix 10 | New SL/TP label distribution confirmed: BUY 25% / SELL 25% / HOLD 50%. Models NOT retrained. |

## Fix 10 — DO NOT RETRAIN UNTIL APPROVED
Old labels: BUY 6% / SELL 6.6% / HOLD 87.4% — spike-biased, model learned to predict nothing.
New labels: BUY 25% / SELL 25% / HOLD 50% — perfectly balanced, 4× more training signal.
Retraining gated on 30 days clean data from June 14 fixes (target: mid-July 2026).
DO NOT run retrain.py with new label logic until explicitly approved by user.
Sunday cron (retrain.py) still runs with OLD labels — do not modify retrain.py yet.

---

## Cost structure (live as of June 14 2026)
- Taker round-trip: $2.90 at $1,000 notional (fees 0.075%×2 + slippage 0.05%×2 + spread 0.02%×2)
- Maker round-trip: $1.80 at $1,000 notional (after Fix 2)
- Break-even BTC move: $185.60 taker / $115.00 maker
- NOTE: old roadmap stated $62 break-even — THIS WAS WRONG. Correct is $185.60 at any notional.
- Median 5m BTC move: $30-50 — still below break-even, signal quality is the real fix

## ML pipeline — current state
- XGBoost: 18.87% honest accuracy (walk-forward). Old 84.68% was fake (random split leakage).
- Labels: "first event wins ±0.5%" — broken (spike bias). Fix 10 pending approval.
- Retrain cron: every Sunday 01:00 UTC — running with OLD labels until Fix 10 approved.

## Next task — do not change code until mid-July 2026
Let all 58 strategies run undisturbed for 30 days collecting clean trade data.
Next code session: Fix 10 retraining (P2a) + locked holdout partition (Prompt 2.5).
Full v2 plan: see docs/roadmap.md (v6.0 — authoritative source for all roadmap detail).
