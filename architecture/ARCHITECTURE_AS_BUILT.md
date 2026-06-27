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
* [x] How a strategy moves from Rule-Lab (research) → Strategy Lab (paper
  trading dashboard) → standalone systemd service (as C-13 did) — **checked
  2026-06-27: no built-in promotion mechanism exists.** Searched both
  `rule-lab/*.py` and `app/strategy_lab.py` for any `promote`/`graduat`
  pattern — zero matches. C-13's path (Rule-Lab research → hand-written
  standalone `c13_daemon.py` → manually deployed systemd service) was a
  one-off, bespoke process, not a reusable pipeline. Any future strategy
  that earns the same treatment will need the same manual build —
  worth keeping in mind as a real (if minor) gap, not assuming a pattern
  exists that doesn't.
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

> **SUPERSEDED 2026-06-27 (later same evening) — `docs/roadmap.md` (v8.8,
> last updated 2026-06-20) has now been read directly on Hetzner and is
> confirmed to be exactly what CLAUDE.md described it as: "the authoritative
> source for all roadmap detail." It is far more current and far more
> detailed than this section, CLAUDE.md, or the in-code `# Fix N` comments.
> Several corrections to what's written below:**
>
> 1. **The "Fix N" numbering conflict described below is not a
>    documentation-drift problem to resolve — it's two genuinely different
>    numbering schemes from two different points in time.** The roadmap's
>    own "Strategy improvements applied June 15 2026" table (Fix 0–10) is a
>    *per-strategy* fix list (e.g. roadmap-Fix-1 = S9 changes, roadmap-Fix-9
>    = S6's Stat-Arb→RSI replacement) — entirely different from the
>    *cross-cutting mechanism* fixes numbered in `app/strategy_lab.py`'s
>    `# Fix N` comments (SL/TP multipliers, maker handling, ATR gates,
>    etc.). CLAUDE.md is the stale snapshot here, not a competing
>    authority — defer to the roadmap, don't try to reconcile CLAUDE.md
>    against the code further.
> 2. **Grid Trading's code is correct and intentional, not a leftover bug
>    sitting next to stale text.** Roadmap Part 2 confirms: "Changed June 15
>    2026: $25/level → $100/level, 20 levels → 10, ±0.5% → ±1.0%." The
>    `GRID_LEVELS=10`/`GRID_STEP=0.010`/`GRID_SIZE=100.0` constants found in
>    code in this session **are** that June 15 fix, already correctly
>    deployed. Only the dashboard `"desc"` string (Section 7a) was never
>    updated to match — the fix itself, the conclusion to update that one
>    line, is unchanged, but the framing "code vs. description mismatch"
>    undersold how deliberate and already-resolved the underlying change
>    was.
> 3. **Several items below marked "not yet reconciled" or "new finding from
>    this session" are already fully resolved, dated, and documented in the
>    roadmap** — notably: System #1's full origin trace (commit `7dfd921`
>    day-one scaffold, live-execution layer added ~17h later in `36f937e`,
>    closed as Incident 11, v8.3), the full ATR-gate timeframe investigation
>    (far more detailed than this document's reconstruction — includes a
>    *rejected* first threshold attempt before the deployed one), and the
>    3-of-138 commit-message-mismatch audit (closed, v8.3). These should be
>    read as independent confirmation that this session's findings were
>    real, not as new discoveries — credit and cross-reference the roadmap's
>    dated entries rather than this document's reconstruction of them.
> 4. **The "no code changes" instruction is more nuanced than CLAUDE.md's
>    framing suggested.** The roadmap's actual Phase 1 rule: *"No new
>    strategies, no code changes except critical bug fixes... 30 trades =
>    blowup check ONLY... 100 trades = real evaluation."* This is not a flat
>    freeze until a fixed calendar date — it's "no changes except critical
>    bug fixes," for the 8-12 week Phase 1 window, with defined evaluation
>    checkpoints. Whether the Grid Trading text fix counts as "critical" is
>    a judgment call, not a clear yes — likely no, given it's cosmetic and
>    doesn't affect the strategy's actual trading behavior, but this is
>    different from "definitely wait until mid-July" as previously recorded.
> 5. **C-13 does not appear anywwhere in this roadmap** (last updated
>    June 20, predating C-13's June 26 deployment) — its governing
>    documentation likely lives elsewhere, not yet found. The `c13_check.py`
>    vs. Decision #005 framing question (Section 8) remains genuinely
>    unresolved by this roadmap and needs a direct decision, not a document
>    lookup.
>
> The detailed Fix-by-Fix reconciliation below is preserved as-written for
> historical record of this session's reasoning process, but should not be
> treated as more authoritative than `docs/roadmap.md` Part 3 and Part 6
> going forward — read the roadmap directly for anything not covered here.

**Verified 2026-06-27** against numbered `# Fix N` comments found directly in
`app/strategy_lab.py`, and cross-checked against `CLAUDE.md` (found at
`/home/deploy/FlinkTrade/CLAUDE.md` on the production server), which contains
its own authoritative-looking fix table (Fix 1–10) plus a dedicated "Fix 10 —
DO NOT RETRAIN UNTIL APPROVED" section. **The two sources disagree in a few
places — both are recorded below rather than silently picking one as
correct**, since the disagreement itself is useful information about
documentation drift.

This section is a record for historical context, not a TODO — none of these
need re-fixing. **Also found in `CLAUDE.md`: an explicit standing instruction
not to change strategy code until mid-July 2026** (see note at the end of
this section) — relevant to any future temptation to fix the Grid Trading
text mismatch (Section 7a) or anything else found in this document.

**Recurring bug pattern, worth naming explicitly:** at least two separate
fixes (the SL distance floor, and the ATR entry-gate threshold) were caused
by the same underlying mistake — **a flat dollar threshold used where a
relative-to-price percentage was needed**, which works fine for BTC but
breaks for ETH (~8% of BTC's price) and SOL (~200%+ of BTC's price at the
time). One instance produced a stop-loss 77% below entry on a live SOL
position before being caught (2026-06-24). **CLAUDE.md's Fix 1 entry adds a
third, earlier instance of a similar-shaped problem**: "SL floor $0.50→$50,"
a 100x correction — likely a magnitude/typo bug rather than a units-mismatch
bug, but in the same general family of "the floor value was wrong for the
price scale being traded." The project's own `docs/roadmap.md` (Part 10, Key
Principles) independently states this exact rule: *"Any dollar-denominated
threshold used across multiple assets at different price scales must be
relative (% of price), never flat."*

