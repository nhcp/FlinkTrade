# FlinkTrade Development Roadmap v8.1
*Verified by: Claude Code + Claude/Anthropic + ChatGPT + Gemini 2.5 Thinking*
*Version 8.1 — June 19 2026. Phase 0 Step 1 complete: retrain.py cron
disabled and verified, retrain.py file audit confirmed, S7/S9 duplicate
resolved into deliberate confidence-threshold comparison. Adds: strategy
source/family tracking table (S1-S6/S8/S10 origin pending verification),
bot count growth projection (~18-22 ceiling, family-gated).*

---

# PART 1 — SERVER AND INFRASTRUCTURE

## Server
- Hetzner 167.233.85.154, user: deploy, path: /home/deploy/FlinkTrade
- Stack: Python Flask + Gunicorn + Nginx + Cloudflare + Fail2ban + systemd
- GitHub: github.com/nhcp/FlinkTrade (private)
- URL: flinktrade.com/strategy-lab
- Database: SQLite WAL mode (replaced state.json June 15 2026 — no more write race)

## Two services — BOTH must restart after any code change
```bash
bash scripts/safe_restart.sh          # restarts flinktrade-bot
sudo systemctl restart flinktrade.service  # restarts web UI
```
CRITICAL: safe_restart.sh only restarts the bot. Always restart flinktrade.service
separately after Flask/template changes or dashboard shows stale data.

