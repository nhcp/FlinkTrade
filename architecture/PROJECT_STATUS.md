# FlinkTrade — PROJECT_STATUS.md

*Last updated: 2026-06-27*

## What this document is

A snapshot of what currently exists, what's running, and what's actively being decided. Updated when something material changes — not on a fixed schedule. This is the "what do we actually have" answer; architecture detail lives in `ARCHITECTURE_AS_BUILT.md`, strategy history in `RESEARCH_LOG.md`, decisions with evidence in `DECISION_LOG.md`.

---

## The one open question that matters right now

**Does C-13 have a persistent edge under forward testing?**

Everything else (cleanup, documentation, new research) is secondary until this resolves. Clock started 2026-06-26, 90-day window, ends approximately 2026-09-24.

---

## What's live right now

**C-13 — asymmetric BTC dip-entry strategy**
- Sole survivor of 58+ candidates tested
- Running as `c13-paper-trade.service` (systemd) on the Hetzner VPS
- Paper trading, 90-day evaluation window, started 2026-06-26
- Not to be touched, restarted, or "optimized" during the evaluation period

**Production infrastructure (Hetzner VPS — 167.233.85.154)**
- Flask app, Gunicorn, Nginx reverse proxy
- Cloudflare in front (DNS, proxy)
- Fail2ban for basic intrusion protection
- systemd managing services (including `c13-paper-trade.service`)
- Resend for transactional email
- SQLite with WAL mode for state storage
- Deployed at flinktrade.com

**Strategy Lab**
- The active research system (`bot.py` tick loop)
- 10 strategies tracked, S1–S10
- This is where the 58+ candidate research actually happened

**rule-lab sandbox**
- Separate isolated environment for strategy research
- Used to avoid touching production while testing new ideas

---

## What exists but is dormant / needs a decision

**System #1 (original scaffold)**
- `app/signals.py`, `app/trader.py` — Version A/B ML+Rules ensemble
- `kraken_trader.py`, `risk_manager.py`, `profit_share.py`
- From the original repo commit (Jun 10), with a live-execution layer added ~17 hours later
- Confirmed safe: `TRADING_MODE=paper`, Kraken API credentials empty in production, structurally isolated from Strategy Lab
- **Open decision:** keep as documented legacy, or remove. Not yet decided — belongs in `DECISION_LOG.md` once resolved.

---

## Known technical debt

