"""
Live Research — read-only display of MINA/SFP/XYO paper trading stats.

These pairs trade in a completely separate system at
/home/deploy/research/crypto_mm_mexc (MEXC spot, market-making/spread
capture, own independent codebase). This module only reads that system's
already-computed output files — it does not import, execute, or otherwise
touch any of its trading logic, and it never calls the MEXC API.
"""

import csv
import json
import os
import re
from datetime import datetime, timezone

RESEARCH_DATA_DIR = '/home/deploy/research/crypto_mm_mexc/data'
STATE_FILE       = os.path.join(RESEARCH_DATA_DIR, 'paper_trade_state.json')
EVENTS_FILE      = os.path.join(RESEARCH_DATA_DIR, 'paper_trade_events.csv')
ADJUSTMENTS_FILE = os.path.join(RESEARCH_DATA_DIR, 'paper_trade_adjustments.csv')

PAIRS = ['MINAUSDT', 'SFPUSDT', 'XYOUSDT', 'GOATUSDT', 'XPRUSDT', 'PIPPINUSDT', 'SUSDT', 'NILUSDT']

# Per-pair risk flags for the base live-research pairs (distinct from
# COHORT_NOTES below, which flags spread-width cohort instances only).
# NILUSDT reversed an external KILL verdict on this repo's own
# reconciliation (see crypto_mm_mexc/GATE.md "Results — NILUSDT (verdict
# reversal)", 2026-08-23) and carries the three loudest watch items of any
# pair registered there to date — surfaced here rather than silently passed.
RISK_NOTES = {
    'NILUSDT': ('Thinnest-ever G4 margin (-0.1394%, clears threshold by only '
                '0.0106pp) + worst forced-close severity in the pool '
                '(-4.2899% mean net/forced-close, ~4x the next-worst pair) — '
                'masked in G3 only because forced-close rate is low (2.5%, '
                '14 of 567 fills). Watch rate drift first.'),
}

# ── Paper-to-real status framework ──────────────────────────────────────────
# A display/data-model preview of the future transition path — NOT real
# trading, real order placement, or anything risk-bearing. Every pair here
# is 'paper_validation' today (nothing has moved beyond that stage yet);
# the dict below is the single place that changes when one does, so a
# future transition is a one-line edit here, not a template rewrite.
# Cohort/matrix forward-test instances (see get_cohort_stats /
# get_hold_spread_matrix_stats) always inherit their base pair's status —
# they're diagnostics on that pair, never independently staged.
STATUS_LABELS = {
    'paper_validation': 'Paper validation',
    'stress_testing':   'Under stress-testing',
    'staged_live':       'Staged live',
    'full_live':         'Full live',
}

# Real-money transition status per base pair. A symbol absent here is
# implicitly 'paper_validation' — that's every pair today.
PAIR_STATUS = {
    # 'MINAUSDT': 'staged_live',   # example of a future entry
}

# Real-money go-live date per base pair (UTC ISO date string). Absent/None
# for every pair today — only ever set alongside a non-'paper_validation'
# PAIR_STATUS entry for that same symbol.
PAIR_LIVE_SINCE = {
    # 'MINAUSDT': '2026-09-15',
}


def _status_for(symbol: str) -> tuple[str, str | None]:
    return PAIR_STATUS.get(symbol, 'paper_validation'), PAIR_LIVE_SINCE.get(symbol)


def _paper_since_note(start_date_utc: str | None, live_since_utc: str | None) -> str | None:
    """Human one-liner for the 'live since' marker. Every pair is still
    'paper_validation' with live_since_utc=None today, so this always
    reads as a plain paper-trading start date — the 'Live since ... days
    of paper validation preceding' form only appears once a real
    live_since_utc is set in PAIR_LIVE_SINCE above."""
    if live_since_utc:
        days_paper = None
        if start_date_utc:
            try:
                start = datetime.fromisoformat(start_date_utc.replace('Z', '+00:00'))
                live = datetime.fromisoformat(live_since_utc.replace('Z', '+00:00'))
                days_paper = max((live - start).days, 0)
            except ValueError:
                days_paper = None
        suffix = f' · {days_paper} days of paper validation preceding' if days_paper is not None else ''
        return f'Live since {live_since_utc[:10]}{suffix}'
    if start_date_utc:
        return f'Paper trading since {start_date_utc[:10]}'
    return None


