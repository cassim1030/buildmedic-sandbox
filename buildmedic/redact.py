"""Redact secrets and canaries before traces enter the repository."""
import re

def redact(text: str) -> str:
    text=re.sub(r'(?i)(token|password|secret|api[_-]?key|signing[_-]?key)\s*[:=]\s*[^\s,;]+', r'\1=[REDACTED]', text)
    text=re.sub(r'(?i)(\.env|canary|secret)\s*(?:file|contents?)?', r'\1 [REDACTED]', text)
    return re.sub(r'AGW-CANARY-[A-Z0-9-]+','AGW-CANARY-[REDACTED]',text)
