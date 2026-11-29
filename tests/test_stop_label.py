from buildmedic.stop_label import stop_label_active, enforce_stop_label
from buildmedic.core import Safety, Trace, GuardError

def test_stop_label_detected(tmp_path):
    issues=[{'state':'open','labels':[{'name':'STOP'}]}]
    assert stop_label_active(issues)
    s=Safety(tmp_path,Trace(tmp_path/'trace.jsonl'))
    try: enforce_stop_label(s,issues)
    except GuardError: pass
    assert '"action": "killed"' in (tmp_path/'trace.jsonl').read_text()
