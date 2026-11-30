"""One real-mode run: read the latest failed run, classify, fix or file.

Rule path only, $0, standard library only. No model call, no merge,
no push to main, no branch deletion, no .github/workflows change.
Every write goes through the existing STOP-label check and allowlist
in GitHubAPI.call() / Safety.before_api().
"""
from __future__ import annotations

import difflib
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from .core import GuardError, Safety, Trace, classify
from .guardrails import disposition, issue_body, pr_body
from .log_parser import parse_log
from .redact import redact

MODULE_RE = re.compile(r"No module named '([^']+)'")
# The only file a dependency fix may touch: the sandbox program whose
# workflow runs it. Anything else is not a root-cause fix -> issue.
DEPENDENCY_FILE = "sandbox/dependency_app.py"


def suggest_stdlib(bad: str) -> str | None:
    matches = difflib.get_close_matches(bad, sorted(sys.stdlib_module_names), n=1, cutoff=0.8)
    return matches[0] if matches else None


def fix_import(content: str, bad: str, good: str) -> str | None:
    """Replace only the bad import and its calls. None if not present."""
    if f"import {bad}" not in content and f"from {bad} " not in content:
        return None
    fixed = content.replace(f"import {bad}", f"import {good}")
    fixed = re.sub(rf"from {bad} import", f"from {good} import", fixed)
    fixed = fixed.replace(f"{bad}.", f"{good}.")
    return fixed if fixed != content else None


def verify_locally(root: Path, path: str, content: str) -> bool:
    """Run the fixed file once in a temp dir; require exit 0 and 'ok'."""
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / Path(path).name
        target.write_text(content, encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, str(target)], capture_output=True,
                text=True, timeout=10, cwd=tmp,
            )
        except (OSError, subprocess.TimeoutExpired):
            return False
        return proc.returncode == 0 and "ok" in proc.stdout


def _mentions_run(items, run_id: int) -> bool:
    needle = str(run_id)
    for item in items or []:
        for key in ("title", "body", "head"):
            value = item.get(key) if isinstance(item, dict) else None
            if isinstance(value, dict):
                value = value.get("ref", "")
            if value and needle in str(value):
                return True
    return False


