# KILL_LOG — DCA bidirectional screen

Append-only. Every one of the 100 pre-registered variants gets exactly one
entry here, PASS or KILL, no omissions, in the order run_screen.py runs
them. Never edit or delete a past entry — a revisited variant gets a new
entry with a new name.

This is a separate, new lineage. It does not touch, append to, or replace:
- `/home/deploy/FlinkTrade/KILL_LOG.md` (root) — the live S5 DCA bot's own log.
- `research/KILL_LOG.md` — the general research-program shared log.
- `research/dca_harness/` — the original DCA backtest harness (reused read-only).

See `gate.json` for the pass criteria (calibrated against
`baseline_stats.json`, the live S5 DCA rule's own historical performance)
and `variants.py` for the 100 pre-registered variant definitions.

---
