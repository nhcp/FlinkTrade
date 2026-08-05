# KILL_LOG — atr_volatility deep-dive

Append-only. Every one of the 180 pre-registered variants (140 broad-sweep
`WIDE*` + 40 frequency-isolation `FREQ*`) gets exactly one entry here, PASS
or KILL, no omissions, in the order run_screen.py runs them. Never edit or
delete a past entry — a revisited variant gets a new entry with a new name.

This is a focused follow-up to `research/dca_bidirectional_screen/` (the
parent screen, untouched by this program): atr_volatility was the
closest-to-viable of that screen's 5 families (avg OOS Sharpe -0.166 vs
-0.62 to -1.6 for the other 4; best single variant ATV15 at +0.298 Sharpe,
see the parent `KILL_LOG.md`). This subfolder does not touch, append to,
or replace:
- `/home/deploy/FlinkTrade/KILL_LOG.md` (root) — the live S5 DCA bot's own log.
- `research/KILL_LOG.md` — the general research-program shared log.
- `research/dca_bidirectional_screen/KILL_LOG.md` — the parent screen's log.
- `research/dca_harness/` — the original DCA backtest harness.

Same gate as the parent screen (`gate.json` in this folder — identical
conditions and thresholds, copied verbatim, calibrated against the same S5
baseline). See `variants.py` for the 180 pre-registered variant
definitions and `generate_variants.py`'s docstring for why Block B
(FREQ01-FREQ40) isolates transaction-cost bleed from signal quality.

---