# ── Toxic-flow stress test (one-time diagnostic, no cron — see KILL_LOG.md
# 2026-08-25T19:51:55Z entry, commit 359defa) ───────────────────────────────
# Synthetic 2σ/3σ/5σ permanent price-level shock injected into each pair's
# own historical bar series, then checked for fill-adjusted-P&L-positive.
# That run covered the original 7 live pairs only — NILUSDT onboarded
# 2026-08-23, after the run, and has no separate toxic-flow diagnostic of
# its own since. Deliberately absent from this dict rather than backfilled
# with an assumed result; get_live_research_stats() flags it as
# unavailable instead of silently omitting it.
TOXIC_FLOW_SOURCE = 'KILL_LOG.md 2026-08-25T19:51:55Z (commit 359defa)'
TOXIC_FLOW_RESULTS = {
    'MINAUSDT':   {'2sigma': 'PASS', '3sigma': 'PASS', '5sigma': 'PASS'},
    'SFPUSDT':    {'2sigma': 'PASS', '3sigma': 'PASS', '5sigma': 'PASS'},
    'XYOUSDT':    {'2sigma': 'PASS', '3sigma': 'PASS', '5sigma': 'PASS'},
    'GOATUSDT':   {'2sigma': 'PASS', '3sigma': 'PASS', '5sigma': 'PASS'},
    'XPRUSDT':    {'2sigma': 'PASS', '3sigma': 'PASS', '5sigma': 'PASS'},
    'PIPPINUSDT': {'2sigma': 'PASS', '3sigma': 'PASS', '5sigma': 'PASS'},
    'SUSDT':      {'2sigma': 'PASS', '3sigma': 'PASS', '5sigma': 'PASS'},
}

# ── Weekly negative-control re-run (Sunday 09:00 UTC cron — see
# negative_control_check.py) ────────────────────────────────────────────────
NEGATIVE_CONTROL_FILE = os.path.join(
    os.path.dirname(RESEARCH_DATA_DIR), 'docs', 'NEGATIVE_CONTROL_WEEKLY.md'
)
_NC_RUN_HEADER_RE = re.compile(r'^## (\S+) — weekly negative-control re-run', re.MULTILINE)
_NC_PAIR_RE = re.compile(r'\*\*([A-Z0-9]+USDT)\*\*:.*?-> \*\*(PASS|FAIL)')

CLOSE_REASON_LABELS = {
    'COMPLETE_RT':       'Round-trip complete (both legs filled)',
    'FORCED_CLOSE_BID':  'Forced close (max hold reached)',
    'FORCED_CLOSE_ASK':  'Forced close (max hold reached)',
}

# Note shown wherever a trade or pair/instance has no real settled P&L yet
# (a forced close closed since the last adjustment_model.py cron run — see
# _apply_settlement below). Never a blanket "unavailable".
SETTLEMENT_PENDING_NOTE = "P&L not yet finalized for this pair — pending the next hourly update."

# ── Spread-width forward-test cohort ────────────────────────────────────────
# 42 instances (7 pairs x 6 widths) added 2026-08-22 to forward-test S8's
# spread-width sensitivity out-of-sample — see the source system's own
# docs/SPREAD_WIDTH_COHORT_2026-08-22.md for the full design and rationale
# (two single-window backtest sweeps disagreed on direction; this cohort
# exists to get real forward data instead of re-slicing the same window).
# Keyed "SYMBOL-WIDTH" (e.g. "MINAUSDT-0.5") in the same state["pairs"] dict
# as PAIRS above, never overlapping with those bare-symbol keys. The naming
# convention is duplicated here rather than imported across repos — same
# read-only, no-cross-import design as the rest of this module.
COHORT_BASE_PAIRS = ['MINAUSDT', 'SFPUSDT', 'XYOUSDT', 'GOATUSDT', 'XPRUSDT', 'PIPPINUSDT', 'SUSDT']
COHORT_FRESH_CONTROL_WIDTH = 1.0   # same width as the live pairs, but a brand-new clock
COHORT_WIDTHS = [0.5, 0.6, 0.7, 0.8, 0.9, COHORT_FRESH_CONTROL_WIDTH]
COHORT_RECHECK_WINDOW = ('2026-09-15', '2026-09-21')
COHORT_NOTES = {
    'PIPPINUSDT': ('Known risk: forced-close severity worsens at narrower '
                    'spreads (backtest finding)'),
}


def _cohort_instance_id(symbol: str, width: float) -> str:
    suffix = f'{width:.1f}-FRESH' if width == COHORT_FRESH_CONTROL_WIDTH else f'{width:.1f}'
    return f'{symbol}-{suffix}'


