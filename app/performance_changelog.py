"""Append-only changelog for /performance's methodology.

Every entry here documents a real change to how figures on /performance are
computed — not a UI tweak. Add new entries to the TOP of CHANGELOG (newest
first) when a methodology/calculation change goes live; never edit or
remove a past entry. 'date' is the day the change actually went live in
production, verified against this repo's own git log (`git log --format='%ci
%H %s'`) — not guessed. 'commit' is the short hash of the commit that shipped
it, for traceability back to the exact diff.
"""

CHANGELOG = [
    {
        'date':   '2026-08-26',
        'title':  'Fixed completed round-trips being discounted by a fill-probability estimate',
        'detail': ("Fixed a calculation bug where completed round-trips were incorrectly "
                   "discounted by a fill-probability estimate meant only for forced-close "
                   "exits — Net P&L % figures increased as a result."),
        'commit': '37e79ef',
    },
    {
        'date':   '2026-08-25',
        'title':  'Fixed pooled statistics summed instead of weighted across pairs',
        'detail': ("Fixed pooled/combined statistics that were incorrectly summing "
                   "percentages across pairs instead of properly weighting them."),
        'commit': 'ff5e9a7',
    },
]