## Cron jobs
- Every Sunday 01:00 UTC: retrain.py — **DISABLED June 19 2026** pending
  Phase 0 retrain. Confirmed via crontab -l: line commented out with
  inline note ("DISABLED 2026-06-19 — pending Phase 0 model retrain, see
  CLAUDE.md Fix 10. Re-enable by removing this line and the leading '# '").
  Root cause for disabling: gate (MIN_ACCURACY=0.55 at line 56, enforced
  311-314) is real and functional but measures global 3-class accuracy,
  not BUY/SELL precision — with the label set ~87% HOLD, a model could
  trivially clear 55% by leaning HOLD while having no real skill on the
  classes that matter. Would have silently overwritten the live
  data/ml_model.pkl (used by S7/S9) with another instance of the same
  flawed methodology, unrelated to when Phase 0's model is actually ready.
- Every 1st month 00:01 UTC: billing_cron.py — confirmed intact
- Every day 08:00 UTC: check_payments.py — confirmed intact
- Every 6 hours: deploy/backup_db.py — confirmed intact
- Every 5 minutes: scripts/collect_oi_funding.py (started June 13 2026) —
  confirmed intact

## Backup convention
- state_backup_YYYYMMDD_HHMMSS.db — automatic 6-hourly SQLite backups
- state_pre_restructure_YYYYMMDD_HHMMSS.db — created before major changes
- Use python sqlite3.backup() API — NOT cp (cp only copies 4K base file, misses WAL)

## Regime filter system (documented June 19 2026 after live debugging)

The bot classifies the market into one of three regimes every tick based on
1H ADX: trending, ranging, transition. Each strategy is only evaluated if its
ID is in the regime's allow-list:

```
REGIME_RANGING   = {2}                          # Grid only
REGIME_ALWAYS    = {3, 5, 6}                     # Sentiment, DCA, RSI Mean Rev
REGIME_TRENDING  = (implicit — all trend strategies)
REGIME_TRANSITION = {1, 3, 4, 5, 6, 7, 9, 10}     # NOTE: excludes 8 (intentional)
```

**S8 is deliberately excluded from REGIME_TRANSITION.** S8 (Pure Trend 1H) is
kept as the simplest possible trend benchmark — pure EMA crossover + ADX>20 +
volume filter, no other logic. By leaving it trending-only while S1/S4/S7/S9/S10
are active in both trending AND transition regimes, this creates a free natural
A/B test: once enough trades accumulate, compare S8 (trending-only) against the
other five (trending+transition) to see whether trading the transition regime
adds genuine edge or just adds noise. Documented in-code as intentional —
do not "fix" this asymmetry without re-running that comparison first.

**_EXCLUDED_IDS gates TWO unrelated filters simultaneously** — documented
after this caused a real bug on June 19 2026 (see Incident 8):
1. ATR entry filter (~line 2935) — skip entry when market is too quiet
2. Macro SELL-block filter (~line 2955) — block SELL when 1H EMA9>EMA21
Adding a strategy ID here exempts it from BOTH at once, even if only one
exemption was intended. Currently empty by design — read the inline comment
before changing it again.

---

# PART 2 — CURRENT 10 STRATEGIES (June 16 2026)

All previous 58 strategies reduced to 10 core strategies on June 15 2026.
48 strategies deleted after full audit and 4-AI review confirmed they were:
- Pure 5m ML strategies with 2-6% win rate (structurally unviable)
- Duplicates of same directional bet on same 5m data
- Generating correlated losses with no diversification benefit

## Why 5m is structurally dead
Median 5m BTC move: $30-50
Break-even move needed (maker): $115
Gap: cost is 3-6× the typical move
No ML improvement can fix a structural math problem.

## Cost structure
- Taker round-trip: $2.90 per trade ($1,000 notional)
- Maker round-trip: $1.80 per trade ($1,000 notional)
- Break-even 5m: $185 (taker) / $115 (maker) — median move $40 — unviable
- Break-even 1H: $185 — median move $600 — viable (81% of move available)
- Break-even 4H: $185 — median move $2,000 — very viable

## The 10 active strategies

| New # | Name | Timeframe | Type | Signal | Status |
|---|---|---|---|---|---|
| S1 | EMA Trend 1H | 1H | Trend | EMA9/21 pullback + EMA200 + ADX>20 | Active |
| S2 | Grid Trading | N/A | Grid | 10 levels ±1.0%, $100/level, ADX<25 | Active |
| S3 | Sentiment Contrarian | Multi | Sentiment | F&G <20/>80 + MACD, 48H hold, 5% TP | Active |
| S4 | SuperTrend EMA | 15m | Trend | SuperTrend(10,2.0) + EMA21 + ADX>20 | Active |
| S5 | DCA Bot | 4H | DCA | $500 BUY every 4H, exit +2%/-1.5% | Active |
| S6 | BTC RSI Mean Reversion | 1H | Mean Rev | RSI<30 BUY />70 SELL + ADX<25 | Active |
| S7 | Maker Orders ML | 1H | ML | XGBoost ≥58%, maker limit entry | PAUSED |
| S8 | Pure Trend 1H | 1H | Trend | EMA9/21 crossover + ADX>20 + vol>1.3× | Active |
| S9 | Maker ML | 1H | ML | XGBoost ≥58%, maker limit entry | Active |
| S10 | Momentum 1H | 1H | Momentum | 1H return >0.7% + vol + 4H direction | Active |

## Strategy details

### S1 — EMA Trend 1H
- Signal changed from crossover to pullback (June 15 2026)
- New condition: price > EMA9 AND EMA9 > EMA21 AND EMA9 slope positive
  AND price pulls back to touch EMA21 AND ADX(14) > 20
- Keep EMA200 direction filter
- Expected: 1-2 signals per week instead of 0

### S2 — Grid Trading
- Changed June 15 2026: $25/level → $100/level, 20 levels → 10, ±0.5% → ±1.0%
- Added ADX(14) < 25 pause filter (grid destroyed in trending markets)
- At $1,000 total capital, grid is proof-of-concept only
- Needs $5,000-10,000 deployed for meaningful returns
- 100% win rate in testing — correct behavior in ranging markets

### S3 — Sentiment Contrarian
- Changed June 15 2026: max_hours 16 → 48, added 5% fixed TP, added 24H cooldown
- Root problem fixed: MACD was generating 20 trades from 1 daily F&G signal
- 24H cooldown = only 1 entry per F&G extreme event
- 48H hold = gives reversal time to develop (was cutting too early)
- 5% TP = matches typical F&G extreme bounce size (8-15% moves common)
- F&G IS a real signal at extremes — the hold time was wrong not the signal

### S4 — SuperTrend EMA
- Changed June 15 2026: moved from 5m to 15m, multiplier 3.0 → 2.0
- 5m volume spike replaced with: 15m volume > 20-period volume SMA
- Added ADX(14) > 20 on 1H as prerequisite
- Expected: 5× more signals at same quality level
- GPT, Gemini, Claude Code all rated this highest near-term potential

### S5 — DCA Bot
- Changed June 15 2026: DCA amount $100 → $500 per entry
- Added safety rule: if unrealized loss across all DCA positions > $150, stop new entries
- Keep 4H interval, keep +2%/-1.5% exits
- Best performing strategy consistently (100% win rate)
- Risk: works in uptrends, destroys capital in sustained downtrends

### S6 — BTC RSI Mean Reversion (REPLACED from Stat Arb BTC/ETH)
- Old S6 Stat Arb had 20% win rate — structurally broken
- BTC/ETH correlation 0.85-0.95 means divergences are structural not temporary
- New signal: RSI(14) < 30 on 1H → BUY, RSI(14) > 70 → SELL
- Filter: ADX(14) < 25 (mean reversion only works in ranging markets)
- SL = 1.5×ATR, TP = 3.0×ATR (R:R = 1:2)
- Max hold: 24H
- Coins: BTC only

### S7 — Maker Orders ML (PAUSED)
- Paused June 15 2026 — awaiting 1H ML retrain
- Current model: 18.87% accuracy on 5m data = 33% win rate = cannot recover
- Will be activated after ML retrain on 1H data
- Post-retrain target: 40-45% directional precision, confidence threshold 70%

### S8 — Pure Trend 1H
- Changed June 15 2026: added ADX(14) > 20 prerequisite
- Added volume > 1.3× 20-period average at crossover
- Kept EMA 9/21 crossover and EMA200 filter
- Purpose: benchmark for pure rule-based 1H trend following

### S9 — Maker ML
- Changed June 15 2026: removed from ML_STRATEGY_IDS (time stop was killing wins)
- SL/TP changed: (1.2, 2.4) → (1.0, 3.0) for 3:1 R:R
- max_hours: 6 → 12 (let trades develop)
- Maker fill threshold: $0.50 → $1.00 through limit price (reduce adverse selection)
- Math: 60% win rate × 3:1 R:R = 0.60×3 - 0.40×1 = +1.4 EV per trade ✅
- Most important ML fix — 60% win rate was being destroyed by time stop

### S10 — Momentum 1H
- Changed June 15 2026: threshold 1.0% → 0.7%
- Added volume confirmation: 1H volume > 1.5× 20-period average
- Added 4H direction filter: only enter in direction of 4H EMA 9/21
- Extended max_hours: 2 → 4
- Was never firing at 1% threshold — 0.7% fires 2-3× more often

## Strategy source and family tracking (started June 19 2026)

Built after discovering S7/S9 were accidental duplicates from two
different AI sources that nobody caught during the 58→10 consolidation.
Going forward, every strategy's origin and family get tracked explicitly
so this can't happen silently again.

**Naming convention for any future strategy:**
- `CC:` — Claude Code proposed it
- `GPT:` — ChatGPT proposed it
- `GEM:` — Gemini proposed it
- `OP:` — original idea / yours, predates the 4-AI-track structure
Source tells you provenance. **Family** (below) is the real duplicate
check — two strategies from two different sources can land in the same
family and still be near-duplicates, exactly like S7/S9.

| # | Name | Source AI | Family | Distinguishing factor | Status |
|---|---|---|---|---|---|
| S1 | EMA Trend 1H | **OP** (confirmed — old id 3, "EMA Trend Following", pre-4AI-track "Original 10", exact name+desc match in d20eb79) | Trend | pullback signal, ADX>20 | Active |
| S2 | Grid Trading | **OP** (confirmed — old id 6, "Grid Trading", pre-4AI-track "Original 10", exact name+desc match in d20eb79) | Grid | $100/level, ADX<25 filter | Active |
| S3 | Sentiment Contrarian | **OP** (confirmed — old id 9, "Sentiment Contrarian", pre-4AI-track "Original 10", exact name+desc match in d20eb79) | Sentiment | F&G extremes, 48H hold | Active |
| S4 | SuperTrend EMA | **OP** (confirmed — old id 11, "SuperTrend + EMA", pre-4AI-track "New 10", exact name+desc match in d20eb79) | Trend | 15m, multiplier 2.0 | Active |
| S5 | DCA Bot | **OP** (confirmed — old id 18, "DCA Bot", pre-4AI-track "New 10", exact name+desc match in d20eb79) | DCA | $500/4H, drawdown gate | Active |
| S6 | BTC RSI Mean Reversion | **OP→CC** (confirmed — slot originated as old id 20 "Stat Arb BTC/ETH", pre-4AI-track "New 10"; current RSI logic is a same-day full replacement in commit 8356e74, "Co-Authored-By: Claude Sonnet 4.6", following CC's own diagnosis in the Part 5 review that BTC/ETH correlation made Stat Arb structurally broken) | Mean Rev | RSI<30/>70, ADX<25 | Active |
| S7 | Maker Orders ML | **Claude Code** (confirmed — old id 30, "CC: Maker Orders") | ML | confidence 58% → **70% post-retrain** | Paused |
| S8 | Pure Trend 1H | **ChatGPT** (confirmed — old id 36, "GPT: Pure Trend", exact name+desc match in d20eb79) | Trend | trending-only, excluded from REGIME_TRANSITION (intentional A/B vs S1/S4) | Active |
| S9 | Maker ML | **ChatGPT** (confirmed — old id 40, "GPT: Maker ML") | ML | confidence 58% (kept) | Active |
| S10 | Momentum 1H | **OP** (confirmed — old id 57, "OP: Momentum Continuation", exact name+desc match in d20eb79) | Momentum | 0.7% threshold, 4H direction | Active |

All 10 traced June 19 2026 via git history, same evidence standard as
S7/S9: exact name+description string match against commit d20eb79
("restructure: 10 core strategies renumbered 1-10") for S1-S5, S8, S10;
commit 8356e74 ("fix: routing, dispatch, and 9 strategy improvements")
for S6's actual replacement logic. No assumptions made — every row above
is backed by a literal diff match, not inference. S1-S5, S6's original
slot, and S10 predate the CC/GPT/GEM/OP 4-track structure entirely (they
shipped under "Original 10" / "New 10" with no AI-source prefix in the
code) — labeled OP per this table's own legend ("original idea, predates
the 4-AI-track structure"), not because a specific person/AI authored
them individually.

**Note on S8:** its current name ("Pure Trend 1H") carries no source
prefix despite confirmed ChatGPT origin (old id 36, "GPT: Pure Trend") —
the CC/GPT/GEM/OP naming convention wasn't applied retroactively when
strategies were renumbered during the 58→10 restructure. Don't assume
the absence of a prefix in any current strategy name means unknown
origin — check this table, not the name.

## Bot count projection (added June 19 2026, after 3-round AI review)

Current: 10 strategies, frozen through Phase 0 and all of Phase 1
(8-12 weeks — see Part 7). No new strategies added during this window,
by design, to avoid the multiple-testing trap all 3 AI reviews flagged.

Growth only happens family-by-family, after Phase 1 data shows which
families actually have edge — "one best-of-family representative,
not five variants of it" (Part 7, Phase 2).

| Stage | Strategies added | Running total | Trigger |
|---|---|---|---|
| Now → Phase 1 end | 0 | 10 | frozen by design |
| Phase 2 (1H expansion) | +1 to +4 | 11-14 | one per family (ML/Trend/MeanRev/Funding) that proves edge |
| Phase 3 (4H expansion) | +1 to +4 | 12-18 | same family-proof rule, applied to 4H |
| Phase 5 (ETH/SOL variants) | +2 to +4 | 14-22 | only variants of strategies already proven on BTC |

**Realistic ceiling: ~18-22 strategies total**, built up gradually and
only when each addition has earned its place. Nothing close to the
original 60-strategy plan from review round 1.

---

# PART 3 — ALL FIXES DEPLOYED (chronological)

## June 13 2026 — ML pipeline fixes (v5.0)
- Walk-forward temporal split fixed (revealed 18.87% honest accuracy)
- vol_ratio zero division fixed
- Feature importance logging added
- OI + funding data collection started
- S21-S28 variant strategies added

## June 14 2026 — Position management overhaul (v6.0)
Three AI reviews (ChatGPT, Gemini, Claude Code) confirmed:
- Break-even = $185.60, NOT $62 (critical math correction)
- Trailing stop mathematically impossible at 5m
- Regime filter needed — models shorting uptrend all day

Applied:
- Trailing stop removed for all 5m strategies
- Maker entry orders enabled ($2.90 → $1.80 cost)
- Position sizing simplified (MAX_NOTIONAL/price)
- Regime filter: EMA9_1H > EMA21_1H blocks SHORTs
- ATR entry filter: skip when ATR < $150
- Enhanced trade logging
- ML time stop 30 min deployed
- Funding rate direction bug fixed
- S33/S34/S43/S51 auto-paused (models not ready)

## June 14 2026 evening — Bug fixes
- Cost modal click fixed
- Regime filter EMA bug fixed (was staying None — filter was non-functional)
- S30/S40 SL/TP skip bug fixed (-$140 loss lesson)
- 825 legacy trades backfilled with costs

## June 15 2026 morning — Additional fixes
- S8 strategy_id bug fixed (ML time stop now works)
- S8 trailing stop bug fixed
- Trailing stop verified clean across all 58 strategies
- S8 fresh start $1,000

## June 15 2026 — SQLite WAL migration (CRITICAL)
- state.json replaced with SQLite WAL database
- Reason: 3 data loss incidents from JSON write race condition
- WAL mode serializes concurrent writes — no more corruption possible
- 822 trades migrated successfully
- Backup: python sqlite3.backup() API (not cp — cp misses WAL file)

## June 15 2026 — Major restructure (v7.0)
- 4 AI reviews conducted (ChatGPT, Gemini, Claude Code, Claude)
- Unanimous conclusion: 5m timeframe structurally unviable
- 58 strategies → 10 core strategies
- 48 strategies deleted after audit
- Remaining 10 renumbered 1-10
- All routing and dispatch code updated to new IDs
- All 10 strategies improved based on AI recommendations
- Commit: 8356e74

### Strategy improvements applied June 15 2026
Fix 0: Routing/dispatch — _get_signal, tick loop, hard stop, F&G exit, HTF filter
Fix 1: S9 — ML time stop removed, SL/TP→(1.0,3.0), max_hours=12, fill threshold $1.00
Fix 2: S3 — max_hours=48, 5% fixed TP, 24H cooldown
Fix 3: S2 — $100/level, ±1.0% bands, 10 levels
Fix 4: S5 — $500/buy, $150 drawdown gate
Fix 5: S4 — 15m timeframe, multiplier 2.0, ADX>20, volume SMA
Fix 6: S8 — ADX>20 + volume>1.3× filter
Fix 7: S1 — pullback signal (EMA21 touch + ADX>20 + EMA200)
Fix 8: S10 — 0.7% threshold, volume 1.5×, 4H direction, max_hours=4
Fix 9: S6 — replaced Stat Arb with BTC RSI Mean Reversion (RSI<30/>70, ADX<25)
Fix 10: S7 — paused until 1H ML retrain

---

# PART 4 — ML MODEL (CURRENT STATE)

## Model files
| File | Algorithm | Used by | Accuracy | Status |
|---|---|---|---|---|
| data/ml_model.pkl | XGBoost | S7, S9 | 18.87% honest | Active (S9 only — S7 paused) |

## Label problem — Fix 10 pending retraining
Current: first-event-wins ±0.5% in 6 candles → 87.4% HOLD
New: SL/TP outcome in 6 candles → 25% BUY / 25% SELL / 50% HOLD
Status: distribution confirmed, NOT retrained yet

## WARNING — 50% accuracy trap
With balanced labels (25/25/50), a model always saying HOLD gets 50% accuracy.
Do NOT measure global accuracy. Measure F1-score and Directional Precision:
Precision = True Positives / (True Positives + False Positives)
Target: 40-48% directional precision (not global accuracy)

## What we know about signal quality
- 5m model: 18.87% accuracy = unviable at any timeframe
- At 1H timeframe: even 38% win rate is profitable (median move $600 vs $185 break-even)
- Retrain target: 40-48% directional precision on 1H data
- Key insight (Claude Code): S9 already has 60% win rate — signal exists, exit was wrong

## retrain.py file audit (confirmed June 19 2026 — Phase 0 Step 1)
Full file read, 746 lines. Structure: fetch_and_accumulate() →
engineer_features() → create_labels() → train_and_save(), invoked by
main() with no arguments — exactly how the (now-disabled) cron called it.

Confirmed findings:
- Labels: main()'s default path calls create_labels() (line 725), the
  ORIGINAL broken spike-detection scheme (lines 194-225) — "first
  significant move in next 6 candles wins, ±0.5%". This is unchanged
  by the 58→10 restructure; retrain.py was not touched during that work.
- New terminal-return/P2A labeling (create_labels_terminal,
  engineer_features_p2a, 18 features) DOES exist in the file already,
  but is only reachable via --s33 or --s34 CLI flags — manual,
  experimental entry points the cron never calls.
- Accuracy gate: real and functional. MIN_ACCURACY = 0.55 (line 56),
  enforced at lines 311-314 — joblib.dump() (the actual save) only
  executes past this check. BUT: acc is global 3-class accuracy
  (accuracy_score), not BUY/SELL precision. Given ~87% HOLD labels,
  a HOLD-leaning model could clear 55% trivially while having zero
  real skill — the exact accuracy trap documented in Part 4 below.
  The gate would likely PASS a bad model, not block it.
- Crontab paths in local files (retrain.py docstring, setup_cron.sh,
  setup.sh) reference three different usernames/paths, none matching
  the actual live deployment — these are stale artifacts from an
  earlier deployment iteration, not reliable. Verified directly on
  the server instead (see cron status in Part 1).

Conclusion: disabling the cron (done — see Part 1) was the correct call.
The gate existing was not sufficient grounds to leave it running, since
it doesn't gate the thing that actually matters for this label scheme.

---

# PART 5 — 4 AI REVIEW SUMMARY (June 15 2026)

All 4 AIs reviewed the same prompt about strategy improvements.

## Unanimous conclusions
1. 5m timeframe structurally dead — median $40 move vs $115+ break-even
2. 1H is the sweet spot — $600 median move, only 38% win rate needed
3. Fix notional bug first (was causing $5,729 positions instead of $1,000)
4. S9 at 60% win rate was being destroyed by 30-min time stop — fix immediately
5. S5 DCA Bot is most reliable non-ML strategy
6. S4 SuperTrend on 15m highest near-term ML-free potential
7. S3 Sentiment is valid signal but wrong hold time (fixed to 48H)

## Key findings per AI

### ChatGPT
- Use Expectancy not win rate: (win_rate × avg_win) - (loss_rate × avg_loss)
- Three buckets: Active / Archived / Experimental — never delete data
- Auto-reset paper balances when they hit zero — goal is data collection not preservation
- 822 trades across 58 strategies = ~14 per strategy = statistically meaningless
- Build research framework: log every prediction + confidence + outcome + regime
- 1H needs completely new training data (different distribution from 5m)

### Gemini
- SQLite WAL will lock under 108 concurrent strategies — keep max 50
- Replace F&G with Funding Rate Z-score (30-day rolling) for S3 (future task)
- Fixed contract size 0.01 BTC per trade instead of $1,000 notional (consider)
- Fractional differentiation for features (preserves long-term memory)
- Cross-asset momentum delta: btc_pct_change(3) - eth_pct_change(3)
- S3 structurally broken in current form (daily F&G + intraday execution mismatch)

### Claude Code (most precise)
- S9 60% win rate losing because time stop cuts wins, not signal problem
- Proof: 3 wins, 2 losses, net -$59 pre-fee → losses 3-4× larger than wins in dollars
- S3 generating 20 trades from 1 daily F&G update — MACD re-entering repeatedly
- S6 Stat Arb: BTC/ETH correlation 0.85-0.95, divergences structural not temporary
- Single most important change: remove S9 from ML_STRATEGY_IDS (one line of code)
- 1H break-even math: $185 cost vs $600 median move = 38% win rate sufficient

### Claude/Anthropic
- Your problem is not that balances hit zero
- Your problem is you don't know if predictive edge exists at all
- Build prediction logging framework before adding more features
- Run feature importance and information coefficient studies
- Ask: does any feature predict future returns? If no, no model will save you

## New features recommended by AIs
| Feature | Recommended by | Priority |
|---|---|---|
| EMA distances (not raw) | All 4 | High |
| ATR percentile | GPT + Gemini | High |
| Candle wick ratios (upper/lower/body) | GPT + Claude Code | High |
| VWAP deviation | Gemini + Claude Code | High |
| Volume Z-score | Gemini + Claude Code | High |
| Session indicator (Asia/London/NY) | GPT + Gemini | High |
| ADX slope | GPT | Medium |
| Consecutive green/red candles | GPT | Medium |
| Lagged returns (1,3,5 candle) | Claude Code | Medium |
| Fractional differentiation | Gemini | Medium |
| Cross-asset BTC-ETH momentum delta | Gemini | Medium |
| Funding rate (KEEP — don't remove) | Claude Code | Keep |
| Volume profile (POC/VAH/VAL distance) | Claude Code | Future |

---

# PART 6 — INCIDENTS LOG

## Incident 1 — state.json reset (June 13 2026)
Cause: bot restart overwrote state.json. Lost all trades after 03:00 UTC.
Recovery: Jun 13 03:00 backup. Prevention: safe_restart.sh backs up before restart.

## Incident 2 — Dashboard stale data (June 14 2026)
Cause: flinktrade.service not restarted after code change.
Resolution: restart flinktrade.service + hard refresh.

## Incident 3 — S30/S40 stuck 19 hours (June 14 2026 evening)
Cause: maker path had continue before _check_sl_tp_hold.
Loss: -$140. Fix: _check_sl_tp_hold added before continue. Commit d33df19.

## Incident 4 — Regime filter silent 8 hours (June 14 2026)
Cause: ADX early returns prevented EMA population. _ema9 stayed None.
All SHORTs passed through regime filter for ~8 hours.
Fix: ADX wrapped in try/except. EMA loop independent. Commit 6425339.

## Incident 5 — state.json corruption (June 15 2026 ~10:03 UTC)
Cause: Flask/bot write race on .tmp file. json.load failed silently.
Lost: 135 S8 trades (clean slate accepted).
Fix: SQLite WAL mode — permanent solution.

## Incident 6 — state.json corrupted again (June 15 2026 ~13:30 UTC)
Cause: same write race during Fix A+B deployment.
Lost: ~800 trades across all strategies.
Recovery: restored state_backup_20260615_100254.json (822 trades).
Fix: SQLite migration — write race eliminated permanently.

## Incident 7 — Wrong notional on some trades (June 14-15 2026)
Cause: balance * multiplier formula not fully replaced with MAX_NOTIONAL/price.
S7 showing $5,729 notional (should be $1,000), costs $17 instead of $2.90.
Fix: all balance * multiplier replaced. Part of overall restructure.

## Incident 8 — 4-day silent save freeze (June 16-19 2026)
Cause: AttributeError calling .lastrowid on the wrong object inside
state_db.py's save path. Every single tick threw and was silently caught,
repeating every 30-38 seconds for 4 full days. Bot was alive and ticking
the whole time but nothing could save — zero new trades across all 10
strategies despite normal-looking dashboard activity from old data.
Detection: WAL file timestamp frozen at Jun 16 00:02 despite 3+ days passing.
Fix: corrected the .lastrowid call target in state_db.py.
Verification: WAL advanced to current time, 11 trades closed cleanly post-fix,
zero recurrence of the error since 09:50 on the fix day.
Lesson: when "fix applied" is claimed, verify against direct DB query +
git log before assuming it landed — caught a separate stale-deploy issue
this same day using exactly this method.

## Incident 9 — Fabricated P&L from phantom positions (June 19 2026)
Cause: 10 leftover phantom positions from before the 58→10 renumbering had
been sitting orphaned since Incident 8's freeze began (created Jun 16 00:02:46).
They carried the wrong symbol in their position dict (ETH/USD) from the old
pre-rename code. When Incident 8's fix finally let Grid's overdue 24h reset
fire, it closed all 10 using the live BTC price feed while the symbol field
stayed stuck at ETH/USD — producing 10 identical fake trades at +$843.06 each
(exit price $62,289.63, a BTC price mislabeled as an ETH exit). Total
fabricated P&L: $8,430.60, inflating Grid's balance to a fake $9,433.11.
Detection: best single trade shown as +$843.06 on a $100/level grid is
mathematically impossible — should be capped around $1-2 per fill.
Audit: scanned all 10 strategies for the same symbol/price-feed mismatch
pattern — confirmed isolated to exactly these 10 Grid trades, nothing
else affected, zero suspect open positions.
Fix: backed up DB (state_pre_fabrication_fix_20260619.db), deleted the
10 fabricated trades, recalculated Grid's balance to the correct $1,002.51.
Prevention: added a symbol/price plausibility guard to _close_position() —
rejects/flags a close if the exit price is implausible for the position's
labeled symbol, instead of silently closing at the wrong feed's price.

## Incident 10 — ATR filter unit mismatch blocking ETH/SOL permanently (June 19 2026)
Cause: ATR_MIN_ENTRY was a flat $150 "skip entry if market too quiet" gate,
calibrated only to BTC's price scale. $150 of 5m movement is ~0.24% of BTC's
price — a reasonable bar — but the same $150 is far too small a bar for ETH
(~8% of its price) and astronomically unreachable for SOL (~200%+ of its
price). This made it structurally impossible for Sentiment Contrarian (S3),
which trades all three coins, to ever fire on its ETH or SOL legs — not
because the market was quiet, but because the threshold measured the wrong
thing entirely for those two coins.
Root trace: traced back to this same session's Fix 1a, which emptied
_EXCLUDED_IDS to disable S7/S9's ML time-stop. _EXCLUDED_IDS also happened
to gate the ATR filter (see Part 1 regime system docs) — old strategy-id 9
(now S3 after renumbering) had been exempted from the ATR filter under the
old set, and emptying it silently removed that exemption too.
Detection: added temporary HOLD-DIAG logging to S1/S3/S4/S6/S7/S9 after
Claude Code's earlier "probably the regime filter" guesses were challenged
and it was asked to trace exact stop-lines instead of inferring. Live
measurement confirmed: PI_XBTUSD atr_pct=0.0395%, PI_ETHUSD atr_pct=0.0178%,
PF_SOLUSD atr_pct=0.2227%, all below the calibrated 0.2382% true BTC-equivalent
bar — but the flat-$150 version made ETH/SOL unreachable on ANY day, not just
quiet ones.
Fix: ATR_MIN_ENTRY ($150 flat) replaced with ATR_MIN_PCT (0.0024 = 0.24%),
checked as (current_atr / current_price) < ATR_MIN_PCT. Applies uniformly
across all 10 strategies and all 3 coins — same relative bar everywhere.
Added inline documentation to _EXCLUDED_IDS explaining it gates two
unrelated filters simultaneously, to prevent this recurring.
Status: fix deployed and verified (commit reference: ATR_MIN_PCT present,
fresh restart confirmed). As of last check, all 3 coins remain below the
relative threshold (genuinely quiet market across the board) — fix is
correct but has not yet been observed unlocking an actual ETH/SOL trade
in practice. Watch for first HOLD-DIAG line showing S3 evaluating its
F&G/MACD signal on ETH or SOL (not stopping at the ATR gate) as confirmation.

---

# PART 7 — FUTURE PLAN (revised June 19 2026 after 3 rounds of AI review)

This plan went through three full review rounds with GPT, Gemini, and Claude.
Round 1 proposed expanding to 60 strategies across 15m/1H/4H. Round 2 and 3
converged on a much smaller, family-based approach after all three AIs
independently flagged the same risk: running dozens of near-identical
variants creates a multiple-testing problem where some will look profitable
by pure chance, not real edge. The 60-strategy expansion tables are
superseded by this version.

## Phase 0 — ML retrain setup (THIS WEEK — restarts now after today's detour)

Today's 3 live bugs (Incidents 8-10) consumed the day that was meant to
start this phase. Nothing below has been started yet.

1. **Check Sunday retrain.py cron risk**
   Confirm the existing 55% accuracy gate actually protects the model from
   being silently overwritten with old 5m-based labels when the cron fires.

2. **Resolve S7/S9 duplicate routing**
   Both currently route to the same signal function (_sig_cc_maker_ml).
   Confirm whether this is an intentional control pair or an unnoticed
   duplicate before proceeding — flagged independently by Claude in review.

3. **Validate the ML pipeline on 6 months of data FIRST**
   Before downloading years of historical data, confirm labeling logic,
   leakage checks, and the gate metric work correctly on a small slice.
   Do not commit to a full download until the methodology is proven.

4. **Download historical OI data from Coinglass NOW**
   Years of OI history available immediately — do not wait for the live
   90-day collection (started June 13) to finish in September. This was
   flagged as a contradiction in the plan itself: if historical OI is
   downloadable today, deferring it has no justification. Include OI
   features in this retrain, not a later one.

5. **Test training window length as a hyperparameter — do not assume**
   Train separate models on 2yr / 3yr / 5yr windows, compare out-of-sample
   performance on the same locked holdout. GPT leaned toward 5yr with
   time-decay weighting (so 2021-era data doesn't dominate recent regime
   data); Gemini leaned toward 3yr (cleaner regime match, less noise from
   the pre-ETF era). Let the data decide rather than picking one upfront.
   If 5yr wins, apply exponential time-decay sample weights so the
   objective function prioritizes 2025-2026 patterns over 2021 structure.

6. **Create locked holdout partition**
   Reserve Jan 2026 - Jun 2026. Never touch until final v2 evaluation.

7. **Build the feature set — final list after 3 rounds of review**

   REMOVE entirely (confirmed across reviews):
   - hour, day_of_week — crypto trades 24/7; time integers cause
     overfitted splits in tree models ("if Tuesday 4am and volume=X, buy")
   - raw EMA values, raw MACD — non-stationary, price-level dependent
   - DXY/QQQ macro features — considered and rejected: weekend/holiday
     gaps in traditional markets create dead or forward-filled data on
     a 24/7 crypto feed; operational complexity not worth the expected
     value for a retail setup

   KEEP (3):
   rsi, vol_ratio, price_chg

   ADD scale-invariant (18):
   ema20_dist, ema50_dist, ema200_dist, macd_hist_norm, return_1h,
   atr_ratio, realized_vol, vol_spike, daily_high_dist, daily_low_dist,
   breakout_flag, bb_position, adx_norm, session, upper_wick_ratio,
   lower_wick_ratio, body_ratio, vwap_dist, volume_zscore

   ADD regime (4):
   trend_regime = abs(ema20-ema50)/close
   vol_regime = realized_vol / realized_vol.rolling(50).mean()
   atr_expansion = atr / atr.rolling(20).mean()
   btc_above_daily_ema200 (macro regime flag)

   ADD funding (2):
   funding_zscore (30-day rolling, not raw level)
   funding_rate_chg_3h (velocity, not just level — precedes liquidations)

   ADD OI (4):
   oi_change_1h, oi_change_4h, funding_zscore_24h, oi_price_divergence

   ADD liquidation (1 — Gemini's addition, considered highest-value
   missing feature for 1H perpetual mean-reversion):
   liquidation_volume_delta

   Total: 32 features

8. **Apply new balanced labels**
   25% BUY / 25% SELL / 50% HOLD — does price hit TP before SL within
   6 1H candles. WARNING: with these labels, a model that always predicts
   HOLD achieves 50% global accuracy — this is a trap, not a result.

9. **Gate on Profit Factor and Expectancy FIRST, precision second**
   Correction from GPT's review: precision alone does not determine
   profitability. A model with BUY precision of 38% can still be
   profitable if average winners are large enough relative to average
   losers. Use precision as a diagnostic metric, not the primary gate.
   Primary gate: Profit Factor > 1.3 on the locked holdout.

10. **Add execution realism before trusting any backtest number**
    Paper fills are currently too optimistic, especially on maker orders
    — confirmed by this session's adverse-selection findings. Gemini's
    specific calibration: 1.5 bps slippage penalty on taker orders, 0.5 bps
    penalty (or ~25% fill-failure rate on marginal touches) on maker orders.
    Paper trading can overstate maker performance by 30-50% without this.

11. **Tag every trade with regime for attribution reporting**
    trend_high_vol / trend_low_vol / range_high_vol / range_low_vol.
    Build a report showing PF/WR/Expectancy broken out by regime, not
    just an aggregate number. Flagged by GPT as the single most important
    missing piece across all three review rounds: most retail bots can
    report "P&L = +$200" but very few can explain "P&L came entirely from
    trending-high-vol regimes between 14:00-20:00 UTC on long trades" —
    that insight is often worth more than the strategy itself.

12. **Deploy winning model, activate S7** (or merge S7/S9 if duplicate
    routing in step 2 turns out to be unintentional)

## Phase 1 — Run current 10 undisturbed (8-12 weeks, starts after Phase 0)

- No new strategies during this phase.
- No code changes except critical bug fixes.
- Automated Saturday evaluation script (not manual SQL queries):
  per strategy — trades, WR, PF, expectancy, regime breakdown.
- **30 trades = blowup check ONLY.** Kill only on catastrophic drawdown
  breach. Do NOT make permanent kill/promote decisions here — corrected
  across all 3 review rounds: at n=30, even a true 50%-edge strategy can
  show negative expectancy by chance alone (95% CI roughly ±18 points on
  win rate from sampling noise at that sample size).
- **100 trades = real evaluation:**
  - Kill if bootstrap CI upper bound on expectancy is still negative
  - Kill if profit factor < 1.0
  - Kill if live MAE breaches the 80th percentile of backtest MAE
    distribution (Gemini addition — catches structural decay before
    drawdown limits trigger)
  - Kill if live drawdown exceeds max historical backtest drawdown
  - Kill if max consecutive losses exceeds backtest maximum
  - Promote if PF > 1.3 → higher notional
  - Promote if PF > 1.5 AND survived a real drawdown event → real
    money candidate
- Set up Telegram/Discord automated alerts so the system can run
  unattended for weeks without manual checking.
- Multiple-testing awareness going forward: when evaluating more than a
  handful of strategies at once, use Benjamini-Hochberg (FDR procedure),
  not Bonferroni — Bonferroni assumes independent hypotheses and is too
  conservative for correlated trading strategies (it would reject true
  alpha). Better still: run a permutation test (shuffle return timelines)
  to verify a strategy outperforms random noise, not just its own history.

## Phase 2 — Expand on 1H only, evaluated at FAMILY level first (weeks 8-16)

Skip 15m entirely — confirmed across all 3 review rounds. The 1.3-1.7x
median-move cushion over break-even disappears once adverse selection
and execution slippage are accounted for.

Before adding any new live strategy, group by family and evaluate which
family shows edge — do NOT multiply near-identical variants live:
```
Family A: ML        (S7, S9 + retrained variants)
Family B: Trend      (S1, S4, S8 + new trend candidates)
Family C: Mean Rev   (S6 + new MR candidates)
Family D: Funding    (S3 + new funding candidates)
```
Feature/architecture comparison (does adding candle structure help? does
a higher confidence threshold help?) happens OFFLINE via cross-validation,
NOT as 5-7 separate live strategies each needing 100 trades to compare —
that is feature ablation dressed up as live strategies, and would take
months to learn what an afternoon of offline testing could answer.

If a family shows genuine edge, add ONE best-of-family representative to
live 1H trading, not five variants of it.

## Phase 3 — 4H expansion (only after Phase 2 results are clear)

Same family-level logic as Phase 2, applied to 4H. Likely the strongest
candidates of all three timeframes — fee drag is smallest relative to
move size (4H median move ~$2,000 vs $115 break-even = 17x cushion).

## Phase 4 — Portfolio risk layer (REQUIRED before any real money)

Flagged by Gemini as the single most important missing piece structurally:
the plan currently evaluates and manages each strategy as an isolated
island. If multiple trend strategies fire the same direction simultaneously
during a sudden move, aggregate exposure multiplies without anyone noticing
until a flash reversal hits every stop-loss at once.

Before real money:
- Aggregate portfolio exposure limit (max combined leverage cap)
- Cross-strategy correlation matrix on daily returns — require < 0.40
  correlation between any two strategies running real capital
  simultaneously
- Joint risk check: if multiple strategies would fire the same direction
  at once, cap the combined exposure rather than letting each one size
  independently

## Phase 5 — ETH/SOL variants (after Phase 2/3 winners identified)

Only variant strategies with positive expectancy after 100+ trades.
Never add a variant of a strategy that hasn't proven edge on BTC first.
- S2 Grid → ETH (higher volatility = more grid cycles)
- S4 SuperTrend → SOL (multiplier 2.5 for higher beta)
- S6 RSI Mean Rev → ETH (similar RSI dynamics)
- S5 DCA → BTC only (ETH drawdowns historically worse, skip)

## Phase 6 — September 2026

Live OI data reaches 90 days collection. Compare live OI vs the historical
Coinglass OI already used in Phase 0 — confirm they agree before fully
switching over. Retrain with live OI once validated against historical.

---

# PART 8 — REAL MONEY GATE (final, combined from all 3 review rounds)

```
✅ Minimum 50 independent 1H trades OR 30 independent 4H trades
✅ Profit factor > 1.5
✅ t-statistic > 2.0 on returns
✅ Bootstrap CI lower bound > 0
✅ Calmar ratio > 2.0 (annualized return / max drawdown — Gemini addition)
✅ Cross-strategy correlation < 0.40 between concurrently-running strategies
✅ Survived at least one real adverse market event within risk limits
   (NOT just "30 calendar days passed" — a calm trending month tells you
   nothing about how a strategy survives a sharp move against it)
✅ Max drawdown < 10%
✅ Kill switch tested (simulated VPS crash)
✅ Execution decay log confirmed — no quote-to-fill latency drag during
   high-volatility periods (Gemini addition)
✅ Paper fills stress-tested with realistic slippage (1.5 bps taker,
   0.5 bps maker, per execution-realism work in Phase 0 step 10)
✅ 3 consecutive profitable months on paper

Start: €1,000 maximum real capital.
Scale: only after 3 profitable live months.

NOTE: "OI features added" is a feature-engineering milestone, not a
risk-readiness check — explicitly excluded from this gate. Don't let a
roadmap item masquerade as a risk control.
```

---

# PART 9 — STRATEGY KILL CRITERIA (revised — supersedes the old 30-trade rule)

Run evaluation every Saturday via automated script, not manual SQL.

**30 trades — blowup check only:**
Kill ONLY if there's a clear risk-limit breach or catastrophic drawdown.
Do not act on expectancy or profit-factor point estimates at this sample
size — they carry barely more signal than a coin flip (see Phase 1 above
for the statistical reasoning).

**100 trades — real kill/promote decision:**
Kill if:
- Bootstrap CI upper bound on expectancy still negative
- Profit factor < 1.0
- Live MAE breaches 80th percentile of backtest MAE distribution
- Live drawdown exceeds max historical backtest drawdown
- Max consecutive losses exceeds backtest maximum

Promote if:
- Profit factor > 1.3 → higher notional
- Profit factor > 1.5 AND survived a real drawdown event → real money

Do NOT kill based on:
- Balance alone (paper balance ≠ real capital, and Incident 9 showed
  balance figures can be corrupted by data bugs — verify before acting)
- Short-term losing streak under 100 trades
- Regime mismatch alone (a strategy may simply be waiting for its regime
  — see S8's intentional trending-only exclusion from REGIME_TRANSITION
  as a built-in example of this)

Formula for break-even win rate at different R:R ratios:
- 1:1 R:R → need 50.9% win rate
- 2:1 R:R → need 34.2% win rate
- 3:1 R:R → need 26.1% win rate

---

# PART 10 — KEY PRINCIPLES (updated June 19 2026)

1. Fix foundation before adding features
2. 5m timeframe is structurally dead — do not return to it
3. 1H is the sweet spot for retail systematic trading
4. Edge = better labels + correct validation + realistic costs
5. Walk-forward only — never random split on time-series
6. Gate every version — no automatic progression
7. Profit Factor and Expectancy are the primary gate; precision is
   diagnostic only — a model can have mediocre precision and still
   be profitable if average winners are large enough vs losers
8. 50% accuracy trap: with 25/25/50 labels, HOLD-only model gets 50% accuracy
9. OI is highest-value missing signal — collecting since June 13, but
   historical OI is downloadable now from Coinglass — do not wait
10. RL is last — needs 100,000+ episodes and proven edge
11. Meta model needs working single model first
12. Complexity kills — prove edge before adding agents
13. Ratios not raw values — ema20_dist not raw ema20
14. Position management cannot save a bad signal
15. Both services must restart after code changes
16. Paper balance = research budget, not trading capital
17. Verify first trade after every deploy (qty, cost, exit_reason)
18. Any maker code path MUST call _check_sl_tp_hold before continue
19. S9 lesson: 60% win rate + wrong exit = still losing. Fix exits before model.
20. S3 lesson: daily signal + intraday execution = cost bleed. Match timescales.
21. Do not collect live data to train ML — download historical candles from Kraken
22. 822 trades across 58 strategies = ~14 per strategy = statistically meaningless
23. Need 5,000-10,000 labeled examples minimum for reliable ML training
24. 30 trades is a blowup check only — never a kill/promote decision.
    100 trades minimum before acting on expectancy or profit factor
25. Multiple-testing bias is real: running many correlated strategies
    guarantees some will look profitable by chance. Evaluate at family
    level before multiplying variants live. Feature ablation belongs
    offline, not as separate live strategies
26. "Fix applied" must be verified against a direct DB query or git log,
    not assumed from a description — caught two separate stale-state
    issues this session by insisting on this
27. When a symptom recurs after multiple claimed fixes, stop and ask for
    proof of root cause before attempting another patch — guessing
    ("probably the regime filter") wastes more time than tracing the
    actual stop-line in code
28. Shared code that ALL strategies pass through (state save/load, close
    logic, the ATR/regime filters) is higher-risk per line changed than
    strategy-specific code — a bug there affects everything at once and
    is harder to isolate by symptom alone
29. Any dollar-denominated threshold used across multiple assets at
    different price scales (BTC/ETH/SOL) must be relative (% of price),
    never flat — a flat $ threshold calibrated to one asset can make
    another asset structurally unreachable regardless of market conditions
30. A set/flag that gates multiple unrelated filters simultaneously
    (_EXCLUDED_IDS gating both the ATR filter and the macro SELL-block)
    must be documented inline — changing it for one reason can silently
    break something unrelated

---

# PART 11 — IMMEDIATE ACTION ITEMS

## Completed ✅ (June 13-19 2026)
- [x] OI collection running
- [x] Walk-forward split fixed
- [x] All position management fixes (trailing stop, maker, regime, ATR filter)
- [x] Regime filter EMA bug fixed
- [x] SQLite WAL migration — write race eliminated
- [x] 822 trades migrated to SQLite
- [x] 58 strategies reduced to 10 core strategies
- [x] All 10 strategies renumbered and improved
- [x] Fix 0: routing/dispatch updated to new IDs
- [x] Fix 1: S9 time stop removed, 3:1 R:R, max_hours=12, fill $1.00
- [x] Fix 2: S3 48H hold, 5% TP, 24H cooldown
- [x] Fix 3: S2 grid $100/level, ±1.0%, 10 levels, ADX<25
- [x] Fix 4: S5 DCA $500/entry, $150 safety stop
- [x] Fix 5: S4 SuperTrend 15m, multiplier 2.0, ADX>20
- [x] Fix 6: S8 ADX>20 + volume>1.3× filter
- [x] Fix 7: S1 pullback signal + ADX>20
- [x] Fix 8: S10 0.7% threshold, volume, 4H direction, 4H max
- [x] Fix 9: S6 replaced with BTC RSI Mean Reversion
- [x] Fix 10: S7 paused until 1H retrain
- [x] Commit 8356e74 — all 10 strategy fixes live
- [x] 4 AI reviews completed on strategy fixes (ChatGPT, Gemini, Claude Code, Claude)
- [x] 3 full rounds of AI review on future plan — converged from 60-bot
  expansion down to family-based approach, skip 15m, 100-trade kill rule
- [x] Regime filter system documented (REGIME_RANGING/ALWAYS/TRANSITION,
  S8's intentional trending-only exclusion as a built-in A/B test)
- [x] Incident 8 fixed: 4-day silent save freeze (lastrowid AttributeError
  in state_db.py) — verified via WAL timestamp + clean trade closes
- [x] Incident 9 fixed: $8,430 fabricated P&L from phantom positions with
  mismatched symbol/price-feed — fabricated trades deleted, Grid balance
  corrected to $1,002.51, plausibility guard added to _close_position()
- [x] Incident 10 fixed: ATR filter unit mismatch (flat $150 → relative
  0.24% of price) — was making ETH/SOL structurally unreachable for S3
  regardless of market conditions; now applies uniformly across all
  10 strategies and all 3 coins
- [x] _EXCLUDED_IDS documented inline — gates two unrelated filters
  simultaneously, root cause of Incident 10, now flagged for future changes
- [x] Roadmap updated to v8.0

## Pending — URGENT (before Sunday retrain.py cron runs)

- [x] CRITICAL: Check retrain.py Sunday cron — RESOLVED June 19 2026.
  Confirmed via code read: gate exists (MIN_ACCURACY=0.55) but measures
  global accuracy, not BUY/SELL precision — would likely pass trivially
  given ~87% HOLD label imbalance. Cron disabled via crontab, confirmed
  via crontab -l: retrain.py line commented out with re-enable instructions
  inline, all 4 other jobs (billing, payments, backup, OI collection)
  confirmed untouched and intact.

- [x] Resolve S7/S9 duplicate routing — RESOLVED June 19 2026.
  Confirmed both route to the identical _sig_cc_maker_ml function with no
  threshold/model distinction. Git history traced: S7 originated from
  Claude Code's recommendation ("CC: Maker Orders"), S9 from ChatGPT's
  ("GPT: Maker ML") — two AI sources independently proposed the same idea
  during the original 4-track strategy build, both implemented, overlap
  never caught during the 58→10 consolidation. No evidence of intentional
  A/B design. Decision: do not merge — instead turn it into a deliberate
  comparison once Phase 0's retrained model deploys: S7 confidence
  threshold 58%, S9 confidence threshold 70%. No code change needed yet
  since both are paused/low-priority until the retrain.

## Pending — Phase 0, This Week (full detail in Part 7)

- [x] Trace original source/family for S1, S2, S3, S4, S5, S6, S8, S10 —
  RESOLVED June 19 2026. All 8 confirmed via git history (commit d20eb79
  exact name+desc match; S6's current logic separately traced to commit
  8356e74). Result: S1/S2/S3/S4/S5/S10 = OP (pre-4AI-track, shipped under
  "Original 10"/"New 10" with no AI-source prefix); S8 = ChatGPT (old id
  36, "GPT: Pure Trend" — previously assumed unverified, now confirmed by
  exact diff match, same standard as S7/S9); S6 = OP-origin slot (old id
  20, Stat Arb) fully replaced same-day by CC-authored RSI Mean Reversion
  logic (commit 8356e74, Co-Authored-By: Claude Sonnet 4.6). Source/family
  table in Part 2 updated directly with the evidence for each row.

- [ ] Validate ML pipeline on 6 months of data first
  before committing to a full historical download —
  confirm labeling, leakage checks, and the
  PF/expectancy gate work correctly on a small slice

- [ ] Download historical OI data from Coinglass NOW
  Years of history available — do not wait for the
  live 90-day collection to finish in September

- [ ] Download 1H BTC candles and test 2yr/3yr/5yr
  as a hyperparameter, compare on the locked holdout
  rather than assuming one window length is correct

- [ ] Create locked holdout partition
  Reserve Jan 2026 - Jun 2026, never touch until
  final v2 evaluation

- [ ] Build the 32-feature set (full list in Part 7
  step 7) — drop hour/day_of_week/DXY, add regime +
  funding velocity + OI + liquidation volume delta

- [ ] Retrain ML offline, gate on Profit Factor and
  Expectancy first (not precision alone — corrected
  this session)

- [ ] Add execution-realism slippage buffers to the
  paper engine before trusting any backtest number
  (1.5 bps taker, 0.5 bps maker per Gemini calibration)

- [ ] Tag every trade with regime
  (trend_high_vol/trend_low_vol/range_high_vol/
  range_low_vol) and build the per-regime attribution
  report — flagged as the single most important
  missing piece across all 3 AI review rounds

- [ ] Deploy retrained model and activate S7
  (or merge with S9 if duplicate routing was
  unintentional — see item above)

- [ ] Monitor first trades under the new ATR fix:
  watch for the first HOLD-DIAG line showing S3
  actually evaluating its F&G/MACD signal on ETH
  or SOL (not stopping at the ATR gate) — this is
  the real-world confirmation that Incident 10's
  fix works in practice, not just in theory

## Pending — Small Fixes

- [ ] Fix S3 old trade cost display
  Old pre-deploy trades showing — for costs.
  Run cost backfill migration specifically for S3.

- [ ] Auto-reset balance when strategy hits zero
  Reset automatically, mark reset in database with
  timestamp, keep all trade history. Goal is data
  collection not capital preservation. Currently
  manual — make it automatic.

- [ ] Consider balance reset for strategies with old
  losses from pre-fix broken settings: S3, S6, S7,
  S8, S9 all still carry historical losses from
  before this session's fixes. Decision: reset to
  $1,000 for a clean baseline going into Phase 1,
  or keep for historical record? Recommend resetting
  now that Incidents 8-10 are resolved, so Phase 1's
  8-12 week evaluation window starts on genuinely
  clean data rather than data mixed with pre-fix
  and incident-affected trades.

## Pending — Phase 1+ (after Phase 0 retrain stable)

- [ ] Set up Telegram/Discord automated alerting so
  the system can run unattended for weeks

- [ ] Automate the Saturday evaluation script —
  not manual SQL queries

- [ ] Begin Phase 1: run current 10 undisturbed for
  8-12 weeks, evaluate only at 30 (blowup check) and
  100 (real decision) trade marks

- [ ] After Phase 1 data is in, evaluate at family
  level (ML / Trend / Mean Rev / Funding) before
  adding any new live strategy — see Part 7 Phase 2

- [ ] Build the portfolio risk layer (Part 7 Phase 4)
  before any real-money deployment — aggregate
  exposure limit + cross-strategy correlation < 0.40

- [ ] Replace S3 Fear & Greed with Funding Z-score
  Needs 30+ days funding rate data first.
  BUY when funding Z-score < -2.0
  SELL when funding Z-score > +2.0
  Exit at next 8H funding epoch

- [ ] Add ETH/SOL variants — only for strategies with
  proven positive expectancy after 100+ trades
  S2 Grid → ETH, S4 SuperTrend → SOL, S6 RSI Mean
  Rev → ETH. S5 DCA stays BTC only.

## Pending — September 2026

- [ ] OI features — confirm collection ≥25,920 rows
  wc -l data/oi_funding_history.csv
- [ ] Compare live OI (90 days collected) against the
  historical Coinglass OI used in Phase 0 — confirm
  they agree before fully switching over
- [ ] Retrain again with live OI features validated

## Non-technical pending

- [ ] Reddit launch post for FlinkTrade
- [ ] IC Markets IB registration
- [ ] SEO meta tags
- [ ] Bildungsgutschein from Herr Frömel
- [ ] Niederlassungserlaubnis — Holger Lörner

---

*Last updated: June 19 2026*
*Version: 8.1 — Phase 0 Step 1 complete: retrain.py cron disabled and
verified, retrain.py file audit confirmed, S7/S9 duplicate resolved into
deliberate confidence-threshold comparison. Adds: strategy source/family
tracking table (S1-S6/S8/S10 origin pending verification), bot count
growth projection (~18-22 ceiling, family-gated).*
*Sources: Claude Code, Claude/Anthropic, ChatGPT, Gemini 2.5 Thinking*
