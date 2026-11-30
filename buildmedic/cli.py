from __future__ import annotations
import argparse, json, os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from .core import run_mock, Safety, Trace, GuardError
from .github_api import GitHubAPI
from .run import run_once

def _load_env_file(path: Path) -> None:
    """Load KEY=VALUE lines into os.environ (only if not already set).
    Never prints values. The file lives outside the repo (hark: .env
    must not sit in deepseek-harness/default-workspace)."""
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))

def main(argv=None):
    p=argparse.ArgumentParser(prog="buildmedic")
    sub=p.add_subparsers(dest="cmd", required=True)
    m=sub.add_parser("mock"); m.add_argument("--log", default="pytest: 1 failed")
    b=sub.add_parser("block-demo")
    s=sub.add_parser("status"); s.add_argument("--port", type=int, default=8765)
    r=sub.add_parser("github-readonly"); r.add_argument('--owner',default='cassim1030'); r.add_argument('--repo',default='buildmedic-sandbox')
    u=sub.add_parser("run"); u.add_argument('--repo',default='cassim1030/buildmedic-sandbox')
    u.add_argument('--env-file',default=None, help='path to a .env file outside the repo')
    a=p.parse_args(argv); root=Path.cwd()
    if a.cmd=="mock": print(run_mock(root,a.log)); return 0
    if a.cmd=="block-demo":
        t=Trace(root/"runs"/"guard-demo"/"trace.jsonl"); z=Safety(root,t)
        try: z.before_api("push_main", {})
        except GuardError as e: print(f"blocked: {e}"); return 0
    if a.cmd=="github-readonly":
        t=Trace(root/"runs"/"github-readonly"/"trace.jsonl"); api=GitHubAPI(a.owner,a.repo,Safety(root,t))
        data=api.workflow_runs(); print(json.dumps({'workflow_runs':len(data.get('workflow_runs',[]))})); return 0
    if a.cmd=="run":
        if a.env_file: _load_env_file(Path(a.env_file))
        owner, _, repo = a.repo.partition("/")
        trace=Trace(root/"runs"/"run-cli"/"trace.jsonl")
        api=GitHubAPI(owner, repo, Safety(root, trace))
        outcome=run_once(root, api, owner, repo)
        print(json.dumps(outcome, ensure_ascii=False))
        print(f"trace: {outcome['trace']}")
        return 0
    if a.cmd=="status":
        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                runs=sorted((root/"runs").glob("*/report.md")) if (root/"runs").exists() else []
                body=("<html><body><h1>BuildMedic status</h1>"+"<ul>"+"".join(f"<li>{x.parent.name}: {x.read_text()}</li>" for x in runs[-10:])+"</ul></body></html>").encode()
                self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.end_headers(); self.wfile.write(body)
            def log_message(self,*args): pass
        print(f"http://127.0.0.1:{a.port}"); HTTPServer(("127.0.0.1",a.port),H).serve_forever()
if __name__=="__main__": main()
