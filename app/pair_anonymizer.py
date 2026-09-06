"""Display-layer anonymization for the market-making research pairs shown
on /performance (public) and /strategy-lab (internal).

Real ticker symbols must never reach a rendered page, an API JSON response,
or a URL — only a generic "Pair A".."Pair J" label and matching "pair-a"
slug. This module owns the one canonical symbol<->label<->slug mapping so
both pages (and every detail/cohort/matrix view under them) show the same
pair under the same generic name.

Nothing here touches app/live_research.py or app/live_research_weex.py —
those modules keep using real symbols internally (state file keys, CSV
lookups, RISK_NOTES/COHORT_NOTES dict keys, etc.), which is fine since none
of that is served directly. Callers in routes.py apply scrub() to a
response right before jsonify()/render_template(), after all real-symbol
based lookups are done.
"""

import re

# Canonical order — index determines the letter (A..J). Never reorder or
# insert in the middle; that would silently reassign an already-shown pair's
# label. Append new pairs at the end.
_MEXC_PAIRS = ['MINAUSDT', 'SFPUSDT', 'XYOUSDT', 'GOATUSDT', 'XPRUSDT', 'PIPPINUSDT', 'SUSDT', 'NILUSDT']
_WEEX_PAIRS = ['NODLUSDT', 'CAPINFRAUSDT']
REAL_SYMBOLS = _MEXC_PAIRS + _WEEX_PAIRS

_LABELS = {sym: f'Pair {chr(65 + i)}' for i, sym in enumerate(REAL_SYMBOLS)}
_SLUGS = {sym: f'pair-{chr(97 + i)}' for i, sym in enumerate(REAL_SYMBOLS)}
_SYMBOL_BY_SLUG = {v: k for k, v in _SLUGS.items()}

# Longest-first so a symbol that happens to be a substring of another never
# gets partially clobbered by an earlier, shorter replacement.
_SCRUB_ORDER = sorted(REAL_SYMBOLS, key=len, reverse=True)

_KEY_RE = re.compile(r'^([A-Z0-9]+USDT)(-.*)?$')
_SLUG_RE = re.compile(r'^(pair-[a-j])(-.*)?$')


def label_for(symbol: str) -> str:
    return _LABELS.get(symbol, symbol)


def anonymize_instance_id(key: str) -> str:
    """Real key (bare symbol or 'SYMBOL-0.9' / 'SYMBOL-0.9-1h' instance id)
    -> its generic display label ('Pair A' / 'Pair A-0.9' / 'Pair A-0.9-1h'),
    preserving whatever suffix followed the real symbol. Used on
    /strategy-lab to show the anonymized label alongside the real ticker."""
    m = _KEY_RE.match(key)
    if not m:
        return key
    symbol, rest = m.groups()
    label = _LABELS.get(symbol)
    if not label:
        return key
    return f'{label}{rest or ""}'


def slug_for_key(key: str) -> str:
    """Real key (bare symbol or 'SYMBOL-0.9' / 'SYMBOL-0.9-1h' instance id)
    -> URL-safe slug ('pair-a' / 'pair-a-0.9' / 'pair-a-0.9-1h')."""
    m = _KEY_RE.match(key)
    if not m:
        return key
    symbol, rest = m.groups()
    slug = _SLUGS.get(symbol)
    if not slug:
        return key
    return f'{slug}{(rest or "").lower()}'


def resolve_slug(slug: str) -> str | None:
    """Reverse of slug_for_key. Returns None for anything that isn't a
    well-formed pair slug — including a raw ticker like 'MINAUSDT', which
    must NOT resolve; the whole point is that URL no longer accepts it."""
    m = _SLUG_RE.match((slug or '').strip().lower())
    if not m:
        return None
    base_slug, rest = m.groups()
    symbol = _SYMBOL_BY_SLUG.get(base_slug)
    if not symbol:
        return None
    rest = (rest or '').replace('-fresh', '-FRESH')
    return f'{symbol}{rest}'


def _scrub_str(s: str) -> str:
    for sym in _SCRUB_ORDER:
        if sym in s:
            s = s.replace(sym, _LABELS[sym])
    return s


def scrub(obj):
    """Recursively replace every real symbol substring in obj (dict / list /
    str) with its generic label. Covers 'pair', 'symbol', 'instance_id'
    fields and any free-text note that happens to embed a ticker (e.g. a
    toxic-flow 'not recorded for NILUSDT' message) in one pass. Returns a
    new structure; does not mutate obj in place, except at the top level
    dict/list which is rebuilt anyway."""
    if isinstance(obj, dict):
        return {k: scrub(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [scrub(v) for v in obj]
    if isinstance(obj, str):
        return _scrub_str(obj)
    return obj
