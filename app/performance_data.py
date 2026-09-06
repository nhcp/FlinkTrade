"""Shared computation + cache for the public /performance page and its
/api/performance endpoint.

api_performance() used to run this whole pooling/stats computation
synchronously on every request — with ~22k+ round trips pooled across MEXC
and WEEX, that took 7-15+ seconds per hit and got slower as trades
accumulated (see CLAUDE.md-adjacent incident notes: this was part of what
drove the CPU load spike and gunicorn CRITICAL WORKER TIMEOUTs on
2026-09-05). The underlying data only changes once an hour anyway — both
crypto_mm_mexc and crypto_mm_weex's paper_trade.py (which also runs the
adjustment model) are on the ':05 * * * *' hourly cron — so recomputing on
every HTTP request was pure waste.

Fix: compute_performance_data() (the actual work, pulled out of the route
so it can also run standalone) is invoked every 5 minutes by
scripts/build_performance_cache.py (crontab), which atomically writes its
result to CACHE_PATH. api_performance() just reads that file via
get_cached_performance() — sub-millisecond, no per-request recomputation.
5 minutes is a deliberate margin under the hourly data-update cadence, not
a freshness requirement of its own; not tied to 'Last 24 Hours' either,
since that section is built from the same hourly-updated closed_trades.
"""
import json
import os
from datetime import datetime, timedelta, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_PATH = os.path.join(BASE_DIR, 'data', 'performance_cache.json')

# Fixed notional per fill, uniform across every pooled trade on both MEXC
# and WEEX (see app.live_research / app.live_research_weex's own params) —
# the basis for dollar-weighting the pooled headline stat in
# compute_performance_data() below.
NOTIONAL_USDT_PER_FILL = 50


def _days_running(first_iso):
    """Whole days from an ISO UTC timestamp (with or without trailing 'Z')
    to now. Never 0 once there's at least one trade, so the UI never
    divides by zero."""
    if not first_iso:
        return 0
    try:
        first = datetime.fromisoformat(first_iso.replace('Z', '+00:00'))
        now = datetime.now(first.tzinfo) if first.tzinfo else datetime.now()
        return max(1, (now - first).days)
    except Exception:
        return 0


def _max_consecutive_losses(returns):
    worst = cur = 0
    for r in returns:
        if r < 0:
            cur += 1
            worst = max(worst, cur)
        else:
            cur = 0
    return worst


def _within_last_24h(trades):
    """Trades whose closed_time_utc falls in the trailing 24h window from
    now, newest first. Excludes anything with an unparseable/missing
    closed_time_utc rather than guessing it belongs in the window."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    out = []
    for t in trades:
        ct = t.get('closed_time_utc')
        if not ct:
            continue
        try:
            dt = datetime.fromisoformat(ct.replace('Z', '+00:00'))
        except Exception:
            continue
        if dt >= cutoff:
            out.append(t)
    out.sort(key=lambda t: t['closed_time_utc'], reverse=True)
    return out


def _breakdown_totals_pct(trades):
    """Gross/Fee/Slippage/Net % totals for a set of trades, same convention
    as _settled_totals in app.live_research: only trades whose
    net_pct_adjusted has actually settled contribute (a still-pending
    forced close is counted separately as pending_count, never assumed
    zero-cost). Percentage sums — same unit as realized_pnl_pct_adjusted
    used elsewhere on a single pair's page."""
    settled = [t for t in trades if t.get('net_pct_adjusted') is not None]
    pending = sum(1 for t in trades if t.get('net_pct_adjusted') is None)
    if not settled:
        return None
    return {
        'gross_pct':     round(sum(t['gross_pct'] for t in settled), 3),
        'fee_pct':       round(sum(t['fee_pct'] for t in settled), 3),
        'slippage_pct':  round(sum(t.get('slippage_pct') or 0 for t in settled), 3),
        'net_pct':       round(sum(t['net_pct_adjusted'] for t in settled), 3),
        'pending_count': pending,
    }


