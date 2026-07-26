"""
Unit tests for research/sweep.py -- walk-forward engine.

Run with:
    python3 -m unittest research/tests/test_sweep.py -v

Three test classes:

TestWindowBoundaries
    Verifies that build_windows() produces strictly disjoint IS / OOS slices
    and non-overlapping OOS periods across consecutive windows.

TestComboSelection
    Verifies that select_best_combo() is deterministic, respects min_trades_is,
    and applies the correct tie-breaking rule.

TestOOSPurity  (acceptance test)
    Creates a synthetic dataset with a regime change at month 12: a strong
    uptrend for months 0-12, then a strong downtrend for months 12-24.  The
    directional strategy has grid {sign: [1, -1]}.

    Expected behaviour:
      - Window 1 IS (months 0-12, uptrend): sign=+1 selected.
      - Window 1 OOS (months 12-18, downtrend): sign=+1 applied to unseen data
        produces negative Sharpe.

    If the engine leaked IS data into the OOS evaluation, the OOS Sharpe would
    be positive (reflecting the IS uptrend, not the OOS downtrend).  A negative
    OOS Sharpe confirms that only unseen data was used.
"""

import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sweep import build_windows, select_best_combo, sweep_symbol  # noqa: E402


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _flat_df(n_days: int, start: str = "2020-01-01") -> pd.DataFrame:
    """Flat price series -- useful for boundary tests (no actual strategy needed)."""
    dates = pd.date_range(start, periods=n_days, freq="D", tz="UTC")
    return pd.DataFrame(
        {"open": 100.0, "high": 100.0, "low": 100.0, "close": 100.0, "volume": 1.0},
        index=dates,
    )


def _trend_df(up_days: int, down_days: int, start: str = "2020-01-01") -> pd.DataFrame:
    """
    Alternating-return price series.  Uptrend: +1.0% / +0.5% alternating per day.
    Downtrend: -1.0% / -0.5% alternating.

    The alternating pattern keeps std > 0 so that _sharpe() produces non-zero
    values for constant-position strategies.
    """
    prices = [100.0]
    for i in range(up_days):
        r = 0.010 if i % 2 == 0 else 0.005
        prices.append(prices[-1] * (1.0 + r))
    for i in range(down_days):
        r = -0.010 if i % 2 == 0 else -0.005
        prices.append(prices[-1] * (1.0 + r))

    dates = pd.date_range(start, periods=len(prices), freq="D", tz="UTC")
    return pd.DataFrame(
        {
            "open": prices, "high": prices,
            "low": prices,  "close": prices,
            "volume": [1.0] * len(prices),
        },
        index=dates,
    )


class _SignStrategy:
    """
    Directional strategy -- holds position = sign for every bar.
    sign: +1 (always long) or -1 (always short).

    Produces exactly 1 switch (initial entry) and no exit before end of df.
    """
    @staticmethod
    def positions(df: pd.DataFrame, **params) -> pd.Series:
        sign = float(params["sign"])
        return pd.Series(sign, index=df.index, dtype=float)


# ---------------------------------------------------------------------------
# TestWindowBoundaries
# ---------------------------------------------------------------------------

class TestWindowBoundaries(unittest.TestCase):
    """build_windows() must produce IS/OOS pairs that share no bars."""

    def setUp(self):
        # 4 years of daily data → should yield at least 4 OOS windows.
        self.df = _flat_df(4 * 365 + 1)
        self.windows = build_windows(self.df, is_months=12, oos_months=6, step_months=6)

    def test_generates_multiple_windows(self):
        self.assertGreaterEqual(
            len(self.windows), 4,
            "Expected at least 4 windows for 4 years of data with 6m OOS step.",
        )

    def test_oos_windows_non_overlapping(self):
        """Last bar of OOS window n must precede first bar of OOS window n+1."""
        for i in range(len(self.windows) - 1):
            last_n    = self.windows[i]["oos_df"].index[-1]
            first_n1  = self.windows[i + 1]["oos_df"].index[0]
            self.assertLess(
                last_n, first_n1,
                f"OOS windows {i+1} and {i+2} overlap or share a bar.",
            )

    def test_is_and_oos_disjoint_within_window(self):
        """IS and OOS slices of the same window must share no bar."""
        for w in self.windows:
            is_idx  = set(w["is_df"].index)
            oos_idx = set(w["oos_df"].index)
            self.assertTrue(
                is_idx.isdisjoint(oos_idx),
                f"Window {w['window_num']}: IS and OOS share bars.",
            )

    def test_oos_starts_where_is_ends(self):
        """OOS slice must start at the first bar on or after is_end."""
        for w in self.windows:
            is_last   = w["is_df"].index[-1]
            oos_first = w["oos_df"].index[0]
            # IS ends before OOS starts; no bar is shared.
            self.assertLess(
                is_last, oos_first,
                f"Window {w['window_num']}: IS last bar >= OOS first bar.",
            )
            # OOS starts at or after is_end.
            self.assertGreaterEqual(
                oos_first, w["is_end"],
                f"Window {w['window_num']}: OOS starts before is_end.",
            )

    def test_window_numbers_are_sequential(self):
        for i, w in enumerate(self.windows, start=1):
            self.assertEqual(w["window_num"], i)


