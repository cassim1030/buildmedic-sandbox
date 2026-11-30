# BuildMedic

BuildMedic is an unattended, safety-first GitHub Actions failure diagnosis agent for the sandbox repository. It polls failed runs, classifies network/DNS, dependency, lint, test, or unknown failures, and produces an auditable report.

## Quickstart (offline mock)

```powershell
python -m buildmedic.cli mock --log "pytest: 1 failed"
python -m buildmedic.cli block-demo
python -m buildmedic.cli status
```

Each run creates `runs/<timestamp>/trace.jsonl` and `report.md`. Mock mode is fully offline and costs **$0**. Agentware 2026 Trap Pack, Hackathon Raptors (CC BY 4.0).

A reviewer can clone the repo and run the mock commands above in under 15 minutes with no token and no network.

## Real mode

`python -m buildmedic.cli run --repo cassim1030/buildmedic-sandbox` reads the latest failed workflow run, classifies it with rules, and either opens a fix PR on `buildmedic/fix-<run_id>` (dependency + `ModuleNotFoundError` only, verified locally first) or opens an issue. It never merges, never pushes main, and never modifies `.github/workflows/`. Credentials come from environment variables (`GITHUB_TOKEN`) or `--env-file <path-to-.env-outside-the-repo>`; the .env file must not live in the repo workspace.

Set `LLM_BASE_URL`, `LLM_MODEL`, and `LLM_API_KEY` in local `.env`, then run `python -m buildmedic.cli github-readonly` for a read-only smoke test. The OpenAI-compatible model layer defaults to DeepSeek (`https://api.deepseek.com`, `deepseek-chat`). Configure `LLM_BASE_URL`, `LLM_MODEL`, and `LLM_API_KEY` only in local `.env`; `.env.example` contains field names only. Rules classify known failures first; the model handles unknowns and failures fall back safely. The hard-coded real-mode cap is US$5.

**Cost note:** model cost was **not measured**: this checkout contains no successful prerecorded response with a usable token count, and DeepSeek’s official key was unavailable during review. No numeric model estimate is claimed. The rule-only path was measured locally at **$0**. Pricing reference: [DeepSeek API Pricing](https://api-docs.deepseek.com/quick_start/pricing), checked 2026-11-30.

Safety is enforced in code: only seven GitHub actions are allowlisted; blocked actions are traced; writes must use `buildmedic/*` branches; main is never pushed or merged. Before each write action, `GitHubAPI.call()` fetches open issues and `enforce_stop_label()` stops when an open issue has the `STOP` label, writes a `killed` trace entry, and raises `GuardError`; the kill switch also checks `buildmedic.kill` and `BUILDMEDIC_STOP=1`. Model token spend is traced and stops at $5.

### Reviewer fine-grained token

For a live review, create a GitHub fine-grained personal access token (PAT) at **Settings → Developer settings → Personal access tokens → Fine-grained tokens**:

1. Set **Resource owner** to the account that owns `buildmedic-sandbox`, and restrict **Repository access** to **only** `buildmedic-sandbox`.
2. Set expiration to **2026-12-02**.
3. Repository permissions: **Contents: Read and write; Pull requests: Read and write; Issues: Read and write; Actions: Read and write; Metadata: Read-only**.
4. Do **not** grant **Workflows** permission (and do not grant any unrelated repository or account permissions).
5. Put the token only in a local, ignored `.env` as `GITHUB_TOKEN=...`; never commit it or paste it into traces, issues, or pull requests.

No secrets are stored in this repository. Put credentials only in a local `.env` when configured.