- Two parallel systems in the same repo (System #1 scaffold + active Strategy Lab) — confusing to navigate, no immediate risk
- Commit-message reliability issue: 3 of 138 commits have messages that don't match their diffs. Large commits need direct diff review regardless of message — can't fully trust commit history as documentation.

---

## Research conclusions so far (detail in RESEARCH_LOG.md)

- 58+ candidates tested across BTC/ETH/SOL and forex/gold, with real transaction costs, two-window out-of-sample validation, bootstrap confidence intervals, and pre-committed kill criteria
- Three independent AI consultations (GPT, Gemini, separate Claude Code session) converged independently: methodology is sound; near-zero hit rate is the expected outcome for directional prediction on public-data markets; mechanical exposure-management strategies are the more promising remaining direction
- Phase 0 ML validation (XGBoost, 1H BTC, 6mo): label distribution missed target, fee-adjusted Profit Factor collapsed to 0.50–0.72 — verdict: no-go on current label/feature scheme
- C-13 is the one candidate that survived all of the above

---

## Incidents resolved (production-relevant, detail TBD in ARCHITECTURE_AS_BUILT.md)

1. Incident 8 — 4-day silent save freeze (`.lastrowid` AttributeError in `state_db.py`)
2. Incident 9 — phantom $8,430 Grid P&L from 10 mismatched positions
3. Incident 10 — ATR entry filter unit mismatch, fixed via `ATR_MIN_PCT=0.0024`
4. Incident 11 — zero-trades investigation for S1/S4/S6/S9, confirmed as the ATR gate working as designed (not a bug)
5. Six bugs fixed in the main system: duplicate-process PID-lock, S3 stop-loss floor unit scaling, dashboard badge label, 24-hour cooldown timezone bug, a follow-on bug from that fix, S6 stale label

---

## Research batch — COMPLETE (2026-06-27)

**Original target:** ~5 strategy families, one at a time, each fully closed before the next is chosen. **Met and slightly exceeded** — 5 family-level experiments plus one confirmatory follow-up, 6 decisions logged, all implementations independently audited for correctness (Decision #005).

**What was tested:**
1. EMA Trend (Experiment 001) — FAIL, drawdown breach + insufficient power
2. Volatility-Regime-Filtered Breakout (Experiment 002) — FAIL, same two failure modes
3. ATR Pullback with EMA Regime Filter (Experiment 003) — FAIL, but the closest to passing: positive expectancy in all 4 markets, failed only on statistical power
4. RSI Mean Reversion (Experiment 004) — FAIL (structural spec defect — entry condition mechanically impossible, zero trades; mean reversion as a family remains genuinely untested)
5. ATR Pullback, Extended-History Confirmatory Re-Test (Experiment 005) — UNRESOLVED; daily-bar trade frequency (4–10/year) makes the 150-trade confirmatory floor unreachable for this construction regardless of how much history is used

**Bottom line: no strategy from this batch is ready for promotion.** This is a valid, informative result, not a failed process — it mirrors the original 58-candidate research, where near-zero hit rate was the expected and predicted outcome, and C-13 was the rare exception.

**What the batch actually produced of lasting value:**
- **The exit-asymmetry finding** (most reproducible result across the whole batch): time-stop exits are consistently profitable, EMA-signal exits are consistently unprofitable, across all 4 markets, in-sample and out-of-sample, across two separate experiments. Not yet tested as its own hypothesis — would need its own clean, pre-committed spec if pursued later.
- **ATR-based stops materially reduce crypto drawdown** — BTC's max drawdown dropped from ~50% (Experiments 001/002, no real stop) to ~17% (Experiment 003/005, 2.5×ATR stop). Worth carrying forward as a default in any future crypto-market design.
- **XAU/USD flagged as structurally unreliable in small samples** — produced misleadingly strong results in two separate experiments (002 and 005) that didn't hold up against larger or differently-timed samples. Treat any future XAU result with extra scrutiny.
- **EUR/USD and XAU/USD's OANDA spread assumptions remain unverified placeholders** — never resolved across the whole batch. Get real numbers before trusting any EUR/USD or XAU/USD result fully.

**Full detail:** `synthesis-experiments-001-004.md` and `DECISION_LOG.md` Decisions #001–#006.

**Status going forward:** this phase is closed. Per the standing rule below, no 7th experiment should be started by default just because the methodology is in place — the next research move (if any) should be a deliberate choice, not a continuation out of habit.

---

## Current priorities (in order)

1. **Leave C-13 alone.** Collect data. Don't restart, redesign, or optimize. ~87 days remaining as of this update.
2. **Document the system as it actually exists** (`ARCHITECTURE_AS_BUILT.md`) — before any cleanup, since commit history alone isn't fully trustworthy. Still not started.
3. **Light technical debt cleanup** once documented — dead scaffold decision (System #1), folder structure, commit discipline going forward.
4. **No new research batch by default.** The 5-family survey is complete and closed. A 7th experiment, a properly-specified exit-asymmetry test, or fixing mean reversion's spec are all legitimate future options — but none should start without a deliberate decision, made fresh, not as a continuation out of habit just because the methodology is already set up.
5. **Wait for C-13's 90-day result (~2026-09-24) before any architectural expansion or promotion decisions.** If it survives, build around it. If it doesn't, revisit the research pipeline with the full 001–006 batch findings in hand.

---

## Explicitly not doing right now

- No 23-document architecture-as-designed rewrite
- No new platform/DDD buildout in parallel with C-13's evaluation
- No restarting or modifying C-13 mid-experiment
