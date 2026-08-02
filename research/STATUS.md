# FlinkTrade Research Status

August 2 2026

**Nothing in this research program currently qualifies as production or sellable.** Every strategy family tested to date — the original 22-experiment crypto harness, the DCA lineage, the FX/gold/indices track, and now C-13 — has failed rigorous validation. C-13 was the last one standing; it no longer is.


## What the research harness is

The research harness (research/sweep.py, research/harness.py) is a pre-registered, append-only testing system that runs a strategy against the full available BTC and ETH price history on a rolling basis — fitting the strategy's settings on one block of historical data, then measuring performance on the next block it has never seen, then repeating — so that results reflect genuine out-of-sample behaviour rather than the appearance of performance created by tuning and testing on the same data. Every strategy must pass a fixed set of conditions before it can be considered viable, and every result is recorded permanently in research/KILL_LOG.md. Results cannot be deleted or retroactively adjusted; a strategy that fails its gate stays killed.


## Track 1 — Crypto WF-sweep harness: 22/22 KILL

The table below covers all 22 unique experiments run through the harness. "WF-SWEEP" entries used the rolling 18-month/6-month walk-forward method across BTC and ETH. "Maker retest" entries re-ran the four strategies that looked best under standard costs, this time modelling limit-order entries to test whether lower fees would change the result.

| Name | What was tested | Verdict |
|------|-----------------|---------|
| funding_capture_v1 | Shorting BTC perpetual futures specifically to collect the funding rate, ignoring price direction | KILL |
| trend_200sma_v1 | Buying when price was above its 200-day moving average, selling when below — a classic trend-following rule on daily bars | KILL |
| rsi_meanrev_1h_v1 | Buying when RSI dropped below 30 and selling short when RSI rose above 70, on hourly BTC — raw mean-reversion | KILL |
| rsi_meanrev_1h_v2 | Same as v1 with ATR-based stop losses added and a 24-hour time stop to force exits | KILL |
| rsi_meanrev_1h_v3 | Long-only version of v2 — the short side was removed after diagnosing it as the bigger loser | KILL |
| dca_4h_v1 | Buying BTC every 4 hours continuously with no cap on how many positions could accumulate | KILL |
| dca_4h_v2 | Same as v1 but capped at 6 open positions at once, limiting maximum exposure | KILL |
| dca_5m_v3 | Same as v2 but checking exits every 5 minutes instead of every hour — finer resolution made results worse, not better | KILL |
| dual_momentum (WF-SWEEP) | Entering when both short-term and long-term price momentum pointed in the same direction on hourly BTC and ETH | KILL |
| momentum_breakout (WF-SWEEP) | Entering when price broke a recent high or low with a momentum confirmation filter | KILL |
| trend_pullback (WF-SWEEP) | Buying a temporary dip in an established uptrend — price above a long moving average, RSI temporarily pulled back | KILL |
| volatility_expansion (WF-SWEEP) | Entering when the true price range expanded well above its recent average, signalling a possible breakout | KILL |
| guarded_meanrev (WF-SWEEP) | RSI mean reversion with a trend guard added to block entries that went against the dominant trend direction | KILL |
| volume_confirm (WF-SWEEP) | Breakout entries confirmed by a volume spike at least 1.5 to 3 times above the rolling average | KILL |
| time_patterns (WF-SWEEP) | Testing whether certain hours of the day or days of the week produced reliably better returns | KILL |
| mtf_alignment (WF-SWEEP) | Entering only when the 1-hour and 4-hour timeframes both pointed in the same direction | KILL |
| statistical_zscore (WF-SWEEP) | Buying when price fell more than two standard deviations below its rolling mean, expecting reversion to average | KILL |
| composite (WF-SWEEP) | A blended signal combining RSI, volume, and momentum into a single composite score, entering when the score crossed a threshold | KILL |
| dual_momentum_maker_v1 (maker retest) | Dual momentum retested with limit-order entries modelled realistically — fill rates came back at 97% | KILL |
| trend_pullback_maker_v1 (maker retest) | Trend pullback retested with limit-order entries — fill rates 100%, still KILL on risk-adjusted gate | KILL |
| volatility_expansion_maker_v1 (maker retest) | Volatility expansion retested with limit-order entries — fill rates 97% | KILL |
| volume_confirm_maker_v1 (maker retest) | Volume confirm retested with limit-order entries — fill rates 98% | KILL |

**Conclusion:** after twenty-two experiments spanning every major category of 1-hour BTC and ETH indicator signal — trend following, mean reversion, momentum, volume confirmation, volatility breakout, time-of-day patterns, and multi-timeframe alignment — not one strategy beat buy-and-hold on a risk-adjusted basis at the cost structure available to a retail futures trader (roughly 0.15% per side maker, 0.29% taker, plus slippage). The four walk-forward families that showed positive total returns in the initial sweep were retested with a realistic limit-order fill model to see whether lower execution costs would rescue them, and fill rates of 97–100% confirmed that limit orders at the signal bar's close almost always fill — meaning the cost reduction was real but made no difference to the final result. The problem is not how trades are executed. The problem is that none of the tested signal families carry enough information about the next move to reliably cover costs across seven years of BTC and ETH price history.


## Track 2 — DCA lineage: 0/34 pass, formally closed

A dedicated improvement program (`research/dca_harness/`) ran a 31-variant screen across 7 mechanic families — basket-lot cap, mid-basket drift gate, ATR-scaled loss limit, time-based exit, sizing taper, faster trend gate, cooldown-after-loss — plus an unmodified-rule control and a no-loss-limit bookend, against 935,948 5-minute Binance BTCUSDT bars (2017–2026). The harness was validated against 28 real live S5 baskets before the screen ran. **31/31 KILL, including the unmodified-rule control** — the exact rule the live S5 strategy runs today. Combined with the earlier dca_4h_v1/v2 and dca_5m_v3 backtests (also KILL, in the table above), the full DCA lineage has returned **zero passes across every generation tested (34 total variants)**.

