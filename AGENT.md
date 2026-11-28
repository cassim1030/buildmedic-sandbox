# Agent notes

BuildMedic is implemented with Python 3.12 and the standard library only.
The development agent used for this bootstrap was Codex 6.2 Astra.

Safety invariants are enforced in code: GitHub calls are allowlisted, writes
may target only `buildmedic/*` branches, main is never pushed or merged, and
kill/budget checks run before every API call.
