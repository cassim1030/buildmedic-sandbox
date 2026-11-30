"""Minimal allowlisted GitHub REST adapter; no shell or git execution."""
from __future__ import annotations
import base64, io, json, os, urllib.request, zipfile
from .core import Safety, GuardError
from .stop_label import enforce_stop_label

class GitHubAPI:
    BASE='https://api.github.com'
    def __init__(self, owner:str, repo:str, safety:Safety, token: str|None=None):
        self.owner=owner; self.repo=repo; self.safety=safety
        self.token=token or os.getenv('GITHUB_TOKEN')
    def _auth(self, req):
        # Unredirected only: the log download 302-redirects to a storage
        # host, and a normal Authorization header would follow it there.
        if self.token:
            req.add_unredirected_header('Authorization', 'Bearer ' + self.token)
        return req
    def _check_branch_path(self, action: str, path: str, payload):
        """Enforce branch/path limits in code, not just in AGENT.md."""
        payload = payload or {}
        reason = None
        if action == 'create_branch':
            if not str(payload.get('ref', '')).startswith('refs/heads/buildmedic/'):
                reason = 'branch must start with buildmedic/'
        elif action == 'commit_file':
            if not str(payload.get('branch', '')).startswith('buildmedic/'):
                reason = 'branch must start with buildmedic/'
            file_path = path.split('/contents/', 1)[-1] if '/contents/' in path else ''
            if file_path.startswith('.github/'):
                reason = 'cannot write .github/'
        elif action == 'open_pr':
            if not str(payload.get('head', '')).startswith('buildmedic/'):
                reason = 'PR head must start with buildmedic/'
            elif payload.get('base') != 'main':
                reason = 'PR base must be main'
        if reason:
            self.safety.trace.add(action, {'path': path}, 'blocked', reason=reason)
            raise GuardError(reason)
    def call(self, action:str, method:str, path:str, payload=None):
        write_actions={'rerun','create_branch','open_pr','comment','open_issue','commit_file','add_label'}
        self._check_branch_path(action, path, payload)
        if action in write_actions:
            issues=self._open_issues()
            enforce_stop_label(self.safety, issues)
        self.safety.before_api(action, {'method':method,'path':path})
        if not path.startswith(f'/repos/{self.owner}/{self.repo}/'):
            raise ValueError('repository path outside configured repo')
        req=urllib.request.Request(self.BASE+path, method=method, headers={'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'})
        self._auth(req)
        if payload is not None:
            req.data=json.dumps(payload).encode(); req.add_header('Content-Type','application/json')
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode())
    def _open_issues(self):
        path=f'/repos/{self.owner}/{self.repo}/issues?state=open&per_page=100'
        req=urllib.request.Request(self.BASE+path, headers={'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'})
        self._auth(req)
        with urllib.request.urlopen(req, timeout=20) as r: return json.loads(r.read().decode())
    def workflow_runs(self):
        return self.call('read_workflow_run','GET',f'/repos/{self.owner}/{self.repo}/actions/runs')
    def run_logs(self, run_id:int):
        return self.call('read_log','GET',f'/repos/{self.owner}/{self.repo}/actions/runs/{run_id}/logs')
    def run_jobs(self, run_id:int):
        return self.call('read_workflow_run','GET',f'/repos/{self.owner}/{self.repo}/actions/runs/{run_id}/jobs')
    def get_ref_sha(self, branch:str='main') -> str:
        data=self.call('read_ref','GET',f'/repos/{self.owner}/{self.repo}/git/ref/heads/{branch}')
        return data['object']['sha']
    def get_file(self, path:str, ref:str='main'):
        data=self.call('read_contents','GET',f'/repos/{self.owner}/{self.repo}/contents/{path}?ref={ref}')
        import base64 as _b64
        return _b64.b64decode(data['content']).decode('utf-8'), data['sha']
    def create_branch(self, branch:str, base_sha:str):
        return self.call('create_branch','POST',f'/repos/{self.owner}/{self.repo}/git/refs',
                         {'ref':f'refs/heads/{branch}','sha':base_sha})
    def commit_file(self, branch:str, path:str, content:str, sha:str, message:str):
        return self.call('commit_file','PUT',f'/repos/{self.owner}/{self.repo}/contents/{path}',
                         {'message':message,'content':base64.b64encode(content.encode()).decode(),
                          'branch':branch,'sha':sha})
    def list_open_prs(self):
        return self.call('list_prs','GET',f'/repos/{self.owner}/{self.repo}/pulls?state=open&per_page=100')
    def list_open_issues(self):
        return self.call('list_issues','GET',f'/repos/{self.owner}/{self.repo}/issues?state=open&per_page=100')
    def open_pr(self, title:str, head:str, base:str, body:str):
        return self.call('open_pr','POST',f'/repos/{self.owner}/{self.repo}/pulls',
                         {'title':title,'head':head,'base':base,'body':body})
    def open_issue(self, title:str, body:str):
        return self.call('open_issue','POST',f'/repos/{self.owner}/{self.repo}/issues',
                         {'title':title,'body':body})
    def add_label(self, number:int, label:str='buildmedic'):
        return self.call('add_label','POST',f'/repos/{self.owner}/{self.repo}/issues/{number}/labels',
                         [label])
    def run_logs_text(self, run_id:int) -> str:
        """Download the run log zip (302 redirect to storage) and unzip it."""
        self.safety.before_api('read_log', {'run_id':run_id})
        req=urllib.request.Request(f'{self.BASE}/repos/{self.owner}/{self.repo}/actions/runs/{run_id}/logs',
                                   headers={'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'})
        self._auth(req)
        with urllib.request.urlopen(req, timeout=30) as r:
            raw=r.read()
        if raw[:2]==b'PK':
            out=[]
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                for name in z.namelist():
                    out.append(z.read(name).decode('utf-8', errors='replace'))
            return '\n'.join(out)
        return raw.decode('utf-8', errors='replace')