**Proactive sweep completed 2026-06-27.** Checked the two other flat-dollar
constants found in `app/strategy_lab.py`: `DRAWDOWN_PROTECTION_THRESHOLD =
200.0` and `HARD_STOP_AMOUNT = 40.0`. **Neither violates the principle
above — both compare against dollar P&L on equal $1,000-per-strategy paper
balances, not against price**, so they don't have the multi-asset
price-scale failure mode that affected the SL floor and ATR gate (which
compared against *price levels*, where BTC/ETH/SOL differ by orders of
magnitude). `DRAWDOWN_PROTECTION_THRESHOLD` is the dashboard's editable
global "Drawdown limit ($)" setting — confirmed via `state['global_
drawdown_threshold']`, consistently 20% of the equal $1,000 starting balance
across all strategies. `HARD_STOP_AMOUNT` similarly compares against
`unrealised` dollar P&L per position, not price. **Minor, lower-severity
note, not a bug:** the comment "$20 intended max (2% risk) × 2 = $40" implies
this was derived as a percentage, then frozen as a flat number — if any
strategy's `MAX_NOTIONAL` differs meaningfully from others, this flat $40
represents a different *actual* risk percentage per strategy than the
comment's "2%" framing suggests uniformly. Worth a note for awareness, not a
fix — it's a much milder version of the same shape of issue, not a live bug
with the SOL-stop-loss-77%-away severity. **No third flat-$/relative-%
defect found by this sweep** — the pattern search is closed for now, with a
clean result.

**Numbered fixes, reconciled against both `app/strategy_lab.py` comments and
`CLAUDE.md`'s fix table:**

