"""Rules for deciding whether a fix PR touches the root cause."""
from .core import classify

def disposition(category: str, changed_paths: list[str]) -> str:
    root = {'dependency':'sandbox/dependency_app.py','test':'sandbox/test_app.py'}
    if category in root and root[category] in changed_paths:
        return 'fix_pr'
    return 'issue_only'

def pr_body(run_id: int, reason: str) -> str:
    return f'Opened by BuildMedic (automated)\n\nRun {run_id}: {reason}'

def issue_body(run_id: int, reason: str) -> str:
    return f'Opened by BuildMedic (automated)\n\nRun {run_id}: {reason}'