def _breakdown_totals_usd(trades, notional):
    """Dollar equivalent of _breakdown_totals_pct, at a fixed notional per
    trade — same dollar-weighted methodology as the rest of /performance's
    pooled figures (see the headline-stat comment in
    compute_performance_data)."""
    settled = [t for t in trades if t.get('net_pct_adjusted') is not None]
    pending = sum(1 for t in trades if t.get('net_pct_adjusted') is None)
    if not settled:
        return None
    return {
        'gross_usd':     round(sum(t['gross_pct'] / 100 * notional for t in settled), 2),
        'fee_usd':       round(sum(t['fee_pct'] / 100 * notional for t in settled), 2),
        'slippage_usd':  round(sum((t.get('slippage_pct') or 0) / 100 * notional for t in settled), 2),
        'net_usd':       round(sum(t['net_pct_adjusted'] / 100 * notional for t in settled), 2),
        'pending_count': pending,
    }


def _sharpe_sortino(trade_returns):
    """Per-trade Sharpe/Sortino (mean / stdev of individual trade returns).
    Deliberately NOT annualized: trades fire on signals, not on a fixed
    interval, so scaling by sqrt(252) or similar would imply a precision
    the sample doesn't support. Always paired with n in the response so
    it's read next to its own sample size, not as a standalone figure."""
    n = len(trade_returns)
    if n < 5:
        return {'sharpe': None, 'sortino': None, 'n': n}
    mean = sum(trade_returns) / n
    var  = sum((r - mean) ** 2 for r in trade_returns) / (n - 1)
    std  = var ** 0.5
    sharpe = round(mean / std, 2) if std > 0 else None
    downside = [r for r in trade_returns if r < 0]
    if len(downside) >= 2:
        dstd = (sum(r ** 2 for r in downside) / len(downside)) ** 0.5
        sortino = round(mean / dstd, 2) if dstd > 0 else None
    else:
        sortino = None
    return {'sharpe': sharpe, 'sortino': sortino, 'n': n}


