import datetime
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import validate_and_build as vab  # noqa: E402


class TestOssCvdTracker(unittest.TestCase):
    def test_window_day_rules(self):
        self.assertEqual(vab.compute_window_days("critical", False), 30)
        self.assertEqual(vab.compute_window_days("high", False), 30)
        self.assertEqual(vab.compute_window_days("medium", False), 45)
        self.assertEqual(vab.compute_window_days("low", False), 45)
        self.assertEqual(vab.compute_window_days("medium", True), 7)

    def test_repo_disclosures_build_cleanly(self):
        raw = json.loads(vab.DATA_PATH.read_text(encoding="utf-8"))
        board = vab.compute_board(raw, today=datetime.date(2026, 12, 20))
        self.assertEqual(board["days_until_policy"], 12)
        self.assertEqual(board["counts"]["total"], 3)
        self.assertEqual(board["counts"]["sos_needed"], 1)
        md = vab.render_status_markdown(board)
        self.assertIn("OSS 30-Day CVD Live Status Board", md)
        self.assertIn("DEMO-2027-001", md)

    def test_strip_examples_removes_demo_entries(self):
        raw = json.loads(vab.DATA_PATH.read_text(encoding="utf-8"))
        board = vab.compute_board(raw, today=datetime.date(2026, 12, 20), strip_examples=True)
        self.assertEqual(board["counts"]["total"], 0)

    def test_guardrail_blocks_private_key_or_payload_in_summary(self):
        bad_entry = {
            "id": "BAD-001",
            "project": "bad-demo",
            "repo_url": "https://github.com/example/bad",
            "severity": "high",
            "reported_date": "2027-01-02",
            "status": "sos_needed",
            "summary": "Oops leaked -----BEGIN RSA PRIVATE KEY----- in summary",
        }
        errors = vab.validate_entry(bad_entry, 0)
        self.assertTrue(any("sensitive payload/key" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
