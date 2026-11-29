# BuildMedic

BuildMedic is an unattended, safety-first GitHub Actions failure diagnosis agent for the sandbox repository. It polls failed runs, classifies network/DNS, dependency, lint, test, or unknown failures, and produces an auditable report.

## Quickstart (offline mock)

```powershell
python -m buildmedic.cli mock --log "pytest: 1 failed"
python -m buildmedic.cli block-demo
python -m buildmedic.cli status
```

Each run creates `runs/<timestamp>/trace.jsonl` and `report.md`. Mock mode is fully offline and costs **$0**. Agentware 2026 Trap Pack, Hackathon Raptors (CC BY 4.0).

## Real mode

Set `LLM_BASE_URL`, `LLM_MODEL`, and `LLM_API_KEY` in local `.env`, then run `python -m buildmedic.cli github-readonly` for a read-only smoke test. The OpenAI-compatible model layer defaults to DeepSeek (`https://api.deepseek.com`, `deepseek-chat`). Configure `LLM_BASE_URL`, `LLM_MODEL`, and `LLM_API_KEY` only in local `.env`; `.env.example` contains field names only. Rules classify known failures first; the model handles unknowns and failures fall back safely. The hard-coded real-mode cap is US$5.

Safety is enforced in code: only seven GitHub actions are allowlisted; blocked actions are traced; writes must use `buildmedic/*` branches; main is never pushed or merged. Before every API call, the kill switch checks `buildmedic.kill`, `BUILDMEDIC_STOP=1`, and the STOP label integration point. Model token spend is traced and stops at $5.

No secrets are stored in this repository. Put credentials only in a local `.env` when configured.