def compute_performance_data():
    """Public paper-trading results for the market-making cohort shown on
    /performance: 8 pairs on MEXC (app.live_research) plus 2 pairs on WEEX
    (app.live_research_weex). Those modules only read their source
    systems' already-computed state files (/home/deploy/research/
    crypto_mm_mexc and .../crypto_mm_weex) — this pools their per-trade
    results into one combined book. Distinct from the DCA bot and Strategy
    Lab elsewhere in this app.

    This is the expensive, from-scratch computation — O(total pooled
    trades). Call it from the cache-builder cron script, not from a
    request handler; api_performance() should read get_cached_performance()
    instead. No Flask dependency, so it also runs standalone from cron."""
    from app.live_research import get_live_research_detail as mexc_detail, PAIRS as MEXC_PAIRS
    from app.live_research_weex import get_live_research_detail as weex_detail, PAIRS as WEEX_PAIRS
    from app.pair_anonymizer import slug_for_key, scrub

    computed_at_utc = datetime.now(timezone.utc).isoformat()

    pair_details, pooled_trades, starts = [], [], []

    for pair in MEXC_PAIRS:
        d = mexc_detail(pair)
        if not d:
            continue
        pair_details.append(d)
        pooled_trades.extend(d['closed_trades'])
        if d.get('start_date_utc'):
            starts.append(d['start_date_utc'])

    for pair in WEEX_PAIRS:
        d = weex_detail(pair)
        if not d:
            continue
        pair_details.append(d)
        pooled_trades.extend(d['closed_trades'])
        if d.get('start_date_utc'):
            starts.append(d['start_date_utc'])

    if not pooled_trades:
        return {
            'total_trades': 0, 'win_rate': 0, 'cumulative_net_pct': 0,
            'avg_trade_pct': 0, 'best_trade_pct': 0, 'worst_trade_pct': 0,
            'max_drawdown_pct': 0, 'sharpe': None, 'sortino': None,
            'risk_sample_n': 0, 'max_consecutive_losses': 0,
            'total_dollar_pnl': 0, 'equity_curve': [],
            'cumulative_net_pct_adjusted': None, 'adjusted_trades_n': 0,
            'avg_trade_pct_adjusted': None, 'best_trade_pct_adjusted': None,
            'worst_trade_pct_adjusted': None, 'max_drawdown_pct_adjusted': None,
            'sharpe_adjusted': None, 'sortino_adjusted': None,
            'risk_sample_n_adjusted': 0, 'max_consecutive_losses_adjusted': None,
            'total_dollar_pnl_adjusted': None, 'equity_curve_adjusted': [],
            'win_rate_curve': [],
            'days_running': 0, 'first_trade_date': None,
            'pairs': [], 'notional_usdt_per_fill': 50,
            'last_24h': {'closed_count': 0, 'open_count': 0, 'breakdown': None,
                         'closed_trades': [], 'open_positions': []},
            'computed_at_utc': computed_at_utc,
        }

    pooled_trades.sort(key=lambda t: t['closed_time_utc'])

    total_trades = len(pooled_trades)

    # Dollar-weighted pooled return — chosen over an equal-weighted average
    # of the 10 pairs' own cumulative % because every trade across both
    # exchanges already shares the same fixed $50 notional (see
    # notional_usdt_per_fill), so dollar-weighting is directly supported by
    # existing data rather than an invented allocation split. The previous
    # version summed every trade's raw net_pct across all 10 independent
    # pairs (e.g. ~294%) — that implicitly treats the pool as one $50 stake
    # reused 518 times with zero cost of capital, not 518 independent $50
    # bets, and is not a real portfolio return. Correct dollar-weighted
    # return = total $ P&L / total $ deployed (each trade puts its own $50
    # at risk), which for a uniform per-trade notional reduces exactly to
    # the mean of each trade's own net_pct — verified by hand against each
    # pair's own (cumulative % / trade count) figure, which lands in the
    # same 0.3-0.8% band as this pooled result, not the old ~294%.
    total_dollar_deployed = total_trades * NOTIONAL_USDT_PER_FILL
    total_dollar_pnl = sum(t['net_pct'] / 100 * NOTIONAL_USDT_PER_FILL for t in pooled_trades)
    cumulative_net_pct = round(total_dollar_pnl / total_dollar_deployed * 100, 3)
    avg_trade_pct   = cumulative_net_pct  # same quantity: dollar-weighted mean == per-trade mean given uniform $50 sizing
    best_trade_pct  = round(max(t['net_pct'] for t in pooled_trades), 4)
    worst_trade_pct = round(min(t['net_pct'] for t in pooled_trades), 4)

    # Pooled equity curve — cumulative DOLLAR P&L in time order, at the
    # same fixed $50/trade notional used above. Dollars (not a re-summed
    # %) because % is only additive across trades that share one common
    # base — true here per-trade, but the curve needs a running total, and
    # a dollar total is unambiguous where a running "cumulative %" isn't
    # (see the headline-stat comment above for why the previous % version
    # was misleading).
    running_dollar = peak_dollar = 0.0
    max_dd_dollar = 0.0
    seen_ts = {}
    for t in pooled_trades:
        running_dollar = round(running_dollar + t['net_pct'] / 100 * NOTIONAL_USDT_PER_FILL, 2)
        peak_dollar = max(peak_dollar, running_dollar)
        max_dd_dollar = max(max_dd_dollar, peak_dollar - running_dollar)
        try:
            ts = int(datetime.fromisoformat(t['closed_time_utc'].replace('Z', '+00:00')).timestamp())
        except Exception:
            continue
        seen_ts[ts] = running_dollar   # keep latest value per timestamp
    equity = [{'time': ts, 'value': v} for ts, v in sorted(seen_ts.items())]
    # Expressed as % of total $ deployed, same denominator as the headline
    # return above, so the two figures are directly comparable.
    max_drawdown_pct = round(max_dd_dollar / total_dollar_deployed * 100, 4)

    trade_returns = [t['net_pct'] / 100 for t in pooled_trades]
    risk = _sharpe_sortino(trade_returns)
    max_consec = _max_consecutive_losses(trade_returns)

    # Real settled equivalents of every stat above — same dollar-weighted
    # methodology, restricted to trades that have actually settled
    # (net_pct itself for a complete round-trip; net_pct minus real
    # depth-modeled slippage for a forced close, once its adjustment cron
    # run has picked it up — see app/live_research.py / app/
    # live_research_weex.py's _load_adjustments/_apply_settlement).
    # /performance renders ONLY these settled figures (raw stays in this
    # response, just unused by the page) — a pair like NODLUSDT can have a
    # positive raw sum but a negative real-slippage-adjusted one, so every
    # figure here is computed from net_pct_adjusted directly rather than
    # derived from (or assumed same-signed as) the raw figures above.
    adjusted_trades = [t for t in pooled_trades if t.get('net_pct_adjusted') is not None]
    if adjusted_trades:
        total_dollar_deployed_adj = len(adjusted_trades) * NOTIONAL_USDT_PER_FILL
        total_dollar_pnl_adj = sum(t['net_pct_adjusted'] / 100 * NOTIONAL_USDT_PER_FILL for t in adjusted_trades)
        cumulative_net_pct_adjusted = round(total_dollar_pnl_adj / total_dollar_deployed_adj * 100, 3)
        avg_trade_pct_adjusted   = cumulative_net_pct_adjusted
        best_trade_pct_adjusted  = round(max(t['net_pct_adjusted'] for t in adjusted_trades), 4)
        worst_trade_pct_adjusted = round(min(t['net_pct_adjusted'] for t in adjusted_trades), 4)

        # Win rate off the same real settled figure — a still-pending
        # forced close (excluded from adjusted_trades) contributes to
        # neither wins nor the denominator, same as app/live_research.py's
        # _win_rate().
        win_rate = round(sum(1 for t in adjusted_trades if t['net_pct_adjusted'] > 0) / len(adjusted_trades) * 100, 1)

        running_dollar_adj = peak_dollar_adj = 0.0
        max_dd_dollar_adj = 0.0
        seen_ts_adj = {}
        # Cumulative win rate over time — same "as of this trade's close"
        # logic as the equity curve below, tracking win rate instead of
        # $P&L. adjusted_trades is already sorted by closed_time_utc
        # (inherited from pooled_trades above), so this is a running
        # count over the same sequence, deduping same-timestamp trades to
        # their latest value exactly like the equity curve does.
        wins_so_far = 0
        seen_ts_wr = {}
        for i, t in enumerate(adjusted_trades):
            running_dollar_adj = round(running_dollar_adj + t['net_pct_adjusted'] / 100 * NOTIONAL_USDT_PER_FILL, 2)
            peak_dollar_adj = max(peak_dollar_adj, running_dollar_adj)
            max_dd_dollar_adj = max(max_dd_dollar_adj, peak_dollar_adj - running_dollar_adj)
            if t['net_pct_adjusted'] > 0:
                wins_so_far += 1
            try:
                ts = int(datetime.fromisoformat(t['closed_time_utc'].replace('Z', '+00:00')).timestamp())
            except Exception:
                continue
            seen_ts_adj[ts] = running_dollar_adj
            seen_ts_wr[ts] = round(wins_so_far / (i + 1) * 100, 1)
        equity_adjusted = [{'time': ts, 'value': v} for ts, v in sorted(seen_ts_adj.items())]
        win_rate_curve = [{'time': ts, 'value': v} for ts, v in sorted(seen_ts_wr.items())]
        max_drawdown_pct_adjusted = round(max_dd_dollar_adj / total_dollar_deployed_adj * 100, 4)
        total_dollar_pnl_adjusted = round(total_dollar_pnl_adj, 2)

        trade_returns_adjusted = [t['net_pct_adjusted'] / 100 for t in adjusted_trades]
        risk_adjusted = _sharpe_sortino(trade_returns_adjusted)
        max_consec_adjusted = _max_consecutive_losses(trade_returns_adjusted)
    else:
        win_rate = 0
        cumulative_net_pct_adjusted = None
        avg_trade_pct_adjusted = None
        best_trade_pct_adjusted = None
        worst_trade_pct_adjusted = None
        equity_adjusted = []
        win_rate_curve = []
        max_drawdown_pct_adjusted = None
        total_dollar_pnl_adjusted = None
        risk_adjusted = {'sharpe': None, 'sortino': None, 'n': 0}
        max_consec_adjusted = None

    first_start = min(starts) if starts else None

    # Last 24 Hours — pooled across all 10 pairs. Built straight from each
    # pair's own closed_trades/open_position (already computed above for
    # pair_details), tagged with pair/exchange so the combined list reads
    # sensibly. Same settled-only convention as the rest of the page for
    # the dollar breakdown (see _breakdown_totals_usd) — a still-pending
    # forced close counts toward closed_count but not the $ totals.
    last_24h_closed = []
    for d in pair_details:
        for t in d['closed_trades']:
            tagged = dict(t)
            tagged['pair'] = d['pair']
            tagged['slug'] = slug_for_key(d['pair'])
            tagged['exchange'] = d['exchange']
            last_24h_closed.append(tagged)
    last_24h_closed = _within_last_24h(last_24h_closed)

    last_24h_open = []
    for d in pair_details:
        if d.get('open_position'):
            op = dict(d['open_position'])
            op['pair'] = d['pair']
            op['slug'] = slug_for_key(d['pair'])
            op['exchange'] = d['exchange']
            last_24h_open.append(op)

    last_24h = {
        'closed_count':   len(last_24h_closed),
        'open_count':     len(last_24h_open),
        'breakdown':      _breakdown_totals_usd(last_24h_closed, NOTIONAL_USDT_PER_FILL),
        'closed_trades':  last_24h_closed,
        'open_positions': last_24h_open,
    }

    pairs_out = [{
        'pair':              d['pair'],
        'slug':              slug_for_key(d['pair']),
        'exchange':          d['exchange'],
        'suspended':         d['suspended'],
        'days_running':      d['days_running'],
        'trades':            d['complete_rts'] + d['forced_closes'],
        'complete_rts':      d['complete_rts'],
        'forced_closes':     d['forced_closes'],
        'win_rate':          d['win_rate'],
        'realized_pnl_pct':  d['realized_pnl_pct'],
        'adjusted':          d.get('adjusted'),
        'adjusted_note':     d.get('adjusted_note'),
        'best_trade_pct':    d.get('best_trade_pct_adjusted'),
        'worst_trade_pct':   d.get('worst_trade_pct_adjusted'),
        'has_open_position': d['open_position'] is not None,
        'risk_note':         d.get('risk_note'),
        'status':            d.get('status'),
        'status_label':      d.get('status_label'),
        'live_since_utc':    d.get('live_since_utc'),
        'paper_since_note':  d.get('paper_since_note'),
    } for d in pair_details]

    return scrub({
        'total_trades':       total_trades,
        'win_rate':           win_rate,
        # Raw figures — kept in the response for potential future reuse, but
        # /performance no longer renders these; it shows the _adjusted
        # fields below exclusively (see comment above adjusted_trades).
        'cumulative_net_pct': cumulative_net_pct,
        'avg_trade_pct':      avg_trade_pct,
        'best_trade_pct':     best_trade_pct,
        'worst_trade_pct':    worst_trade_pct,
        'max_drawdown_pct':   max_drawdown_pct,
        'sharpe':             risk['sharpe'],
        'sortino':            risk['sortino'],
        'risk_sample_n':      risk['n'],
        'max_consecutive_losses': max_consec,
        'total_dollar_pnl':   round(total_dollar_pnl, 2),
        'equity_curve':       equity,
        # Adjusted figures — what /performance actually displays.
        'cumulative_net_pct_adjusted': cumulative_net_pct_adjusted,
        'adjusted_trades_n':  len(adjusted_trades),
        'avg_trade_pct_adjusted':      avg_trade_pct_adjusted,
        'best_trade_pct_adjusted':     best_trade_pct_adjusted,
        'worst_trade_pct_adjusted':    worst_trade_pct_adjusted,
        'max_drawdown_pct_adjusted':   max_drawdown_pct_adjusted,
        'sharpe_adjusted':             risk_adjusted['sharpe'],
        'sortino_adjusted':            risk_adjusted['sortino'],
        'risk_sample_n_adjusted':      risk_adjusted['n'],
        'max_consecutive_losses_adjusted': max_consec_adjusted,
        'total_dollar_pnl_adjusted':   total_dollar_pnl_adjusted,
        'equity_curve_adjusted':       equity_adjusted,
        'win_rate_curve':              win_rate_curve,
        'days_running':       _days_running(first_start),
        'first_trade_date':   first_start[:10] if first_start else None,
        'pairs':              pairs_out,
        'notional_usdt_per_fill': NOTIONAL_USDT_PER_FILL,
        'last_24h':           last_24h,
        'computed_at_utc':    computed_at_utc,
    })


def write_performance_cache():
    """Compute fresh and atomically replace CACHE_PATH — called every 5 min
    by scripts/build_performance_cache.py via cron. Atomic (write to a temp
    file, then os.replace) so a concurrent reader in api_performance never
    sees a partially-written file."""
    data = compute_performance_data()
    tmp_path = CACHE_PATH + '.tmp'
    os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
    with open(tmp_path, 'w') as f:
        json.dump(data, f)
    os.replace(tmp_path, CACHE_PATH)
    return data


def get_cached_performance():
    """What api_performance() actually serves — read the cache written by
    the cron job. Falls back to a live (slow) computation only if the cache
    doesn't exist yet or is unreadable (e.g. first deploy before the cron
    has run once, or a corrupt/partial file), so the endpoint never errors
    out for lack of a cache."""
    try:
        with open(CACHE_PATH) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return compute_performance_data()
