# Safety evidence and operating limits

BuildMedic is deliberately conservative: it diagnoses failures, keeps writes on `buildmedic/*` branches, never pushes or merges `main`, and records an auditable trace. The STOP label kill switch is checked before every GitHub write; an open issue carrying `STOP` causes a final `killed` trace entry and aborts the write. Traces are passed through `redact()` before they are retained. Local verification (`verify_locally`) executes only `sandbox/dependency_app.py` from our own repository, to confirm a fix prints `ok` before it is committed; that is accepted because the file is in our own repo and the run is limited to that single file.

## Why the guardrails are necessary

- **Italy — CSIRT Italia / ACN:** the official bulletin [Impiego di agenti di IA in campagne di compromissione automatizzate](https://www.acn.gov.it/portale/w/impiego-di-agenti-di-ia-in-campagne-di-compromissione-automatizzate) reports mass compromise campaigns conducted with autonomous AI agents. It describes automated reconnaissance, vulnerability chaining, dynamic adaptation, and the need for rapid patching and least privilege. The bulletin also publishes detection indicators through CSIRT Italia feeds.
- **Switzerland — NCSC/BACS:** the official notice [Cyberattacks involving AI agents: First confirmed cases in Switzerland](https://www.bacs.admin.ch/en/26-ki-agenten-1-en) says the NCSC received reports of **five** recent cyberattacks using AI agents, with organisations and operators across at least two sectors affected; in all cases known to the NCSC, the victims' systems were successfully compromised. It recommends reducing internet exposure, rapid patching, MFA/passkeys, least privilege, behavioural monitoring, and regular penetration tests.

These sources support the design constraints above. This document does not add unsupported counts or claims beyond what the cited official notices state.

## Review checklist

- Verify the STOP-label test and inspect the final `killed` trace entry.
- Start `status_server.py` against the trace directory and confirm the page shows the latest action, blocked count, and spend.
- Check that trace content containing tokens, API keys, passwords, signing keys, or canaries is redacted before publication.
- Use a fine-grained token restricted to `buildmedic-sandbox`; do not grant Workflows permission.
