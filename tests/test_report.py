import unittest
from tools.report import summarize


class Report(unittest.TestCase):
    def test_samples(self):
        sample = [
            "Pulse X first pager sample profile=Auto",
            "card_mb=4000 budget_mb=5200 target_mb=5040 min_headroom_mb=1000",
            "card_mb=5700 budget_mb=5100 target_mb=4940 min_headroom_mb=-600",
            "hitch: frame interval 99 ms",
        ]
        result = summarize(sample)
        self.assertEqual(result["profiles_seen"], ["Auto"])
        self.assertEqual(result["samples"], 2)
        self.assertEqual(result["peak_sampled_usage_mib"], 5700)
        self.assertEqual(result["samples_over_budget"], 1)
        self.assertEqual(result["minimum_logged_headroom_mib"], -600)
        self.assertEqual(result["hitch_messages"], 1)

    def test_no_samples(self):
        r = summarize(["card_mb=50 budget_mb=0 target_mb=0", "unrecognized input"])
        self.assertIsNone(r["peak_sampled_usage_mib"])
        self.assertIsNone(r["samples_over_budget"])

    def test_json_and_privacy(self):
        r = summarize(['{"card_mb": 1234.5, "budget_mb": 8000, "target_mb": 7750, "path":"PRIVATE"}'])
        self.assertNotIn("PRIVATE", str(r))
        self.assertEqual(r["peak_sampled_usage_mib"], 1234.5)
