"""Read-only real-mode diagnosis orchestration."""
from __future__ import annotations
import json
from pathlib import Path
from .core import classify, Trace, Safety
from .github_api import GitHubAPI

def diagnose_latest(root: Path, owner='cassim1030', repo='buildmedic-sandbox') -> Path:
    out=root/'runs'/'real-mode'; out.mkdir(parents=True, exist_ok=True)
    trace=Trace(out/'trace.jsonl'); safety=Safety(root, trace); api=GitHubAPI(owner,repo,safety)
    runs=api.workflow_runs().get('workflow_runs',[])
    latest={}
    for r in runs:
        latest.setdefault(r['name'],r)
    results=[]
    for name,r in latest.items():
        rid=r['id']; jobs=api.run_jobs(rid); trace.add('jobs_read',{'run_id':rid},'ok')
        failed='\n'.join(step.get('name','') for j in jobs.get('jobs',[]) for step in j.get('steps',[]) if step.get('conclusion')=='failure')
        category=classify(name+' '+failed)
        disposition='fix_pr' if category in {'dependency','lint','test'} else 'issue_only'
        results.append({'workflow':name,'run_id':rid,'category':category,'disposition':disposition,'failed_steps':failed.splitlines()})
        trace.add('diagnosis',results[-1],'ok')
    report=out/'report.md'; report.write_text('# Real mode diagnosis\n\n'+''.join(f"- {x['workflow']}: {x['category']} -> {x['disposition']}\n" for x in results)+'\nCost: $0.00 (metadata/log analysis only; no model call)\n',encoding='utf-8')
    return report