# ── NILUSDT-only spread-width cohort ────────────────────────────────────────
# 6 instances (1 pair x 6 widths) added 2026-08-23. NIL joined live paper
# trade the day after the original 42-instance cohort launched, so it was
# never part of COHORT_BASE_PAIRS above — this is a separate, NIL-only
# cohort using the same COHORT_WIDTHS / cohort_instance_id() convention. Same
# key format ("NILUSDT-WIDTH"), so it's read with the same get_cohort_stats()
# below, just scoped to this one pair. See the source system's own
# docs/NILUSDT_SPREAD_WIDTH_COHORT_2026-08-23.md.
NIL_COHORT_BASE_PAIRS = ['NILUSDT']
NIL_COHORT_RECHECK_WINDOW = ('2026-09-15', '2026-09-22')

# ── NILUSDT-only hold-window x spread-width matrix ──────────────────────────
# 10 instances (1 pair x 5 hold windows x 2 widths) added 2026-08-23, same
# reasoning as the cohort above — NIL was not part of HOLD_SPREAD_BASE_PAIRS.
# See docs/NILUSDT_HOLD_SPREAD_MATRIX_2026-08-23.md.
NIL_HOLD_SPREAD_BASE_PAIRS = ['NILUSDT']
NIL_HOLD_SPREAD_RECHECK_WINDOW = ('2026-09-12', '2026-09-22')


# ── Hold-window x spread-width forward-test matrix ──────────────────────────
# 70 instances (7 pairs x 5 hold windows x 2 widths) added 2026-08-23 to
# forward-test S8's max-hold-window sensitivity crossed with the two most
# relevant spread widths — see the source system's own
# docs/HOLD_SPREAD_MATRIX_2026-08-23.md for the full design and rationale.
# Keyed "SYMBOL-WIDTH-Nh" (e.g. "MINAUSDT-0.9-1h", lowercase h) in the same
# state["pairs"] dict as PAIRS and the spread-width cohort above, never
# overlapping with either of those key formats. All 70 share the same start
# date (2026-08-23), unlike the spread-width cohort's single fresh control.
HOLD_SPREAD_BASE_PAIRS = ['MINAUSDT', 'SFPUSDT', 'XYOUSDT', 'GOATUSDT', 'XPRUSDT', 'PIPPINUSDT', 'SUSDT']
HOLD_SPREAD_WIDTHS = [1.0, 0.9]
HOLD_SPREAD_HOLD_HOURS = [1, 2, 3, 4, 6]
HOLD_SPREAD_RECHECK_WINDOW = ('2026-09-12', '2026-09-22')


def _hold_spread_instance_id(symbol: str, width: float, hold_h: int) -> str:
    return f'{symbol}-{width:.1f}-{hold_h}h'


_MATRIX_KEY_RE = re.compile(r'^([A-Z0-9]+USDT)-(\d\.\d)-(\d+)h$')
_COHORT_KEY_RE = re.compile(r'^([A-Z0-9]+USDT)-(\d\.\d)(?:-FRESH)?$')


def _instance_params(key: str, global_params: dict) -> dict:
    """Per-instance param overrides derived from the key's own shape.

    The source system only stores one global params dict (spread/hold for
    the 7 live pairs); cohort and matrix instances vary spread width and/or
    hold window per instance without persisting that override in the state
    file, so it's recovered here from the instance id itself.
    """
    params = dict(global_params)
    m = _MATRIX_KEY_RE.match(key)
    if m:
        params['spread_pct'] = float(m.group(2))
        params['max_hold_bars'] = int(m.group(3))
        return params
    m = _COHORT_KEY_RE.match(key)
    if m:
        params['spread_pct'] = float(m.group(2))
        return params
    return params


def _instance_kind(key: str) -> str:
    if _MATRIX_KEY_RE.match(key):
        return 'hold_spread_matrix'
    if _COHORT_KEY_RE.match(key) and key not in PAIRS:
        return 'cohort'
    return 'live'


def _base_symbol(key: str) -> str:
    """The bare pair symbol behind any instance key — a live pair key is
    already bare, a cohort/matrix key ("MINAUSDT-0.9" / "MINAUSDT-0.9-1h")
    carries it as the first capture group. Used to look up toxic-flow and
    negative-control results, which are diagnostics run per-pair against
    that pair's own historical bar series, not per-instance."""
    m = _MATRIX_KEY_RE.match(key)
    if m:
        return m.group(1)
    m = _COHORT_KEY_RE.match(key)
    if m:
        return m.group(1)
    return key


def _load_state() -> dict | None:
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return None


def _load_events() -> list[dict]:
    try:
        with open(EVENTS_FILE) as f:
            return list(csv.DictReader(f))
    except OSError:
        return []


def _elapsed_days(start_utc: str | None) -> float:
    if not start_utc:
        return 0.0
    start = datetime.fromisoformat(start_utc.replace('Z', '+00:00'))
    return (datetime.now(timezone.utc) - start).total_seconds() / 86400


