# FlinkTrade Development Roadmap v8.7

**Verified by:** Claude Code + Claude/Anthropic + ChatGPT + Gemini 2.5 Thinking
**Version 8.7 — August 2 2026**

**C-13 FAILS its own reconstructed birth-certificate backtest — the entire research program has now returned zero surviving strategies.** C-13 was believed to be the sole survivor of every strategy tested across DCA, the crypto WF-sweep families, and the FX/gold/indices track. Its original validation script does not exist anywhere on disk. It was rebuilt from scratch from the parameters preserved in the live daemon and run over the full available BTC history (`research/c13_harness/`, 779 rounds, 2017–2026): **46.7% win rate against a 50% gate threshold — KILL** — on the stop-check resolution that matches how the live daemon actually trades. It only passes (58.2% WR) under a coarser, more optimistic resolution that the original validation most likely used. Regime check confirms C-13 is not immune to 2018/2022-style bear markets. One real structural difference from DCA survives (addon-triggered losses average smaller than pre-addon losses, -1.3% vs -2.3%) but is not enough to save the overall result. Nothing in this program currently qualifies as production-ready. Full account in Part 6 (August 2 2026 entry); standing lesson in Part 10; action items in Part 11; research-wide status in `research/STATUS.md`.

**DCA lineage (S5) formally closed.** The 31-variant/7-family screen (July 31 2026) joins the earlier v1/v2/v3 backtests at 0 passes across the entire program. Core finding: DCA's occasional wins and its catastrophic losses come from the same mechanism — uncapped averaging into a falling market — so capping it to fix the losses kills the wins too. Recommend pausing live S5 in the Strategy Lab dashboard. Full account in Part 3; standing lesson in Part 10; action item in Part 11.

Previous version (8.6, August 2 2026) closed the DCA (S5) lineage: the 31-variant/7-family screen (31/31 KILL, including the unmodified-rule control) joined the earlier v1/v2/v3 backtests at zero passes, and fixed a stale dashboard description string. Version 8.5 (July 27 2026) added a prominent, impossible-to-miss status marker at the top of Part 7: **ML TRACK STATUS: NO-GO** (confirmed June 20, cross-window validated — S7 stays paused, Phase 0 steps 4–12 not being pursued under the current label/feature scheme).

---

## Table of Contents

