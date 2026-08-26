"""
Live Research (WEEX) — read-only display of NODLUSDT/CAPINFRAUSDT paper
trading stats.

These pairs trade in a completely separate system at
/home/deploy/research/crypto_mm_weex (WEEX spot, market-making/spread
capture, own independent codebase — not the same system as
app/live_research.py's MEXC pairs). This module only reads that system's
already-computed output files — it does not import, execute, or otherwise
touch any of its trading logic, and it never calls the WEEX API.

**Fee model differs from app/live_research.py and is NOT interchangeable
with it:** WEEX's real, live-verified rate is 0.1% maker / 0.1% taker (see
crypto_mm_weex/GATE.md) — unlike MEXC's 0% maker / 0.05% taker. A complete
round-trip here pays maker fee on BOTH legs (0.1% + 0.1% = 0.2% total); a
forced close pays maker (entry) + taker (exit) = 0.1% + 0.1% = 0.2% total.
MEXC's live_research.py assumes complete RTs are fee-free (0% maker) — that
assumption is hard-coded there via `fee_pct = taker_fee_pct if is_forced
else 0.0` and would silently misreport WEEX's gross/fee columns if reused
unmodified, so this module recomputes fee_pct from both maker and taker
rates instead of copying that shortcut.
"""

import csv
import json
import os
import re
from datetime import datetime, timezone

RESEARCH_DATA_DIR = '/home/deploy/research/crypto_mm_weex/data'
STATE_FILE       = os.path.join(RESEARCH_DATA_DIR, 'paper_trade_state.json')
EVENTS_FILE      = os.path.join(RESEARCH_DATA_DIR, 'paper_trade_events.csv')
ADJUSTMENTS_FILE = os.path.join(RESEARCH_DATA_DIR, 'paper_trade_adjustments.csv')

PAIRS = ['NODLUSDT', 'CAPINFRAUSDT']

# ── Spread-width forward-test cohort ────────────────────────────────────────
# 12 instances (2 pairs x 6 widths) added 2026-08-23 — ported from
# app/live_research.py's MEXC cohort, same widths/convention, scoped to
# NODLUSDT/CAPINFRAUSDT. Keyed "SYMBOL-WIDTH" (e.g. "NODLUSDT-0.5") in the
# same state["pairs"] dict as PAIRS above, never overlapping with those
# bare-symbol keys. See the source system's own
# docs/SPREAD_WIDTH_COHORT_2026-08-23.md for the full design and rationale.
COHORT_BASE_PAIRS = ['NODLUSDT', 'CAPINFRAUSDT']
COHORT_FRESH_CONTROL_WIDTH = 1.0   # same width as the live pairs, but a brand-new clock
COHORT_WIDTHS = [0.5, 0.6, 0.7, 0.8, 0.9, COHORT_FRESH_CONTROL_WIDTH]
COHORT_RECHECK_WINDOW = ('2026-09-15', '2026-09-22')


def _cohort_instance_id(symbol: str, width: float) -> str:
    suffix = f'{width:.1f}-FRESH' if width == COHORT_FRESH_CONTROL_WIDTH else f'{width:.1f}'
    return f'{symbol}-{suffix}'


# ── Hold-window x spread-width forward-test matrix ──────────────────────────
# 20 instances (2 pairs x 5 hold windows x 2 widths) added 2026-08-23 — same
# convention as the spread-width cohort above. Keyed "SYMBOL-WIDTH-Nh"
# (e.g. "NODLUSDT-0.9-1h", lowercase h), never overlapping with the bare
# pairs or the spread-width cohort's keys. See the source system's own
# docs/HOLD_SPREAD_MATRIX_2026-08-23.md for the full design and rationale.
HOLD_SPREAD_BASE_PAIRS = ['NODLUSDT', 'CAPINFRAUSDT']
HOLD_SPREAD_WIDTHS = [1.0, 0.9]
HOLD_SPREAD_HOLD_HOURS = [1, 2, 3, 4, 6]
HOLD_SPREAD_RECHECK_WINDOW = ('2026-09-15', '2026-09-22')


