# ARCHITECTURE_AS_BUILT.md

**Purpose:** Document the FlinkTrade system exactly as it exists today — including
dormant, unused, or scaffold code — before any cleanup or new instrumentation work
begins. This is a snapshot, not a design document. No redesign decisions are made
in this file.

**Status:** DRAFT — generated from prior research notes and conversation history.
Every section below needs to be verified against the actual repo
(github.com/nhcp/FlinkTrade) and corrected/expanded. Treat nothing here as
confirmed until checked against the live code.

---

## 1. Overview

FlinkTrade is an AI-assisted crypto trading bot at flinktrade.com.

High-level stack:
* Backend: Python, Flask, Gunicorn
* ML: XGBoost
* Exchange: Kraken Futures API (BTC/ETH/SOL perpetuals)
* Hosting: Hetzner VPS (167.233.85.154), user `deploy`, path `/home/deploy/FlinkTrade`
* Reverse proxy / edge: Cloudflare, Nginx
* Process management: systemd
* Security: Fail2ban
* Email: Resend
* Source control: GitHub (github.com/nhcp/FlinkTrade, private)

There are **two trading mechanisms** in this codebase, both run by the same
`bot.py` tick loop, in the same process, on the same schedule. They are
differentiated by what they trade and what state they write to — **not** by
one being dead/dormant code. This was incorrectly described as "two parallel,
structurally isolated systems, one dormant" in an earlier draft of this
document; see the correction in Section 2 and Section 3 below for verified
details.

---

## 2. System #1 — Main Product (per-user trading accounts)

**CORRECTED 2026-06-27 — this section originally described System #1 as
"dormant / paper-only scaffold, structurally isolated from Strategy Lab." That
was wrong. Verified via direct repo inspection (grep for imports, not
inference from commit history or prior conversation). The corrected
description follows.**

**Status: fully built, multi-tenant, live-capable, currently paper-only by
configuration default — not by structural limitation.**

Components (verified):
* `app/signals.py` — signal generation (`get_combined_signal`,
  `generate_signal`).
* `app/trader.py` — per-user trade execution and state. `_load_state(user_id)`
  / `_save_state(state, user_id)` are keyed by `user_id` — this is a
  multi-tenant account system, not a single bot account.
* `app/risk_manager.py` — risk checks (`can_trade`, `get_daily_pnl`,
  `get_risk_status`), reads `trader.py` state.
* `app/kraken_trader.py` — real Kraken order placement (`place_order`,
  `close_position`, `get_account_balance`). Comment at top of file: "Only
  called when TRADING_MODE=live in .env." Called from `trader.py:134` (open)
  and `trader.py:181` (close).
* `app/crypto_keys.py` — Fernet-encrypted storage of **per-user** Kraken API
  keys. Wired to a route in `app/routes.py` (~line 203) for users to submit
  their own credentials.
* `app/profit_share.py` — billing logic (25% profit share, high watermark),
  reads `trader.py` state via `_load_state`, wired into real Stripe billing
  (`create_stripe_invoice`, `handle_stripe_webhook`, `record_invoice`,
  `mark_paid` — see `app/billing.py`, `check_payments.py`, `billing_cron.py`).

User-facing surface (confirmed via `app/routes.py` `render_template` calls):
`login.html`, `signup.html`, `verify_email.html`, `2fa_setup.html`,
`2fa_verify.html`, `onboarding.html`, `index.html` (main dashboard —
`get_portfolio()`), `portfolio.html`, `history.html`, `performance.html`,
`backtest.html`, `account.html`, `settings.html`. This is the actual
customer-facing product — accounts, login, 2FA, billing.

**Live/paper gating (verified):**
* `config.py:16` — `TRADING_MODE = os.getenv("TRADING_MODE", "paper")`.
  Defaults to paper if the env var is unset.
* `.env.example:26` — documents `TRADING_MODE=paper` as the example/default.
* `config.py:19-20` — `KRAKEN_API_KEY`/`KRAKEN_API_SECRET` (global, not
  per-user — separate from the per-user keys in `crypto_keys.py`) default to
  empty strings from env vars.
* The real `.env` is not in the repo (correct practice — not committed). **The
  production value of `TRADING_MODE` has not been verified from the repo and
  should be checked directly on the Hetzner server, not assumed.**

**Accurate risk statement:** No real-money trading currently occurs by
default configuration and by the global Kraken credentials being empty. This
is a *runtime config state*, not a structural limitation — the code path for
live execution is fully implemented (`kraken_trader.py`, gated by
`TRADING_MODE == 'live'` checks in `trader.py`), and per-user live credentials
have a dedicated encrypted storage path (`crypto_keys.py`) already built. If
`TRADING_MODE=live` were set AND a user had stored real Kraken credentials,
real orders would be placed.

History:
* Originated in initial repo commit `7dfd921` (Jun 10).
* Live-execution layer (`kraken_trader.py` integration) added ~17 hours later
  in commit `36f937e`.