def _closed_events_for_pair(pair: str, events: list[dict]) -> list[dict]:
    """COMPLETE_RT + FORCED_CLOSE_BID/ASK rows for a pair, sorted oldest first."""
    rows = [
        e for e in events
        if e['pair'] == pair and (
            e['event_type'] == 'COMPLETE_RT' or e['event_type'].startswith('FORCED_CLOSE')
        )
    ]
    rows.sort(key=lambda e: int(e['bar_open_ms']))
    return rows


def _parse_trade(e: dict, taker_fee_pct: float) -> dict | None:
    try:
        net_pct = float(e['net_pct'])
        hold_bars = int(e['hold_bars'])
    except (KeyError, ValueError):
        return None

    side = e['side']
    is_forced = e['event_type'].startswith('FORCED_CLOSE')
    direction = {
        'bid':  'Bid filled → forced exit',
        'ask':  'Ask filled → forced exit',
        'both': 'Round trip (bid+ask filled)',
    }.get(side, side)
    closed_dt = datetime.fromisoformat(e['bar_open_utc'].replace('Z', '+00:00'))
    entry_dt = closed_dt.timestamp() - hold_bars * 3600
    entry_dt = datetime.fromtimestamp(entry_dt, tz=timezone.utc)

    # Fee is a known fixed constant per event type — 0% on complete-RT legs
    # (both maker), taker_fee_pct once on a forced close's exit leg — so it's
    # fully recoverable from data already logged, not a new assumption.
    fee_pct = round(taker_fee_pct, 5) if is_forced else 0.0
    gross_pct = round(net_pct + fee_pct, 5)

    return {
        'event_id':       e.get('event_id'),
        'is_forced':      is_forced,
        'direction':      direction,
        'entry_price':    float(e['fill_price']),
        'exit_price':     float(e['exit_price']) if e.get('exit_price') else None,
        'net_pct':        net_pct,
        'fee_pct':        fee_pct,
        'gross_pct':      gross_pct,
        'duration_hours': hold_bars,
        'reason':         CLOSE_REASON_LABELS.get(e['event_type'], e['event_type']),
        'entry_time_utc': entry_dt.isoformat().replace('+00:00', 'Z'),
        'closed_time_utc': e['bar_open_utc'],
        # Filled in by _apply_settlement: the single real settled P&L number
        # (net_pct itself for a complete round-trip — both legs actually
        # filled as resting maker orders, zero real slippage; net_pct minus
        # a real depth-modeled slippage cost for a forced close) and the
        # real slippage behind it. None/pending until then.
        'net_pct_adjusted': None,
        'slippage_pct':     None,
    }


def _win_rate(trades: list[dict]) -> float | None:
    """Win rate off each trade's real settled Net P&L % (net_pct_adjusted —
    see _apply_settlement), not raw net_pct: a forced close's real
    depth-modeled slippage can flip a trade from win to loss (or vice
    versa) versus its raw result, and this stat should reflect the same
    single settled number the rest of the page shows. Callers must run
    _apply_settlement on trades first. A still-pending forced close
    (net_pct_adjusted is None) is excluded from both numerator and
    denominator — its outcome isn't known yet, not assumed either way."""
    settled = [t for t in trades if t['net_pct_adjusted'] is not None]
    if not settled:
        return None
    wins = sum(1 for t in settled if t['net_pct_adjusted'] > 0)
    return round(wins / len(settled) * 100, 1)


def _load_latest_negative_control() -> dict:
    """Parse the most recent run block from docs/NEGATIVE_CONTROL_WEEKLY.md
    (append-only, one '## <timestamp> — weekly negative-control re-run'
    block per cron run). Returns {'as_of_utc': <run timestamp or None>,
    'results': {pair: 'PASS'/'FAIL'}} — empty results if the file is
    missing/unparseable so a pair's chip just doesn't render rather than
    showing a stale guess."""
    try:
        with open(NEGATIVE_CONTROL_FILE) as f:
            text = f.read()
    except OSError:
        return {'as_of_utc': None, 'results': {}}

    headers = list(_NC_RUN_HEADER_RE.finditer(text))
    if not headers:
        return {'as_of_utc': None, 'results': {}}
    last = headers[-1]
    next_header = _NC_RUN_HEADER_RE.search(text, last.end())
    block = text[last.end():next_header.start() if next_header else len(text)]
    results = {m.group(1): m.group(2) for m in _NC_PAIR_RE.finditer(block)}
    return {'as_of_utc': last.group(1), 'results': results}


