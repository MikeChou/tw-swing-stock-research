import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.peer_analysis import compare_industry_peers


def prices(end):
    # 61 close values; controlled trend for deterministic tests
    return [100 + (end / 60) * i for i in range(61)]


class PeerAnalysisTests(unittest.TestCase):
    def test_peer_relative_strength(self):
        universe = [{"market":"TWSE","symbol":"1000","name":"target","industry":"半導體業","adjusted_closes":prices(30)}]
        for i, end in enumerate([10, 15, 20, 25, 35], start=1):
            universe.append({"market":"TPEx","symbol":str(2000+i),"name":f"peer{i}",
                             "industry":"半導體業","adjusted_closes":prices(end)})
        result = compare_industry_peers(universe, "1000", "TWSE")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["peer_count"], 5)
        self.assertGreater(result["relative_strength20"], 0)
        self.assertGreaterEqual(result["peer_breadth20"], 0)
        self.assertLessEqual(result["peer_breadth20"], 1)

    def test_reject_insufficient_peers(self):
        universe = [{"market":"TWSE","symbol":"1000","industry":"半導體業","adjusted_closes":prices(30)}]
        result = compare_industry_peers(universe, "1000", "TWSE")
        self.assertEqual(result["status"], "insufficient_peer_sample")

    def test_unconfirmed_industry_not_guessed(self):
        universe = [{"market":"TWSE","symbol":"1000","adjusted_closes":prices(30)}]
        result = compare_industry_peers(universe, "1000", "TWSE")
        self.assertEqual(result["status"], "industry_unconfirmed")


if __name__ == "__main__":
    unittest.main()