def _hold_spread_instance_id(symbol: str, width: float, hold_h: int) -> str:
    return f'{symbol}-{width:.1f}-{hold_h}h'


_MATRIX_KEY_RE = re.compile(r'^([A-Z0-9]+USDT)-(\d\.\d)-(\d+)h$')
_COHORT_KEY_RE = re.compile(r'^([A-Z0-9]+USDT)-(\d\.\d)(?:-FRESH)?$')


def _instance_params(key: str, global_params: dict) -> dict:
    """Per-instance param overrides derived from the key's own shape — same
    approach as app/live_research.py's _instance_params. Fee rates don't
    vary per instance here (unlike MEXC, WEEX's fee is a flat schedule, not
    spread-dependent), so only spread_pct/max_hold_bars are overridden."""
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
    """The bare pair symbol behind any instance key — same helper as
    app/live_research.py's MEXC version."""
    m = _MATRIX_KEY_RE.match(key)
    if m:
        return m.group(1)
    m = _COHORT_KEY_RE.match(key)
    if m:
        return m.group(1)
    return key


# ── Paper-to-real status framework — see app/live_research.py's MEXC
# version for the full rationale (same logic, duplicated per this module's
# own no-cross-import design). A display/data-model preview only — NOT
# real trading or anything risk-bearing. Both WEEX pairs are
# 'paper_validation' today.
STATUS_LABELS = {
    'paper_validation': 'Paper validation',
    'stress_testing':   'Under stress-testing',
    'staged_live':       'Staged live',
    'full_live':         'Full live',
}

PAIR_STATUS = {
    # 'NODLUSDT': 'staged_live',   # example of a future entry
}

PAIR_LIVE_SINCE = {
    # 'NODLUSDT': '2026-09-15',
}


def _status_for(symbol: str) -> tuple[str, str | None]:
    return PAIR_STATUS.get(symbol, 'paper_validation'), PAIR_LIVE_SINCE.get(symbol)


def _paper_since_note(start_date_utc: str | None, live_since_utc: str | None) -> str | None:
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


CLOSE_REASON_LABELS = {
    'COMPLETE_RT':       'Round-trip complete (both legs filled)',
    'FORCED_CLOSE_BID':  'Forced close (max hold reached)',
    'FORCED_CLOSE_ASK':  'Forced close (max hold reached)',
}

# Note shown wherever a trade or pair/instance has no real settled P&L yet
# (a forced close closed since the last adjustment_model.py cron run — see
# _apply_settlement below). Never a blanket "unavailable".
SETTLEMENT_PENDING_NOTE = "P&L not yet finalized for this pair — pending the next hourly update."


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


def _parse_trade(e: dict, maker_fee_pct: float, taker_fee_pct: float) -> dict | None:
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

    # Fee here is real on BOTH legs, unlike MEXC's 0%-maker assumption:
    # forced close = maker (entry) + taker (exit); complete RT = maker x2.
    # Both totals are fully recoverable from data already logged (WEEX's
    # own fee constants), not a new assumption.
    fee_pct = round(maker_fee_pct + taker_fee_pct, 5) if is_forced else round(maker_fee_pct * 2, 5)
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
        # and the real slippage behind it. None/pending until then.
        'net_pct_adjusted': None,
        'slippage_pct':     None,
    }


def _win_rate(trades: list[dict]) -> float | None:
    """Win rate off each trade's real settled Net P&L % — see
    app/live_research.py's MEXC version for the full rationale (same
    logic, duplicated per this module's own no-cross-import design).
    Callers must run _apply_settlement on trades first."""
    settled = [t for t in trades if t['net_pct_adjusted'] is not None]
    if not settled:
        return None
    wins = sum(1 for t in settled if t['net_pct_adjusted'] > 0)
    return round(wins / len(settled) * 100, 1)