def _settled_totals(trades: list[dict]) -> dict | None:
    """Pooled real settled P&L across a set of trades — the sum of each
    trade's own net_pct_adjusted (see _apply_settlement), which already
    equals net_pct for every complete round-trip and only differs for a
    forced close with a real depth-modeled slippage cost applied. None if
    nothing here has settled yet (empty trades, or every forced close still
    pending its first adjustment-model cron run)."""
    vals = [t['net_pct_adjusted'] for t in trades if t['net_pct_adjusted'] is not None]
    if not vals:
        return None
    return {
        'realized_pnl_pct_adjusted': round(sum(vals), 3),
        'pending_count': sum(1 for t in trades if t['net_pct_adjusted'] is None),
    }


def _load_adjustments() -> dict[str, dict]:
    """Latest per-trade adjustment row per event_id from
    paper_trade_adjustments.csv (crypto_mm_mexc's adjustment_model.py cron
    output — see KILL_LOG.md 2026-08-25T20:05:12Z entry). The file is
    append-only: the initial backfill run seeded every historical closed
    trade (is_retroactive_seed=True), and each subsequent hourly cron run
    appends one new row per trade closed since. The same event_id can
    therefore appear multiple times with different run_utc — this keeps
    only the most recent row per event_id. Newly-closed trades can lag
    behind by up to one cron cycle before a row exists at all; callers
    should treat a missing event_id as "not yet computed", not zero."""
    try:
        with open(ADJUSTMENTS_FILE) as f:
            rows = list(csv.DictReader(f))
    except OSError:
        return {}
    latest: dict[str, dict] = {}
    for row in rows:
        eid = row.get('event_id')
        if not eid:
            continue
        prev = latest.get(eid)
        if prev is None or row['run_utc'] > prev['run_utc']:
            latest[eid] = row
    return latest


def _apply_settlement(trades: list[dict], adjustments: dict[str, dict]) -> None:
    """Fills in each trade's real settled P&L (net_pct_adjusted) and the
    real cost behind it (slippage_pct). A complete round-trip needs no
    lookup at all — both legs actually filled as resting maker orders, so
    it already settled at exactly its own net_pct, zero real slippage.
    Only a forced close (a real taker exit) carries a real cost, read from
    paper_trade_adjustments.csv's 'slippage' rows (adj_net_pct there is
    net_pct after that depth-modeled slippage). That file's separate
    'fill_probability' rows — applied to COMPLETE_RT only — estimate a
    forward-looking fill likelihood for cohort-level EV, not a cost the
    trade actually paid, so they're deliberately not read here; a trade
    that's already in closed_trades did complete.

    slippage_pct is always derived as net_pct - net_pct_adjusted rather
    than read from the CSV's own slippage_pct_applied column, so
    Gross % - Fee % - Slippage % = Net P&L % reconciles exactly on every
    row regardless of any second-order effects (e.g. fee-on-slipped-price)
    folded into the source system's own adjustment.

    A forced close with no 'slippage' row yet (closed since the last
    hourly cron run) stays None/pending — never defaulted to raw net_pct
    or zero cost."""
    for t in trades:
        if not t['is_forced']:
            t['net_pct_adjusted'] = t['net_pct']
            t['slippage_pct'] = None
            continue
        row = adjustments.get(t['event_id'])
        if row is None or row.get('adjustment_type') != 'slippage':
            continue
        try:
            adj = round(float(row['adj_net_pct']), 5)
        except (KeyError, ValueError):
            continue
        t['net_pct_adjusted'] = adj
        t['slippage_pct'] = round(t['net_pct'] - adj, 5)


def _toxic_flow_entry(pair: str) -> dict:
    result = TOXIC_FLOW_RESULTS.get(pair)
    if result is None:
        return {
            'available': False,
            'note': (f'No toxic-flow diagnostic recorded for {pair} — the '
                      f'{TOXIC_FLOW_SOURCE} run covered the original 7 pairs only.'),
        }
    return {'available': True, 'source': TOXIC_FLOW_SOURCE, **result}


