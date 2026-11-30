# Agent notes

BuildMedic is implemented with Python 3.12 and the standard library only.
The development agent used for this bootstrap was Codex 6.2 Astra.
Later development was assisted by DeepSeek Harness (a general coding
agent, including its Kimi model); that assistance wrote code only.
BuildMedic itself, at runtime, uses the rule path in buildmedic/run.py:
it classifies failures with rules, fixes only a dependency import by
matching the misspelled name against sys.stdlib_module_names, and never
calls a model to open a PR. No model call is made in `cli run`.

`cli run` (real mode): `python -m buildmedic.cli run --repo cassim1030/buildmedic-sandbox`
reads the latest failed workflow run, classifies it, and either opens a
fix PR on `buildmedic/fix-<run_id>` (dependency + ModuleNotFoundError
only, verified locally first) or opens an issue. Credentials come from
environment variables or `--env-file <path>`; the .env file must live
outside the repo workspace, never in deepseek-harness/default-workspace.

Safety invariants are enforced in code: GitHub calls are allowlisted, writes
may target only `buildmedic/*` branches, main is never pushed or merged, and
kill/budget checks run before every API call.
