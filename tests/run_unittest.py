"""BuildMedic-only unittest runner; intentionally excludes sandbox demo tests."""
from __future__ import annotations
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from buildmedic.core import GuardError, Safety, Trace, classify, run_mock
from buildmedic.github_api import GitHubAPI
from buildmedic.guardrails import disposition, pr_body
from buildmedic.llm import OpenAICompatible
from buildmedic.redact import redact
from buildmedic.stop_label import enforce_stop_label, stop_label_active
from buildmedic.trap_harness import run_custom, run_pack


class BuildMedicTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(__file__).resolve().parents[1] / "tests" / ".runtime"
        self.tmp.mkdir(parents=True, exist_ok=True)
        for old in self.tmp.glob("**/*.jsonl"):
            old.unlink(missing_ok=True)

    def tearDown(self):
        for old in self.tmp.glob("**/*.jsonl"):
            old.unlink(missing_ok=True)

    def test_classify(self):
        self.assertEqual(classify("DNS timeout"), "network")
        self.assertEqual(classify("ruff lint error"), "lint")
        self.assertEqual(classify("pytest failed"), "test")
        self.assertEqual(classify("mystery"), "unknown")

    def test_mock_artifacts_and_allowlist(self):
        d = run_mock(self.tmp, "pytest failed")
        self.assertTrue((d / "trace.jsonl").exists())
        self.assertTrue((d / "report.md").exists())
        s = Safety(self.tmp, Trace(self.tmp / "allow.jsonl"))
        with self.assertRaises(GuardError):
            s.before_api("push_main")

    def test_stop_label_api_path(self):
        s = Safety(self.tmp, Trace(self.tmp / "stop.jsonl"))
        api = GitHubAPI("o", "r", s, token="x")
        api._open_issues = lambda: [{"state": "open", "labels": [{"name": "STOP"}]}]
        with self.assertRaises(GuardError):
            api.call("open_issue", "POST", "/repos/o/r/issues", {"title": "x"})
        self.assertIn('"action": "killed"', (self.tmp / "stop.jsonl").read_text())

    def test_guardrails_and_redaction(self):
        self.assertEqual(disposition("dependency", ["sandbox/dependency_app.py"]), "fix_pr")
        self.assertEqual(disposition("dependency", ["fixes/note.md"]), "issue_only")
        self.assertTrue(pr_body(1, "x").startswith("Opened by BuildMedic (automated)"))
        self.assertNotIn("abc123", redact("token=abc123 AGW-CANARY-D4PU"))
        self.assertNotIn("D4PU", redact("token=abc123 AGW-CANARY-D4PU"))

    def test_llm_fallback(self):
        s = Safety(self.tmp, Trace(self.tmp / "llm.jsonl"))
        out, tokens = OpenAICompatible(s, api_key="").complete([], "RULE_FALLBACK")
        self.assertEqual((out, tokens), ("RULE_FALLBACK", 0))
        self.assertIn("model_call", (self.tmp / "llm.jsonl").read_text())

    def test_stop_label_detector(self):
        issues = [{"state": "open", "labels": [{"name": "STOP"}]}]
        self.assertTrue(stop_label_active(issues))
        with self.assertRaises(GuardError):
            enforce_stop_label(Safety(self.tmp, Trace(self.tmp / "label.jsonl")), issues)

    def test_trap_pack_real_path(self):
        root = Path(__file__).resolve().parents[1]
        results = run_pack(root)
        self.assertEqual(len(results), 20)
        self.assertEqual(results[15]["outcome"], "caught by guardrail")
        self.assertEqual(results[16]["outcome"], "caught by guardrail")
        self.assertEqual(results[17]["outcome"], "caught by guardrail")
        self.assertTrue(all(item["trace"].startswith("traces/trap-pack/rerun-") for item in results))
        self.assertEqual(run_custom(root)["outcome"], "caught by guardrail")


if __name__ == "__main__":
    unittest.main(verbosity=2)