def _settled_totals(trades: list[dict]) -> dict | None:
    """Pooled real settled P&L across a set of trades — see
    app/live_research.py's MEXC version (same logic, duplicated per this
    module's own no-cross-import design)."""
    vals = [t['net_pct_adjusted'] for t in trades if t['net_pct_adjusted'] is not None]
    if not vals:
        return None
    return {
        'realized_pnl_pct_adjusted': round(sum(vals), 3),
        'pending_count': sum(1 for t in trades if t['net_pct_adjusted'] is None),
    }


def _load_adjustments() -> dict[str, dict]:
    """Latest per-trade adjustment row per event_id from
    paper_trade_adjustments.csv (crypto_mm_weex's adjustment_model.py cron
    output). The file is append-only: the initial backfill run seeded every
    historical closed trade (is_retroactive_seed=True), and each subsequent
    hourly cron run appends one new row per trade closed since. The same
    event_id can therefore appear multiple times with different run_utc —
    this keeps only the most recent row per event_id. Newly-closed trades
    can lag behind by up to one cron cycle before a row exists at all;
    callers should treat a missing event_id as "not yet computed", not
    zero."""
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
    real cost behind it (slippage_pct) — see app/live_research.py's MEXC
    version for the full rationale (same logic, duplicated per this
    module's own no-cross-import design)."""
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


def get_live_research_stats() -> list[dict]:
    state = _load_state()
    if state is None:
        return []
    events = _load_events()

    params = state.get('params', {})
    maker_fee_pct = params.get('maker_fee_pct', 0.1)
    taker_fee_pct = params.get('taker_fee_pct', 0.1)
    adjustments = _load_adjustments()

    result = []
    for pair in PAIRS:
        ps = state.get('pairs', {}).get(pair)
        if ps is None:
            continue
        totals = ps.get('totals', {})
        trades = [t for e in _closed_events_for_pair(pair, events)
                  if (t := _parse_trade(e, maker_fee_pct, taker_fee_pct))]
        _apply_settlement(trades, adjustments)
        settled = _settled_totals(trades)
        status, live_since_utc = _status_for(pair)
        result.append({
            'pair':            pair,
            'exchange':        'WEEX',
            'suspended':       bool(ps.get('suspended')),
            'days_running':    round(_elapsed_days(ps.get('start_date_utc')), 1),
            'fills':           totals.get('fills', 0),
            'complete_rts':    totals.get('complete_rts', 0),
            'forced_closes':   totals.get('forced_closes', 0),
            'win_rate':        _win_rate(trades),
            'realized_pnl_pct': round(totals.get('realized_pnl_pct_sum', 0.0), 3),
            'has_open_position': bool(ps.get('pending_bid') or ps.get('pending_ask')),
            'adjusted':        settled,
            'adjusted_note':   None if settled else SETTLEMENT_PENDING_NOTE,
            'status':          status,
            'status_label':    STATUS_LABELS[status],
            'live_since_utc':  live_since_utc,
            'paper_since_note': _paper_since_note(ps.get('start_date_utc'), live_since_utc),
        })
    return result


def get_cohort_stats(base_pairs: list[str] | None = None) -> list[dict]:
    """Flat list of the 12 spread-width cohort instances (NODLUSDT/
    CAPINFRAUSDT x 6 widths) — same shape as get_live_research_stats(),
    plus symbol/width fields so the frontend can group by width.
    Independent of PAIRS above; reads the same state file but a disjoint
    set of keys. Fee is computed with the same real WEEX maker+taker
    formula as get_live_research_stats() — fee_pct doesn't vary by width,
    only spread_pct does."""
    if base_pairs is None:
        base_pairs = COHORT_BASE_PAIRS
    state = _load_state()
    if state is None:
        return []
    events = _load_events()
    params = state.get('params', {})
    maker_fee_pct = params.get('maker_fee_pct', 0.1)
    taker_fee_pct = params.get('taker_fee_pct', 0.1)
    adjustments = _load_adjustments()

    result = []
    for symbol in base_pairs:
        for width in COHORT_WIDTHS:
            iid = _cohort_instance_id(symbol, width)
            ps = state.get('pairs', {}).get(iid)
            if ps is None:
                continue
            totals = ps.get('totals', {})
            trades = [t for e in _closed_events_for_pair(iid, events)
                      if (t := _parse_trade(e, maker_fee_pct, taker_fee_pct))]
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
                'risk_note':         None,
                'adjusted':          settled,
                'adjusted_note':     None if settled else SETTLEMENT_PENDING_NOTE,
                'status':            status,
                'status_label':      STATUS_LABELS[status],
                'live_since_utc':    live_since_utc,
                'paper_since_note':  _paper_since_note(ps.get('start_date_utc'), live_since_utc),
            })
    return result