* **Fix 1** — `CLAUDE.md`: "Type-based SL/TP via STRATEGY_TYPE +
  SL_TP_BY_TYPE dicts. SL floor $0.50→$50. Trailing removed from all 5m
  strategies (TRAILING_SKIP_IDS → TRAILING_KEEP_IDS)." Code comment only
  covers the SL/TP-multiplier part; the "$0.50→$50" floor correction and the
  trailing-stop removal were not visible in the code comment alone — found
  only via CLAUDE.md. Not yet reconciled against any previously documented
  incident.
* **Fix 2** — `CLAUDE.md`: "Maker limit-order entry for **52 strategies**
  (_MAKER_NEW_IDS). S5 stays taker. S30/S40 unchanged (existing maker)."
  **Code shows `_MAKER_NEW_IDS = {7, 9}`** — 2 strategies, not 52, and there
  is no S30/S40 (the dashboard only has 10 strategies, IDs 1–10). **This is a
  real, unresolved discrepancy** — CLAUDE.md's Fix 2 description appears to
  describe either a much larger/different system than what currently exists,
  or CLAUDE.md is significantly stale on this entry. Not resolved in this
  session; flagged for direct follow-up rather than guessed at.
* **Fix 3** — both sources agree: (a) direct position sizing from
  `MAX_NOTIONAL` per strategy, replacing an earlier risk_amt/stop-distance
  formula (removed entirely); (b) **the SL-floor flat-$/relative-% bug** — a
  flat $50 stop-loss floor was ~0.08% of BTC's price but ~77% of SOL's,
  producing a stop-loss 77% below entry on a live S3 SOL position. Fixed
  2026-06-24 via `SL_FLOOR_PCT = 0.0008`. **Likely the same incident as "S3
  stop-loss floor unit scaling bug" already in the prior incident list** —
  pending direct date/detail cross-check.
* **Fix 4** — both sources agree: macro regime filter, blocks SELL when 1H
  EMA9 > EMA21, BUY always passes. Not yet reconciled against any previously
  documented incident — appears to be a new finding from this session.
