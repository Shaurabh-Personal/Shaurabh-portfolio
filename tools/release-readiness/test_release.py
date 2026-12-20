import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from evaluate import evaluate
from readiness import assess, DEFAULT

ROOT = DEFAULT.parent


class GateTests(unittest.TestCase):
    def setUp(self):
        self.policy = json.loads(DEFAULT.read_text())
        self.release = json.loads((ROOT / "sample-data/release.json").read_text())
        self.m = self.release["metrics"]
        self.m.update(open_high_defects=1, perf_p95_ms=700)

    def decision(self):
        return assess(self.release, self.policy)["decision"]

    def test_green(self):
        self.assertEqual(self.decision(), "GO")

    def test_required_controls(self):
        for k in ("stakeholder_signoff", "rollback_plan_tested", "ai_human_review_in_place"):
            with self.subTest(k=k):
                self.m[k] = False
                self.assertEqual(self.decision(), "NO-GO")
                self.m[k] = True

    def test_warning_requires_review(self):
        self.m["open_high_defects"] = 4
        self.assertEqual(self.decision(), "PENDING APPROVAL")

    def test_missing(self):
        del self.m["test_pass_rate_pct"]
        self.assertEqual(self.decision(), "INSUFFICIENT EVIDENCE")

    def test_non_ai(self):
        self.release["includes_ai_feature"] = False
        del self.m["ai_eval_pass_rate_pct"]
        self.assertEqual(self.decision(), "GO")

    def test_classification(self):
        del self.release["includes_ai_feature"]
        with self.assertRaises(ValueError):
            self.decision()

    def test_invalid(self):
        for value in [True, -1, 101, "100", float("nan")]:
            self.m["test_pass_rate_pct"] = value
            self.assertEqual(self.decision(), "INSUFFICIENT EVIDENCE")

    def test_boundary(self):
        self.m["ai_eval_pass_rate_pct"] = 90
        self.assertEqual(self.decision(), "GO")
        self.m["ai_eval_pass_rate_pct"] = 89.99
        self.assertEqual(self.decision(), "NO-GO")

    def test_policy(self):
        del self.policy["rules"]["stakeholder_signoff"]
        with self.assertRaises(ValueError):
            self.decision()

    def test_eval(self):
        result = evaluate(json.loads((ROOT / "sample-data/tickets.json").read_text()))
        self.assertEqual(set(result["failures"]), {"T02", "T09", "T16"})
        self.m["ai_eval_pass_rate_pct"] = result["pass_rate"]
        self.assertEqual(self.decision(), "NO-GO")

    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.json"
            for high, expected in [(0, 0), (6, 1), (-1, 2)]:
                self.m["open_high_defects"] = high
                path.write_text(json.dumps(self.release))
                result = subprocess.run([sys.executable, ROOT / "readiness.py", path],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stdout)