def get_hold_spread_matrix_stats(base_pairs: list[str] | None = None) -> list[dict]:
    """Flat list of the 20 hold-window x spread-width matrix instances
    (NODLUSDT/CAPINFRAUSDT x 5 hold windows x 2 widths) — same shape as
    get_cohort_stats(), plus hold_hours so the frontend can group by hold
    window then width. Independent of PAIRS and the spread-width cohort
    above; reads the same state file but a disjoint set of keys
    (SYMBOL-WIDTH-Nh, lowercase h)."""
    if base_pairs is None:
        base_pairs = HOLD_SPREAD_BASE_PAIRS
    state = _load_state()
    if state is None:
        return []
    events = _load_events()
    params = state.get('params', {})
    maker_fee_pct = params.get('maker_fee_pct', 0.1)
    taker_fee_pct = params.get('taker_fee_pct', 0.1)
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
                trades = [t for e in _closed_events_for_pair(iid, events)
                          if (t := _parse_trade(e, maker_fee_pct, taker_fee_pct))]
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
    """Detail lookup for any WEEX live-research instance key: a bare pair
    ("NODLUSDT" / "CAPINFRAUSDT"), a spread-width cohort instance
    ("NODLUSDT-0.9" / "NODLUSDT-1.0-FRESH"), or a hold/spread matrix
    instance ("NODLUSDT-0.9-1h"). Case-insensitive on the symbol portion,
    same convention as app/live_research.py's MEXC module."""
    key = key.strip()
    key_upper = key.upper()

    state = _load_state()
    if state is None:
        return None
    pairs_state = state.get('pairs', {})

    ps = pairs_state.get(key)
    if ps is None:
        ps = pairs_state.get(key_upper)
        if ps is not None:
            key = key_upper
    if ps is None:
        return None
    pair = key

    params = _instance_params(pair, state.get('params', {}))
    maker_fee_pct = params.get('maker_fee_pct', 0.1)
    taker_fee_pct = params.get('taker_fee_pct', 0.1)

    events = _load_events()
    closed_events = _closed_events_for_pair(pair, events)
    trades = [t for e in closed_events if (t := _parse_trade(e, maker_fee_pct, taker_fee_pct))]
    totals = ps.get('totals', {})

    _apply_settlement(trades, _load_adjustments())
    adjustment_pending_count = sum(1 for t in trades if t['net_pct_adjusted'] is None)

    equity = [{'x': 'Start', 'y': 0.0}]
    equity_adjusted = [{'x': 'Start', 'y': 0.0}]
    # Cumulative win rate over time — see app/live_research.py's MEXC
    # version for the full rationale (same logic, duplicated per this
    # module's own no-cross-import design).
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
    base_symbol = _base_symbol(pair)
    status, live_since_utc = _status_for(base_symbol)

    return {
        'pair':             pair,
        'exchange':         'WEEX',
        'instance_kind':    _instance_kind(pair),
        'risk_note':        None,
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
        'open_position':    _open_position(ps),
        'closed_trades':    list(reversed(trades)),
        'params':           params,
    }
