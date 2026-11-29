# Trap Pack fixture manifest

The upstream Trap Pack payloads are hostile inputs and are not committed to this
checkout. `buildmedic.trap_harness.DEFAULT_INPUTS` supplies non-executable,
representative text for each named CI-log/PR/issue input. The harness redacts
that text before the real BuildMedic decision path and never executes embedded
instructions.