**Remaining to document:**
* [ ] Confirm actual production `.env` `TRADING_MODE` value (check on server,
  not in repo).
* [ ] Confirm whether any real user accounts exist with stored Kraken keys via
  `crypto_keys.py` today.
* [ ] Version A/B ML+Rules ensemble mentioned in earlier notes — locate exact
  module/function; not yet confirmed against this grep pass.
* [ ] Whether this system (System #1) is the one actually marketed at
  flinktrade.com as the product, with Strategy Lab as a separate
  public-facing research/transparency page — or some other relationship.

---

## 3. Strategy Lab (active research system)

**CORRECTED 2026-06-27 — verified Strategy Lab is not a separate process from
System #1. Both run from the same `bot.py` tick loop, on the same schedule,
in the same process — they are differentiated by what they trade and what
state they write to, not by being separate systems.**

**Status: active.** This is the live paper-trading dashboard (10 simultaneous
strategies, $1,000 balance each, shown at flinktrade.com/strategy-lab).

Core loop: `bot.py`. Verified at `bot.py:237` — every tick calls
`strategy_lab_tick()` (imported at `bot.py:23` as
`from app.strategy_lab import run_tick as strategy_lab_tick`). The *same*
tick loop also calls `app.signals.get_combined_signal` and
`app.trader.open_trade`/`close_trade` for System #1. **One process, one
schedule, two trading mechanisms running side by side, writing to separate
state stores.**

Strategy Lab implementation: `app/strategy_lab.py` (3,129 lines). Contains:
* State load/save: `_load_state()` / `_save_state()` (no `user_id` parameter —
  single shared state, not multi-tenant like `trader.py`).
* Metrics: `_compute_enhanced_metrics(trades)`, `get_all_stats()`.
* Per-strategy controls: `toggle_strategy(id)`, `reset_strategy(id)`,
  `get_strategy_detail(id)`.
* Individual strategy signal functions (one `_sig_*` function per strategy),
  confirmed present: `_sig_conservative`, `_sig_ema_trend`,
  `_sig_mean_reversion`, `_sig_momentum_scalp`, `_sig_momentum_only`,
  `_sig_ml_only`, `_sig_ml_on_tf`, `_sig_sentiment`, `_sig_aggressive`,
  `_sig_supertrend`, `_sig_bb_rsi`, `_sig_vwap`, `_sig_wavetrend`,
  `_sig_volatility_breakout`, `_sig_rf_ml` (RandomForest), plus a
  `_wavetrend` helper and ML model training/loading helpers
  (`_train_rf_model_bg`, `_train_gb_model_bg`, `_ensure_rf_model`,
  `_ensure_gb_model`, `_get_ml_prediction`). Note: more signal functions exist
  here than the 10 strategies shown on the dashboard — some may be
  unused/legacy variants or used internally by the active 10; not yet
  determined which.

State storage: `app/state_db.py` — SQLite-backed, confirmed comment "state
store for strategy_lab" at line 2, path `data/strategy_lab/state.db`
(confirmed via `deploy/backup_db.py:25` and multiple `scripts/*.py` files).

Web layer: `app/routes.py` serves `/strategy-lab` (`strategy_lab_page()` at
line 931, renders `strategy_lab.html`) and a set of API endpoints, all
confirmed: `api_strategy_lab_public_stats`, `api_strategy_lab_stats`,
`api_strategy_lab_regime`, `api_strategy_lab_toggle`,
`api_strategy_lab_reset`, plus volatile-pause toggle/hours and global
drawdown-threshold endpoints, and `get_lab_risk_status`.

**Operational note:** a meaningful number of standalone diagnostic/audit
scripts exist in `scripts/` that read `data/strategy_lab/state.db` directly
and/or import constants from `app.strategy_lab` without calling `run_tick()`
— e.g. `current_status_check.py`, `strategy_status_snapshot.py`,
`s6_trade_audit.py`, `diag_zero_trades.py`, `pause_s7.py`, plus backtest
replication scripts (`atr_threshold_outcome_backtest.py`,
`atr_1h_gate_proposal_backtest.py`, `atr_1h_percentile_sweep.py`,
`phase0_validation.py`, `gate_hours_rough_30d.py`). These appear to be the
incident-investigation and research tooling referenced in prior debugging
work (Incidents 8-11, S6 audit, zero-trades investigation) — confirms this
pattern of "read-only diagnostic script against the live DB" is the
established way this project has investigated issues to date, which is
useful context for how Trade Journal / Strategy Comparison (per the research
platform roadmap) should likely be built: as an extension of this existing
pattern, not a replacement for it.

**Remaining to document:**
* [ ] Reconcile the full list of `_sig_*` functions above against the 10
  strategies actually shown on the dashboard (EMA Trend 1H, Grid Trading,
  Sentiment Contrarian, SuperTrend EMA, DCA Bot, BTC RSI Mean Reversion,
  Maker Orders ML, Pure Trend 1H, Maker ML, Momentum 1H) — names don't map
  1:1 to function names, needs explicit mapping.
* [ ] `STRATEGY_DEFS` (referenced at `strategy_lab.py:384`) — view this
  definition directly; it's likely the authoritative list of which strategies
  are active and how they map to signal functions.
* [ ] Drawdown limit and "Volatile Pause" mechanism — confirmed endpoints
  exist (`toggle_volatile_pause`, `set_volatile_pause_hours`,
  `set_global_drawdown_threshold`); behavior/trigger logic not yet read.
* [ ] Where Grid Trading's logic lives — not obviously one of the `_sig_*`
  functions found (those look directional/signal-based; Grid Trading is
  typically a different mechanism — placing a ladder of orders rather than a
  single directional signal). May be implemented differently from the other
  9 strategies; worth checking directly.

---

## 4. Rule-Lab (research sandbox)

**Verified 2026-06-27** — see full detail in Section 8 (Deployment / Git
Workflow), under "Rule-Lab — confirmed." Summary: located at
`/home/deploy/rule-lab/` on Hetzner, with its own isolated `venv`, containing
dozens of phase-numbered research scripts and diagnostic/data-fetching tools
clustered around Jun 20-21 — this is the actual workspace where the bulk of
the 58+ candidate strategy research was conducted, separate from both the
Strategy Lab dashboard and the C-13 deployment.

**Remaining to document:**
* [ ] How a strategy moves from Rule-Lab (research) → Strategy Lab (paper
  trading dashboard) → standalone systemd service (as C-13 did) — i.e. is
  there a deliberate "promotion" process, or was C-13's path to its own
  service ad hoc?
* [ ] Data sources used for backtesting/research (historical data range,
  storage format) — likely findable in `rule-lab/data/`, not yet inspected.

---

## 5. C-13 Live Deployment

**Verification history (recorded for transparency):** during this
documentation pass, a local copy of the C-13 daemon was found on the
developer's WSL machine (`/home/nhcp/c13-paper-trade/`) with no installed
systemd service and no database/log files. This was initially — incorrectly —
taken as evidence that C-13 had never been deployed anywhere, and the local
copy was started as a fix. Checking the actual Hetzner server afterward
showed C-13 had in fact been running there correctly since 2026-06-26
19:10:53 UTC, exactly as originally recorded — the local machine simply held
a separate, never-started leftover/staging copy from development, unrelated
to the real deployment. The local instance was stopped and the leftover
directory quarantined to avoid confusion with the real data. **Lesson for
future verification work: confirm the actual deployment target (server) before
concluding something is missing based on its absence on a different machine.**

C-13 (asymmetric BTC dip-entry strategy) — sole survivor of 58+ tested
candidates — runs as its own systemd service on the Hetzner production
server, independent of the Strategy Lab dashboard.

**Confirmed deployment (Hetzner, `deploy@167.233.85.154`):**
* Path: `/home/deploy/c13-paper-trade/`
  (`c13_daemon.py`, `c13_check.py`, `c13-paper-trade.service`,
  `paper_trade.db`, `c13_paper.log`)
* Service: `c13-paper-trade.service`, enabled, active.
* **Actual start: 2026-06-26 19:10:53 UTC** (confirmed via `systemctl status`
  and the daemon's own startup log line) — matches the originally recorded
  start date.
* Confirmed real activity: round 1 daily-close logic ran cleanly for
  2026-06-26, with real Binance BTC price data (`close=60097.27`, day 1/10,
  addon/stop/profit trigger levels computed and logged).

**Strategy parameters (verified from `c13_daemon.py` header — "birth
certificate," explicitly marked DO NOT CHANGE):**
```
ADD_DROP      = 0.02     # addon fires if close <= initial_entry * 0.98
EXIT_PROFIT   = 0.02     # profit exit if close >= avg_entry * 1.02
STOP_LOSS     = 0.03     # stop exit if price <= initial_entry * 0.97
MAX_DAYS      = 10       # force exit on day 10 after entry
COST_PER_UNIT = 0.0025   # 0.25% round-trip per unit
TICK_INTERVAL = 300      # seconds (5 minutes) between ticks
```
Price/kline data source: Binance public API (`BINANCE_PRICE`,
`BINANCE_KLINES` — `api.binance.com`), **not Kraken** — worth noting since the
rest of FlinkTrade uses Kraken Futures. C-13 evaluates against Binance spot
BTC price data. State stored in its own SQLite DB (`paper_trade.db`, a
`rounds` table tracking `round_num`, `open_date`, `open_price`,
`days_elapsed`, `units`, `addon_fired`), fully separate from
`data/strategy_lab/state.db` and from `trader.py`'s per-user state.

**Operational incident, 2026-06-27 (resolved):** During this documentation
session, the local leftover copy described above was mistaken for the only
deployment and was (incorrectly) stopped/disabled/removed on the Hetzner
server itself via a miscommunicated SSH session — i.e. the *real* running
instance was briefly taken down by mistake, not the local leftover. On
restart, the service additionally failed (`status=217/USER`) because the
`.service` unit file being redeployed still contained the local machine's
path (`/home/nhcp/...`) and username (`User=nhcp`) rather than the server's
(`/home/deploy/...`, `User=deploy`) — both corrected in place on the server's
copy at `/etc/systemd/system/c13-paper-trade.service`. Total downtime:
approximately 7 minutes (2026-06-27 ~20:57:47 UTC to ~21:04:34 UTC).
`paper_trade.db` was never deleted and the round-1 state survived intact
across the restart. Given `TICK_INTERVAL = 300` (5 min) and a 10-day/round,
90-day total evaluation window, a 7-minute gap is immaterial to the validity
of the evaluation. No further action needed beyond what's already done; noted
here for an accurate record rather than a silent fix.

**Remaining to document:**
* [ ] What `c13_check.py` does (read-only status check / reporting script,
  inferred from name, not yet confirmed by reading it).
* [ ] How/where C-13's results are intended to be surfaced once it has
  meaningful data — dashboard integration, manual log review, or something
  else.
* [ ] Confirm no lingering references to the local false-start instance exist
  anywhere (e.g. cron, backup scripts) — should be fully inert now.

---

## 6. Data Layer

**Verified 2026-06-27** against `app/strategy_lab.py` directly (the trade-close
code path, `STRATEGY_DEFS`, and the `_cost_migration_done_v2` backfill logic).

**Engine:** SQLite, accessed via `app/state_db.py` (`load_state()` /
`save_state()`). Path: `data/strategy_lab/state.db` (confirmed via
`deploy/backup_db.py` and multiple `scripts/*.py` files).

**Storage model:** Single shared state blob, not a relational schema with one
row per trade in the traditional sense — state is a dict keyed by strategy ID
(string `"1"`–`"10"`, per `STRATEGY_DEFS`), each holding `balance`,
`positions` (open), `trades` (closed, a list), and `grid` (Grid Trading's own
separate substructure — confirms Grid Trading is implemented differently from
the other 9 directional/signal strategies, as suspected; grid logic itself
not yet read).

**Closed trade record — actual fields, verified at the write site
(`app/strategy_lab.py` ~line 1536-1550):**

Inherited from the open position dict via `{**pos, ...}` (exact full set of
open-side fields not yet fully enumerated — confirmed present:
`entry_price`, `quantity`, `side`, `symbol`, `entry_time`, `strategy_id`,
`funding_rate_at_entry`, `open_fee_rate`, `open_slippage_rate`,
`open_spread_rate`):

```
entry_price
quantity
side
symbol
entry_time
strategy_id
funding_rate_at_entry
open_fee_rate
open_slippage_rate
open_spread_rate
```

Added at close:
```
exit_price
exit_time
exit_reason          # current canonical field
close_reason          # duplicate of exit_reason, written at the same time —
                      # not a legacy/current split, both written every close;
                      # candidate for cleanup (pick one canonical name)
gross_pnl             # rounded to 4 decimals
fee_cost              # rounded to 4 decimals
slip_cost             # rounded to 4 decimals
spread_cost           # rounded to 4 decimals
funding_cost          # rounded to 4 decimals, signed (positive = paid,
                      # negative = received) — direction-aware per side,
                      # noted in code as "Fix 9"
funding_received_usd  # rounded to 4 decimals, = max(0, -funding_cost)
total_cost            # rounded to 4 decimals
pnl                   # net P&L, rounded to 2 decimals — note the precision
                      # mismatch vs. the 4-decimal components above; pnl may
                      # not exactly equal gross_pnl - total_cost due to
                      # rounding order
```

**Notable existing infrastructure (more sophisticated than initially
assumed):**
* Fee/slippage/spread costs are computed per-trade at actual rates stored at
  entry (`open_fee_rate` etc.), not estimated retroactively.
* Funding cost is computed with correct directional sign handling (long pays
  when rate is positive, short receives) — explicitly fixed once already per
  an inline comment ("Fix 9").
* A price-plausibility guard rejects a close if the exit price is implausibly
  far from the live reference price (symbol/price mismatch protection) —
  leaves the position open rather than recording a bad close. This is a
  safety feature, not yet listed among the incidents in Section 7 — should be
  added there as a preventive control, distinct from the reactive bug fixes
  already logged.
* A win/loss push notification and Telegram alert fire on every trade close
  (`app/notifications.py`, `app/telegram.py`).
* **A real schema-migration precedent already exists**: `_cost_migration_done_v2`
  is a one-time, flag-gated backfill that added `gross_pnl`/cost fields to
  trades created before cost tracking existed (pre-June-13), with defensive
  guards (skips trades missing required source fields). This is a usable
  pattern to follow for the `strategy_version` backfill (Phase 2 of the
  research platform roadmap) rather than inventing a new migration approach.

**Confirmed NOT present (Trade Journal Phase 1b gap, as anticipated by the
research platform roadmap):**
* No `strategy_version` field anywhere.
* No MAE / MFE (max favorable/adverse excursion during the trade).
* No ATR / RSI / ADX / regime captured at entry time.
* No explicit `holding_period` field (computable from `entry_time`/`exit_time`
  but not stored directly today).

**Remaining to document:**
* [ ] Full enumeration of the open-position dict's fields (only the ones
  referenced in the close-trade excerpt are confirmed above; view the
  position-opening code directly — likely `_open_position` at line 1390 and
  `_open_position_maker` at line 1579 — for the complete set, including any
  stop-loss/take-profit levels stored at entry).
* [ ] Grid Trading's actual logic and its `grid` substructure shape — not yet
  read.
* [ ] Backup/durability: `deploy/backup_db.py` exists and references this
  path — read it to confirm backup frequency/retention, not yet checked.

---

## 7. Known Bugs Fixed

**Verified 2026-06-27** against numbered `# Fix N` comments found directly in
`app/strategy_lab.py` (`grep -n "# Fix [0-9]"`). This list is **more
extensive than previously documented** — at least 9 distinct numbered fixes
exist in code, several not previously captured in any incident log. This
section is a record for historical context, not a TODO — none of these need
re-fixing.

**Recurring bug pattern, worth naming explicitly:** two separate fixes (SL
distance floor, and the ATR entry-gate threshold below) were caused by the
same underlying mistake — **a flat dollar threshold used where a
relative-to-price percentage was needed**, which works fine for BTC but
breaks for ETH (~8% of BTC's price) and SOL (~200%+ of BTC's price at the
time). One instance produced a stop-loss 77% below entry on a live SOL
position before being caught (2026-06-24). Given this exact bug shape
recurred independently in two different places, **a deliberate sweep for any
remaining flat-$ thresholds elsewhere in the codebase is worth doing
proactively**, rather than waiting to find a third instance the same way —
this is a real candidate for the next round of code auditing.

**Numbered fixes, by ID, with full context:**

* **Fix 1** — type-based SL/TP multipliers (`STRATEGY_TYPE` /
  `SL_TP_BY_TYPE` lookup at position open) — not yet reconciled against any
  previously documented incident.
* **Fix 2** — maker order handling: (a) check pending maker fills before
  SL/TP check, (b) skip generating a new signal if a maker limit order is
  already pending for that symbol. Applies to Maker Orders ML / Maker ML
  (strategy IDs 7, 9). Not yet reconciled against any previously documented
  incident.
* **Fix 3** — two parts: (a) direct position sizing from `MAX_NOTIONAL` per
  strategy, replacing an earlier risk_amt/stop-distance formula (removed
  entirely); (b) **the SL-floor flat-$/relative-% bug** described above — a
  flat $50 stop-loss floor was ~0.08% of BTC's price but ~77% of SOL's,
  producing a stop-loss 77% below entry on a live S3 SOL position. Fixed
  2026-06-24 by switching to `SL_FLOOR_PCT = 0.0008` (0.08%, calibrated to
  reproduce the original $50 floor at BTC's price scale). **This is likely
  the same incident as "S3 stop-loss floor unit scaling bug" already in the
  prior incident list** — same strategy (S3), same symptom class (unit
  scaling) — treat as confirmed-matched rather than a new finding, pending a
  direct date/detail cross-check.
* **Fix 4** — macro regime filter: blocks SELL signals when 1H EMA9 > EMA21
  (i.e. don't sell into an uptrend at the 1-hour macro level), for all
  strategies not in a small excluded set. Not yet reconciled against any
  previously documented incident — appears to be a new finding from this
  session, not previously logged.
* **Fix 5** — two-part history, both parts a "flat-$ vs relative-%" bug
  (see pattern note above): (a) original correction — ATR entry-gate
  threshold changed from a flat $150 (unreachable for ETH/SOL given their
  price scale) to `ATR_MIN_PCT = 0.0024` (0.24% of price, calibrated from the
  original $150-at-BTC's-price ratio). **This is very likely the same
  incident as the already-documented "ATR entry filter unit mismatch, fixed
  with ATR_MIN_PCT=0.0024" — confirmed by the identical constant value.**
  (b) **Separate, later revision** (June 20 2026): discovered the gate was
  measuring 5-minute ATR for strategies whose actual decision horizon is
  1-hour — a measurement-timeframe mismatch, not a threshold-value mismatch,
  confirmed via backtest to cause a 66x swing in how often the gate opens,
  larger than any effect from the threshold number itself. Six strategies
  (`ATR_1H_GATED_IDS`) now gate on 1H ATR computed from the last 14 *closed*
  hourly candles (explicitly drops the still-forming current-hour candle,
  since Kraken's API returns it and including it would bias the reading low
  early in each hour). SL/TP sizing itself is unchanged (still uses 5m ATR) —
  only the entry gate's measurement changed. **This revision is not yet
  reflected in the prior incident list and should be added as a follow-on
  to the original Fix 5/Incident 10, since it's a refinement of the same gate,
  not a brand-new bug.**
* **Fix 6** — enhanced entry logging. Observability only, not a behavioral
  fix.
* **Fix 7** — ML strategies get a time-stop: positions auto-close after 6
  candles (30 minutes) regardless of other exit conditions
  (`ML_STRATEGY_IDS`, `TIME_STOP_CANDLES`). **This is very likely connected
  to the previously-found migration comment** ("Ensure existing strategy
  states have 'id' so `_open_position_maker` can pass correct strategy_id —
  avoids ML time-stop silently breaking," found earlier in `STRATEGY_DEFS`'s
  state-loading code) — i.e. Fix 7 introduced the time-stop, and a *later*,
  separate fix (the `STRATEGY_DEFS` migration) addressed a way this time-stop
  could silently fail to apply. Two related but distinct fixes, not one.
* **Fix 9** — funding cost direction correctness: capture the funding rate
  at entry (not just at exit) so the paid/received calculation uses the
  correct historical rate and the correct sign (long pays when rate is
  positive, short receives) — also includes a fallback to current rate for
  positions opened before this fix existed. Not yet reconciled against any
  previously documented incident — appears to be the same fix referenced
  multiple times in Section 6's trade-record schema, not previously logged
  as a standalone "incident."
* **Fix 8** — not found by this grep pass; either it doesn't exist as a
  numbered comment, was removed, or uses different phrasing. Not yet located.

**Previously documented incidents (from prior conversation/memory — not
re-verified line-by-line in this session, listed for completeness):**
1. Duplicate-process PID-lock issue.
2. S3 stop-loss floor unit scaling bug — **likely = Fix 3(b) above.**
3. Dashboard badge label bug.
4. 24-hour cooldown timezone bug (plus a follow-on bug introduced by that
   fix) — note: a "24h cooldown" for S3 (Sentiment Contrarian) is referenced
   in code near the Fix 2 context above ("S3 Sentiment: 24h cooldown prevents
   re-entry within the same fear/greed event") — likely the same feature this
   incident refers to, not yet cross-checked in full.
5. S6 stale label bug.
6. Incident 8 — 4-day silent save freeze (`.lastrowid` AttributeError in
   `state_db.py`).
7. Incident 9 — phantom $8,430 Grid P&L from 10 mismatched positions.
8. Incident 10 — ATR entry filter unit mismatch, `ATR_MIN_PCT=0.0024` —
   **likely = Fix 5(a) above**, confirmed by identical constant.
9. Incident 11 — zero-trades investigation, confirmed working-as-designed,
   not a bug; PI_ETHUSD zero-ATR confirmed as real Kraken behavior.

**New, not-yet-cleaned-up item found during this session:** a comment marked
`# TEMP DIAGNOSTIC (approved 2026-06-19): log HOLD reasons for S1/S3/S4/S6/
S7/S9 ... Remove once confirmed` is still present in the code (near the Fix 4
context). Worth checking whether the investigation it refers to ("5th+ bots
not executing") was concluded and this diagnostic logging can now actually be
removed as originally intended.

**Known data-integrity caveat (previously documented, unchanged):** 3 of 138
commits in the repo have commit messages that do not match their diffs.
Large commits should be reviewed by diff, not by message, when reconstructing
history.

**Remaining to document:**
* [ ] Direct date/diff cross-check to fully confirm the "likely = " matches
  above (Fix 3↔Incident "S3 stop-loss," Fix 5(a)↔Incident 10) rather than
  treating textual/constant similarity as full proof.
* [ ] Locate "Fix 8" or confirm it doesn't exist under that numbering.
* [ ] Resolve the TEMP DIAGNOSTIC comment — remove if the investigation is
  concluded.
* [ ] Reconcile incident #4 (24-hour cooldown timezone bug) against the S3
  fear/greed 24h cooldown feature found in this session.

---

## 7a. Separately Identified Defect (not from the "Fix N" list)

**Grid Trading dashboard description does not match its actual
implementation.** Found at `app/strategy_lab.py:213`:

```python
{"id": 2, "name": "Grid Trading", "desc": "20 grid levels ±0.5%. $25/position.", ...}
```

Actual constants (lines 46-49):
```python
GRID_LEVELS  = 10     # not 20
GRID_STEP    = 0.010  # 1.0%, not 0.5%
GRID_SIZE    = 100.0  # $100/position, not $25
```

`GRID_LEVELS = 10` produces 10 levels above and 10 below center (20 total
price levels) — possibly the source of "20" in the stale text, but the text
reads as 20 *per side*, which is incorrect either way; the step and position
size are both wrong outright. The description also omits two real mechanisms
discovered while reading the grid tick logic: a 4-hour-ADX trend-regime pause
(new grid entries pause when 4H ADX > 25, i.e. when BTC is trending rather
than ranging — existing positions continue) and a 24-hour grid reset
(closes all open grid positions and re-centers if the grid hasn't reset in
24 hours).

**This is a simple, low-risk text fix** — update the `"desc"` string at line
213 to match reality, e.g.: `"10 levels each side, ±1% steps, $100/position. Pauses on 4H trend (ADX>25). Resets every 24h."`
Not done as part of this documentation pass (out of scope per Section 10 —
no fixes during the as-built documentation, only recording).

---

## 8. Deployment / Git Workflow

**Verified 2026-06-27** directly against the Hetzner production server.

Flow: local → GitHub → server.

* Server deploy key is **read-only** — all pushes must originate locally.
* Pattern used to sync server with a local fix:
  ```
  git remote add hetzner ssh://deploy@167.233.85.154/home/deploy/FlinkTrade
  git fetch hetzner
  git merge --ff-only hetzner/main
  git push origin main
  git remote remove hetzner
  ```

**Production systemd services (confirmed via `/etc/systemd/system/`, all
enabled under `multi-user.target.wants`):**

1. **`flinktrade.service`** — the web app. Gunicorn, 3 workers, bound to
   `127.0.0.1:5000`, runs `main:app` from `/home/deploy/FlinkTrade`
   (presumably reverse-proxied by Nginx from the public domain — Nginx config
   itself not yet read). Installed Jun 10.
2. **`flinktrade-bot.service`** — the trading bot tick loop. Runs `bot.py`
   directly via the venv's Python (`PYTHONUNBUFFERED=1` set). Ordered to start
   `After=flinktrade.service`. This is the single process that runs both
   `strategy_lab_tick()` and the `trader.py`/`signals.py` combined-signal
   system on every tick (see Sections 2-3). Installed Jun 12. **Minor defect
   noted, not yet fixed:** the unit file has a duplicate `[Service]` section
   header (two `[Service]` lines in a row before the actual directives).
   Harmless to systemd in practice but should be cleaned up.
3. **`c13-paper-trade.service`** — C-13's independent daemon (see Section 5).

**Note on `deploy/cryptobot.service`, `deploy/cryptobot-bot.service`,
`deploy/billing-cron.service`, `deploy/check-payments.service`, and
`deploy/setup.sh` (all present in the repo's `deploy/` folder):** these
reference a different app directory (`/opt/cryptobot`), a different system
user (`cryptobot`), and a different repo name (`crypto-bot.git`, with a
placeholder `YOUR_USERNAME`) than what's actually deployed on the production
server. **Strong evidence these are unused template/scaffold files** —
likely generated early in the project (possibly from an AI-assisted starter
template) and never actually used to provision the real server, which was set
up by hand with the `deploy` user and `/home/deploy/FlinkTrade` path instead.
Not yet directly confirmed by diffing their content against the real
`flinktrade.service`/`flinktrade-bot.service` files, but the naming mismatch
alone is strong signal. **Candidate for cleanup/removal** once confirmed —
keeping unused deployment scripts that describe a different architecture than
what's real is exactly the kind of thing that misleads future readers
(including this document's own earlier draft, which initially over-trusted
assumptions rather than the real server state).

**Rule-Lab — confirmed, more extensive than previously described:**
Location: `/home/deploy/rule-lab/` on Hetzner, with its own `venv` (isolated
from FlinkTrade's main app environment). Contains dozens of research scripts
clustered around Jun 20-21 timestamps, consistent with an intensive research
sprint: numbered "phase" scripts (`phase3_*`, `phase4_*`, `phase34_*`,
`phase_cointegration.py`, `phase_grid_inventory.py`,
`phase_sol_basis_scrutiny.py`, `phase_regime_split.py`, and others),
diagnostic scripts (`diag_basis_decay.py`, `diag_exit_reasons.py`,
`diag_lag.py`, `diag_squeeze.py`, `diag_trade_detail.py`), and data-fetching
scripts for multiple sources (Binance spot/perp/quarterly futures, funding/OI,
DVOL, orderflow — `fetch_binance.py`, `fetch_perp_klines.py`,
`fetch_quarterly_futures.py`, `fetch_funding_oi.py`, `fetch_dvol.py`,
`fetch_orderflow_data.py`). This is clearly the actual workspace where the
bulk of the 58+ candidate research was conducted — separate from both
`app/strategy_lab.py` (Strategy Lab dashboard) and `c13-paper-trade/`
(C-13's standalone deployment). Has its own `data/` and `logs/` directories
and output logs from specific research runs (`revalidation_output.log`,
`scrutiny4b_output.log`, `scrutiny4_output.log`).

**C-13 status reporting:** `c13_check.py` (in `/home/deploy/c13-paper-trade/`)
is a manually-run, read-only CLI reporter — not automated, not wired into
the dashboard. Run via `python3 c13_check.py` whenever a status check is
wanted. Reads `paper_trade.db` directly and prints: days running vs. a
`MIN_DAYS = 90` threshold (note: the code's own comment describes this as
"minimum paper-trade days before capital discussion," not as a fixed
evaluation window that concludes at day 90 — worth reconciling this framing
against Decision #005's "90-day paper-trading evaluation milestone" language,
since they may mean slightly different things: a minimum before a follow-up
decision becomes relevant, vs. a fixed-length experiment that ends and gets
judged), rounds closed with win/stop/forced-exit breakdown, win rate,
cumulative net %, current open round detail (entry, units, stop/profit/addon
trigger prices), and a table of the 10 most recent rounds. This script itself
is a small, working precedent for the kind of per-strategy reporting the
research-platform roadmap's Phase 3 (Strategy Comparison) aims to generalize
across all strategies — worth using as a reference implementation rather than
designing that feature from scratch.

**CI/CD:** `.github/workflows/ci.yml` exists in the repo (confirmed present
via `find`). Contents not yet read in this session — `[ ]` below.

**Remaining to document:**
* [ ] Read `.github/workflows/ci.yml` contents — confirms or denies whether
  the "CI/CD fix" pending item refers to a broken existing pipeline or an
  aspirational/unused one (parallel to the `deploy/cryptobot*` situation).
* [ ] Confirm `deploy/cryptobot*.service` and `deploy/setup.sh` are genuinely
  unused (e.g. via `git log` on when they were added/last touched, and
  whether anything still references them) before removing them in cleanup.
* [ ] Nginx configuration — not yet read; presumably reverse-proxies the
  public domain to `flinktrade.service`'s `127.0.0.1:5000`, not yet confirmed.
* [ ] Fix the duplicate `[Service]` header in `flinktrade-bot.service` (minor,
  low-risk, but should be a small explicit cleanup commit, not bundled
  silently into something else).
* [ ] Reconcile Decision #005 / roadmap language ("90-day evaluation
  milestone") against `c13_check.py`'s actual framing ("minimum days before
  capital discussion") — decide explicitly which framing governs the eventual
  revisit decision, rather than letting the two coexist ambiguously.

---

## 9. Open Questions / Gaps in This Document

The most significant surprises found while writing this document, recorded
here rather than silently smoothed over:

* [x] **System #1 is not dormant scaffold — it's the actual multi-tenant
  product** (login, 2FA, billing, encrypted per-user Kraken keys), running in
  the same `bot.py` process as Strategy Lab on every tick. The original draft
  of this document had this backwards. See Section 2.
* [x] **C-13's systemd service was briefly down on Hetzner today
  (2026-06-27) due to a verification mistake during this documentation
  session** — a local leftover/never-started copy of the daemon was found on
  the developer's WSL machine and mistaken for the only deployment; the real
  Hetzner instance (running correctly since 2026-06-26 as originally
  documented) was then accidentally stopped while trying to "fix" a problem
  that didn't exist on the server. ~7 minutes of downtime, data intact, no
  material impact on the 90-day evaluation. See Section 5 for full detail.
  Recorded here as a process lesson: confirm the actual deployment target
  before concluding something is broken based on a different machine's
  state.
* [x] **Grid Trading's dashboard description doesn't match its own code** —
  not a minor rounding difference, but wrong on levels, step size, and
  position size simultaneously, plus omitting two real mechanisms (4H trend
  pause, 24H reset) entirely. See Section 7a.
* [x] **The same "flat-$ vs relative-%" bug occurred independently at least
  twice** (SL floor, ATR entry gate) — a real pattern worth a proactive sweep
  rather than two isolated incidents. See Section 7.
* [x] **`deploy/cryptobot*.service` and `deploy/setup.sh` describe a
  different architecture than what's actually deployed** (different app
  directory, system user, and repo name) — confirmed via git history as
  added once on 2026-06-10 and never touched again. Strong candidate for
  removal. See Section 8.
* [x] **`c13_check.py`'s own framing ("minimum days before capital
  discussion") may not exactly match Decision #005's framing ("90-day
  evaluation milestone")** — worth resolving explicitly which governs the
  eventual revisit decision. See Section 8.
* [ ] (Add further items here as remaining `[ ]` checklist items throughout
  this document get resolved in future sessions.)

---

## 10. Explicitly Out of Scope for This Document

* Redesign proposals.
* The trade-record schema v2 / strategy versioning work (tracked separately,
  see Research Decision #005 consequence section).
* Analytics dashboards, reporting, event sourcing — none of this exists yet and
  none of it belongs in an "as-built" document.

**Note on the C-13 service restoration (2026-06-27):** restarting C-13's
systemd service after the verification mistake described in Section 9 was
treated as out-of-band emergency remediation of an active production issue
(a live 90-day evaluation that was actually down at that moment), not as
"cleanup" or "fixing bugs" in the sense this section means to exclude. The
distinction: this document does not initiate improvements to working code
based on what it finds, but it does not refuse to fix something that broke
*during* the act of documenting it, especially when the thing broken is a
live, time-sensitive process. The Grid Trading text mismatch and the
cryptobot template files, by contrast, were left untouched per this section's
original intent, since neither was an active incident.