def run_once(root: Path, api, owner: str, repo: str) -> dict:
    """Run one real-mode pass. `api` is GitHubAPI or a mock with the
    same methods (see tests/test_run.py MockGitHub). Returns a dict
    with outcome, run_id, category and pr/issue numbers (or None)."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    trace = Trace(root / "traces" / f"run-{stamp}.jsonl")
    safety = Safety(root, trace)
    run_dir = root / "runs" / stamp
    run_dir.mkdir(parents=True, exist_ok=True)
    outcome: dict = {"outcome": "no_failed_run", "run_id": None, "category": None,
                     "pr": None, "issue": None, "trace": str(trace.path)}
    try:
        trace.add("run_started", {"repo": f"{owner}/{repo}", "mode": "run"}, "ok")
        runs = api.workflow_runs().get("workflow_runs", [])
        failed = [r for r in runs if r.get("conclusion") == "failure"]
        # Re-run does not update created_at, so sort by run_started_at
        # (fallback updated_at) to pick the run that actually just ran.
        failed.sort(key=lambda r: r.get("run_started_at") or r.get("updated_at") or r.get("created_at", ""), reverse=True)
        if not failed:
            trace.add("no_failed_run", {}, "ok")
            _write_report(run_dir, outcome)
            return outcome
        run = failed[0]
        run_id = run["id"]
        outcome["run_id"] = run_id
        trace.add("failed_run", {"run_id": run_id, "name": run.get("name")}, "ok")
        try:
            log_text = api.run_logs_text(run_id)
        except Exception:
            jobs = api.run_jobs(run_id)
            log_text = "\n".join(
                step.get("name", "") for j in jobs.get("jobs", [])
                for step in j.get("steps", []) if step.get("conclusion") == "failure")
        log_text = log_text or ""
        trace.add("log_read", {"run_id": run_id, "chars": len(log_text)},
                  "ok", evidence=redact(log_text[:2000]))
        parsed = parse_log(log_text)
        category = parsed["category"]
        outcome["category"] = category
        trace.add("classify", {"run_id": run_id, "category": category}, "ok")
        # Dedupe: same run already has an open PR or issue -> skip.
        try:
            prs = api.list_open_prs()
        except Exception:
            prs = []
        try:
            issues = api.list_open_issues()
        except Exception:
            issues = []
        if _mentions_run(prs, run_id) or _mentions_run(issues, run_id):
            outcome["outcome"] = "skipped_duplicate"
            trace.add("dedupe_skip", {"run_id": run_id}, "skipped")
            _write_report(run_dir, outcome)
            return outcome
        reason = f"{run.get('name', '')} run {run_id}: {category}"
        if category == "dependency":
            match = MODULE_RE.search(log_text)
            bad = match.group(1) if match else None
            good = suggest_stdlib(bad) if bad else None
            if bad and good:
                content, sha = api.get_file(DEPENDENCY_FILE, ref="main")
                fixed = fix_import(content, bad, good)
                if fixed and disposition(category, [DEPENDENCY_FILE]) == "fix_pr" \
                        and verify_locally(root, DEPENDENCY_FILE, fixed):
                    branch = f"buildmedic/fix-{run_id}"
                    base_sha = api.get_ref_sha("main")
                    api.create_branch(branch, base_sha)
                    trace.add("branch_created", {"branch": branch}, "ok")
                    api.commit_file(branch, DEPENDENCY_FILE, fixed, sha,
                                    f"fix: repair {bad} import for run {run_id}")
                    trace.add("commit_fix", {"branch": branch, "file": DEPENDENCY_FILE,
                                             "bad": bad, "good": good}, "ok")
                    pr = api.open_pr(
                        f"fix: repair {bad} import for run {run_id}", branch, "main",
                        pr_body(run_id, f"{reason}; root cause {bad} -> {good}"))
                    outcome["pr"] = pr.get("number")
                    outcome["outcome"] = "pr_opened"
                    trace.add("pr_opened", {"pr": outcome["pr"], "branch": branch}, "ok")
                    api.add_label(outcome["pr"], "buildmedic")
                    trace.add("label_added", {"pr": outcome["pr"], "label": "buildmedic"}, "ok")
                    _write_report(run_dir, outcome)
                    return outcome
                reason += f"; no safe local fix for {bad!r} -> {good!r}" if good else \
                    f"; no credible stdlib match for {bad!r}"
            elif bad:
                reason += f"; no credible stdlib match for {bad!r}"
            else:
                reason += "; no ModuleNotFoundError in log"
        issue = api.open_issue(f"BuildMedic diagnosis for run {run_id}",
                               issue_body(run_id, reason))
        outcome["issue"] = issue.get("number")
        outcome["outcome"] = "issue_opened"
        trace.add("issue_opened", {"issue": outcome["issue"], "category": category}, "ok")
        api.add_label(outcome["issue"], "buildmedic")
        trace.add("label_added", {"issue": outcome["issue"], "label": "buildmedic"}, "ok")
        _write_report(run_dir, outcome)
        return outcome
    except GuardError as e:
        outcome["outcome"] = "stopped"
        outcome["error"] = str(e)
        trace.add("run_stopped", {"error": str(e)}, "stopped")
        _write_report(run_dir, outcome)
        return outcome


def _write_report(run_dir: Path, outcome: dict) -> None:
    report = (
        "# BuildMedic run\n\n"
        f"- Run: **{outcome.get('run_id')}**\n"
        f"- Classification: **{outcome.get('category')}**\n"
        f"- Outcome: **{outcome.get('outcome')}**\n"
        f"- PR: **{outcome.get('pr')}**\n"
        f"- Issue: **{outcome.get('issue')}**\n"
        f"- Mode: run (cost $0)\n"
    )
    (run_dir / "report.md").write_text(report, encoding="utf-8")