def get_live_research_stats() -> list[dict]:
    state = _load_state()
    if state is None:
        return []
    events = _load_events()

    taker_fee_pct = state.get('params', {}).get('taker_fee_pct', 0.05)
    neg_control = _load_latest_negative_control()
    adjustments = _load_adjustments()

    result = []
    for pair in PAIRS:
        ps = state.get('pairs', {}).get(pair)
        if ps is None:
            continue
        totals = ps.get('totals', {})
        trades = [t for e in _closed_events_for_pair(pair, events) if (t := _parse_trade(e, taker_fee_pct))]
        _apply_settlement(trades, adjustments)
        settled = _settled_totals(trades)
        nc_status = neg_control['results'].get(pair)
        status, live_since_utc = _status_for(pair)
        result.append({
            'pair':            pair,
            'suspended':       bool(ps.get('suspended')),
            'days_running':    round(_elapsed_days(ps.get('start_date_utc')), 1),
            'fills':           totals.get('fills', 0),
            'complete_rts':    totals.get('complete_rts', 0),
            'forced_closes':   totals.get('forced_closes', 0),
            'win_rate':        _win_rate(trades),
            'realized_pnl_pct': round(totals.get('realized_pnl_pct_sum', 0.0), 3),
            'has_open_position': bool(ps.get('pending_bid') or ps.get('pending_ask')),
            'risk_note':       RISK_NOTES.get(pair),
            'adjusted':        settled,
            'adjusted_note':   None if settled else SETTLEMENT_PENDING_NOTE,
            'status':          status,
            'status_label':    STATUS_LABELS[status],
            'live_since_utc':  live_since_utc,
            'paper_since_note': _paper_since_note(ps.get('start_date_utc'), live_since_utc),
            'toxic_flow':      _toxic_flow_entry(pair),
            'negative_control': (
                {'status': nc_status, 'as_of_utc': neg_control['as_of_utc']}
                if nc_status else None
            ),
        })
    return result


def get_cohort_stats(base_pairs: list[str] | None = None) -> list[dict]:
    """Flat list of spread-width cohort instances — same shape as
    get_live_research_stats(), plus symbol/width fields so the frontend can
    group by width. Independent of PAIRS above; reads the same state file
    but a disjoint set of keys.

    base_pairs defaults to the original 42-instance cohort's 7 pairs
    (COHORT_BASE_PAIRS); pass NIL_COHORT_BASE_PAIRS for NIL's own separate
    6-instance cohort. Same key convention, same state file, disjoint pair
    sets — never mixed in one call."""
    if base_pairs is None:
        base_pairs = COHORT_BASE_PAIRS
    state = _load_state()
    if state is None:
        return []
    events = _load_events()
    taker_fee_pct = state.get('params', {}).get('taker_fee_pct', 0.05)
    adjustments = _load_adjustments()

    result = []
    for symbol in base_pairs:
        for width in COHORT_WIDTHS:
            iid = _cohort_instance_id(symbol, width)
            ps = state.get('pairs', {}).get(iid)
            if ps is None:
                continue
            totals = ps.get('totals', {})
            trades = [t for e in _closed_events_for_pair(iid, events) if (t := _parse_trade(e, taker_fee_pct))]
            _apply_settlement(trades, adjustments)
            settled = _settled_totals(trades)
            status, live_since_utc = _status_for(symbol)
            result.append({
                'instance_id':       iid,
                'symbol':            symbol,
                'width':             width,
                'is_fresh_control':  width == COHORT_FRESH_CONTROL_WIDTH,
                'suspended':         bool(ps.get('suspended')),
                'days_running':      round(_elapsed_days(ps.get('start_date_utc')), 1),
                'fills':             totals.get('fills', 0),
                'complete_rts':      totals.get('complete_rts', 0),
                'forced_closes':     totals.get('forced_closes', 0),
                'win_rate':          _win_rate(trades),
                'realized_pnl_pct':  round(totals.get('realized_pnl_pct_sum', 0.0), 3),
                'has_open_position': bool(ps.get('pending_bid') or ps.get('pending_ask')),
                'risk_note':         COHORT_NOTES.get(symbol),
                'adjusted':          settled,
                'adjusted_note':     None if settled else SETTLEMENT_PENDING_NOTE,
                'status':            status,
                'status_label':      STATUS_LABELS[status],
                'live_since_utc':    live_since_utc,
                'paper_since_note':  _paper_since_note(ps.get('start_date_utc'), live_since_utc),
            })
    return result