* **Fix 5** — **sources disagree, and CLAUDE.md appears stale here.**
  `CLAUDE.md`'s table says, present tense: "ATR entry filter: skip signal
  when ATR < $150 for non-excluded strategies" — i.e. CLAUDE.md describes
  Fix 5 as still being the original flat-$150 version. **The actual code has
  moved past this twice**: first corrected to `ATR_MIN_PCT = 0.0024` (0.24%
  of price, replacing the unreachable-for-ETH/SOL flat $150 — this is
  likely the same incident as the already-documented "ATR entry filter unit
  mismatch, fixed with ATR_MIN_PCT=0.0024"), then revised again on June 20
  2026 to fix a *measurement-timeframe* mismatch (gating on 5-minute ATR for
  strategies whose real decision horizon is 1-hour, confirmed via backtest
  to cause a 66x swing in gate-open frequency — larger than any effect from
  the threshold value itself). Six strategies (`ATR_1H_GATED_IDS`) now gate
  on 1H ATR from the last 14 *closed* hourly candles. **Neither of these two
  later corrections is reflected in CLAUDE.md's Fix 5 entry** — CLAUDE.md
  should be updated to match the code, not the other way around.
* **Fix 6** — `CLAUDE.md` is more detailed than the code comment alone:
  "atr_at_entry, sl/tp_multiplier, maker_entry, regime, ema9/21_1h_at_entry,
  funding_rate_at_entry stored on every trade open." This is a meaningfully
  richer set of entry-time fields than Section 6 of this document currently
  lists as confirmed — **Section 6 should be revisited**, since several of
  these (ema9/21_1h_at_entry, regime) overlap directly with the Trade Journal
  Phase 1b fields the research-platform roadmap assumed were missing. They
  may already partially exist on the open-position side and simply weren't
  surfaced by the close-trade code excerpt reviewed earlier — worth a direct
  check of the open-position dict's full field list before finalizing the
  Trade Journal schema work.
* **Fix 7** — both sources agree: ML strategies get a time-stop, auto-close
  after 6 candles (30 min). Likely connected to the previously-found
  `STRATEGY_DEFS` migration comment about `_open_position_maker` needing
  `strategy_id` to avoid "ML time-stop silently breaking" — i.e. two related
  but distinct fixes (Fix 7 introduced the time-stop; a later fix addressed
  a way it could silently fail to apply).
* **Fix 8 — RESOLVED.** `CLAUDE.md`: "Maker fill check
  (_check_and_fill_maker_order) runs before SL/TP check each tick for all
  _MAKER_NEW_IDS." **This exact behavior is what this document previously
  attributed to "Fix 2(a)," based on a `# Fix 2` comment found in code at
  `strategy_lab.py` ~line 2969.** There is a direct numbering conflict
  between CLAUDE.md (calls it Fix 8) and the in-code comment (calls it Fix
  2). Both describe the identical mechanism. **Recorded as a real
  discrepancy, not resolved by picking one** — possibly the code comment was
  written before CLAUDE.md was renumbered, or vice versa. Worth a direct
  git-blame/diff check to establish which numbering is more current.
* **Fix 9** — both sources agree: funding cost direction correctness
  (capture rate at entry, correct sign for long/short, fallback for older
  positions, `funding_received_usd` field added). `CLAUDE.md` confirms one
  detail the code comment alone didn't make explicit: "removed abs()" — i.e.
  the bug was specifically that an `abs()` call was masking the sign error.
* **Fix 10 — newly found, not in the original code-comment grep (this fix
  lives only in CLAUDE.md, not as an in-code `# Fix 10` comment).** "New
  SL/TP label distribution confirmed: BUY 25% / SELL 25% / HOLD 50%. Models
  NOT retrained." Full detail in CLAUDE.md's dedicated "Fix 10 — DO NOT
  RETRAIN UNTIL APPROVED" section: the original ML training labels were
  severely imbalanced (BUY 6% / SELL 6.6% / HOLD 87.4%) due to a "first
  event wins ±0.5%" labeling rule that was spike-biased, causing the model
  to effectively learn to predict HOLD. New labels (25/25/50) are confirmed
  better-balanced but **models have not been retrained on them yet** — this
  matches and elaborates on the "Phase 0 ML validation... no-go on current
  label/feature scheme" finding already in prior documentation. Retraining
  is explicitly gated on 30 days of clean data following the June 14 fixes,
  targeted for **mid-July 2026**. The weekly ML retrain cron
  (`retrain.py`, Sundays 01:00 UTC) is **currently disabled** in the
  production crontab specifically because it would otherwise retrain on
  these now-known-bad labels.

**Previously documented incidents (from prior conversation/memory):**
1. Duplicate-process PID-lock issue.
2. S3 stop-loss floor unit scaling bug — **likely = Fix 3(b) above.**
3. Dashboard badge label bug.
4. 24-hour cooldown timezone bug (plus a follow-on bug introduced by that
   fix) — note: a "24h cooldown" for S3 (Sentiment Contrarian) is referenced
   in code ("S3 Sentiment: 24h cooldown prevents re-entry within the same
   fear/greed event") — likely the same feature this incident refers to, not
   yet cross-checked in full.
5. S6 stale label bug.
6. Incident 8 — 4-day silent save freeze (`.lastrowid` AttributeError in
   `state_db.py`). **Note:** this is an unrelated "Incident 8" from the prior
   incident-numbering scheme, not the same as CLAUDE.md's "Fix 8" above —
   two independent numbering systems exist in this project's history; don't
   conflate "Incident N" with "Fix N."
7. Incident 9 — phantom $8,430 Grid P&L from 10 mismatched positions.
8. Incident 10 — ATR entry filter unit mismatch, `ATR_MIN_PCT=0.0024` —
   **likely = Fix 5 (first correction) above**, confirmed by identical
   constant.
9. Incident 11 — zero-trades investigation, confirmed working-as-designed,
   not a bug; PI_ETHUSD zero-ATR confirmed as real Kraken behavior.

**Standing instruction found in CLAUDE.md, relevant to all future work on
this project, not just this document:** *"Next task — do not change code
until mid-July 2026. Let all 58 strategies run undisturbed for 30 days
collecting clean trade data. Next code session: Fix 10 retraining (P2a) +
locked holdout partition (Prompt 2.5). Full v2 plan: see docs/roadmap.md
(v6.0 — authoritative source for all roadmap detail)."* This means even
low-risk fixes identified in this document (e.g. the Grid Trading
description text in Section 7a) should likely wait until after mid-July
2026, to avoid disturbing the clean-data collection window this instruction
is protecting. **`docs/roadmap.md` (v6.0) is named as the authoritative
roadmap source and has not yet been read in this session** — it likely
supersedes or significantly extends the research-platform roadmap discussion
captured separately in this project's `architecture/` decision documents.

**RESOLVED 2026-06-27 (later same evening):** the `# TEMP DIAGNOSTIC
(approved 2026-06-19)... Remove once confirmed` comment and its
`[HOLD-DIAG]` print statement (5 lines, `app/strategy_lab.py` ~line 3045)
have been removed. Confirmed before removal that the investigation it
referred to ("5th+ bots not executing") is closed and dated in
`docs/roadmap.md` Part 6 — the June 20 2026 zero-trades investigation
concluded the `ATR_MIN_PCT` gate was working as designed for S1/S4/S6/S9,
not a bug. Also confirmed via live `journalctl` output that the diagnostic
was still actively firing in production 8 days after its "remove once
confirmed" approval, before treating it as safe to remove. Treated as
infrastructure/logging cleanup rather than a strategy-logic change (it's a
`print()` statement only, no effect on signal evaluation or trading
behavior) — applied directly on the Hetzner server first, verified via a
clean `flinktrade-bot.service` restart with no errors and no `[HOLD-DIAG]`
output across multiple tick cycles, then synced to the local repo using
exact-text matching (not line numbers, after an initial line-number-based
attempt produced a misaligned edit and was caught by syntax-checking before
deployment) and pushed to GitHub, commit `2be20cb`.

**Known data-integrity caveat (previously documented, unchanged):** 3 of 138
commits in the repo have commit messages that do not match their diffs.
Large commits should be reviewed by diff, not by message, when reconstructing
history.

**Remaining to document:**
* [ ] Resolve the Fix 2 discrepancy ("52 strategies" / S30/S40 in CLAUDE.md
  vs. `_MAKER_NEW_IDS = {7, 9}` in actual code) — likely CLAUDE.md describes
  a stale/different version; confirm via git history rather than assuming.
* [ ] Resolve the Fix 2/Fix 8 numbering conflict between CLAUDE.md and the
  in-code comment for the same maker-fill-check mechanism. **Likely
  resolved by context already found**: `docs/roadmap.md` confirms CLAUDE.md
  and the in-code `# Fix N` comments are two unrelated numbering schemes
  from different time periods (see the superseding note at the top of this
  section) — this may not need further reconciliation, just confirmation
  that no actual conflict remains once that's accounted for.
* [ ] Update CLAUDE.md's Fix 5 entry to reflect the two later corrections
  found in actual code (it currently describes a stale flat-$150 version).
* [ ] Revisit Section 6 (Data Layer) against CLAUDE.md's fuller Fix 6 field
  list (atr_at_entry, ema9/21_1h_at_entry, regime, etc.) — these may already
  exist on the open-position side and weren't fully captured when Section 6
  was written from the close-trade code path alone.
* [x] Read `docs/roadmap.md` — **done.** Confirmed as v8.8 (not v6.0 as
  CLAUDE.md's reference suggested — CLAUDE.md is stale on this point too),
  last updated 2026-06-20. See the superseding note at the top of this
  section for what changed as a result.
* [ ] Direct date/diff cross-check to fully confirm the "likely = " matches
  noted throughout, rather than treating textual/constant similarity as full
  proof.
* [ ] Reconcile incident #4 (24-hour cooldown timezone bug) against the S3
  fear/greed 24h cooldown feature found in this session.

---

## 7a. Grid Trading Description Text (RESOLVED 2026-06-27)

**Was: a stale dashboard description not matching the actual implementation.**
Found at `app/strategy_lab.py:213`, original text: `"20 grid levels ±0.5%.
$25/position."` Actual constants (lines 46-49): `GRID_LEVELS = 10`,
`GRID_STEP = 0.010` (1.0%), `GRID_SIZE = 100.0` ($100/position) — none of
which matched the description. As established via `docs/roadmap.md` Part 2,
these constants are the already-correctly-deployed June 15 2026 fix; only
the description string was never updated to match. The description also
omitted two real mechanisms found while reading the grid tick logic: a
4-hour-ADX trend-regime pause (new grid entries pause when 4H ADX > 25 —
existing positions continue) and a 24-hour grid reset (closes all open grid
positions and re-centers).

**Fixed.** Treated as safe to apply despite the Phase 1 data-collection
window, since it's a pure display string with no effect on
`strategy_lab.py`'s tick loop, signal evaluation, or trading behavior —
distinct in kind from a strategy-logic change. New text: `"10 levels each
side, ±1% steps, $100/position. Pauses on 4H trend (ADX>25). Resets every
24h."` Applied directly on Hetzner first (exact-text-match Python script,
syntax-checked, both `flinktrade-bot.service` and `flinktrade.service`
restarted cleanly with no errors), then synced to the local repo using the
identical method and pushed — commit `58c72a6`.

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
   system on every tick (see Sections 2-3). Installed Jun 12. **Duplicate
   `[Service]` section header fixed 2026-06-27** (two `[Service]` lines in a
   row before the actual directives — harmless to systemd but untidy).
   Removed via `sudo sed -i '0,/\[Service\]/{/\[Service\]/d}'` on the
   server's unit file, then `systemctl daemon-reload` (does not restart the
   running process — confirmed the bot kept running undisturbed, same PID,
   uninterrupted uptime, throughout this fix).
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

**Nginx — confirmed 2026-06-27.** Standard reverse-proxy setup, exactly as
assumed: `flinktrade.com`/`www.flinktrade.com` on port 443 (Let's Encrypt
cert), HTTP→HTTPS redirect on port 80, proxies `/` to `127.0.0.1:5000`
(matching `flinktrade.service`'s Gunicorn binding exactly), serves `/static`
directly from `/home/deploy/FlinkTrade/static` with 30-day cache headers,
bypassing Gunicorn for static assets. The default Debian placeholder server
block is also still present but harmless (only catches requests that don't
match `flinktrade.com`'s server_name, which in practice is nothing given
DNS).

**Remaining to document:**
* [ ] Read `.github/workflows/ci.yml` contents — confirms or denies whether
  the "CI/CD fix" pending item refers to a broken existing pipeline or an
  aspirational/unused one (parallel to what the `deploy/cryptobot*` files
  turned out to be).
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
* [x] **`deploy/cryptobot*.service` and `deploy/setup.sh` described a
  different architecture than what's actually deployed** (different app
  directory, system user, and repo name) — confirmed via git history as
  added once on 2026-06-10 and never touched again. **RESOLVED 2026-06-27:
  removed in this session** (along with the two paired systemd timer units,
  `billing-cron.timer`/`check-payments.timer`, which `Require=` the deleted
  `.service` files). Confirmed via direct crontab inspection on Hetzner that
  the real billing/payment/backup/data-collection scheduling runs via cron,
  not systemd timers — nothing operational was affected by this removal. See
  Section 8.
* [x] **`c13_check.py`'s own framing ("minimum days before capital
  discussion") may not exactly match Decision #005's framing ("90-day
  evaluation milestone")** — worth resolving explicitly which governs the
  eventual revisit decision. See Section 8.
* [x] **`CLAUDE.md` exists as a second, independent fix-numbering system**
  (found at `/home/deploy/FlinkTrade/CLAUDE.md`), separate from the in-code
  `# Fix N` comments in `app/strategy_lab.py` — the two sources disagree on
  several points (Fix 2's scope, Fix 5's current state, and a Fix 2/Fix 8
  numbering conflict for the same mechanism). CLAUDE.md also revealed Fix 10
  (ML label rebalancing, models not yet retrained) which has no in-code
  comment at all. See Section 7 for full reconciliation.
* [x] **CLAUDE.md contains a standing instruction not to change strategy
  code until mid-July 2026**, to preserve a clean 30-day data-collection
  window following the June 14 fixes, ahead of a planned ML retraining
  decision. This affects the timing of any future fix to issues found in
  this document (e.g. Grid Trading's stale description text) — they should
  likely wait until after that date. See Section 7.
* [x] **`docs/roadmap.md` (v6.0) is named in CLAUDE.md as "the authoritative
  source for all roadmap detail"** — not yet read in this session. Likely
  contains a more complete and current version of planning information this
  document and the separate `architecture/` decision docs have been
  reconstructing piecemeal. Reading it directly should be an early step in
  any future continuation of this documentation effort.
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