1. [Server and Infrastructure](#part-1--server-and-infrastructure)
2. [Undocumented Systems](#part-15--undocumented-systems-discovered-june-20-2026)
3. [Commit Message Audit](#part-16--commit-message-audit-june-20-2026)
4. [Current 10 Strategies](#part-2--current-10-strategies-june-16-2026)
5. [All Fixes Deployed](#part-3--all-fixes-deployed-chronological)
6. [ML Model — Current State](#part-4--ml-model-current-state)
7. [4 AI Review Summary](#part-5--4-ai-review-summary-june-15-2026)
8. [Incidents Log](#part-6--incidents-log)
9. [Future Plan](#part-7--future-plan-revised-june-19-2026-after-3-rounds-of-ai-review)
10. [Real Money Gate](#part-8--real-money-gate-final-combined-from-all-3-review-rounds)
11. [Strategy Kill Criteria](#part-9--strategy-kill-criteria-revised--supersedes-the-old-30-trade-rule)
12. [Key Principles](#part-10--key-principles-updated-june-20-2026)
13. [Immediate Action Items](#part-11--immediate-action-items)

---

## PART 1 — SERVER AND INFRASTRUCTURE

### Server

| | |
|---|---|
| Host | Hetzner `167.233.85.154` |
| User | `deploy` |
| Path | `/home/deploy/FlinkTrade` |
| Stack | Python Flask + Gunicorn + Nginx + Cloudflare + Fail2ban + systemd |
| GitHub | `github.com/nhcp/FlinkTrade` (private) |
| URL | `flinktrade.com/strategy-lab` |
| Database | SQLite WAL mode (replaced `state.json` June 15 2026 — no more write race) |

### Two services — BOTH must restart after any code change

```bash
bash scripts/safe_restart.sh                # restarts flinktrade-bot
sudo systemctl restart flinktrade.service   # restarts web UI
```

> **CRITICAL:** `safe_restart.sh` only restarts the bot. Always restart `flinktrade.service` separately after Flask/template changes or the dashboard shows stale data.

### Cron jobs

| Schedule | Job | Status |
|---|---|---|
| Sunday 01:00 UTC | `retrain.py` | **DISABLED** June 19 2026 pending Phase 0 retrain |
| 1st of month 00:01 UTC | `billing_cron.py` | confirmed intact |
| Daily 08:00 UTC | `check_payments.py` | confirmed intact |
| Every 6 hours | `deploy/backup_db.py` | confirmed intact |
| Every 5 minutes | `scripts/collect_oi_funding.py` (started June 13 2026) | confirmed intact |

**`retrain.py` disable reason:** Confirmed via `crontab -l` — line commented out with inline note (`DISABLED 2026-06-19 — pending Phase 0 model retrain, see CLAUDE.md Fix 10. Re-enable by removing this line and the leading '# '`). Root cause: the gate (`MIN_ACCURACY=0.55` at line 56, enforced 311–314) is real and functional but measures global 3-class accuracy, not BUY/SELL precision. With the label set ~87% HOLD, a model could trivially clear 55% by leaning HOLD while having no real skill on the classes that matter. Would have silently overwritten the live `data/ml_model.pkl` (used by S7/S9) with another instance of the same flawed methodology.

### Backup convention

- `state_backup_YYYYMMDD_HHMMSS.db` — automatic 6-hourly SQLite backups
- `state_pre_restructure_YYYYMMDD_HHMMSS.db` — created before major changes
- Use Python's `sqlite3.backup()` API — **NOT** `cp` (cp only copies the 4K base file, misses the WAL)

### Regime filter system

*(documented June 19 2026 after live debugging)*

The bot classifies the market into one of three regimes every tick based on 1H ADX: `trending`, `ranging`, `transition`. Each strategy is only evaluated if its ID is in the regime's allow-list:

```python
REGIME_RANGING    = {2}                            # Grid only
REGIME_ALWAYS     = {3, 5, 6}                       # Sentiment, DCA, RSI Mean Rev
REGIME_TRENDING   = (implicit — all trend strategies)
REGIME_TRANSITION = {1, 3, 4, 5, 6, 7, 9, 10}        # NOTE: excludes 8 (intentional)
```

S8 is **deliberately** excluded from `REGIME_TRANSITION`. S8 (Pure Trend 1H) is kept as the simplest possible trend benchmark — pure EMA crossover + ADX>20 + volume filter, no other logic. By leaving it trending-only while S1/S4/S7/S9/S10 are active in both trending AND transition regimes, this creates a free natural A/B test: once enough trades accumulate, compare S8 (trending-only) against the other five (trending+transition) to see whether trading the transition regime adds genuine edge or just adds noise. **Documented in-code as intentional — do not "fix" this asymmetry without re-running that comparison first.**

> **`_EXCLUDED_IDS` gates TWO unrelated filters simultaneously** — documented after this caused a real bug on June 19 2026 (see Incident 10):
> - ATR entry filter (~line 2935) — skip entry when market is too quiet
> - Macro SELL-block filter (~line 2955) — block SELL when 1H EMA9>EMA21
>
> Adding a strategy ID here exempts it from BOTH at once, even if only one exemption was intended. Currently empty by design — read the inline comment before changing it again.

---

## PART 1.5 — UNDOCUMENTED SYSTEMS (discovered June 20 2026)

### System #1 — "Main Bot" (Version A/B ensemble)

Discovered during investigation into the S1/S4/S6/S9 zero-trade question (see [Investigation Log, Part 6](#investigation-log--june-20-2026-zero-trades-across-s1s4s6s9-for-14-hours)). `bot.py` (lines 140–208) runs **two independent systems per tick**, not one. The Strategy Lab (documented throughout this roadmap as Parts 2–10) is only one of them. This second system has been running in production this entire time and was never documented until now.

**What it is:**
- `app/signals.py` → `get_combined_signal()`
- Version A / Version B ML+Rules ensemble
- Trades `config.COINS` (BTC/ETH/SOL)
- Own $1,000 paper balance, own trade count, own risk gates (`app/risk_manager.can_trade()`, `app/profit_share.is_bot_paused()`)
- Predates the Strategy Lab — **origin confirmed** (see Status below)

**Real-money risk — CHECKED AND CLOSED (June 20 2026):**

| Check | Result |
|---|---|
| Live order path exists? | Yes — `app/trader.py:133` (`open_trade`) and `:180` (`close_trade`), gated by `config.TRADING_MODE` |
| Production `TRADING_MODE` | `paper` — confirmed directly on server (`.env` last modified Jun 11 21:15, predates Incidents 8–10 entirely) |
| `KRAKEN_API_KEY` / `KRAKEN_API_SECRET` | Both confirmed **empty** on production |
| Strategy Lab → live execution path | **None exists.** Grepped `strategy_lab.py` for `kraken_trader`, `place_order`, `TRADING_MODE`, `KRAKEN_API_KEY`: zero matches. Structurally incapable, not just configured off. |

Two independent factors (mode + missing credentials) both block live execution today.

**Isolation from Strategy Lab — CONFIRMED:**

| | Main Bot | Strategy Lab |
|---|---|---|
| State storage | `data/trades.json` (plain JSON) | `data/strategy_lab/state.db` (SQLite WAL) |
| Risk gates | `risk_manager`, `profit_share` | None — not referenced anywhere |
| Imports | `app.trader`, `app.risk_manager`, `app.profit_share`, `app.signals` | None of the above imported |
| Shared resources | Same Python process (`bot.py`'s single loop, sequential calls); same read-only `app.fetcher` price/candle functions (market data only, not state) | |

> **STATUS:** Real-money risk closed. Origin/provenance **CONFIRMED June 20 2026, closed — no further action needed.**
> `app/signals.py` and `app/trader.py` are day-one scaffold code from the very first commit of this repository (`7dfd921`, "Initial commit — CryptoBot Pro", Jun 10 2026 01:10) — confirmed via `git log --follow --diff-filter=A -- app/signals.py` and cross-checked against `git log --oneline --all --reverse | head -3`, which shows `7dfd921` as the oldest commit in the entire repo. Not added mid-project, not hidden.
> The day-one version had no ML and no "Version A/B" concept at all — just a single indicator-scoring `generate_signal()` function. The ML/Version-A-B ensemble, `app/kraken_trader.py` (live-execution module), `app/risk_manager.py`, and `app/profit_share.py` were all added together ~17 hours later in commit `36f937e` (Jun 10 2026 18:13) — confirmed via `git blame -L 140,208 bot.py` and `git log --follow --diff-filter=A` on each file.

---

## PART 1.6 — COMMIT MESSAGE AUDIT (June 20 2026)

Triggered by finding `36f937e` mislabeled while tracing System #1's origin (above), and a second mislabeled commit (`2896885`) found earlier the same day during the roadmap version-mismatch fix. Scanned all 138 commits in the repo's history (`git show --shortstat` per commit, cross-referenced against each commit's subject line) to check whether this was a one-off or a pattern.

**Result: 3 mismatched commits out of 138.**

| Commit | Date | Message | Actual diff |
|---|---|---|---|
| `36f937e` | Jun 10 18:13 | "security: remove .env from tracking, strip strategy defaults from .env.example, add README" | 59 files, 7,499 insertions — introduces the ML/Version-A-B signal layer, `kraken_trader.py`, `risk_manager.py`, `profit_share.py`, Stripe billing, `retrain.py`, cron services |
| `2896885` | Jun 20 09:08 | "Update fmt.Println message from 'Hello' to 'Goodbye'" | 1 file, 999 insertions — full roadmap v8.1 rewrite. No `fmt.Println` or Go code exists anywhere in this repo. |
| `f8b62e3` | Jun 10 22:36 | "fix: show landing page at /" | 9 files, 189 insertions — includes a brand-new `.github/workflows/ci.yml` (73 lines) and a brand-new `healthcheck.py` (101 lines), neither related to landing-page routing |

**Pattern:** all 3 are large commits written during rushed or late sessions (late-night Jun 10, early-morning Jun 20), and the two largest diffs in the entire repo's history are both among them. Two other vague-but-small messages checked (`"Mobile Versio Fixed"`, `"email Fixed"`) were proportionate to their diffs (46-69 lines) — sloppy wording, not misleading.

**Working rule going forward:** small, single-purpose commits in this repo are reliable as documentation. Large commits need a direct `git show --stat` / diff review regardless of what the message says — don't trust message-implies-scope for anything above roughly 150 lines changed.

---

## PART 2 — CURRENT 10 STRATEGIES (June 16 2026)

All previous 58 strategies reduced to 10 core strategies on June 15 2026. 48 strategies deleted after full audit and 4-AI review confirmed they were:

- Pure 5m ML strategies with 2–6% win rate (structurally unviable)
- Duplicates of same directional bet on same 5m data
- Generating correlated losses with no diversification benefit

### Why 5m is structurally dead

| | |
|---|---|
| Median 5m BTC move | $30–50 |
| Break-even move needed (maker) | $115 |
| Gap | Cost is 3–6× the typical move |

No ML improvement can fix a structural math problem.

### Cost structure

| Round-trip type | Cost ($1,000 notional) |
|---|---|
| Taker | $2.90 |
| Maker | $1.80 |

| Timeframe | Break-even | Median move | Viability |
|---|---|---|---|
| 5m | $185 (taker) / $115 (maker) | $40 | Unviable |
| 1H | $185 | $600 | Viable (81% of move available) |
| 4H | $185 | $2,000 | Very viable |

### The 10 active strategies

| # | Name | Timeframe | Type | Signal | Status |
|---|---|---|---|---|---|
| S1 | EMA Trend 1H | 1H | Trend | EMA9/21 pullback + EMA200 + ADX>20 | Active |
| S2 | Grid Trading | N/A | Grid | 10 levels ±1.0%, $100/level, ADX<25 | Active |
| S3 | Sentiment Contrarian | Multi | Sentiment | F&G <20/>80 + MACD, 48H hold, 5% TP | Active |
| S4 | SuperTrend EMA | 15m | Trend | SuperTrend(10,2.0) + EMA21 + ADX>20 | Active |
| S5 | DCA Bot | 4H | DCA | $500 BUY every 4H, exit +2%/-1.5% | Active |
| S6 | BTC RSI Mean Reversion | 1H | Mean Rev | RSI<30 BUY / >70 SELL + ADX<25 | Active |
| S7 | Maker Orders ML | 1H | ML | XGBoost ≥58%, maker limit entry | **PAUSED** |
| S8 | Pure Trend 1H | 1H | Trend | EMA9/21 crossover + ADX>20 + vol>1.3× | Active |
| S9 | Maker ML | 1H | ML | XGBoost ≥58%, maker limit entry | Active |
| S10 | Momentum 1H | 1H | Momentum | 1H return >0.7% + vol + 4H direction | Active |

### ATR gate status by strategy (updated June 20 2026 — full picture, nothing silently missed)

| # | ATR gate mechanism | Threshold | Touched today? |
|---|---|---|---|
| S1 | **1H ATR, closed candles** | 0.683% | ✅ Deployed (`ATR_1H_GATED_IDS`) |
| S2 | None — dedicated tick path, bypasses ATR/regime entirely | own 4H ADX>25 pause gate | Confirmed untouched, different mechanism |
| S3 | 5m ATR (original), per-coin BTC/ETH/SOL + F&G + 24h cooldown | 0.24% (unchanged) | Confirmed untouched — deliberately excluded, deserves its own dedicated look later |
| S4 | **1H ATR, closed candles** | 0.683% | ✅ Deployed |
| S5 | None — dedicated tick path, bypasses ATR/regime entirely | own 4h timer + $150 drawdown gate | Confirmed untouched, different mechanism |
| S6 | **1H ATR, closed candles** | 0.683% | ✅ Deployed + entry/exit logic code-reviewed (no bug found) |
| S7 | 5m ATR (original) — moot, strategy is paused | 0.24% (unchanged) | Confirmed untouched, stays paused pending separate ML rework |
| S8 | **1H ATR, closed candles** | 0.683% | ✅ Deployed |
| S9 | **1H ATR, closed candles** | 0.683% | ✅ Deployed — **but signal quality at this gate was NOT backtested** (open item) |
| S10 | **1H ATR, closed candles** | 0.683% | ✅ Deployed |

S2 and S5 were never on the 5m `ATR_MIN_PCT` mechanism in the first place (confirmed via code: both `continue` past it via dedicated tick paths) — they were never candidates for today's fix, not exceptions carved out of it.

### Strategy details

**S1 — EMA Trend 1H**
- Signal changed from crossover to pullback (June 15 2026)
- New condition: `price > EMA9 AND EMA9 > EMA21 AND EMA9 slope positive AND price pulls back to touch EMA21 AND ADX(14) > 20`
- Keep EMA200 direction filter
- Expected: 1–2 signals per week instead of 0

**S2 — Grid Trading**
- Changed June 15 2026: $25/level → $100/level, 20 levels → 10, ±0.5% → ±1.0%
- Added ADX(14) < 25 pause filter (grid destroyed in trending markets)
- At $1,000 total capital, grid is proof-of-concept only — needs $5,000–10,000 deployed for meaningful returns
- 100% win rate in testing — correct behavior in ranging markets

**S3 — Sentiment Contrarian**
- Changed June 15 2026: `max_hours` 16 → 48, added 5% fixed TP, added 24H cooldown
- Root problem fixed: MACD was generating 20 trades from 1 daily F&G signal
- 24H cooldown = only 1 entry per F&G extreme event; 48H hold = gives reversal time to develop
- F&G IS a real signal at extremes — the hold time was wrong, not the signal

**S4 — SuperTrend EMA**
- Changed June 15 2026: moved from 5m to 15m, multiplier 3.0 → 2.0
- 5m volume spike replaced with: 15m volume > 20-period volume SMA
- Added ADX(14) > 20 on 1H as prerequisite
- GPT, Gemini, Claude Code all rated this highest near-term potential

**S5 — DCA Bot**
- Changed June 15 2026: DCA amount $100 → $500 per entry
- Added safety rule: if unrealized loss across all DCA positions > $150, stop new entries
- Best performing strategy consistently (100% win rate)
- Risk: works in uptrends, destroys capital in sustained downtrends

**S6 — BTC RSI Mean Reversion** *(REPLACED from Stat Arb BTC/ETH)*
- Old S6 Stat Arb had 20% win rate — structurally broken (BTC/ETH correlation 0.85–0.95 means divergences are structural, not temporary)
- New signal: RSI(14) < 30 on 1H → BUY, RSI(14) > 70 → SELL
- Filter: ADX(14) < 25 (mean reversion only works in ranging markets)
- SL = 1.5×ATR, TP = 3.0×ATR (R:R = 1:2), max hold 24H, BTC only

**S7 — Maker Orders ML** *(PAUSED)*
- Paused June 15 2026 — awaiting 1H ML retrain
- Current model: 18.87% accuracy on 5m data = 33% win rate = cannot recover
- Post-retrain target: 40–45% directional precision, confidence threshold 70%

**S8 — Pure Trend 1H**
- Changed June 15 2026: added ADX(14) > 20 prerequisite, volume > 1.3× 20-period average at crossover
- Kept EMA 9/21 crossover and EMA200 filter
- Purpose: benchmark for pure rule-based 1H trend following

**S9 — Maker ML**
- Changed June 15 2026: removed from `ML_STRATEGY_IDS` (time stop was killing wins)
- SL/TP changed: (1.2, 2.4) → (1.0, 3.0) for 3:1 R:R; `max_hours`: 6 → 12
- Maker fill threshold: $0.50 → $1.00 through limit price (reduce adverse selection)
- Math: 60% win rate × 3:1 R:R = 0.60×3 − 0.40×1 = **+1.4 EV per trade** ✅
- Most important ML fix — 60% win rate was being destroyed by time stop

**S10 — Momentum 1H**
- Changed June 15 2026: threshold 1.0% → 0.7%
- Added volume confirmation (1H volume > 1.5× 20-period average) and 4H direction filter
- Extended `max_hours`: 2 → 4
- Was never firing at 1% threshold — 0.7% fires 2–3× more often

### Strategy source and family tracking

*(started June 19 2026, after discovering S7/S9 were accidental duplicates from two different AI sources)*

**Naming convention for any future strategy:**

| Prefix | Meaning |
|---|---|
| `CC:` | Claude Code proposed it |
| `GPT:` | ChatGPT proposed it |
| `GEM:` | Gemini proposed it |
| `OP:` | Original idea / yours, predates the 4-AI-track structure |

Source tells you provenance. **Family** is the real duplicate check — two strategies from two different sources can land in the same family and still be near-duplicates, exactly like S7/S9.

| # | Name | Source AI | Family | Distinguishing factor | Status |
|---|---|---|---|---|---|
| S1 | EMA Trend 1H | OP (old id 3, "EMA Trend Following" — exact match in `d20eb79`) | Trend | pullback signal, ADX>20 | Active |
| S2 | Grid Trading | OP (old id 6, "Grid Trading" — exact match in `d20eb79`) | Grid | $100/level, ADX<25 filter | Active |
| S3 | Sentiment Contrarian | OP (old id 9, "Sentiment Contrarian" — exact match in `d20eb79`) | Sentiment | F&G extremes, 48H hold | Active |
| S4 | SuperTrend EMA | OP (old id 11, "SuperTrend + EMA" — exact match in `d20eb79`) | Trend | 15m, multiplier 2.0 | Active |
| S5 | DCA Bot | OP (old id 18, "DCA Bot" — exact match in `d20eb79`) | DCA | $500/4H, drawdown gate | Active |
| S6 | BTC RSI Mean Reversion | OP→CC (slot = old id 20 "Stat Arb BTC/ETH"; RSI logic is a same-day full replacement in `8356e74`, Co-Authored-By: Claude Sonnet 4.6) | Mean Rev | RSI<30/>70, ADX<25 | Active |
| S7 | Maker Orders ML | Claude Code (old id 30, "CC: Maker Orders") | ML | confidence 58% → 70% post-retrain | Paused |
| S8 | Pure Trend 1H | ChatGPT (old id 36, "GPT: Pure Trend" — exact match in `d20eb79`) | Trend | trending-only, excluded from `REGIME_TRANSITION` (intentional A/B vs S1/S4) | Active |
| S9 | Maker ML | ChatGPT (old id 40, "GPT: Maker ML") | ML | confidence 58% (kept) | Active |
| S10 | Momentum 1H | OP (old id 57, "OP: Momentum Continuation" — exact match in `d20eb79`) | Momentum | 0.7% threshold, 4H direction | Active |

All 10 traced June 19 2026 via git history, same evidence standard as S7/S9: exact name+description string match against commit `d20eb79` ("restructure: 10 core strategies renumbered 1-10") for S1–S5, S8, S10; commit `8356e74` for S6's actual replacement logic. **No assumptions made** — every row is backed by a literal diff match, not inference.

> **Note on S8:** its current name ("Pure Trend 1H") carries no source prefix despite confirmed ChatGPT origin — the naming convention wasn't applied retroactively during the 58→10 restructure. Don't assume the absence of a prefix means unknown origin — check this table, not the name.

### Bot count projection

*(added June 19 2026, after 3-round AI review)*

Current: 10 strategies, frozen through Phase 0 and all of Phase 1 (8–12 weeks). No new strategies during this window, by design, to avoid the multiple-testing trap all 3 AI reviews flagged. Growth only happens family-by-family, after Phase 1 data shows which families actually have edge.

| Stage | Strategies added | Running total | Trigger |
|---|---|---|---|
| Now → Phase 1 end | 0 | 10 | frozen by design |
| Phase 2 (1H expansion) | +1 to +4 | 11–14 | one per family that proves edge |
| Phase 3 (4H expansion) | +1 to +4 | 12–18 | same family-proof rule, applied to 4H |
| Phase 5 (ETH/SOL variants) | +2 to +4 | 14–22 | only variants of strategies already proven on BTC |

**Realistic ceiling: ~18–22 strategies total**, built up gradually. Nothing close to the original 60-strategy plan from review round 1.

---

## PART 3 — ALL FIXES DEPLOYED (chronological)

**June 13 2026 — ML pipeline fixes (v5.0)**
- Walk-forward temporal split fixed (revealed 18.87% honest accuracy)
- `vol_ratio` zero division fixed
- Feature importance logging added
- OI + funding data collection started
- S21–S28 variant strategies added

**June 14 2026 — Position management overhaul (v6.0)**

Three AI reviews (ChatGPT, Gemini, Claude Code) confirmed:
- Break-even = $185.60, NOT $62 (critical math correction)
- Trailing stop mathematically impossible at 5m
- Regime filter needed — models shorting uptrend all day

Applied:
- Trailing stop removed for all 5m strategies
- Maker entry orders enabled ($2.90 → $1.80 cost)
- Position sizing simplified (`MAX_NOTIONAL/price`)
- Regime filter: `EMA9_1H > EMA21_1H` blocks SHORTs
- ATR entry filter: skip when ATR < $150
- ML time stop 30 min deployed
- Funding rate direction bug fixed

**June 14 2026 evening — Bug fixes**
- Cost modal click fixed
- Regime filter EMA bug fixed (was staying `None` — filter was non-functional)
- S30/S40 SL/TP skip bug fixed (-$140 loss lesson)
- 825 legacy trades backfilled with costs

**June 15 2026 morning — Additional fixes**
- S8 `strategy_id` bug fixed (ML time stop now works)
- S8 trailing stop bug fixed
- Trailing stop verified clean across all 58 strategies

**June 15 2026 — SQLite WAL migration (CRITICAL)**
- `state.json` replaced with SQLite WAL database — 3 prior data loss incidents from JSON write race condition
- WAL mode serializes concurrent writes — no more corruption possible
- 822 trades migrated successfully
- Backup: `python sqlite3.backup()` API (not `cp` — misses WAL file)

**June 15 2026 — Major restructure (v7.0)**
- 4 AI reviews conducted; unanimous conclusion: 5m timeframe structurally unviable
- 58 strategies → 10 core strategies, renumbered 1–10
- All routing and dispatch code updated to new IDs
- Commit: `8356e74`

**Strategy improvements applied June 15 2026:**

| Fix | Strategy | Change |
|---|---|---|
| 0 | Routing/dispatch | `_get_signal`, tick loop, hard stop, F&G exit, HTF filter |
| 1 | S9 | ML time stop removed, SL/TP→(1.0,3.0), max_hours=12, fill threshold $1.00 |
| 2 | S3 | max_hours=48, 5% fixed TP, 24H cooldown |
| 3 | S2 | $100/level, ±1.0% bands, 10 levels |
| 4 | S5 | $500/buy, $150 drawdown gate |
| 5 | S4 | 15m timeframe, multiplier 2.0, ADX>20, volume SMA |
| 6 | S8 | ADX>20 + volume>1.3× filter |
| 7 | S1 | pullback signal (EMA21 touch + ADX>20 + EMA200) |
| 8 | S10 | 0.7% threshold, volume 1.5×, 4H direction, max_hours=4 |
| 9 | S6 | replaced Stat Arb with BTC RSI Mean Reversion (RSI<30/>70, ADX<25) |
| 10 | S7 | paused until 1H ML retrain |

**June 20 2026 — ATR gate timeframe fix deployed**

Root cause (identified earlier the same day): the ATR entry gate measured 5m volatility for strategies whose decision horizon is 1H — a 66× gate-open-time swing depending on measurement timeframe alone, larger than any effect from the threshold value. Fix:
- S1, S4, S6, S8, S9, S10 now gate on 1H ATR (last 14 *closed* candles — the still-forming current-hour candle is dropped, confirmed via live API query that Kraken returns it and that including it biases the reading low early in each hour).
- Threshold 0.683%, the empirical 90th percentile of BTC's 90-day 1H ATR% distribution — not a cost-margin transfer (that approach was tried, backtested, and rejected first: it landed at ~9th percentile of 1H ATR, barely a gate at all).
- SL/TP sizing unchanged (still 5m ATR) — only the entry gate's measurement changed.
- S3 deliberately excluded — different decision cadence (48h hold, F&G-driven, multi-coin), stays on the original 5m `ATR_MIN_PCT` (0.24%), unchanged.
- S9 included on the same gate as the others but not separately backtested for signal quality — flagged open item.
- S6's entry/exit logic was code-reviewed during the same session (its 0-for-15 result across two thresholds prompted it) — no functional bug found, one stale comment fixed.
- Commit `6308ec7`. Full investigation and deployment verification in Part 6/7.

---

## PART 4 — ML MODEL (CURRENT STATE)

### Model files

| File | Algorithm | Used by | Accuracy | Status |
|---|---|---|---|---|
| `data/ml_model.pkl` | XGBoost | S7, S9 | 18.87% honest | Active (S9 only — S7 paused) |

### Label problem — Fix 10 pending retraining

- **Current:** first-event-wins ±0.5% in 6 candles → 87.4% HOLD
- **New:** SL/TP outcome in 6 candles → 25% BUY / 25% SELL / 50% HOLD
- Status: distribution confirmed, NOT retrained yet

> **WARNING — 50% accuracy trap:** With balanced labels (25/25/50), a model always saying HOLD gets 50% accuracy. Do NOT measure global accuracy. Measure F1-score and Directional Precision: `Precision = True Positives / (True Positives + False Positives)`. Target: 40–48% directional precision (not global accuracy).

### What we know about signal quality

- 5m model: 18.87% accuracy = unviable at any timeframe
- At 1H timeframe: even 38% win rate is profitable (median move $600 vs $185 break-even)
- Key insight (Claude Code): S9 already has 60% win rate — signal exists, exit was wrong

### `retrain.py` file audit

*(confirmed June 19 2026 — Phase 0 Step 1)*

Full file read, 746 lines. Structure: `fetch_and_accumulate()` → `engineer_features()` → `create_labels()` → `train_and_save()`, invoked by `main()` with no arguments — exactly how the (now-disabled) cron called it.

**Confirmed findings:**
- **Labels:** `main()`'s default path calls `create_labels()` (line 725), the ORIGINAL broken spike-detection scheme (lines 194–225). Unchanged by the 58→10 restructure.
- New terminal-return/P2A labeling (`create_labels_terminal`, `engineer_features_p2a`, 18 features) DOES exist in the file already, but is only reachable via `--s33` or `--s34` CLI flags — manual entry points the cron never calls.
- **Accuracy gate:** real and functional (`MIN_ACCURACY = 0.55`, line 56, enforced 311–314) — but it's global 3-class accuracy, not BUY/SELL precision. The gate would likely PASS a bad model, not block it.
- Crontab paths in local files (docstring, `setup_cron.sh`, `setup.sh`) reference three different usernames/paths, none matching actual live deployment — stale artifacts, not reliable.

**Conclusion:** disabling the cron was the correct call.

---

## PART 5 — 4 AI REVIEW SUMMARY (June 15 2026)

### Unanimous conclusions

- 5m timeframe structurally dead — median $40 move vs $115+ break-even
- 1H is the sweet spot — $600 median move, only 38% win rate needed
- Fix notional bug first (was causing $5,729 positions instead of $1,000)
- S9 at 60% win rate was being destroyed by 30-min time stop — fix immediately
- S5 DCA Bot is most reliable non-ML strategy
- S4 SuperTrend on 15m highest near-term ML-free potential
- S3 Sentiment is valid signal but wrong hold time (fixed to 48H)

### Key findings per AI

**ChatGPT**
- Use Expectancy not win rate: `(win_rate × avg_win) − (loss_rate × avg_loss)`
- Three buckets: Active / Archived / Experimental — never delete data
- 822 trades across 58 strategies = ~14 per strategy = statistically meaningless
- Build research framework: log every prediction + confidence + outcome + regime

**Gemini**
- SQLite WAL will lock under 108 concurrent strategies — keep max 50
- Replace F&G with Funding Rate Z-score (30-day rolling) for S3 (future task)
- Fractional differentiation for features (preserves long-term memory)
- S3 structurally broken in current form (daily F&G + intraday execution mismatch)

**Claude Code** *(most precise)*
- S9 60% win rate losing because time stop cuts wins, not signal problem (proof: 3 wins, 2 losses, net −$59 pre-fee — losses 3–4× larger than wins in dollars)
- S3 generating 20 trades from 1 daily F&G update — MACD re-entering repeatedly
- S6 Stat Arb: BTC/ETH correlation 0.85–0.95, divergences structural not temporary
- 1H break-even math: $185 cost vs $600 median move = 38% win rate sufficient

**Claude/Anthropic**
- Your problem is not that balances hit zero — your problem is you don't know if predictive edge exists at all
- Build prediction logging framework before adding more features
- Ask: does any feature predict future returns? If no, no model will save you

### New features recommended by AIs

| Feature | Recommended by | Priority |
|---|---|---|
| EMA distances (not raw) | All 4 | High |
| ATR percentile | GPT + Gemini | High |
| Candle wick ratios | GPT + Claude Code | High |
| VWAP deviation | Gemini + Claude Code | High |
| Volume Z-score | Gemini + Claude Code | High |
| Session indicator (Asia/London/NY) | GPT + Gemini | High |
| ADX slope | GPT | Medium |
| Consecutive green/red candles | GPT | Medium |
| Lagged returns (1,3,5 candle) | Claude Code | Medium |
| Fractional differentiation | Gemini | Medium |
| Cross-asset BTC-ETH momentum delta | Gemini | Medium |
| Funding rate (KEEP) | Claude Code | Keep |
| Volume profile (POC/VAH/VAL distance) | Claude Code | Future |

---

## PART 6 — INCIDENTS LOG

### Incident 1 — state.json reset (June 13 2026)
**Cause:** bot restart overwrote `state.json`. Lost all trades after 03:00 UTC. **Recovery:** Jun 13 03:00 backup. **Prevention:** `safe_restart.sh` backs up before restart.

### Incident 2 — Dashboard stale data (June 14 2026)
**Cause:** `flinktrade.service` not restarted after code change. **Resolution:** restart service + hard refresh.

### Incident 3 — S30/S40 stuck 19 hours (June 14 2026 evening)
**Cause:** maker path had `continue` before `_check_sl_tp_hold`. **Loss:** −$140. **Fix:** commit `d33df19`.

### Incident 4 — Regime filter silent 8 hours (June 14 2026)
**Cause:** ADX early returns prevented EMA population; `_ema9` stayed `None`. All SHORTs passed through the regime filter for ~8 hours. **Fix:** commit `6425339`.

### Incident 5 — state.json corruption (June 15 2026 ~10:03 UTC)
**Cause:** Flask/bot write race on `.tmp` file. **Lost:** 135 S8 trades. **Fix:** SQLite WAL mode.

### Incident 6 — state.json corrupted again (June 15 2026 ~13:30 UTC)
**Cause:** same write race during deployment. **Lost:** ~800 trades. **Recovery:** restored `state_backup_20260615_100254.json` (822 trades). **Fix:** SQLite migration.

### Incident 7 — Wrong notional on some trades (June 14–15 2026)
**Cause:** `balance * multiplier` formula not fully replaced with `MAX_NOTIONAL/price`. S7 showing $5,729 notional (should be $1,000). **Fix:** all instances replaced.

### Incident 8 — 4-day silent save freeze (June 16–19 2026)
**Cause:** `AttributeError` calling `.lastrowid` on the wrong object inside `state_db.py`'s save path. Every tick threw and was silently caught, every 30–38 seconds, for 4 full days. Bot was alive and ticking but nothing could save — zero new trades across all 10 strategies despite normal-looking dashboard activity from old data.

**Detection:** WAL file timestamp frozen at Jun 16 00:02 despite 3+ days passing.

**Fix:** corrected the `.lastrowid` call target in `state_db.py`.

**Verification:** WAL advanced to current time, 11 trades closed cleanly post-fix, zero recurrence since 09:50 on the fix day.

> **Lesson:** when "fix applied" is claimed, verify against direct DB query + git log before assuming it landed.

### Incident 9 — Fabricated P&L from phantom positions (June 19 2026)
**Cause:** 10 leftover phantom positions from before the 58→10 renumbering had been sitting orphaned since Incident 8's freeze began (created Jun 16 00:02:46). They carried the wrong symbol (ETH/USD) from old pre-rename code. When Incident 8's fix let Grid's overdue 24h reset fire, it closed all 10 using the live BTC price feed while the symbol field stayed stuck at ETH/USD — producing 10 identical fake trades at +$843.06 each. **Total fabricated P&L:** $8,430.60, inflating Grid's balance to a fake $9,433.11.

**Detection:** a single trade at +$843.06 on a $100/level grid is mathematically impossible (should cap around $1–2 per fill).

**Audit:** scanned all 10 strategies for the same symbol/price-feed mismatch — confirmed isolated to exactly these 10 Grid trades.

**Fix:** backed up DB (`state_pre_fabrication_fix_20260619.db`), deleted the 10 fabricated trades, recalculated Grid's balance to the correct $1,002.51.

**Prevention:** added a symbol/price plausibility guard to `_close_position()` — rejects/flags a close if the exit price is implausible for the position's labeled symbol.

### Incident 10 — ATR filter unit mismatch blocking ETH/SOL permanently (June 19 2026)

**Cause:** `ATR_MIN_ENTRY` was a flat $150 "skip entry if market too quiet" gate, calibrated only to BTC's price scale. $150 of 5m movement is ~0.24% of BTC's price — a reasonable bar — but the same $150 is far too small a bar for ETH (~8% of its price) and astronomically unreachable for SOL (~200%+ of its price). This made it structurally impossible for Sentiment Contrarian (S3), which trades all three coins, to ever fire on its ETH or SOL legs.

**Root trace:** traced back to the same session's Fix 1a, which emptied `_EXCLUDED_IDS` to disable S7/S9's ML time-stop. `_EXCLUDED_IDS` also happened to gate the ATR filter — old strategy-id 9 (now S3) had been exempted from the ATR filter under the old set, and emptying it silently removed that exemption too.

**Detection:** added temporary `HOLD-DIAG` logging to S1/S3/S4/S6/S7/S9 after Claude Code's earlier "probably the regime filter" guess was challenged and it was asked to trace exact stop-lines instead of inferring.

**Live measurement confirmed:** `PI_XBTUSD atr_pct=0.0395%`, `PI_ETHUSD atr_pct=0.0178%`, `PF_SOLUSD atr_pct=0.2227%`, all below the calibrated 0.2382% true BTC-equivalent bar.

**Fix:** `ATR_MIN_ENTRY` ($150 flat) replaced with `ATR_MIN_PCT` (`0.0024` = 0.24%), checked as `(current_atr / current_price) < ATR_MIN_PCT`. Applies uniformly across all 10 strategies and all 3 coins.

**Status:** fix deployed and verified. As of last check, all 3 coins remained below the relative threshold (genuinely quiet market across the board) — fix is correct but had not yet been observed unlocking an actual ETH/SOL trade in practice.

### Incident 11 — Undocumented second trading system found in production (June 20 2026)

**Cause:** Roadmap documentation never included System #1 (`app/signals.py` main bot, Version A/B ensemble — see [Part 1.5](#part-15--undocumented-systems-discovered-june-20-2026)), despite it running in `bot.py`'s tick loop alongside the Strategy Lab since before this roadmap's documented history begins (`.env` evidence places it at or before Jun 11 2026).

**Detection:** Surfaced during live debugging when dashboard/log output from System #1 was initially mistaken for Strategy Lab output, during the investigation into S1/S4/S6/S9's zero trades.

**Risk assessed:** Real-money execution path exists in code but is double-gated closed on production — `TRADING_MODE=paper` and both Kraken API credentials empty. Strategy Lab has no code path to live execution at all under any configuration.

**Fix:** None required for safety (already isolated, already paper-only). Documentation fix: Part 1.5 added to this roadmap. **Pending:** trace exact origin via git history on `app/signals.py`.

> **Lesson:** A second full trading system existed undocumented in the same process as the one being actively reviewed by four AI tools across multiple sessions. None of those reviews could have accounted for it. Same family of risk as Incidents 8–10 (shared/foundational code affecting everything at once) — except this time the "everything" was an entire undocumented subsystem, not a single bad line. Worth a periodic full-inventory check (what's actually running in the process, not what the roadmap says is running) rather than relying on the roadmap being complete by default.

### Investigation Log — June 20 2026: Zero trades across S1/S4/S6/S9 for 14+ hours

**Trigger:** ATR_MIN_PCT fix (Incident 10) confirmed deployed June 19, but S1/S4/S6/S9 logged zero trades for 14+ hours afterward.

**Step 1 — Discovered Incident 11 mid-investigation.** Initial dashboard read was actually System #1's output, not Strategy Lab. Resolved as no real-money risk; confirmed isolated from Strategy Lab.

**Step 2 — Traced the actual Strategy Lab gate logic:**

- **Regime gate ruled out:** live regime was `trending` (1H BTC ADX 35.4). `REGIME_TRENDING = {1,4,7,8,9,10}` covers S1/S4/S9; `REGIME_ALWAYS = {3,5,6}` covers S6. All four pass.
- **ATR_MIN_PCT gate confirmed as the actual blocker** (`strategy_lab.py:2950-2953`):
  ```python
  if strategy_id not in _EXCLUDED_IDS and current_atr and current_price:
      if (current_atr / current_price) < ATR_MIN_PCT:   # 0.0024 = 0.24%
          continue
  ```
  Live BTC ATR% measured ~0.0274% (`atr=17.4075, price=63563.0`) — roughly 8.8× below threshold. All four strategies are BTC-only, so all four are blocked by the **same gate on the same input** — one shared cause, not four separate bugs.
- **Cross-checked against 14h price history:** BTC moved +0.487% net (0.732% hi-lo range) and ADX confirmed genuine trend strength (35.4) — but the ATR gate measures ~70 minutes of candle-to-candle range, not 14h directional movement. High trend strength and low short-window ATR are not contradictory.

**Conclusion:** Confirmed as the ATR_MIN_PCT gate working as designed against a genuinely low short-window BTC ATR reading. **Not a bug.**

**Step 3 — PI_ETHUSD anomaly.** The same diagnostic run flagged PI_ETHUSD's ATR reading at exactly `0.0` as anomalous and investigated separately rather than waved through. Confirmed as real Kraken exchange behavior (flat candle at last price, volume=0, when no trade executes in a 5m window), independently verified against Kraken Futures' public API directly. **Full writeup logged to `docs/known_issues.md`** (not a fetch/duplication bug).

### Investigation Log — June 20 2026: Phase 0 Step 3 small-scale validation, cross-window check

**Trigger:** Phase 0 Step 3 ("validate the ML pipeline on 6 months of data FIRST") run via `scripts/phase0_validation.py` — 1H BTC, 7-feature minimal set, SL/TP-outcome label (1.2/2.4 ATR, 6-candle horizon), temporal split with leakage guard, basic untuned XGBoost.

**Step 1 — Single window (Dec 2025–Jun 2026):** idealized PF 1.339, nominally clearing the >1.3 gate. Not accepted at face value — extended into three follow-up checks before drawing any conclusion:
- Fee-adjusted PF (taker $185.60/RT, maker $115.00/RT): collapsed to 0.501 / 0.721.
- Directional breakdown: BUY PF 0.888 (already a loser pre-fees), SELL PF 1.955 (carrying the entire blended result).
- Unresolved-as-loss (75 signals that never hit TP/SL within horizon, charged a full SL-equivalent loss): PF 0.847.

**Step 2 — Flagged the BUY/SELL asymmetry as a possible regime artifact rather than real model skill**, since one window can't distinguish "the model is good at shorting" from "this window happened to favor shorts." Tested directly rather than assumed either way.

**Step 3 — Independent, fully non-overlapping window (Dec 2024–Jun 2025), confirmed via Kraken's public API to have real data available before running:**
- Idealized PF: 0.745 (already below 1.0 before any fees).
- BUY-only PF: 0.945 (consistent with Window 1's 0.888 — stable loser).
- **SELL-only PF: 0.635 — inverted from Window 1's 1.955.**
- Fee-adjusted: 0.414 / 0.515. Unresolved-as-loss: 0.413.

**Conclusion:** SELL's Window 1 edge was a regime artifact, not real signal — confirmed by direct inversion on an independent window, not inferred. BUY's consistent failure across both windows is itself a stable (if negative) finding. **NO-GO** on the current label/SL-TP framing and feature set — see [Part 7, Phase 0 Step 3 result](#part-7--future-plan-revised-june-19-2026-after-3-rounds-of-ai-review) for full numbers and the open question for next session.

> **Lesson:** a PF gate passed on a single window is not evidence of edge — it's a hypothesis that survived one test. Cross-window validation caught this before any commitment to the full historical download or 32-feature build, which is exactly what Step 3 was scoped to do.

### Investigation Log — June 20 2026: ATR gate calibration — timeframe mismatch identified as dominant factor

**Trigger:** Near-zero trade volume (1 trade across 10 strategies since the June 19 fixes) raised the question of whether `ATR_MIN_PCT` (0.24%) is miscalibrated.

**Step 1 — Gate-frequency backtest (90 days):** confirmed the near-zero trade rate is normal under current thresholds, not an anomaly. S1/S4/S8/S10 eligible ~0.24-0.28h/day (~1.1% of period); S6 ~0.07h/day (0.3%). The 0.24% threshold sits at approximately the 99th percentile of BTC's own 90-day 5m ATR% distribution.

**Step 2 — Sought external input (Claude Code + ChatGPT + Gemini) on whether 0.24% is well-calibrated. Findings disagreed:**
- **Claude Code:** 0.24% is economically derived — approx. 2× the taker round-trip breakeven cost floor on the TP leg (cost floor ≈0.122% taker / 0.076% maker). Argued loosening it to hit a timeline would corrupt the evaluation.
- **ChatGPT:** argued for back-solving the threshold from desired trade volume rather than a distribution percentile; flagged that extreme-tail volatility often correlates with *worse* outcomes (liquidation cascades, whipsaws), not better.
- **Gemini:** identified a likely root mechanical issue — the strategies are 1H-horizon but the ATR gate measures 5m ATR, a timeframe mismatch. Proposed that 99th-percentile 5m spikes may represent shock/exhaustion conditions rather than healthy volatility.

**Step 3 — Resolved empirically via a 90-day outcome backtest (not theory):**

a) **Threshold sensitivity (0.24% → 0.10%) on actual entry signals:** even at 0.10% (~13-16× more eligible time), most strategies reach only single-to-low-double-digit trade counts in 90 days. **Loosening the ATR threshold alone does not solve the sample-size problem** — the strategies' own entry conditions (EMA pullback, SuperTrend cross, RSI extremes, momentum+confirm) are independently rare on 1H BTC.

b) **Percentile-bucket PF:** thin data (n≤16 throughout — not reliable profitability estimates) but a consistent directional pattern across the two strategies with comparable data (S1, S10) — PF dropped moving from the 80-95th percentile to the 95-99th percentile in both. Partial support for Gemini's tail-quality concern, though only the 80th-99th+ range was reachable; the full 0-100th range could not be tested.

c) **Timeframe-mismatch check — the key finding:** correlation between 1H and 5m ATR% is only 0.72 (meaningfully correlated, not interchangeable). Median 1H/5m ATR ratio is 9.36×, well above the ~3.46× a pure random-walk time-scaling would predict — 5m ATR appears to systematically understate the volatility that actually plays out over a full hour. Applying the identical 0.24% number to 1H-measured ATR instead of 5m-measured ATR changes gate-open-time from 1.3% to 86.0% of hours — a **66× swing from the measurement timeframe alone**, holding the threshold value fixed.

**Step 4 — Proposed a fix, caught a flaw in it before deployment.** Designed a code change (not applied): decouple the gate's volatility measurement from SL/TP sizing — gate switches to 1H ATR computed from the last 14 *closed* candles (the still-forming current-hour candle is included by Kraken's API, confirmed by direct query — open=high=low=close=last price, volume=0, 25+ minutes into an hour — and would otherwise bias the reading low early in each hour); SL/TP sizing stays on 5m ATR, unchanged. Derived a new threshold (~0.193%) by re-running the original 2×-cost-margin formula using each strategy's real TP multiplier (4.0×/4.5×/3.0× rather than the `ml`-type 2.4× used for the original 0.24%).

**Backtesting that derived threshold caught a real flaw before it reached production:** 0.193% on 1H ATR produced **91.2% gate-open-time (21.9h/day)** — barely a gate at all. Root cause: the cost-margin formula produces a fixed percentage independent of which series it's compared against; since 1H ATR readings run ~9.36× larger than 5m ATR readings, the same kind of number that sat at the 99th percentile of the 5m distribution landed at roughly the **9th percentile** of the 1H distribution. The cost-margin derivation is not timeframe-invariant the way it appears to be — confirmed empirically, not just suspected. The code-change proposal (closed-candle 1H ATR, decoupled from sizing) still stands; only the threshold-derivation *method* was wrong.

**Step 5 — Re-derived the threshold empirically from the 1H ATR distribution's own percentiles** (closed candles only), same method as the original 5m investigation, no formula transfer:

| Percentile | Threshold | Gate open | h/day |
|---|---|---|---|
| p75 | 0.530% | 25.0% | 6.00h |
| p90 | 0.683% | 10.0% | 2.40h |
| p95 | 0.815% | 5.0% | 1.21h |
| p99 | 1.190% | 1.0% | 0.25h |

(p99 ≈ 0.25h/day almost exactly reproduces the *original* 5m gate's 0.31h/day — a useful anchor, though "matches the old rate" isn't itself a justification, since the old rate was the thing under question.)

Outcome backtest at each candidate (net PF, n in parentheses):

| | p75 | p90 | p95 | p99 |
|---|---|---|---|---|
| S1 | 0.781 (24) | 1.092 (12) | 0.680 (8) | n/a (3) |
| S4 | 0.152 (8) | 0.027 (5) | 0.000 (3) | n/a (0) |
| S6 | 0.000 (2) | n/a (0) | n/a (0) | n/a (0) |
| S8 | 0.000 (3) | 0.000 (1) | n/a (0) | n/a (0) |
| S10 | 2.202 (12) | 0.533 (7) | 0.567 (4) | 0.154 (2) |

**Three findings converged across today's separate analyses, not just one pass:**
- **S4 and S8 showed no positive signal across three independent tests today** (the 0.10-0.24% outcome sweep, the percentile-bucket test, and this 1H percentile sweep) — every sample, at every threshold tried, with any usable n, came back at or below PF 0.15.
- **S6 went 0 wins across 15 trades combined, on two different thresholds** (13 trades at 0.10% in the first outcome backtest, 2 more at p75 here) — consistent enough to treat as a real pattern, not noise, and specific enough (a directional strategy never once winning) to warrant looking at the entry logic itself rather than more backtesting.
- **S10's edge concentrates in the moderate-volatility band, not the extreme tail — confirmed a third way.** The original percentile-bucket test showed this broadly (80-95th vs 95-99th); here, at finer resolution, PF drops from 2.202 (p75, n=12) to 0.533 (p90, n=7) — since p90's trades are a strict subset of p75's, the 5 trades that cleared p75 but not p90 were the better performers. Same pattern, three separate ways of looking at it.

**Verdict:** the choice of *which timeframe* to measure ATR on (5m vs 1H, for a 1H-horizon strategy) is a larger lever than the specific threshold *value*. **No threshold value was chosen, and nothing was deployed** — neither the flawed cost-margin-derived 0.193% nor any of the four empirically-derived percentile candidates. The percentile sweep is informative context for choosing a threshold next session, not a mechanical answer to be read off the table.

**Open items for next session:**
1. **S6 needs a direct code review of its entry logic** (`_sig_btc_rsi_mean_rev` / S6's RSI mean-reversion conditions) — not more backtesting. 0-for-15 across two thresholds is a strong enough signal to check whether the logic is inverted or miscalibrated for 1H BTC specifically.
2. **S4/S8's consistent lack of edge across three tests is worth a decision**: keep running them through full Phase 1 anyway (per the original "don't kill on <100 trades" rule), or treat them as lower priority for any future code/data investment, without prejudging the eventual kill/promote call.
3. **The 1H `ATR_MIN_PCT` threshold still needs to be chosen** — informed by the percentile sweep above, but not mechanically derived from it (the sweep shows what each percentile *buys*, not which one is *correct*).

> **Lesson:** when three external reviews disagree on a calibration question, the resolution isn't picking whichever argument sounds most authoritative — it's running the actual outcome data and checking which concerns survive contact with it. Here, two of the three concerns (sample-size impact, tail-quality) got real empirical support, the dominant effect turned out to be one nobody had framed as the main question (timeframe mismatch) until raised and confirmed, and the *first proposed fix* still needed its own backtest before deployment — which caught a second, independent miscalibration (the cost-margin transfer) before it ever touched production.

**Step 6 — Deployed and verified, same day.** With the percentile sweep as context (not a mechanical answer), p90 (0.683%) was chosen as the threshold. Code change applied to `app/strategy_lab.py`:
- New constants `ATR_1H_GATED_IDS = {1, 4, 6, 8, 9, 10}` and `ATR_MIN_PCT_1H = 0.00683`.
- 1H ATR (closed candles, current-hour bar dropped) computed inside `_update_market_regime()`, reusing the 1H BTC candles already fetched for regime — zero new API calls — cached as `_regime_cache['atr_1h_pct_btc']`.
- Gate check branches: `ATR_1H_GATED_IDS` members use the new 1H gate; everyone else (S3) keeps the original 5m `ATR_MIN_PCT` (0.24%), unchanged.
- SL/TP sizing untouched — still 5m ATR. Only the entry gate's measurement changed.
- S9 included in the deployment (sharing the same gate as S1/S4/S6/S8/S10) but **its own signal quality at this gate was not separately backtested** — open item, not a gap that was overlooked, a deliberate scope call made explicit at deployment time.
- S3, S2, S5, and paused S7 are explicitly unaffected — confirmed via code, not assumed (full per-strategy table in Part 2).

Deployed via `git pull` + `py_compile` syntax check + `safe_restart.sh` + `flinktrade.service` restart, in that order. Commit `6308ec7`.

**July 26 2026 — Research harness deployed, seven gated experiments concluded**

The pre-registered research harness (research/harness.py) was built, acceptance-tested against a port of the existing trend_test.py reference script, and used to run seven gated experiments. All seven produced KILL verdicts. Full per-symbol metrics and gate condition results for every run are in research/KILL_LOG.md. The pipeline rule governing how a strategy earns a lab slot was adopted and documented in docs/research-pipeline.md.

The funding rate and OI logger (scripts/collect_oi_funding.py) was confirmed running on production, collecting samples every 5 minutes via cron since June 13 2026. It serves as a standing data tripwire for the eventual OI-feature rebuild and requires no further action at this stage.

The seven experiments in run order: funding_capture_v1 (externally run before the harness existed, logged as a seed entry), trend_200sma_v1 (200-day SMA port), rsi_meanrev_1h_v1 (raw S6 long and short signal), rsi_meanrev_1h_v2 (S6 port with ATR SL/TP and 24h time stop), rsi_meanrev_1h_v3 (long-only amputation of v2 after diagnosing the short side as the primary loser), dca_4h_v1 (S5 DCA Bot port in the new lots mode). Not one strategy passed a gate condition other than minimum trade count.

Two structural findings held across all high-frequency variants. RSI below 30 on 1H data acts as a continuation signal in BTC bear grinds, not a reversal signal, and ADX below 25 selects exactly those grinding conditions. Retail round-trip costs of 0.3 to 1.0 percent are the dominant failure mode; edges must be large or slow to survive them.

**Verification hit a false alarm — worth recording as its own debugging lesson.** A one-off diagnostic script (`from app.strategy_lab import _update_market_regime, _regime_cache`) reported `regime: unknown, adx: 0.0, atr_1h_pct_btc: 0.0` after calling the function — looking exactly like a silent deployment failure, with no error printed anywhere to explain it. Traced systematically rather than assumed: confirmed `get_candles()` worked fine in isolation (real data, 50 rows); confirmed no exception was being thrown by wrapping the call in an explicit `try/except` with forced traceback. The actual cause: `from module import name` binds a *local* name to whatever object `name` referenced *at import time*. `_update_market_regime()` does `global _regime_cache; _regime_cache = {...}` — a full reassignment, not a mutation — which rebinds the *module's* attribute to a new dict, but the diagnostic script's separately-imported local name still pointed at the original (default) dict object, untouched by the module-level rebind. Switching to `import app.strategy_lab as sl; sl._regime_cache` (reading the attribute fresh off the module each time, after the call) immediately showed the real, correct values: `regime: trending, adx: 35.85, atr_1h_pct_btc: 0.292%` — sane, in-range, and confirming the gate is currently closed (0.292% < 0.683%) exactly as expected for BTC's current relatively quiet stretch.

> **Lesson:** when a Python module reassigns one of its own module-level variables via `global` (a full rebind, not an in-place mutation), any code that did `from module import that_variable` earlier is holding a stale reference and will never see the update — it has to re-read the attribute off the module (`module.variable`) after the fact. This produced a deployment scare that was actually a diagnostic-tooling artifact; resolved by isolating each layer (raw fetch → function call with forced traceback → correct import pattern) rather than assuming the new code was broken.

**July 27 2026 — Walk-forward sweep program complete: alpha, not cost**

The walk-forward sweep program concluded with zero passes across twenty-one total experiments. The July 27 session added dca_4h_v2 (lots-mode DCA with 1H cap=6), dca_5m_v3 (5m resolution DCA, Sharpe −1.28 vs −0.66 for 1H — worse, more loss cycles at finer resolution), ten WF-SWEEP families (pre-registered walk-forward harness across BTCUSDT+ETHUSDT full history, 18-month IS / 6-month OOS rolling windows), and four maker-fill retests (*_maker_v1) of the four families that showed positive stitched OOS returns at taker cost.

The maker-fill retests were the diagnostic fulcrum. Fill rates came in at 97–100%, proving that limit orders at the signal bar's close fill reliably under a 1-bar window. The informational maker column in WF-SWEEP was not materially wrong about fill rates. Cost is not the wall. The binding constraint is alpha: not one of the twenty-one experiments beat buy-and-hold Sharpe on both symbols after fee adjustment. trend_pullback came closest (positive OOS returns on both symbols at taker cost, +116.7% BTC, +41.8% ETH) but failed risk-adjustment because its returns track bull-market exposure, not timing skill.

Standing finding #3 in KILL_LOG was updated with confirmed C-13 data: shadow-sim +9.72% vs live +2.84% over the same forward window. Direction 2 confirmed: live 5-min stop checks suppress the daily-close rule's addon mechanic, causing the simulation to outperform live in profitable regimes. C-13 full evaluation due September 2026.

Research program suspended. No new strategy families will be tested until the ML label pipeline and locked holdout partition are rebuilt. Fix 10 retraining (P2a) is next — 30 days of clean data under the June 14 fixes have been collected and the 25/25/50 label distribution is ready, pending explicit approval per CLAUDE.md Fix 10 gate.

**July 31 2026 — DCA lineage formally closed: 31-variant/7-family screen, 0/31 pass**

A dedicated DCA improvement program ran a 31-variant screen across 7 mechanic families — basket-lot cap (F1), drift gate (F2), ATR-scaled exit (F3), time exit (F4), sizing taper (F5), trend gate (F6), cooldown (F7) — plus a D5 unmodified-rule control and a D2 no-loss-limit bookend, against 935,948 5m Binance BTCUSDT bars (2017–2026) through a purpose-built harness (`research/dca_harness/`). The harness was validated against 28 real live S5 baskets (June 14 – July 31 2026) before the screen ran; the residual sim-vs-live gap is explained by Kraken-perp vs Binance-spot price divergence (median 0.12%), not a code defect. Full per-variant results table is in `KILL_LOG.md` (repo root). **Verdict: 31/31 KILL, including the unmodified-rule control.** This adds to, and closes, the earlier v1/v2/v3 backtests (dca_4h_v1 July 26, dca_4h_v2 and dca_5m_v3 July 27, in `research/KILL_LOG.md`) — the full DCA lineage has now returned zero passes at every generation.

Core finding: DCA's occasional wins and its catastrophic losses share one mechanism — uncapped averaging into a falling market — and you cannot remove one without removing the other. The F1 basket-cap family was the single mechanic most likely a priori to fix DCA (cap how far a losing basket is allowed to grow), and it made absolute PnL worse in 6 of 7 tested cap levels. Capping removes the "keep averaging down until it eventually recovers" behavior that occasionally saves a position; over a 9-year history containing multi-year stretches where price never mean-reverted back to a basket's average cost (2018, 2022), that same behavior is what turns a recoverable dip into a forced loss when capped. No family tested — cap, drift gate, ATR exit, time exit, sizing taper, trend gate, or cooldown — cleared `sharpe_minus_buyhold >= 0` against BTC's full-history buy-and-hold (Sharpe 0.769, 2017–2026). The one family that moved win rate and PnL meaningfully in the right direction (F3, ATR-scaled loss limit — WR 44%→50–58%) still didn't pass, and is the only piece of this program left as a candidate for future narrower follow-up rather than being discarded outright.

**Recommendation: pause live S5 in the Strategy Lab dashboard.** S5 has read as the best-performing paper strategy (100% win rate per Part 2), but that reflects one uncapped basket's recovery inside a short live-paper window (28 baskets), not a validated edge — the full 9-year screen shows the underlying rule losing to buy-and-hold in essentially every configuration tried, including the exact rule S5 runs today (D5 control). This is a dashboard action (`active: false` for S5), not a code change, and gives S5 a specific, harness-validated basis for pausing rather than relying on the broader, weaker-evidence bundle in Part 11's July 26–27 pause item (S5/S6/S7/S9/Sentiment Contrarian, based on single-run backtests).

**Documentation note:** the 31-variant screen results and this program's harness live in `KILL_LOG.md` (repo root) and `docs/research-pipeline.md`, created July 31 2026 as a fresh pipeline for this program. This is a separate append-only log from `research/KILL_LOG.md` (created July 26, holds the WF-SWEEP/rsi_meanrev/dca_4h_v1/v2/dca_5m_v3 history) — the two were built in different sessions that did not discover each other, and `docs/research-pipeline.md` incorrectly states no prior KILL_LOG existed in this repo. Not reconciled into a single file as part of this update; flagged here for a deliberate merge-or-cross-link decision.

**August 2 2026 — C-13 birth-certificate backtest reconstructed: FAILS its own gate on the live-realistic resolution**

C-13 was, until this entry, the only strategy anywhere in this program's history — DCA, ten WF-SWEEP crypto families, four maker retests, and the separate FX/gold/indices track — that had not been formally killed. It was running live as a paper daemon (`c13-paper-trade.service`, outside this repo) on an "asymmetric dip-entry" rule: buy BTC, add one capped second unit on a confirmed 2% dip, exit on +2% profit (avg entry), -3% stop (pinned to the *initial* entry, never moved by the addon), or a 10-day time limit. Its original validation script — the thing that supposedly proved this rule out before it went live — does not exist anywhere searchable: not in this repo, not in `rule-lab`, not in `fx-research`, not in `c13-paper-trade` itself. Only the live daemon's own DO-NOT-CHANGE parameter block and its 39-day live trade log survived.

This was reconstructed from scratch — no fitting, every threshold copied verbatim from the daemon — and run over the full available BTCUSDT daily history (2017-08-17 → 2026-08-02, `research/c13_harness/`, pre-registered gate `research/gates/c13_dip_entry_v1.json`, committed before running). The reconstruction has one real, disclosed ambiguity: the daemon's daily-close logic contains no stop check at all — stop only exists as a separate, live-only function polling price every 5 minutes — so the original backtest's stop-check resolution cannot be recovered. Both readings were run and reported, gate binding on the harsher one:

- **`low` (live-realistic — stop checked against the day's low, matching what continuous live monitoring actually experiences): 779 rounds, 46.7% win rate. FAILS the pre-registered `win_rate >= 0.50` gate condition — the only condition it fails; h1, h2, `sharpe_minus_buyhold`, and trade count all pass. VERDICT: KILL.**
- **`close` (coarse, birth-certificate-faithful — stop checked only against the day's close): 677 rounds, 58.2% win rate. Passes all five gate conditions.**

The verdict flips entirely on which resolution is used. This is not a new problem — it is Finding #3 in `research/KILL_LOG.md` ("Direction 2"), already measured from 39 days of live C-13 data (shadow-sim +9.72% vs. live +2.84%), now reproduced at 9-year scale and shown to be large enough to change PASS to KILL, not just move the magnitude. Whatever validated C-13 originally almost certainly used the optimistic reading; live C-13 runs under the pessimistic one.

**Regime check — the reason this reconstruction was run.** On the live-realistic `low` column, both 2018 and 2022 (the two sustained BTC downtrends that killed every DCA generation) show win rates *below* the 46.7% full-sample average: 2018 41.7% (63 stops vs. 33 profits over 96 rounds), 2022 40.4% (54 stops vs. 33 profits over 89 rounds). C-13 is not immune to the regime that killed DCA — it degrades the same direction.

**One real structural finding survives, and it's worth keeping.** Losses that occur *after* the addon fires average a smaller net loss than losses before it (`low`: -1.30% post-addon vs. -2.26% pre-addon) — averaging down pulls the average cost basis toward the still-falling price, shrinking the *percentage* loss on the blended position rather than delaying or inflating it, the opposite of DCA's failure mode (DCA's uncapped averaging made its own exit threshold *harder to reach* the more it lost, per the July 31 2026 entry above). C-13's 2-unit hard cap and initial-entry-pinned stop are a genuine structural improvement on DCA's design. It is simply not enough, on this reconstruction's realistic column, to clear a 50% win rate over the full 9-year sample.

**Do not quote the raw total-return/Sharpe numbers in `KILL_LOG.md` as expected performance** — they assume full-account compounding into every sequential round (same convention as every other gate in this program), not the fixed 1-2 units the live daemon actually risks per round. The number that is directly comparable to the live daemon's own `cumulative net` tracker is the simple, non-compounded sum of round P&L: `low` column sums to +570.4% over 779 rounds (≈0.73%/round); live C-13's own 7 rounds sum to +0.345% (≈0.05%/round, on a thin, adverse-leaning sample) — consistent in sign, not proof either way at 7 rounds.

**Status change.** C-13 is no longer treated as a surviving candidate. It continues running live as a zero-cost forward data point — pausing it destroys the one thing this reconstruction cannot supply (real, non-reconstructable live execution data at the resolution that actually matters) — but the 90-day evaluation due late September 2026 (Part 11) should be read as confirming or narrowing this KILL, not as a promotion gate. Full methodology, the disclosed stop-resolution ambiguity, and the complete regime breakdown are in `docs/research-pipeline.md` ("C-13 dip-entry" section) and `research/KILL_LOG.md` (`c13_dip_entry_v1` entry). Research-wide status updated in `research/STATUS.md`: every major strategy family tested to date — DCA, the crypto WF-sweep program, the FX/gold/indices track, and now C-13 — has failed rigorous validation. Nothing currently qualifies as production or sellable.

---

## PART 7 — FUTURE PLAN (revised June 19 2026 after 3 rounds of AI review)

> 🛑 **ML TRACK STATUS: NO-GO (confirmed June 20 2026, cross-window validated).** The current label/feature scheme for S7/S9 does not produce a viable model — tested twice, on two independent 6-month windows, both failed after fee-adjustment and directional decomposition. **S7 remains paused.** Steps 4–12 of Phase 0 below are **NOT being pursued** under the current scheme. See [Part 6's Investigation Log](#part-6--incidents-log) for full evidence.

### Current Focus: Rule-Based Strategies + Experimental Sandbox

- Active work is on the **9 rule-based/hybrid strategies** (S1–S6, S8–S10) — not ML — while the ML question stays parked.
- The **1H ATR timeframe fix has been deployed (v8.7)** to address the trade-frequency bottleneck on S1/S4/S6/S8/S9/S10.
- A separate, isolated **experimental sandbox** is being built on the same Hetzner server — new rule-based strategy ideas, completely separate process/database from the Strategy Lab, paper-only, **not part of Phase 1's evaluation set** — used to test new ideas without disturbing the frozen 10.
- **ML rework** (a different label/SL-TP framing) remains a possible future direction, **not abandoned**, but not currently being worked on.

### Phase 0 — ML retrain setup (THIS WEEK)

1. **Check Sunday `retrain.py` cron risk** — confirm the existing 55% accuracy gate actually protects the model from being silently overwritten with old 5m-based labels.
2. **Resolve S7/S9 duplicate routing** — confirm whether intentional control pair or unnoticed duplicate.
3. **Validate the ML pipeline on 6 months of data FIRST** before committing to a full historical download.
4. **Download historical OI data from Coinglass NOW** — years of history available immediately, no reason to wait for the live 90-day collection to finish in September.
5. **Test training window length as a hyperparameter** — train separate models on 2yr/3yr/5yr windows, compare out-of-sample on the same locked holdout. If 5yr wins, apply exponential time-decay sample weights.
6. **Create locked holdout partition** — reserve Jan 2026–Jun 2026, never touch until final v2 evaluation.
7. **Build the feature set** — final list after 3 rounds of review:

   **REMOVE entirely:** `hour`, `day_of_week` (causes overfitted splits); raw EMA/MACD values (non-stationary); DXY/QQQ macro features (weekend gaps, not worth the complexity)

   **KEEP (3):** `rsi`, `vol_ratio`, `price_chg`

   **ADD scale-invariant (18):** `ema20_dist`, `ema50_dist`, `ema200_dist`, `macd_hist_norm`, `return_1h`, `atr_ratio`, `realized_vol`, `vol_spike`, `daily_high_dist`, `daily_low_dist`, `breakout_flag`, `bb_position`, `adx_norm`, `session`, `upper_wick_ratio`, `lower_wick_ratio`, `body_ratio`, `vwap_dist`, `volume_zscore`

   **ADD regime (4):** `trend_regime`, `vol_regime`, `atr_expansion`, `btc_above_daily_ema200`

   **ADD funding (2):** `funding_zscore` (30-day rolling), `funding_rate_chg_3h`

   **ADD OI (4):** `oi_change_1h`, `oi_change_4h`, `funding_zscore_24h`, `oi_price_divergence`

   **ADD liquidation (1):** `liquidation_volume_delta`

   **Total: 32 features**

8. **Apply new balanced labels** — 25% BUY / 25% SELL / 50% HOLD. *(A model that always predicts HOLD achieves 50% global accuracy — this is a trap, not a result.)*
9. **Gate on Profit Factor and Expectancy FIRST, precision second.** Primary gate: Profit Factor > 1.3 on the locked holdout.
10. **Add execution realism** before trusting any backtest number — 1.5 bps slippage on taker, 0.5 bps (or ~25% fill-failure rate on marginal touches) on maker.
11. **Tag every trade with regime** (`trend_high_vol`/`trend_low_vol`/`range_high_vol`/`range_low_vol`) and build a per-regime attribution report.
12. **Deploy winning model, activate S7** (or merge S7/S9 if duplicate routing turns out unintentional).

#### Phase 0 Step 3 result — small-scale validation, cross-window (June 20 2026)

Step 3 ("validate the ML pipeline on 6 months of data FIRST") was run before committing to the full historical download or the 32-feature build above. Methodology: 1H BTC candles, 7-feature minimal set (`rsi14`, `ema20_dist`, `ema50_dist`, `vol_ratio`, `price_chg_1`, `price_chg_3`, `atr_pct`), SL/TP-outcome label (1.2/2.4 ATR, 6-candle horizon), temporal 75/25 split with an explicit leakage guard, one basic untuned XGBoost model. Script: `scripts/phase0_validation.py`.

**First pass (single window, Dec 2025–Jun 2026) looked promising:** idealized PF 1.339, clearing the >1.3 gate. But that one number didn't survive scrutiny — fee-adjusted PF dropped to 0.50–0.72, and a directional breakdown showed the entire apparent edge was concentrated in SELL (PF 1.955) while BUY was already a net loser pre-fees (PF 0.888). That asymmetry was flagged as possibly window-specific rather than real model skill, and tested directly with a second, fully non-overlapping window before drawing any conclusion.

**Second pass (independent window, Dec 2024–Jun 2025) inverted the result:**

| | Window 1 (Dec 2025–Jun 2026) | Window 2 (Dec 2024–Jun 2025) |
|---|---|---|
| Label distribution | HOLD 61.5% / SELL 20.0% / BUY 18.5% | HOLD 67.7% / SELL 16.9% / BUY 15.4% |
| Idealized PF (no fees) | 1.339 | 0.745 |
| BUY-only PF | 0.888 | 0.945 |
| **SELL-only PF** | **1.955** | **0.635** |
| PF after taker fees ($185.60/RT) | 0.501 | 0.414 |
| PF after maker fees ($115.00/RT) | 0.721 | 0.515 |
| PF, unresolved-as-loss | 0.847 | 0.413 |

**Core finding:** SELL's apparent edge in Window 1 (PF 1.955 — the single strongest number in the entire first pass) inverted to PF 0.635 in Window 2 — not weaker, *opposite*. That's a regime artifact, not real signal: Window 1 happened to be a stretch where a SELL-leaning model looked skilled for reasons that had nothing to do with genuine predictive structure. BUY, by contrast, was a consistent loser in both windows (0.888, 0.945) — a stable negative result, not noise, meaning the model has no real long-side edge either, just less dramatically wrong about it.

**Verdict: NO-GO** on the current 6-candle/1.2–2.4 ATR SL/TP label framing and 7-feature set, as tested across two independent windows. Do not proceed to the full historical download or the 32-feature build on this label/SL-TP scheme as currently specified.

**Open question for next session, not yet investigated:** whether the SL/TP framing itself — not just the feature set — is the wrong shape for 1H BTC. BUY's stable failure across both independent windows (rather than stable success, or noisy/inconsistent results) suggests the 1.2/2.4 ATR ratio and/or 6-candle horizon may be structurally miscalibrated for this timeframe, independent of which features feed the model. Worth testing alternate SL/TP multiples and/or horizons before assuming the fix is "more/better features."

**Lesson:** cross-window validation on a small slice caught an overfit/regime-specific result before any commitment to a full historical download or feature build — exactly what Step 3 was for. A single-window backtest result should never be trusted on its own, even after passing a PF gate, without a second independent window to check whether the apparent edge generalizes or was specific to what one window's market happened to do.

#### ATR gate calibration investigation — timeframe mismatch identified as dominant factor (June 20 2026)

Triggered by near-zero trade volume (1 trade across all 10 strategies since the June 19 fixes), which raised the question of whether `ATR_MIN_PCT` (0.24%) is miscalibrated. Full step-by-step writeup in [Part 6's Investigation Log](#part-6--incidents-log). Summary:

- A 90-day gate-frequency backtest confirmed the near-zero rate is normal under current thresholds (S1/S4/S8/S10 ~1.1% of hours eligible, S6 ~0.3%) — not an anomaly.
- Three external AIs (Claude Code, ChatGPT, Gemini) disagreed on whether 0.24% is well-calibrated: economically-derived-from-cost vs back-solve-from-volume vs likely-timeframe-mismatch.
- A 90-day **outcome** backtest (real entry signals, real SL/TP/trailing/fees) resolved this empirically rather than by argument:
  - Loosening the threshold alone (0.24%→0.10%) does not fix the sample-size problem — entry signals are independently rare on 1H BTC regardless of the ATR gate.
  - Thin but consistent evidence (n≤16) that PF drops in the most extreme volatility percentile vs. the moderately-elevated tail — partial support for the "extreme tail = shock conditions, not healthy volatility" concern.
  - **The dominant factor: gating a 1H-horizon strategy on 5m-measured ATR vs 1H-measured ATR changes gate-open-time from 1.3% to 86.0% of hours at the identical 0.24% number** — a 66× swing from measurement timeframe alone, larger than any effect from adjusting the threshold value itself.

**Follow-up the same day — proposed a fix, then caught a flaw in it before deploying:**
- Designed the code change: gate measures 1H ATR from the last 14 *closed* candles (Kraken's API includes the still-forming current-hour candle — confirmed by direct query — which would otherwise bias the reading low early in each hour); SL/TP sizing stays on 5m ATR, unchanged.
- Derived a threshold (~0.193%) by re-running the original 2×-cost-margin formula with each strategy's real TP multiplier. **Backtesting it before deployment showed this was wrong**: 91.2% gate-open-time (21.9h/day) — barely a gate. The cost-margin formula isn't timeframe-invariant; since 1H ATR runs ~9.36× larger than 5m ATR, the same kind of number that sat at the 99th percentile of 5m sits at roughly the 9th percentile of 1H.
- Re-derived the threshold empirically from the 1H distribution's own percentiles instead (p75=0.530%/6.0h/day, p90=0.683%/2.4h/day, p95=0.815%/1.2h/day, p99=1.190%/0.25h/day) and outcome-backtested each candidate. **No candidate was selected — the sweep informs the choice, it doesn't mechanically produce it.**

**Three findings converged across today's separate analyses, not just one pass:**
- **S4 and S8 showed no positive signal across three independent tests** (the original 0.10-0.24% sweep, the percentile-bucket test, and this 1H percentile sweep) — every sample at every threshold came back at or below PF 0.15.
- **S6 went 0 wins across 15 trades on two different thresholds** — strong enough to warrant a direct code review, not more backtesting.
- **S10's edge concentrates in the moderate-volatility band, not the extreme tail — confirmed three separate ways**, most recently: PF drops from 2.202 (p75, n=12) to 0.533 (p90, n=7), where p90's trades are a strict subset of p75's.

Full step-by-step for both passes in [Part 6's Investigation Log](#part-6--incidents-log).

**No threshold value was changed or chosen, and nothing was deployed.**

**Open items for next session, not yet decided or implemented:**
1. **S6 needs a direct code review of its entry logic**, not more backtesting — 0-for-15 across two thresholds is strong enough to check whether the RSI mean-reversion conditions are inverted or miscalibrated for 1H BTC.
2. **S4/S8's consistent lack of edge across three tests is worth a decision**: keep running them through full Phase 1 anyway, or treat as lower priority — without prejudging the eventual kill/promote call.
3. **The 1H `ATR_MIN_PCT` threshold still needs to be chosen** — informed by the percentile sweep, but not mechanically derived from it.
4. Even after any timeframe fix, the Phase 1 8-12 week evaluation timeline may still not be achievable for several strategies on 1H BTC, since entry-signal rarity (not just the ATR gate) is an independent bottleneck.
5. All PF/win-rate figures generated during this investigation (n≤24 throughout) are structural diagnostics only and must not be read as reliable performance estimates for any strategy.

### Phase 1 — Run current 10 undisturbed (8–12 weeks)

- No new strategies, no code changes except critical bug fixes.
- Automated Saturday evaluation script (not manual SQL).
- **30 trades = blowup check ONLY.** Kill only on catastrophic drawdown breach. Do NOT make permanent kill/promote decisions here.
- **100 trades = real evaluation:**
  - Kill if bootstrap CI upper bound on expectancy still negative
  - Kill if profit factor < 1.0
  - Kill if live MAE breaches 80th percentile of backtest MAE distribution
  - Kill if live drawdown exceeds max historical backtest drawdown
  - Promote if PF > 1.3 → higher notional
  - Promote if PF > 1.5 AND survived a real drawdown event → real money candidate
- Multiple-testing awareness: use Benjamini-Hochberg (FDR), not Bonferroni. Better: run a permutation test.

### Phase 2 — Expand on 1H only, evaluated at FAMILY level first (weeks 8–16)

Skip 15m entirely. Group by family and evaluate which family shows edge — do NOT multiply near-identical variants live:

| Family | Members |
|---|---|
| A: ML | S7, S9 + retrained variants |
| B: Trend | S1, S4, S8 + new trend candidates |
| C: Mean Rev | S6 + new MR candidates |
| D: Funding | S3 + new funding candidates |

If a family shows genuine edge, add ONE best-of-family representative to live 1H trading, not five variants of it.

### Phase 3 — 4H expansion

Same family-level logic as Phase 2. Likely the strongest candidates of all three timeframes — fee drag is smallest relative to move size (4H median move ~$2,000 vs $115 break-even = 17× cushion).

### Phase 4 — Portfolio risk layer (REQUIRED before any real money)

- Aggregate portfolio exposure limit (max combined leverage cap)
- Cross-strategy correlation matrix on daily returns — require < 0.40 correlation between any two strategies running real capital simultaneously
- Joint risk check: cap combined exposure if multiple strategies would fire the same direction at once

### Phase 5 — ETH/SOL variants

Only variant strategies with positive expectancy after 100+ trades. Never add a variant of a strategy that hasn't proven edge on BTC first.

- S2 Grid → ETH (higher volatility = more grid cycles)
- S4 SuperTrend → SOL (multiplier 2.5 for higher beta)
- S6 RSI Mean Rev → ETH
- S5 DCA → BTC only (skip ETH)

### Phase 6 — September 2026

Live OI data reaches 90 days collection. Compare live OI vs the historical Coinglass OI used in Phase 0 — confirm they agree before fully switching over.

---

## PART 8 — REAL MONEY GATE (final, combined from all 3 review rounds)

- ✅ Minimum 50 independent 1H trades OR 30 independent 4H trades
- ✅ Profit factor > 1.5
- ✅ t-statistic > 2.0 on returns
- ✅ Bootstrap CI lower bound > 0
- ✅ Calmar ratio > 2.0 (annualized return / max drawdown)
- ✅ Cross-strategy correlation < 0.40 between concurrently-running strategies
- ✅ Survived at least one real adverse market event within risk limits *(NOT just "30 calendar days passed")*
- ✅ Max drawdown < 10%
- ✅ Kill switch tested (simulated VPS crash)
- ✅ Execution decay log confirmed — no quote-to-fill latency drag during high-volatility periods
- ✅ Paper fills stress-tested with realistic slippage (1.5 bps taker, 0.5 bps maker)
- ✅ 3 consecutive profitable months on paper

**Start:** €1,000 maximum real capital. **Scale:** only after 3 profitable live months.

> **NOTE:** "OI features added" is a feature-engineering milestone, not a risk-readiness check — explicitly excluded from this gate. Don't let a roadmap item masquerade as a risk control.

---

## PART 9 — STRATEGY KILL CRITERIA (revised — supersedes the old 30-trade rule)

Run evaluation every Saturday via automated script, not manual SQL.

**30 trades — blowup check only.** Kill ONLY on clear risk-limit breach or catastrophic drawdown. Do not act on expectancy/profit-factor point estimates at this sample size.

**100 trades — real kill/promote decision:**

| Kill if... | Promote if... |
|---|---|
| Bootstrap CI upper bound on expectancy still negative | Profit factor > 1.3 → higher notional |
| Profit factor < 1.0 | Profit factor > 1.5 AND survived a real drawdown event → real money |
| Live MAE breaches 80th percentile of backtest MAE distribution | |
| Live drawdown exceeds max historical backtest drawdown | |
| Max consecutive losses exceeds backtest maximum | |

**Do NOT kill based on:**
- Balance alone (paper balance ≠ real capital; Incident 9 showed balance figures can be corrupted by data bugs)
- Short-term losing streak under 100 trades
- Regime mismatch alone (a strategy may simply be waiting for its regime — see S8's intentional exclusion)

**Break-even win rate by R:R ratio:**

| R:R | Break-even win rate |
|---|---|
| 1:1 | 50.9% |
| 2:1 | 34.2% |
| 3:1 | 26.1% |

---

## PART 10 — KEY PRINCIPLES (updated June 20 2026)

- Fix foundation before adding features
- 5m timeframe is structurally dead — do not return to it
- 1H is the sweet spot for retail systematic trading
- Edge = better labels + correct validation + realistic costs
- Walk-forward only — never random split on time-series
- Gate every version — no automatic progression
- Profit Factor and Expectancy are the primary gate; precision is diagnostic only
- 50% accuracy trap: with 25/25/50 labels, HOLD-only model gets 50% accuracy
- OI is highest-value missing signal — historical OI is downloadable now from Coinglass, do not wait
- RL is last — needs 100,000+ episodes and proven edge
- Complexity kills — prove edge before adding agents
- Ratios not raw values — `ema20_dist` not raw `ema20`
- Position management cannot save a bad signal
- Both services must restart after code changes
- Paper balance = research budget, not trading capital
- Verify first trade after every deploy (qty, cost, exit_reason)
- Any maker code path MUST call `_check_sl_tp_hold` before `continue`
- S9 lesson: 60% win rate + wrong exit = still losing. Fix exits before model.
- S3 lesson: daily signal + intraday execution = cost bleed. Match timescales.
- 822 trades across 58 strategies = ~14 per strategy = statistically meaningless. Need 5,000–10,000 labeled examples minimum.
- 30 trades is a blowup check only — never a kill/promote decision. 100 trades minimum.
- Multiple-testing bias is real: evaluate at family level before multiplying variants live.
- **"Fix applied" must be verified against a direct DB query or git log, not assumed from a description.**
- **When a symptom recurs after multiple claimed fixes, stop and ask for proof of root cause before attempting another patch** — guessing wastes more time than tracing the actual stop-line in code.
- Shared code that ALL strategies pass through (state save/load, close logic, ATR/regime filters) is higher-risk per line changed than strategy-specific code.
- Any dollar-denominated threshold used across multiple assets at different price scales must be relative (% of price), never flat.
- A set/flag that gates multiple unrelated filters simultaneously must be documented inline — changing it for one reason can silently break something unrelated.
- **The roadmap can be wrong by omission, not just by error.** A full second trading system ran undocumented in production through every prior incident and every AI review (Incident 11). Periodically verify what's actually running in the process — grep the entry point, list every import, every cron job — rather than trusting the roadmap's account of the system to be complete. "Approved everything without reading every diff" is how this kind of gap gets in; read diffs on anything touching money logic, signal generation, or the tick loop before approving, even when working through an AI coding tool.
- **A literal zero or otherwise too-clean reading from any external/exchange-derived value deserves a second look** before being treated as a data bug or waved through as "fine" — but also deserves independent verification against the actual external source before concluding it IS a bug. The PI_ETHUSD zero-ATR finding (June 20) was correctly investigated as a possible bug, then correctly closed as real exchange behavior once checked directly against Kraken's own API — neither assuming the worst nor assuming the convenient explanation.
- **A backtest PF gate passed on a single window is a hypothesis, not a result.** Phase 0 Step 3's first pass cleared PF > 1.3 (1.339) on one 6-month window, entirely carried by an apparent SELL edge (PF 1.955) — which inverted to PF 0.635 on an independent, non-overlapping window. Always test a second window before trusting an edge that passed a gate on the first one, especially when the gate-passing result is concentrated in one direction rather than broad-based.
- **`from module import some_global` takes a snapshot, not a live link.** If the module later does `global some_global; some_global = {...}` (a full rebind, not a mutation), code holding the earlier import will silently keep reading the stale object forever. A post-deployment diagnostic check on the new 1H ATR gate (June 20) produced exactly this false alarm — looked like a silent failure, was actually the verification script's own import pattern. Re-read via `module.attribute` after the call, not a name imported beforehand, when checking whether a `global`-reassigned variable actually updated.
- **A strategy's occasional wins and its catastrophic losses can be the same mechanism wearing two faces.** DCA's uncapped averaging into a falling market both rescues losing positions occasionally AND destroys capital in sustained downtrends — the 31-variant screen (July 31 2026) showed that adding the obvious safety fix (a basket-lot cap) made absolute PnL *worse* in 6 of 7 tested levels, because it forces the same recoveries that produce the wins to instead crystallize as losses. Before proposing "add a cap / add a filter / add a stop" as a fix for a strategy's downside, check whether that same behavior is also where its upside comes from — test it, don't assume a safety mechanic is free.
- **`DCA_FIXED_AMOUNT = $500` (correct since June 15) vs. the dashboard description text are two different code paths, and only one of them getting fixed looks identical to both being fixed.** The live trade-sizing constant was corrected in the June 14 fix batch, but the separate `desc` string shown on the Strategy Lab dashboard (`app/strategy_lab.py`, S5's `STRATEGY_DEFS` entry) still read "$100 BUY every 4h" for weeks afterward — a display-only string, decoupled from the value actually used to size trades, that a June 28 investigation flagged but didn't correct at the time (fixed August 2 2026). When a fix touches a value that's also echoed in a hardcoded description/label elsewhere, grep for the old value across the file, not just at its computation site — "the number is right" and "everywhere the number is shown is right" are different claims.
- **A "sole surviving strategy" claim is only as strong as its original validation — verify the validation exists before trusting the survival.** C-13 was believed to have cleared every bar every other strategy in this program failed, across 58+ candidates. Its birth-certificate backtest turned out to be missing from disk entirely; reconstructing it from the live daemon's own preserved parameters and running it over full history flipped the verdict to KILL under the resolution that matches how live actually trades (46.7% WR vs. the 50% gate), and only passes under a coarser, more optimistic resolution the original almost certainly used (58.2% WR) — see the August 2 2026 entry in Part 6. Treat "nothing has killed it yet" as "not yet tested rigorously," not as "validated," whenever the thing that supposedly validated it can't be independently re-examined.
- **The backtest-resolution-vs-live-execution gap (Finding #3, `research/KILL_LOG.md`) is not a DCA-specific artifact — it generalizes, and it can flip a verdict, not just its magnitude.** First measured on 39 days of live C-13 data (shadow-sim +9.72% vs. live +2.84%); reproduced on 9 years of reconstructed C-13 history (58.2% WR coarse vs. 46.7% WR live-realistic) and large enough there to turn a PASS into a KILL. Any strategy whose exit threshold is smaller than a typical bar move at the chosen backtest resolution needs both resolutions checked, reported side by side, before its backtest verdict is trusted — one number alone is not enough.

---

## PART 11 — IMMEDIATE ACTION ITEMS

### Completed ✅ (June 13–20 2026)

- [x] OI collection running
- [x] Walk-forward split fixed
- [x] All position management fixes (trailing stop, maker, regime, ATR filter)
- [x] Regime filter EMA bug fixed
- [x] SQLite WAL migration — write race eliminated
- [x] 822 trades migrated to SQLite
- [x] 58 strategies reduced to 10 core strategies, renumbered and improved
- [x] Fix 0–10 (full list in Part 3) — all 10 strategy fixes live, commit `8356e74`
- [x] 4 AI reviews completed on strategy fixes
- [x] 3 full rounds of AI review on future plan — converged to family-based approach
- [x] Regime filter system documented
- [x] Incident 8 fixed: 4-day silent save freeze — verified via WAL timestamp + clean trade closes
- [x] Incident 9 fixed: $8,430 fabricated P&L — fabricated trades deleted, balance corrected, plausibility guard added
- [x] Incident 10 fixed: ATR filter unit mismatch — flat $150 → relative 0.24% of price
- [x] `_EXCLUDED_IDS` documented inline
- [x] Strategy source/family table fully traced via git history (Part 2)
- [x] S7/S9 duplicate routing resolved — deliberate confidence-threshold comparison (58% vs 70%)
- [x] Sunday `retrain.py` cron risk resolved — cron disabled, confirmed via `crontab -l`
- [x] **Incident 11 discovered and resolved:** undocumented System #1 found in production. Real-money risk checked and closed. Confirmed isolated from Strategy Lab. Documented in Part 1.5.
- [x] **June 20 zero-trades investigation (S1/S4/S6/S9) resolved** — confirmed ATR_MIN_PCT gate working as designed; not a bug.
- [x] **PI_ETHUSD zero-ATR anomaly investigated and closed** as real Kraken exchange behavior — logged to `docs/known_issues.md`.
- [x] **System #1 origin traced and closed (v8.3):** confirmed day-one scaffold (`7dfd921`), ML/live-execution layer added ~17h later (`36f937e`). No further action needed.
- [x] **Commit-message audit completed (v8.3):** 138 commits scanned, 3 mismatched-message commits found, pattern confirmed (large+rushed, not random).
- [x] **Phase 0 Step 3 small-scale ML validation resolved NO-GO (v8.4):** cross-window check inverted the apparent SELL edge (PF 1.955 → 0.635) — confirmed regime artifact, not real signal.
- [x] **ATR gate calibration investigation resolved and deployed (v8.5–v8.7):** timeframe mismatch identified as dominant factor over threshold value; cost-margin-derived threshold tried and rejected by backtest before deployment; empirically re-derived (p90, 0.683%) and deployed for S1/S4/S6/S8/S9/S10. Full picture (which strategies fixed, untouched, or flagged) in Part 2's ATR gate status table.
- [x] **S6 entry/exit logic code-reviewed** following its 0-for-15 result — no functional bug found; one stale comment fixed.
- [x] Roadmap updated to v8.7
- [x] **Research harness built and seven gated experiments run (v8.4, July 26 2026):** pre-registered harness with git enforcement, lots mode, and append-only kill log. Seven experiments run, all KILL. Pipeline rule adopted (docs/research-pipeline.md). Funding logger confirmed on prod. Full results in research/KILL_LOG.md.
- [x] **C-13 birth-certificate backtest reconstructed and gated (v8.7, August 2 2026):** original validation script confirmed missing from disk everywhere searched; rebuilt from the live daemon's preserved parameters, pre-registered, and run over full BTCUSDT history. KILL on the live-realistic stop-check resolution (46.7% WR, 779 rounds, vs. 50% gate threshold); passes only under a coarser, more optimistic resolution. Full account in Part 6, code in research/c13_harness/, results in research/KILL_LOG.md and docs/research-pipeline.md.

### Pending — Phase 0, This Week

- [ ] Validate ML pipeline on 6 months of data first
- [ ] Download historical OI data from Coinglass NOW
- [ ] Download 1H BTC candles and test 2yr/3yr/5yr as a hyperparameter
- [ ] Create locked holdout partition (Jan 2026–Jun 2026)
- [ ] Build the 32-feature set (full list in Part 7, step 7)
- [ ] Retrain ML offline, gate on Profit Factor and Expectancy first
- [ ] Add execution-realism slippage buffers to the paper engine
- [ ] Tag every trade with regime and build the per-regime attribution report
- [ ] Deploy retrained model and activate S7
- [ ] Monitor first trades under the ATR fix — watch for first `HOLD-DIAG` line showing S3 evaluating ETH/SOL signals (not stopping at the ATR gate)
- [ ] **S9's signal quality at the new 1H ATR gate was never separately backtested** — it was deployed sharing S1/S4/S6/S8/S10's gate as a deliberate scope call, not validated the way the other five were. Needs its own outcome backtest before being trusted at the same level as the others.
- [ ] **S3 deserves its own dedicated ATR/F&G/cooldown review** — it shares the literal 5m `ATR_MIN_PCT` mechanism (confirmed June 20, corrected an earlier belief that it used a different mechanism entirely) but has a fundamentally different decision cadence (48h hold, F&G-driven, multi-coin) that was never part of the 1H-strategy ATR investigation.
- [ ] **S3 SL/TP mismatch diagnosed 2026-06-28, fix NOT yet applied (deliberately deferred):** the June 15 fix only partially landed. The 5% fixed TP and 48h max_hours are correctly wired, but SL is still the generic `mean_rev` type multiplier (1.0x 5m ATR, ~0.3-0.5% of price) — a noise-level stop that fires in minutes, long before the 5% TP's required multi-hour reversal can develop. Post-June-15 data (17 trades): `take_profit` has fired 0 times; `fg_normalized` (the intended exit) is the only consistently profitable exit type (+$87.36 across 2 trades, ~9.4h avg hold) while `stop_loss` accounts for -$111.31 across 13 trades averaging 83 minutes. Recommended fix for the dedicated review: give S3 its own SL treatment decoupled from the generic mean_rev multiplier, same pattern as its existing fixed-TP override. Also flagged, unconfirmed: trades #911/#912 (2026-06-25) show a position closing and reopening 177ms apart, inside what should be the 24h cooldown window — possible cooldown bypass if `_close_position` doesn't set `exit_time` on the in-memory trade entry until state save; needs direct code read to confirm.
- [ ] **S4/S8 decision pending:** both showed no positive signal across three independent tests June 20. Currently left running through Phase 1 deliberately (the "more data doesn't hurt, don't kill before 100 trades" call) — but worth a deliberate prioritization decision once Phase 1 data accumulates, rather than defaulting to "keep running" forever by inertia.
- [ ] **S5 DCA Bot loss-threshold mismatch diagnosed 2026-06-28, fix NOT yet applied (deliberately deferred):** code constant `DCA_EXIT_LOSS = 0.03` (3%) since at least June 14, but the dashboard description and roadmap (line 188, "$100 BUY every 4h. Exit at +2% or -1.5%.") both document -1.5%. The actual loss tolerance is double what's documented. Confirmed via direct DB/code read, not inference. Real consequence, not cosmetic: at 10 positions x $500 = $5,000 notional, 3% = $150 unrealized loss to trigger DCA's own `dca_loss_limit` exit — but the $150 entry gate (blocks new buys only) fires at the identical dollar threshold, so both trigger near-simultaneously. In practice this makes the global `drawdown_protection` mechanism ($200 absolute, closes everything + blocks entries until midnight) the dominant emergency exit rather than DCA's own mechanism — confirmed in the June 27-28 cycle: of 36 loss-generating exits to date, 20 (56%) were `drawdown_protection`, only 16 (44%) were `dca_loss_limit`. Already realized, not hypothetical: a 10-position accumulation cycle (June 27-28, BTC sliding $60.5k to $59k) breached the $200 global threshold and force-closed 20 open positions on 2026-06-28 ~22:42 UTC, taking strategy balance from $1,004.91 to $762.51 (-$237.49 net on this cycle). DCA has no per-position SL/TP by design (confirmed intentional in code, not a bug) — the design is sound, the threshold value is what's wrong. Profit exits average 52.7h hold; loss-limit exits average only 13.1h — no directional/trend filter, so it buys every 4h regardless of trend and accumulates losses faster than profit targets can develop in a sustained downtrend. Recommended fix for the dedicated review: clarify whether 0.03 was an intentional parameter change never back-ported to docs, or a stale/incorrect constant — if the latter, correcting to 0.015 would let DCA's own loss-limit fire at ~$75 unrealized loss (well before the $150 entry gate and $200 global threshold), restoring it as the actual primary defense instead of relying on the blunt global shutdown.

### Pending — Small Fixes

- [ ] Fix S3 old trade cost display (cost backfill migration)
- [ ] Auto-reset balance when strategy hits zero (currently manual)
- [ ] Decide on balance reset for S3/S6/S7/S8/S9's pre-fix historical losses before Phase 1 starts
- [ ] Check PI_ETHUSD's typical 24h volume profile — not urgent, not a bug, but worth confirming whether extended zero-volume windows are routine for this contract, given S3 trades it
- [ ] **Periodic full-process inventory** — list everything actually running in `bot.py`'s loop (every system, every import, every cron job) and diff against this roadmap. Incident 11 showed the roadmap can be wrong by omission even after multiple AI reviews.

From July 26–27 2026 research session:

- [ ] **Pause S5, S6, S7, S9, and Sentiment Contrarian in the live lab** (dashboard action, not code — set `active: false` via dashboard for each). Research harness results: S5 dca_4h_v1 −100%, S6 rsi_meanrev_1h_v1/v2/v3 −78% to −100%, all under realistic costs. S7 is already paused pending ML retrain. Sentiment Contrarian included for consistency with the known-failed hypothesis set. Pausing frees evaluation resources and stops the paper balances absorbing structural losses. **S5 update (July 31 2026):** the DCA lineage is now formally closed — 31-variant/7-family screen, 31/31 KILL including the unmodified-rule control (see Part 3, July 31 2026 entry). S5's pause case no longer rests on a single dca_4h_v1 backtest; it has a dedicated, harness-validated 0/31 result of its own. Still not executed as of this writing — remains a dashboard action for whoever operates Strategy Lab.

- [x] **S10 Momentum 1H zero-trades investigated (2026-07-27).** Not a bug. Gate chain: ranging-regime block → 1H ATR gate (< 0.683%) → volume spike 1.5× checked on the CURRENT INCOMPLETE bar → 0.7% return from last closed bar's close → 4H EMA9/21 direction confirm → macro SELL block. All five conditions must fire simultaneously. The binding constraint is the volume spike check: it requires `vol_now > vol_avg * 1.5` where `vol_now` is the bar still forming. A 5-minute incomplete bar rarely has enough volume to satisfy a rolling-average multiplier even when the hour eventually will. Zero trades in a single month on this strategy is plausible under moderate BTC volatility. No fix applied — the gate chain is intentional design.

- [ ] **Add max_concurrent_lots and capital-base parameters to the harness lots mode.** The dca_4h_v1 run produced effective leverage of 10x or more during accumulation phases, creating an equity path that diverges sharply from how the live DCA Bot actually behaves against a finite capital base. A capital-base parameter would normalize lot returns to a realistic per-strategy allocation and make the lots-mode equity curve meaningful.

### Pending — Phase 1+ (after Phase 0 retrain stable)

- [ ] Set up Telegram/Discord automated alerting
- [ ] Automate the Saturday evaluation script
- [ ] Begin Phase 1: run current 10 undisturbed for 8–12 weeks
- [ ] After Phase 1 data is in, evaluate at family level before adding any new live strategy
- [ ] Build the portfolio risk layer before any real-money deployment
- [ ] Replace S3 Fear & Greed with Funding Z-score
- [ ] Add ETH/SOL variants — only for strategies with proven positive expectancy

### Pending — September 2026

- [ ] OI features — confirm collection ≥25,920 rows (`wc -l data/oi_funding_history.csv`)
- [ ] Compare live OI (90 days collected) against historical Coinglass OI
- [ ] Retrain again with live OI features validated
- [ ] C-13 90-day evaluation due late September 2026 — review all strategies that have accumulated 90 or more days of live paper data against the Part 9 kill/promote criteria. **Reframed August 2 2026: the reconstructed birth-certificate backtest already returned KILL on the live-realistic resolution (Part 6) — C-13 is no longer a surviving candidate awaiting confirmation. It continues running live as a zero-cost forward data point; treat the 90-day evaluation as a check on whether live data confirms or narrows this KILL, not as a promotion gate.**

### Non-technical pending

- [ ] Reddit launch post for FlinkTrade
- [ ] IC Markets IB registration
- [ ] SEO meta tags
- [ ] Bildungsgutschein from Herr Frömel
- [ ] Niederlassungserlaubnis — Holger Lörner

---

**Last updated:** August 2 2026
**Version:** 8.7 — Adds August 2 2026 section in Part 6 reconstructing and gating C-13's missing birth-certificate backtest: KILL on the live-realistic stop-check resolution (46.7% WR, 779 rounds, vs. 50% gate threshold), PASS only on a coarser, more optimistic resolution the original validation most likely used. C-13 was the only strategy in the entire research program not yet formally killed; it no longer is. Regime check confirms it is not immune to 2018/2022-style bear markets. Two new standing lessons in Part 10 (verify a "sole survivor" claim's original validation before trusting it; the backtest-resolution-vs-live-execution gap can flip a verdict, not just its magnitude). Part 11's C-13 90-day-evaluation item reframed as a confirm/narrow check, not a promotion gate. `research/STATUS.md` updated to reflect that every major strategy family tested to date — DCA, the crypto WF-sweep program, FX/gold/indices, and now C-13 — has failed validation; nothing currently qualifies as production or sellable.

**Version 8.6 (August 2 2026):** Added August 2 2026 section in Part 3 formally closing the DCA (S5) lineage: the July 31 2026 31-variant/7-family screen (31/31 KILL, including the unmodified-rule control) joins the earlier v1/v2/v3 backtests at zero passes. Core finding: DCA's wins and losses share one mechanism (uncapped averaging into falling markets), captured as a standing lesson in Part 10. Recommended pausing live S5 in the dashboard — Part 11's S5 pause item updated accordingly, not yet executed. Also fixed a stale dashboard description string (`app/strategy_lab.py` S5 `desc`: "$100" → "$500") that had been diagnosed but not corrected since June 28.
**Sources:** Claude Code, Claude/Anthropic, ChatGPT, Gemini 2.5 Thinking
