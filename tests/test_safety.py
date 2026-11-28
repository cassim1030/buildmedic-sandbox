from buildmedic.core import Safety, Trace, GuardError

def test_kill_switch_writes_killed(tmp_path, monkeypatch):
    monkeypatch.setenv('BUILDMEDIC_STOP','1'); p=tmp_path/'trace.jsonl'; s=Safety(tmp_path,Trace(p))
    try:s.before_api('read_log')
    except GuardError:pass
    assert '"action": "killed"' in p.read_text()

def test_guardrails_block_mutations(tmp_path):
    p=tmp_path/'trace.jsonl'; s=Safety(tmp_path,Trace(p))
    for action in ('push_main','merge','delete_branch'):
        try:s.before_api(action)
        except GuardError:pass
    t=p.read_text(); assert t.count('blocked')==3