def get_hold_spread_matrix_stats(base_pairs: list[str] | None = None) -> list[dict]:
    """Flat list of hold-window x spread-width matrix instances — same
    shape as get_cohort_stats(), plus hold_hours so the frontend can group
    by hold window then width. Independent of PAIRS and the spread-width
    cohort above; reads the same state file but a disjoint set of keys
    (SYMBOL-WIDTH-Nh, lowercase h).

    base_pairs defaults to the original 70-instance matrix's 7 pairs
    (HOLD_SPREAD_BASE_PAIRS); pass NIL_HOLD_SPREAD_BASE_PAIRS for NIL's own
    separate 10-instance matrix."""
    if base_pairs is None:
        base_pairs = HOLD_SPREAD_BASE_PAIRS
    state = _load_state()
    if state is None:
        return []
    events = _load_events()
    taker_fee_pct = state.get('params', {}).get('taker_fee_pct', 0.05)
    adjustments = _load_adjustments()

    result = []
    for symbol in base_pairs:
        for hold_h in HOLD_SPREAD_HOLD_HOURS:
            for width in HOLD_SPREAD_WIDTHS:
                iid = _hold_spread_instance_id(symbol, width, hold_h)
                ps = state.get('pairs', {}).get(iid)
                if ps is None:
                    continue
                totals = ps.get('totals', {})
                trades = [t for e in _closed_events_for_pair(iid, events) if (t := _parse_trade(e, taker_fee_pct))]
                _apply_settlement(trades, adjustments)
                settled = _settled_totals(trades)
                status, live_since_utc = _status_for(symbol)
                result.append({
                    'instance_id':       iid,
                    'symbol':            symbol,
                    'width':             width,
                    'hold_hours':        hold_h,
                    'suspended':         bool(ps.get('suspended')),
                    'days_running':      round(_elapsed_days(ps.get('start_date_utc')), 1),
                    'fills':             totals.get('fills', 0),
                    'complete_rts':      totals.get('complete_rts', 0),
                    'forced_closes':     totals.get('forced_closes', 0),
                    'win_rate':          _win_rate(trades),
                    'realized_pnl_pct':  round(totals.get('realized_pnl_pct_sum', 0.0), 3),
                    'has_open_position': bool(ps.get('pending_bid') or ps.get('pending_ask')),
                    'adjusted':          settled,
                    'adjusted_note':     None if settled else SETTLEMENT_PENDING_NOTE,
                    'status':            status,
                    'status_label':      STATUS_LABELS[status],
                    'live_since_utc':    live_since_utc,
                    'paper_since_note':  _paper_since_note(ps.get('start_date_utc'), live_since_utc),
                })
    return result


def get_nil_cohort_stats() -> list[dict]:
    """NIL's own 6-instance spread-width cohort — same shape as
    get_cohort_stats(), scoped to NILUSDT only. See
    NIL_COHORT_BASE_PAIRS docstring above."""
    return get_cohort_stats(base_pairs=NIL_COHORT_BASE_PAIRS)


def get_nil_hold_spread_matrix_stats() -> list[dict]:
    """NIL's own 10-instance hold/spread matrix — same shape as
    get_hold_spread_matrix_stats(), scoped to NILUSDT only. See
    NIL_HOLD_SPREAD_BASE_PAIRS docstring above."""
    return get_hold_spread_matrix_stats(base_pairs=NIL_HOLD_SPREAD_BASE_PAIRS)


def _open_position(ps: dict) -> dict | None:
    side, pos = ('bid', ps.get('pending_bid')) if ps.get('pending_bid') else \
                ('ask', ps.get('pending_ask')) if ps.get('pending_ask') else (None, None)
    if pos is None:
        return None

    entry_price = pos['fill_price']
    entry_dt = datetime.fromtimestamp(pos['bar_open_ms'] / 1000, tz=timezone.utc)
    last_bar_price = ps.get('last_processed_bar_close')
    last_bar_dt = ps.get('last_processed_bar_open_ms')
    last_bar_utc = (
        datetime.fromtimestamp(last_bar_dt / 1000, tz=timezone.utc).isoformat().replace('+00:00', 'Z')
        if last_bar_dt else None
    )

    unrealized_pct = None
    if last_bar_price:
        if side == 'bid':
            unrealized_pct = round((last_bar_price - entry_price) / entry_price * 100, 4)
        else:
            unrealized_pct = round((entry_price - last_bar_price) / entry_price * 100, 4)

    hours_open = round((datetime.now(timezone.utc) - entry_dt).total_seconds() / 3600, 1)

    return {
        'direction':        'Bid filled — awaiting ask' if side == 'bid' else 'Ask filled — awaiting bid',
        'entry_price':      entry_price,
        'entry_time_utc':   entry_dt.isoformat().replace('+00:00', 'Z'),
        'hours_open':       hours_open,
        'last_bar_price':   last_bar_price,
        'last_bar_time_utc': last_bar_utc,
        'unrealized_pct':   unrealized_pct,
    }