# ---------------------------------------------------------------------------
# TestComboSelection
# ---------------------------------------------------------------------------

class TestComboSelection(unittest.TestCase):
    """select_best_combo() must be deterministic and respect min_trades_is."""

    def test_selects_highest_sharpe(self):
        combos = [
            ({"a": 1}, {"sharpe": 0.5, "num_trades": 50}),
            ({"a": 2}, {"sharpe": 1.2, "num_trades": 40}),
            ({"a": 3}, {"sharpe": 0.3, "num_trades": 80}),
        ]
        best_p, best_m = select_best_combo(combos, min_trades_is=10)
        self.assertEqual(best_p, {"a": 2})
        self.assertAlmostEqual(best_m["sharpe"], 1.2)

    def test_min_trades_filter(self):
        combos = [
            ({"a": 1}, {"sharpe": 2.0, "num_trades": 5}),   # excluded
            ({"a": 2}, {"sharpe": 0.5, "num_trades": 50}),
        ]
        best_p, _ = select_best_combo(combos, min_trades_is=10)
        self.assertEqual(best_p, {"a": 2})

    def test_no_eligible_combo_returns_none(self):
        combos = [
            ({"a": 1}, {"sharpe": 2.0, "num_trades": 3}),
        ]
        best_p, best_m = select_best_combo(combos, min_trades_is=10)
        self.assertIsNone(best_p)
        self.assertIsNone(best_m)

    def test_deterministic_on_repeated_calls(self):
        """Calling select_best_combo 10 times on the same input yields the same result."""
        combos = [
            ({"rsi": 14, "sl": 1.5}, {"sharpe": 0.7, "num_trades": 45}),
            ({"rsi": 21, "sl": 2.0}, {"sharpe": 0.7, "num_trades": 45}),
            ({"rsi":  7, "sl": 1.0}, {"sharpe": 1.1, "num_trades": 60}),
        ]
        results = [select_best_combo(combos, min_trades_is=30) for _ in range(10)]
        unique_params = {str(p) for p, _ in results}
        self.assertEqual(len(unique_params), 1, "Selection varied across calls.")
        self.assertEqual(results[0][0], {"rsi": 7, "sl": 1.0})

    def test_tie_broken_by_lexicographic_params(self):
        """
        When sharpe and num_trades are equal, the combo with the lexicographically
        smaller sorted(params.items()) is selected.  This is the only deterministic
        rule that resolves a tie without any randomness.

        For grid {sign: [-1, 1]}, sorted({"sign": -1}.items()) < sorted({"sign": 1}.items())
        because -1 < 1, so sign=-1 wins.
        """
        combos = [
            ({"sign":  1}, {"sharpe": 0.5, "num_trades": 50}),
            ({"sign": -1}, {"sharpe": 0.5, "num_trades": 50}),
        ]
        best_p, _ = select_best_combo(combos, min_trades_is=0)
        self.assertEqual(best_p, {"sign": -1})

        # Verify again from a different input ordering -- result must not change.
        combos_reversed = list(reversed(combos))
        best_p2, _ = select_best_combo(combos_reversed, min_trades_is=0)
        self.assertEqual(best_p2, {"sign": -1})


# ---------------------------------------------------------------------------
# TestOOSPurity  (acceptance test for the whole engine)
# ---------------------------------------------------------------------------

