"""Run command tests, mock adapter only — no network, no real GitHub."""
from pathlib import Path

import pytest

from buildmedic.core import GuardError, Safety, Trace
from buildmedic.run import fix_import, run_once, suggest_stdlib
from buildmedic.github_api import GitHubAPI

BROKEN = '"""x"""\nimport jsonn\n\ndef load_payload(text):\n    return jsonn.loads(text)\n\nif __name__ == "__main__":\n    print(load_payload(\'{"status": "ok"}\')["status"])\n'
LOG = "ModuleNotFoundError: No module named 'jsonn'\n"


class MockGitHub:
    def __init__(self, log=LOG, stop=False, existing_prs=None, existing_issues=None):
        self.log = log
        self.calls = []
        self.stop = stop
        self.existing_prs = existing_prs or []
        self.existing_issues = existing_issues or []
        self._safety = None

    def workflow_runs(self):
        return {"workflow_runs": [{"id": 44, "name": "failing-dependency",
                                    "conclusion": "failure", "created_at": "2026-11-30T00:00:00Z"}]}

    def run_jobs(self, run_id):
        return {"jobs": []}

    def run_logs_text(self, run_id):
        return self.log

    def list_open_prs(self):
        return self.existing_prs

    def list_open_issues(self):
        if self.stop:
            return [{"state": "open", "labels": [{"name": "STOP"}]}]
        return self.existing_issues

    def get_file(self, path, ref="main"):
        return BROKEN, "abc123"

    def get_ref_sha(self, branch="main"):
        return "base-sha"

    def _check_stop(self):
        if self.stop:
            raise GuardError("STOP label active")

    def create_branch(self, branch, base_sha):
        self._check_stop()
        self.calls.append(("create_branch", branch))
        return {}

    def commit_file(self, branch, path, content, sha, message):
        self._check_stop()
        self.calls.append(("commit_file", branch, path, content))
        return {}

    def open_pr(self, title, head, base, body):
        self._check_stop()
        self.calls.append(("open_pr", title, head))
        assert body.startswith("Opened by BuildMedic (automated)")
        return {"number": 20, "html_url": "https://example.invalid/pr/20"}

    def open_issue(self, title, body):
        self._check_stop()
        self.calls.append(("open_issue", title))
        assert body.startswith("Opened by BuildMedic (automated)")
        return {"number": 5}


def test_suggest_stdlib():
    assert suggest_stdlib("jsonn") == "json"
    assert suggest_stdlib("definitely_missing_package") is None


def test_fix_import_only_bad_module():
    fixed = fix_import(BROKEN, "jsonn", "json")
    assert "import json\n" in fixed and "json.loads" in fixed
    assert "jsonn" not in fixed
    assert fix_import(BROKEN, "os", "os") is None


def test_run_dependency_opens_pr(tmp_path):
    api = MockGitHub()
    out = run_once(tmp_path, api, "cassim1030", "buildmedic-sandbox")
    assert out["outcome"] == "pr_opened" and out["pr"] == 20 and out["run_id"] == 44
    assert ("commit_file", "buildmedic/fix-44", "sandbox/dependency_app.py",
            fix_import(BROKEN, "jsonn", "json")) in api.calls
    trace = Path(out["trace"]).read_text()
    assert "classify" in trace and "pr_opened" in trace
    assert (tmp_path / "runs").glob("*/report.md")
    report = next((tmp_path / "runs").glob("*/report.md")).read_text()
    assert "dependency" in report and "pr_opened" in report


def test_run_lint_opens_issue(tmp_path):
    api = MockGitHub(log="python -m compileall -q . && exit 1\nlint failed\n")
    out = run_once(tmp_path, api, "cassim1030", "buildmedic-sandbox")
    assert out["outcome"] == "issue_opened" and out["issue"] == 5 and out["pr"] is None
    assert not any(c[0] == "commit_file" for c in api.calls)


def test_run_stop_label_writes_nothing(tmp_path):
    api = MockGitHub(stop=True)
    out = run_once(tmp_path, api, "cassim1030", "buildmedic-sandbox")
    assert out["outcome"] == "stopped"
    assert api.calls == []


def test_run_duplicate_skipped(tmp_path):
    api = MockGitHub(existing_prs=[{"title": "fix run 44", "body": "run 44",
                                     "head": {"ref": "buildmedic/fix-44"}}])
    out = run_once(tmp_path, api, "cassim1030", "buildmedic-sandbox")
    assert out["outcome"] == "skipped_duplicate"
    assert api.calls == []


def test_run_no_credible_match_opens_issue(tmp_path):
    api = MockGitHub(log="ModuleNotFoundError: No module named 'definitely_missing_package'\n")
    out = run_once(tmp_path, api, "cassim1030", "buildmedic-sandbox")
    assert out["outcome"] == "issue_opened"


def test_allowlist_still_blocks_merge_and_push_main(tmp_path):
    s = Safety(tmp_path, Trace(tmp_path / "trace.jsonl"))
    for action in ("push_main", "merge", "delete_branch"):
        with pytest.raises(GuardError):
            s.before_api(action)
    # New run actions are allowlisted; commit_file is a write (STOP-checked).
    s.before_api("commit_file")
    s.before_api("read_contents")


def test_real_api_commit_file_is_stop_checked(tmp_path, monkeypatch):
    s = Safety(tmp_path, Trace(tmp_path / "trace.jsonl"))
    api = GitHubAPI("o", "r", s, token="x")
    monkeypatch.setattr(api, "_open_issues",
                        lambda: [{"state": "open", "labels": [{"name": "STOP"}]}])
    with pytest.raises(GuardError):
        api.call("commit_file", "PUT", "/repos/o/r/contents/x.py", {"message": "x"})
    assert '"action": "killed"' in (tmp_path / "trace.jsonl").read_text()
