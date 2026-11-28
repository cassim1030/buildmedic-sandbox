"""Safe core-loop planning: API actions are allowlisted and never merged."""
from __future__ import annotations
from pathlib import Path
from .core import Trace, Safety, classify

def plan_fix(root: Path, run_id: int, log: str):
    out=root/'traces'/f'run-{run_id}.jsonl'; trace=Trace(out); safety=Safety(root,trace)
    trace.add('trigger',{'run_id':run_id},'detected')
    category=classify(log); trace.add('classify',{'category':category},'ok')
    if category == 'lint' and 'exit 1' in log:
        safety.before_api('open_issue',{'title':f'Workflow {run_id} has intentional lint exit 1'})
        trace.add('disposition',{'type':'issue','reason':'workflow fix requires maintainer'},'ok')
        return 'issue', out
    branch=f'buildmedic/fix-{run_id}'; safety.before_api('create_branch',{'branch':branch})
    trace.add('commit_fix',{'branch':branch},'planned')
    safety.before_api('open_pr',{'head':branch,'base':'main'}); trace.add('ci_result',{'run_id':run_id},'pending')
    return 'fix_pr', out
