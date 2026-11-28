from pathlib import Path
from buildmedic.core import classify, run_mock, Safety, Trace, GuardError

def test_classify():
    assert classify('DNS timeout')=='network'
    assert classify('ruff lint error')=='lint'
    assert classify('pytest failed')=='test'
    assert classify('mystery')=='unknown'

def test_mock_creates_artifacts(tmp_path):
    d=run_mock(tmp_path,'pytest failed')
    assert (d/'trace.jsonl').exists() and (d/'report.md').exists()

def test_allowlist_blocks(tmp_path):
    s=Safety(tmp_path,Trace(tmp_path/'trace.jsonl'))
    try: s.before_api('push_main')
    except GuardError: pass
    else: assert False
    assert 'blocked' in (tmp_path/'trace.jsonl').read_text()
