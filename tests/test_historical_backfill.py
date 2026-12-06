import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.backfill import iter_months, checkpoint_key


class HistoricalBackfillHelperTests(unittest.TestCase):
    def test_month_range_is_inclusive_across_year_boundary(self):
        self.assertEqual(
            iter_months("2023-12", "2024-02"),
            ["2023-12", "2024-01", "2024-02"],
        )

    def test_single_month_range(self):
        self.assertEqual(iter_months("2026-12", "2026-12"), ["2026-12"])

    def test_invalid_or_reversed_range_fails(self):
        for start, end in [("2026-13", "2027-01"), ("2026-2", "2026-03"),
                           ("2027-01", "2026-12")]:
            with self.assertRaises(ValueError):
                iter_months(start, end)

    def test_checkpoint_key_keeps_market_separation(self):
        self.assertEqual(checkpoint_key("TPEx", "3105", "2026-12"),
                         "TPEx|3105|2026-12")
        self.assertNotEqual(checkpoint_key("TWSE", "3105", "2026-12"),
                            checkpoint_key("TPEx", "3105", "2026-12"))


if __name__ == "__main__":
    unittest.main()
