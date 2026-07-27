# FlinkTrade Research Status

July 27 2026


## What the research harness is

The research harness (research/sweep.py, research/harness.py) is a pre-registered, append-only testing system that runs a strategy against the full available BTC and ETH price history on a rolling basis — fitting the strategy's settings on one block of historical data, then measuring performance on the next block it has never seen, then repeating — so that results reflect genuine out-of-sample behaviour rather than the appearance of performance created by tuning and testing on the same data. Every strategy must pass a fixed set of conditions before it can be considered viable, and every result is recorded permanently in research/KILL_LOG.md. Results cannot be deleted or retroactively adjusted; a strategy that fails its gate stays killed.


## Every experiment

The table below covers all 22 unique experiments run through the harness to date. "WF-SWEEP" entries used the rolling 18-month/6-month walk-forward method across BTC and ETH. "Maker retest" entries re-ran the four strategies that looked best under standard costs, this time modelling limit-order entries to test whether lower fees would change the result.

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


## Overall conclusion

After twenty-two experiments spanning every major category of 1-hour BTC and ETH indicator signal — trend following, mean reversion, momentum, volume confirmation, volatility breakout, time-of-day patterns, and multi-timeframe alignment — not one strategy beat buy-and-hold on a risk-adjusted basis at the cost structure available to a retail futures trader (roughly 0.15% per side maker, 0.29% taker, plus slippage). The four walk-forward families that showed positive total returns in the initial sweep were retested with a realistic limit-order fill model to see whether lower execution costs would rescue them, and fill rates of 97–100% confirmed that limit orders at the signal bar's close almost always fill — meaning the cost reduction was real but made no difference to the final result. The problem is not how trades are executed. The problem is that none of the tested signal families carry enough information about the next move to reliably cover costs across seven years of BTC and ETH price history. The DCA experiments reached the same conclusion from a different angle: a mechanical accumulation strategy that buys on a fixed schedule without a directional filter will lose money in any sustained downtrend regardless of how often it checks for exits. The research program is suspended. No new strategy families will be tested until the machine-learning label pipeline has been rebuilt with corrected labels and a locked holdout partition.


## What's still alive

One experiment is running: C-13, a paper-only trading daemon on the production server. It runs a BTC dip-entry strategy with asymmetric position sizing and exits, collecting live trade data to compare against a shadow simulation of the same strategy evaluated at daily bar closes. The purpose is to measure a specific timing gap: the daemon checks exit conditions every 30 seconds, while the shadow simulation only checks at bar close, and the difference in exit timing is expected to produce a measurable divergence in returns. Early forward-window data already shows this: live +2.84% vs shadow-sim +9.72% over the same period. The simulation runs ahead because its coarser exit clock captures an add-on return that the live daemon exits before reaching — the daily-close rule accumulates extra return that a sub-minute stop check cuts short.

The service name is c13-paper-trade.service and the process is:

    ExecStart=/usr/bin/python3 /home/deploy/c13-paper-trade/c13_daemon.py

The full 90-day evaluation closes in late September 2026. At that point, the live trade log will be compared against the shadow simulation to quantify the 30-second versus daily-close timing gap and determine whether the strategy has positive expectancy on either clock.

To check whether C-13 is running:

    ssh deploy@167.233.85.154 "sudo systemctl status c13-paper-trade"


## What to check and how

Check C-13's live log (stream, press Ctrl-C to stop):

    ssh deploy@167.233.85.154 "sudo journalctl -u c13-paper-trade -f"

View the full experiment kill log locally:

    less research/KILL_LOG.md

Check the Strategy Lab dashboard (live paper trading, 58 strategies):

    https://flinktrade.com/strategy-lab
