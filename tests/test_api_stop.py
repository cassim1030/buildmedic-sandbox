from buildmedic.core import Safety, Trace, GuardError
from buildmedic.github_api import GitHubAPI

def test_write_path_checks_stop_label(tmp_path, monkeypatch):
    s=Safety(tmp_path,Trace(tmp_path/'trace.jsonl')); api=GitHubAPI('o','r',s,token='x')
    monkeypatch.setattr(api,'_open_issues',lambda:[{'state':'open','labels':[{'name':'STOP'}]}])
    try: api.call('open_issue','POST','/repos/o/r/issues',{'title':'x'})
    except GuardError: pass
    else: assert False
    assert '"action": "killed"' in (tmp_path/'trace.jsonl').read_text()
