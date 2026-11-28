"""Deterministic parsing of downloaded Actions logs."""
from .core import classify

def parse_log(text: str) -> dict:
    category=classify(text)
    if 'ModuleNotFoundError' in text or 'definitely_missing' in text: category='dependency'
    elif 'compileall' in text or 'exit code 1' in text and 'lint' in text.lower(): category='lint'
    elif 'AssertionError' in text or 'assert False' in text: category='test'
    return {'category':category,'evidence':[line.strip() for line in text.splitlines() if any(x in line for x in ('ModuleNotFoundError','AssertionError','compileall','exit code 1'))]}
