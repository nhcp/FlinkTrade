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
from datetime import datetime, timezone

RESEARCH_DATA_DIR = '/home/deploy/research/crypto_mm_weex/data'
STATE_FILE  = os.path.join(RESEARCH_DATA_DIR, 'paper_trade_state.json')
EVENTS_FILE = os.path.join(RESEARCH_DATA_DIR, 'paper_trade_events.csv')

PAIRS = ['NODLUSDT', 'CAPINFRAUSDT']

CLOSE_REASON_LABELS = {
    'COMPLETE_RT':       'Round-trip complete (both legs filled)',
    'FORCED_CLOSE_BID':  'Forced close (max hold reached)',
    'FORCED_CLOSE_ASK':  'Forced close (max hold reached)',
}

# Diagnostic-only slippage estimate for forced-close exit legs (taker market
# orders in reality) — same constant and same "what-if" purpose as
# app/live_research.py's DIAGNOSTIC_SLIPPAGE_PCT (FlinkTrade DCA Bot's
# per-leg SLIPPAGE_RATE, app/strategy_lab.py:25). This system's paper-trade
# runner (crypto_mm_weex/src/paper_trade.py) also does not model or log any
# slippage — forced closes exit at the exact bar close price — so the same
# labeled comparison applies here. NOT applied to realized_pnl_pct_sum or
# any totals from the source system.
DIAGNOSTIC_SLIPPAGE_PCT = 0.05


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

    # Diagnostic only — see DIAGNOSTIC_SLIPPAGE_PCT docstring above. Not part
    # of net_pct/gross_pct/realized_pnl_pct_sum; not applied to complete RTs
    # (resting maker limit fills genuinely have zero slippage).
    slippage_diagnostic_pct = DIAGNOSTIC_SLIPPAGE_PCT if is_forced else None
    net_pct_with_diagnostic_slippage = (
        round(net_pct - DIAGNOSTIC_SLIPPAGE_PCT, 5) if is_forced else net_pct
    )

    return {
        'direction':      direction,
        'entry_price':    float(e['fill_price']),
        'exit_price':     float(e['exit_price']) if e.get('exit_price') else None,
        'net_pct':        net_pct,
        'fee_pct':        fee_pct,
        'gross_pct':      gross_pct,
        'slippage_diagnostic_pct': slippage_diagnostic_pct,
        'net_pct_with_diagnostic_slippage': net_pct_with_diagnostic_slippage,
        'duration_hours': hold_bars,
        'reason':         CLOSE_REASON_LABELS.get(e['event_type'], e['event_type']),
        'entry_time_utc': entry_dt.isoformat().replace('+00:00', 'Z'),
        'closed_time_utc': e['bar_open_utc'],
    }


def _win_rate(trades: list[dict]) -> float | None:
    if not trades:
        return None
    wins = sum(1 for t in trades if t['net_pct'] > 0)
    return round(wins / len(trades) * 100, 1)


def get_live_research_stats() -> list[dict]:
    state = _load_state()
    if state is None:
        return []
    events = _load_events()

    params = state.get('params', {})
    maker_fee_pct = params.get('maker_fee_pct', 0.1)
    taker_fee_pct = params.get('taker_fee_pct', 0.1)

    result = []
    for pair in PAIRS:
        ps = state.get('pairs', {}).get(pair)
        if ps is None:
            continue
        totals = ps.get('totals', {})
        trades = [t for e in _closed_events_for_pair(pair, events)
                  if (t := _parse_trade(e, maker_fee_pct, taker_fee_pct))]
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
    """Detail lookup for a WEEX live-research pair ("NODLUSDT" /
    "CAPINFRAUSDT"). No cohort/matrix instances exist in this repo — just
    the two bare pairs, unlike app/live_research.py's MEXC module."""
    key = key.strip().upper()

    state = _load_state()
    if state is None:
        return None
    pairs_state = state.get('pairs', {})

    ps = pairs_state.get(key)
    if ps is None:
        return None
    pair = key

    params = state.get('params', {})
    maker_fee_pct = params.get('maker_fee_pct', 0.1)
    taker_fee_pct = params.get('taker_fee_pct', 0.1)

    events = _load_events()
    closed_events = _closed_events_for_pair(pair, events)
    trades = [t for e in closed_events if (t := _parse_trade(e, maker_fee_pct, taker_fee_pct))]
    totals = ps.get('totals', {})

    equity = [{'x': 'Start', 'y': 0.0}]
    running = 0.0
    for t in trades:
        running = round(running + t['net_pct'], 4)
        equity.append({'x': t['closed_time_utc'][:16].replace('T', ' '), 'y': running})

    durations = [t['duration_hours'] for t in trades]
    realized_pnl_pct = round(totals.get('realized_pnl_pct_sum', 0.0), 3)
    realized_pnl_pct_with_diagnostic_slippage = round(
        sum(t['net_pct_with_diagnostic_slippage'] for t in trades), 3
    )

    return {
        'pair':             pair,
        'exchange':         'WEEX',
        'instance_kind':    'live',
        'risk_note':        None,
        'suspended':        bool(ps.get('suspended')),
        'start_date_utc':   ps.get('start_date_utc'),
        'days_running':     round(_elapsed_days(ps.get('start_date_utc')), 1),
        'fills':            totals.get('fills', 0),
        'complete_rts':     totals.get('complete_rts', 0),
        'forced_closes':    totals.get('forced_closes', 0),
        'win_rate':         _win_rate(trades),
        'realized_pnl_pct': realized_pnl_pct,
        'realized_pnl_pct_with_diagnostic_slippage': realized_pnl_pct_with_diagnostic_slippage,
        'best_trade_pct':   round(max((t['net_pct'] for t in trades), default=0.0), 4),
        'worst_trade_pct':  round(min((t['net_pct'] for t in trades), default=0.0), 4),
        'avg_duration_hours': round(sum(durations) / len(durations), 1) if durations else 0,
        'equity':           equity,
        'open_position':    _open_position(ps),
        'closed_trades':    list(reversed(trades)),
        'params':           params,
    }