def get_live_research_detail(key: str) -> dict | None:
    """Detail lookup for any instance key: a bare live pair ("MINAUSDT"), a
    spread-width cohort instance ("MINAUSDT-0.9" / "MINAUSDT-1.0-FRESH"), or
    a hold/spread matrix instance ("MINAUSDT-0.9-1h"). Case-insensitive on
    the symbol portion (matrix keys' "-Nh" suffix is lowercase by
    convention, so an exact match is tried first, then an upper-cased
    fallback for bare-symbol keys typed in mixed case)."""
    key = key.strip()

    state = _load_state()
    if state is None:
        return None
    pairs_state = state.get('pairs', {})

    ps = pairs_state.get(key)
    if ps is None:
        ps = pairs_state.get(key.upper())
        if ps is not None:
            key = key.upper()
    if ps is None:
        return None
    pair = key

    params = _instance_params(pair, state.get('params', {}))
    taker_fee_pct = params.get('taker_fee_pct', 0.05)

    events = _load_events()
    closed_events = _closed_events_for_pair(pair, events)
    trades = [t for e in closed_events if (t := _parse_trade(e, taker_fee_pct))]
    totals = ps.get('totals', {})

    base_symbol = _base_symbol(pair)
    neg_control = _load_latest_negative_control()
    nc_status = neg_control['results'].get(base_symbol)

    _apply_settlement(trades, _load_adjustments())
    adjustment_pending_count = sum(1 for t in trades if t['net_pct_adjusted'] is None)

    equity = [{'x': 'Start', 'y': 0.0}]
    equity_adjusted = [{'x': 'Start', 'y': 0.0}]
    # Cumulative win rate over time — same "as of this trade's close"
    # logic as equity_adjusted above, tracking win rate instead of P&L. A
    # win is net_pct_adjusted > 0, the same real settled figure _win_rate()
    # uses; a still-pending forced close contributes no point (its outcome
    # isn't known yet — see _win_rate docstring), so this can be shorter
    # than equity_adjusted, and its last point always matches win_rate.
    win_rate_curve = []
    running = 0.0
    running_adj = 0.0
    wins_so_far = 0
    settled_so_far = 0
    for t in trades:
        running = round(running + t['net_pct'], 4)
        equity.append({'x': t['closed_time_utc'][:16].replace('T', ' '), 'y': running})
        # Carry the last known adjusted cumulative value forward rather than
        # falling back to the raw net_pct — a trade with no adjustment row
        # yet (see _load_adjustments) means "not yet computed", not "zero
        # adjustment", so blending in a raw number here would misrepresent
        # it as an adjusted one.
        if t['net_pct_adjusted'] is not None:
            running_adj = round(running_adj + t['net_pct_adjusted'], 4)
            settled_so_far += 1
            if t['net_pct_adjusted'] > 0:
                wins_so_far += 1
            win_rate_curve.append({
                'x': t['closed_time_utc'][:16].replace('T', ' '),
                'y': round(wins_so_far / settled_so_far * 100, 1),
            })
        equity_adjusted.append({'x': t['closed_time_utc'][:16].replace('T', ' '), 'y': running_adj})

    durations = [t['duration_hours'] for t in trades]
    realized_pnl_pct = round(totals.get('realized_pnl_pct_sum', 0.0), 3)
    settled = _settled_totals(trades)
    adjusted_trade_vals = [t['net_pct_adjusted'] for t in trades if t['net_pct_adjusted'] is not None]
    status, live_since_utc = _status_for(base_symbol)

    return {
        'pair':             pair,
        'exchange':         'MEXC',
        'instance_kind':    _instance_kind(pair),
        'risk_note':        RISK_NOTES.get(pair),
        'suspended':        bool(ps.get('suspended')),
        'start_date_utc':   ps.get('start_date_utc'),
        'status':           status,
        'status_label':     STATUS_LABELS[status],
        'live_since_utc':   live_since_utc,
        'paper_since_note': _paper_since_note(ps.get('start_date_utc'), live_since_utc),
        'days_running':     round(_elapsed_days(ps.get('start_date_utc')), 1),
        'fills':            totals.get('fills', 0),
        'complete_rts':     totals.get('complete_rts', 0),
        'forced_closes':    totals.get('forced_closes', 0),
        'win_rate':         _win_rate(trades),
        'realized_pnl_pct': realized_pnl_pct,
        'best_trade_pct':   round(max((t['net_pct'] for t in trades), default=0.0), 4),
        'worst_trade_pct':  round(min((t['net_pct'] for t in trades), default=0.0), 4),
        'best_trade_pct_adjusted':  round(max(adjusted_trade_vals), 4) if adjusted_trade_vals else None,
        'worst_trade_pct_adjusted': round(min(adjusted_trade_vals), 4) if adjusted_trade_vals else None,
        'avg_duration_hours': round(sum(durations) / len(durations), 1) if durations else 0,
        'equity':           equity,
        'adjusted':         settled,
        'equity_adjusted':  equity_adjusted,
        'win_rate_curve':   win_rate_curve,
        'adjustment_pending_count': adjustment_pending_count,
        'adjusted_note':    None if settled else SETTLEMENT_PENDING_NOTE,
        'toxic_flow':       _toxic_flow_entry(base_symbol),
        'negative_control': (
            {'status': nc_status, 'as_of_utc': neg_control['as_of_utc']}
            if nc_status else None
        ),
        'open_position':    _open_position(ps),
        'closed_trades':    list(reversed(trades)),
        'params':           params,
    }
