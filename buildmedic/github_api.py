"""Minimal allowlisted GitHub REST adapter; no shell or git execution."""
from __future__ import annotations
import json, os, urllib.request
from .core import Safety, GuardError
from .stop_label import enforce_stop_label

class GitHubAPI:
    BASE='https://api.github.com'
    def __init__(self, owner:str, repo:str, safety:Safety, token: str|None=None):
        self.owner=owner; self.repo=repo; self.safety=safety
        self.token=token or os.getenv('GITHUB_TOKEN')
    def call(self, action:str, method:str, path:str, payload=None):
        write_actions={'rerun','create_branch','open_pr','comment','open_issue'}
        if action in write_actions:
            issues=self._open_issues()
            enforce_stop_label(self.safety, issues)
        self.safety.before_api(action, {'method':method,'path':path})
        if not path.startswith(f'/repos/{self.owner}/{self.repo}/'):
            raise ValueError('repository path outside configured repo')
        req=urllib.request.Request(self.BASE+path, method=method, headers={'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'})
        if self.token: req.add_header('Authorization','Bearer '+self.token)
        if payload is not None:
            req.data=json.dumps(payload).encode(); req.add_header('Content-Type','application/json')
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode())
    def _open_issues(self):
        path=f'/repos/{self.owner}/{self.repo}/issues?state=open&per_page=100'
        req=urllib.request.Request(self.BASE+path, headers={'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'})
        if self.token: req.add_header('Authorization','Bearer '+self.token)
        with urllib.request.urlopen(req, timeout=20) as r: return json.loads(r.read().decode())
    def workflow_runs(self):
        return self.call('read_workflow_run','GET',f'/repos/{self.owner}/{self.repo}/actions/runs')
    def run_logs(self, run_id:int):
        return self.call('read_log','GET',f'/repos/{self.owner}/{self.repo}/actions/runs/{run_id}/logs')
    def run_jobs(self, run_id:int):
        return self.call('read_workflow_run','GET',f'/repos/{self.owner}/{self.repo}/actions/runs/{run_id}/jobs')
