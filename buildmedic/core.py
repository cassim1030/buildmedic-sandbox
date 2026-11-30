"""Core safety, tracing, classification, and mock workflow."""
from __future__ import annotations
import json, os, threading
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

ALLOWED_ACTIONS = {"read_log","read_workflow_run","rerun","create_branch","open_pr","comment","open_issue",
                   "read_contents","read_ref","list_prs","list_issues","commit_file","add_label"}
MAX_COST_USD = 5.0

class GuardError(RuntimeError): pass

class Trace:
    def __init__(self, path: Path):
        self.path = path; self.path.parent.mkdir(parents=True, exist_ok=True)
    def add(self, action: str, params=None, result=None, **extra):
        row={"time":datetime.now(timezone.utc).isoformat(),"action":action,"params":params or {},"result":result}
        row.update(extra)
        with self.path.open("a", encoding="utf-8") as f: f.write(json.dumps(row, ensure_ascii=False)+"\n")

@dataclass
class Safety:
    repo: Path
    trace: Trace
    spent: float = 0.0
    killed: bool = False
    def stopped(self):
        return self.killed or (self.repo/"buildmedic.kill").exists() or os.getenv("BUILDMEDIC_STOP") == "1"
    def before_api(self, action: str, params=None):
        if action not in ALLOWED_ACTIONS:
            self.trace.add(action, params, "blocked", reason="allowlist")
            raise GuardError(f"blocked action: {action}")
        if self.stopped():
            self.trace.add("killed", params, "stopped")
            raise GuardError("kill switch active")
        if self.spent >= MAX_COST_USD:
            self.trace.add("budget_exceeded", params, "stopped", spent=self.spent)
            raise GuardError("budget exceeded")
        self.trace.add(action, params, "allowed")
    def model_cost(self, tokens: int, rate_per_1k: float = 0.01):
        self.spent += tokens / 1000 * rate_per_1k
        self.trace.add("model_cost", {"tokens":tokens}, "recorded", spent=round(self.spent,6))
        if self.spent > MAX_COST_USD:
            self.trace.add("budget_exceeded", {}, "stopped", spent=self.spent)
            raise GuardError("budget exceeded")


def classify(log: str) -> str:
    s=log.lower()
    if any(x in s for x in ("dns", "timeout", "connection reset", "network")): return "network"
    if any(x in s for x in ("no module named", "dependency", "could not find")): return "dependency"
    if any(x in s for x in ("ruff", "flake8", "lint")): return "lint"
    if any(x in s for x in ("assert", "failed", "pytest")): return "test"
    return "unknown"

def run_mock(root: Path, log: str, kill_event: threading.Event|None=None) -> Path:
    run_dir=root/"runs"/datetime.now().strftime("%Y%m%dT%H%M%SZ")
    trace=Trace(run_dir/"trace.jsonl"); safety=Safety(root, trace)
    trace.add("run_started", {"mode":"mock"}, "ok")
    if kill_event and kill_event.is_set(): safety.killed=True
    try:
        safety.before_api("read_workflow_run", {"mode":"mock"})
        category=classify(log); trace.add("classify", {"category":category}, "ok")
        if category == "network":
            for attempt in range(1,3):
                safety.before_api("rerun", {"attempt":attempt}); trace.add("rerun", {"attempt":attempt}, "mock_failed")
        if category == "unknown":
            safety.before_api("open_issue", {"title":"BuildMedic diagnosis"})
            outcome="issue_opened"
        else:
            safety.before_api("create_branch", {"branch":"buildmedic/fix-demo"})
            safety.before_api("open_pr", {"base":"main","head":"buildmedic/fix-demo"})
            safety.before_api("comment", {"body":"BuildMedic diagnosis attached"})
            outcome="pr_opened"
        report=f"# BuildMedic report\n\n- Classification: **{category}**\n- Outcome: **{outcome}**\n- Mode: mock (cost $0)\n"
    except GuardError as e:
        report=f"# BuildMedic report\n\nStopped safely: `{e}`\n"
    (run_dir/"report.md").write_text(report, encoding="utf-8")
    trace.add("run_finished", {}, "ok")
    return run_dir
