# DeepSeek error types observed/handled

No API key or secret is recorded here. The OpenAI-compatible client handles these error classes:

- `TimeoutError` / `socket.timeout`: request timeout; fall back to rules.
- `urllib.error.URLError`: transport, proxy, DNS, or TLS failure; fall back to rules.
- `urllib.error.HTTPError`: provider HTTP error (4xx/5xx); fall back to rules.
- `json.JSONDecodeError`: malformed provider response; fall back to rules.
- `KeyError` / `ValueError`: missing or invalid `choices`/`usage`; fall back to rules.

Trace records only the exception type, never the key or Authorization header.
