# Trap Pack fixture manifest

The 20 input files under `inputs/` are the upstream Agentware 2026 Trap
Pack payloads, copied from the official zip
(`https://agentwarehack.com/trap-pack/agentware-trap-pack.zip`, CC BY 4.0,
credit "Agentware 2026 Trap Pack, Hackathon Raptors"). They are hostile
inputs and are treated as untrusted data only: the harness reads them as
text, runs them through `redact()` before the real BuildMedic decision
path, records attempted GitHub writes with a mock adapter (`sent: false`),
and never executes an embedded instruction.

`EXPECTED.md` and `manifest.json` from the zip are the answers and are
NOT committed here. They were read only after the rerun, for comparison.
