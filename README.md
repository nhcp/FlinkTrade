# FlinkTrade

## What this is

FlinkTrade is my personal algorithmic trading project: a Python and Flask web platform, a research harness for testing strategies, and live trading experiments through exchange API keys. It is a learning and research project, not a financial service and not financial advice.

## Current status

No strategy here is proven to be profitable. Live trading on MEXC has been stopped, the old production server has been rebuilt, and the descriptions of the original platform below document how it was built rather than a service that is running today.

## Platform

The application covers registration and login with two factor authentication, a dashboard, paper trading, a Strategy Lab, trade history, performance reports and billing code. It uses Python, Flask, SQLite, Gunicorn and Nginx, with systemd services on Ubuntu and Cloudflare in front.

The first version traded BTC perpetual futures signals for Kraken using a rules engine combined with an XGBoost model. Later work added MEXC and WEEX spot accounts for several users.

## Live trading with API keys

A user connects their own exchange account with an API key and secret, plus a passphrase where the exchange needs one. Keys are created on the exchange with read and trade permissions and should never have withdrawal permission.

Before a key is stored, the application checks it with a real balance request. Each field is encrypted with Fernet, a symmetric encryption method, using a server key kept outside the repository. Stored keys are not shown again, and connection events are written to an audit log without the secret values. For other exchanges a key with withdrawal permission is rejected. MEXC and WEEX are exempt from that automatic check because their account response reports the permission unreliably, so the user has to leave withdrawal disabled.

Each connection has its own trading state, a lock against double processing, an execution log and a kill switch. The execution engine lives outside this repository and reads this data.

Changing the server encryption key makes all stored credentials unreadable, because key rotation is not implemented.

## What live trading showed

The first real money strategy quoted resting buy and sell orders on thin pairs. Most positions had to be closed without a matching fill. A stop rule that only polled the exchange reacted too late, so real losses were several times larger than the intended threshold. A faster check every five minutes worked but did not remove the delay or the slippage. Paper results did not carry over to live trading.

## Research method

Strategies are registered before they are run, tested on data not used for fitting, compared with costs and random controls, and recorded in an append only kill log. A failed strategy stays failed.

## Research results

Twenty two experiments on hourly BTC and ETH signals (trend, mean reversion, momentum, volume, volatility and time patterns) all failed. A DCA averaging screen failed in all 34 variants. Mean reversion and momentum on EURUSD, gold and two indices failed. A dip entry rule called C13 failed when its backtest was rebuilt.

Funding carry failed because the yield was too small and the short futures leg could be liquidated in a sharp rise. Leveraged token rebalancing failed against random controls. A volatility risk premium pilot limited single trade losses as designed but failed on drawdown and on the random entry control. Weekly time series momentum in that run passed in none of ten variants.

Triangular and cross exchange arbitrage was measured on MEXC, Kraken, Gate and other venues. Fees, thin books, speed or EU access rules removed the edge. The one repeatable MEXC triangle found was too small and too short lived to trade from my server.

## Later research

This work ran outside this repository. It covered order flow, liquidations, options data, lead and lag between Binance and Kraken, and rebound entries after sharp price drops. None reached a confirmed edge.

A later weekly and daily trend following family passed its backtest rules for some variants. Those are being checked in forward paper books only, which means simulated trades on new data. They are not confirmed.

## Where to look

The main test records are research/STATUS.md, research/KILL_LOG.md, KILL_LOG.md and docs/research-pipeline.md.

## Run it locally

    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env
    bash run_dashboard.sh

Fill in your own values in .env before starting. Keep TRADING_MODE set to paper, and never commit .env or any API key.
