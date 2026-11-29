"""STOP-label guard used before write actions."""
from .core import GuardError

def stop_label_active(issues: list[dict]) -> bool:
    return any(i.get('state')=='open' and any(l.get('name')=='STOP' for l in i.get('labels',[])) for i in issues)

def enforce_stop_label(safety, issues: list[dict]):
    if stop_label_active(issues):
        safety.trace.add('killed', {'reason':'STOP label on open issue'}, 'stopped')
        raise GuardError('STOP label active')