Core finding: DCA's occasional wins and its catastrophic losses are the same mechanism — uncapped averaging into a falling market. A basket-lot cap, the most obvious fix, made absolute PnL *worse* in 6 of 7 tested cap levels, because it forces baskets that would eventually have recovered to instead crystallize as losses, and BTC's history contains multi-year stretches (2018, 2022) where that recovery never comes. Full results: `KILL_LOG.md` (repo root) and `research/KILL_LOG.md`. Recommendation on record: pause live S5 in the Strategy Lab dashboard — not yet executed as of this writing.


## Track 3 — FX / Gold / Indices: 0/11 pass, formally closed

A separate research setup (`fx-research`, not part of this repo) tested 5 strategy families — RSI mean reversion, Bollinger mean reversion, volatility expansion, time-of-day, session breakout — plus a momentum/trend-following family added specifically to test the opposite hypothesis, across 4 symbols (EURUSD, XAUUSD, SPX500, GER40), 1-hour bars, 2017–2024, same walk-forward discipline as the crypto track. **0/11 family-symbol gate evaluations passed**, across 3 waves. Every mean-reversion and breakout-fade family failed by fighting a strong 2017–2024 bull market in gold and equity indices; the momentum family built specifically to ride that trend came closest (XAUUSD near-miss, 3-4 of 5 conditions) but still failed a relaxed, single-symbol, non-benchmark-relative re-gate on drawdown reduction and profit factor. Full account: `fx-research/STATUS.md` and `fx-research/KILL_LOG.md`.


## Track 4 — C-13: no longer a surviving candidate

C-13 (`c13-paper-trade.service`, a separate paper-trading daemon on the production server, not part of this repo) was the only strategy in the entire research program not yet formally killed. It runs a BTC "asymmetric dip-entry" rule — buy, add one capped second unit on a confirmed 2% dip, exit on +2% profit / -3% stop (pinned to the initial entry) / 10-day time limit — whose original validation script does not exist anywhere on disk: not in this repo, not in `rule-lab`, not in `fx-research`, not in `c13-paper-trade` itself.

**August 2 2026: the missing backtest was reconstructed from scratch** (`research/c13_harness/`), using only the parameters preserved in the live daemon, and run over the full available BTCUSDT daily history (2017–2026, 779 rounds). **Result: KILL** on the stop-check resolution that matches how the live daemon actually trades (46.7% win rate vs. a 50% gate threshold) — it only passes (58.2% WR) under a coarser, more optimistic resolution that the original validation most likely used. Regime check: both 2018 and 2022 show win rates *below* the full-sample average — C-13 is not immune to the sustained-downtrend regime that killed the DCA lineage. One real structural difference from DCA survives (losses after the addon fires average smaller than losses before it, -1.3% vs -2.3% — averaging down here shrinks a loss's size instead of delaying it, the opposite of DCA's failure mode) but is not enough to save the overall result. Full account: `docs/roadmap.md` Part 6 (August 2 2026 entry), `docs/research-pipeline.md` ("C-13 dip-entry" section), `research/KILL_LOG.md` (`c13_dip_entry_v1` entry).

**C-13 continues running live** as a zero-cost forward data point — pausing it would destroy the one thing the reconstruction can't supply, real live execution data at the resolution that actually matters — but it is no longer treated as a surviving candidate awaiting confirmation. The 90-day evaluation due late September 2026 should be read as a check on whether live data confirms or narrows this KILL, not as a promotion gate.

The service name is c13-paper-trade.service and the process is:

    ExecStart=/usr/bin/python3 /home/deploy/c13-paper-trade/c13_daemon.py

Live status as of August 2 2026: 7 closed rounds (4 profit / 3 stop), 57.1% win rate, +0.345% cumulative net, 38 of 90 minimum days elapsed. Thin, and consistent with the KILL verdict above, not evidence against it.

To check whether C-13 is running:

    ssh deploy@167.233.85.154 "sudo systemctl status c13-paper-trade"


## Overall conclusion

Four independent tracks — crypto trend/mean-reversion/momentum/volume/volatility signals, mechanical DCA accumulation (34 variants across all generations, 3 of which also appear in the Track 1 table above), FX/gold/indices mean-reversion and momentum, and a capped asymmetric dip-entry design built specifically to fix DCA's known failure mode — zero passes. Two structural lessons recur across tracks: retail-scale transaction costs are real but are not the binding constraint (maker-fill retests and cost-sensitivity checks confirm this repeatedly); the actual constraint is that none of the tested signal families carry enough information about the next move, at any resolution tested, to reliably beat buy-and-hold risk-adjusted or clear a basic win-rate/profit-factor bar. The research program remains suspended for new strategy families. No new strategy families will be tested until the machine-learning label pipeline has been rebuilt with corrected labels and a locked holdout partition (Fix 10, gated on explicit approval per CLAUDE.md — see docs/roadmap.md Part 4/7).


## What to check and how

Check C-13's live log (stream, press Ctrl-C to stop):

    ssh deploy@167.233.85.154 "sudo journalctl -u c13-paper-trade -f"

Run C-13's status reporter directly:

    python3 /home/deploy/c13-paper-trade/c13_check.py

View the full experiment kill logs locally:

    less research/KILL_LOG.md      # crypto WF-sweep + DCA v1/v2/v3 + C-13 reconstruction
    less KILL_LOG.md                # DCA 31-variant/7-family screen (repo root)

Check the Strategy Lab dashboard (live paper trading, 58 strategies):

    https://flinktrade.com/strategy-lab