class TestOOSPurity(unittest.TestCase):
    """
    Acceptance test: the engine must evaluate OOS performance on genuinely unseen
    data, not on in-sample data.

    Dataset: 24 months of daily bars.
      Months  0-12: strong uptrend (+1.0% / +0.5% alternating daily).
      Months 12-24: strong downtrend (-1.0% / -0.5% alternating daily).

    Strategy: _SignStrategy with grid {sign: [1, -1]}.
      sign=+1 earns +0.75% per bar (mean) in uptrend, loses -0.75% in downtrend.
      sign=-1 is the mirror.

    Walk-forward setup: is_months=12, oos_months=6, step_months=6.

    Expected for Window 1:
      IS  (months  0-12, pure uptrend): sign=+1 has Sharpe >> 0 → SELECTED.
      OOS (months 12-18, downtrend):    sign=+1 applied to downtrend → Sharpe < 0.

    OOS purity proof:
      If the engine leaked IS data into OOS evaluation, the OOS Sharpe would be
      positive (matching the IS uptrend).  A negative OOS Sharpe proves the OOS
      was evaluated on the actual downtrend period.
    """

    def setUp(self):
        self.df = _trend_df(up_days=365, down_days=365)  # ~12m up + ~12m down

        self.family = {
            "strategy":      "_sign",  # not used by sweep_symbol directly
            "is_months":     12,
            "oos_months":     6,
            "step_months":    6,
            "selection_metric": "sharpe",
            "min_trades_is":  1,       # directional strategy makes 1 switch (entry)
            "param_grid":    {"sign": [1, -1]},
            "timeframe":     "1d",
        }

        self.result = sweep_symbol(self.df, _SignStrategy, self.family)

    def test_at_least_one_window_generated(self):
        self.assertGreaterEqual(self.result["total_windows"], 1)

    def test_window1_is_selects_long(self):
        """
        IS window 1 is entirely within the uptrend.  sign=+1 must be selected.
        If sign=-1 were selected, either the IS evaluation is wrong or the
        selection rule inverted the Sharpe comparison.
        """
        w1 = self.result["windows"][0]
        self.assertEqual(
            w1["selected_params"]["sign"], 1,
            f"Expected sign=+1 selected in IS uptrend, got {w1['selected_params']}.",
        )

    def test_window1_is_sharpe_positive(self):
        """IS Sharpe with sign=+1 on the uptrend must be clearly positive."""
        w1 = self.result["windows"][0]
        self.assertGreater(
            w1["is_sharpe"], 0.0,
            f"IS Sharpe should be positive for uptrend, got {w1['is_sharpe']:.3f}.",
        )

    def test_window1_oos_taker_sharpe_negative(self):
        """
        Core purity assertion.  sign=+1 applied to the OOS downtrend (months 12-18)
        must produce negative Sharpe.

        A positive OOS Sharpe would indicate IS data leaked into the OOS evaluation.
        """
        w1 = self.result["windows"][0]
        self.assertLess(
            w1["oos_sharpe_taker"], 0.0,
            f"OOS Sharpe should be negative (downtrend with long sign), "
            f"got {w1['oos_sharpe_taker']:.3f}.  "
            "If positive, IS data may have leaked into the OOS evaluation.",
        )

    def test_window1_oos_maker_sharpe_negative(self):
        """Same check for the maker cost column -- must also be negative."""
        w1 = self.result["windows"][0]
        self.assertLess(
            w1["oos_sharpe_maker"], 0.0,
            f"OOS maker Sharpe should be negative, got {w1['oos_sharpe_maker']:.3f}.",
        )

    def test_is_sharpe_clearly_exceeds_oos_sharpe(self):
        """
        IS Sharpe must be substantially higher than OOS Sharpe for window 1.
        This confirms the regime change is captured: IS selected for uptrend,
        OOS exposed to downtrend.
        """
        w1 = self.result["windows"][0]
        self.assertGreater(
            w1["is_sharpe"] - w1["oos_sharpe_taker"], 5.0,
            f"IS Sharpe ({w1['is_sharpe']:.2f}) should be much higher than "
            f"OOS Sharpe ({w1['oos_sharpe_taker']:.2f}).",
        )

    def test_total_combos_equals_grid_size(self):
        self.assertEqual(
            self.result["total_combos"], 2,  # grid {sign: [1, -1]}
        )


if __name__ == "__main__":
    unittest.main()
