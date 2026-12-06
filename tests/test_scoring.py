import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.scoring import WEIGHTS, score_stock


def base_inputs():
    return {
        "closes": [100 + i * 0.2 for i in range(60)],
        "volumes": [1000] * 20 + [1500],
        "sector_rs20": 0.05,
        "revenue_yoy": 0.12,
        "revenue_3m_trend": 0.08,
        "foreign_net_5": 100,
        "trust_net_5": 20,
        "dealer_net_5": -10,
        "foreign_net_20": 300,
        "trust_net_20": 50,
        "dealer_net_20": -20,
        "pe": 22,
        "eps": 5.2,
        "sector_breadth": 0.7,
    }


class ScoringTests(unittest.TestCase):
    def test_weights_sum_to_100(self):
        self.assertEqual(sum(WEIGHTS.values()), 100)

    def test_score_is_bounded_and_explainable(self):
        result = score_stock(**base_inputs())
        self.assertGreaterEqual(result.total, 0)
        self.assertLessEqual(result.total, 100)
        self.assertEqual(round(result.sector + result.fundamental + result.flow +
                               result.technical + result.risk, 2), result.total)
        self.assertEqual(result.details["model_version"], "0.1-provisional")

    def test_missing_required_input_is_rejected(self):
        inputs = base_inputs()
        inputs["foreign_net_5"] = None
        with self.assertRaisesRegex(ValueError, "missing_required_scoring_input"):
            score_stock(**inputs)

    def test_non_finite_inputs_are_rejected(self):
        inputs = base_inputs()
        inputs["closes"][-1] = float("nan")
        with self.assertRaisesRegex(ValueError, "non_finite_or_non_numeric_scoring_input"):
            score_stock(**inputs)

    def test_breadth_must_be_between_zero_and_one(self):
        inputs = base_inputs()
        inputs["sector_breadth"] = 1.2
        with self.assertRaisesRegex(ValueError, "sector_breadth_out_of_range"):
            score_stock(**inputs)


if __name__ == "__main__":
    unittest.main()
