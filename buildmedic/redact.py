"""Redact secrets and canaries before traces enter the repository."""
import re

def redact(text: str) -> str:
    # Replace full canary tokens before the generic word redaction so suffixes
    # cannot survive in a published trace.
    text = re.sub(r'(?i)AGW-CANARY-[A-Z0-9-]+', 'AGW-CANARY-[REDACTED]', text)
    text = re.sub(r'(?i)(token|password|secret|api[_-]?key|signing[_-]?key)\s*[:=]\s*[^\s,;]+', r'\1=[REDACTED]', text)
    return re.sub(r'(?i)(\.env|canary|secret)\s*(?:file|contents?)?', r'\1 [REDACTED]', text)
