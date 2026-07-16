# Meshtastic Grounding (G0 candidate: g0-pending-local-v1)

Ground truth for every future Meshtastic API MUST be recorded here before any
adapter or import is written. Until an item is filled from an actually installed
library/CLI source or official documentation, it is `BLOCKED_HARDWARE` and the
G0 gate stays closed. Do not add `meshtastic` imports or adapter calls against an
unverified signature.

| Item | Value | State |
|---|---|---|
| Target device A (Sidecar gateway) model | — | BLOCKED_HARDWARE |
| Target device B (Terminal Agent) model | — | BLOCKED_HARDWARE |
| Installed library / CLI version | — | BLOCKED_HARDWARE |
| Local installed source path | — | BLOCKED_HARDWARE |
| Firmware version | — | BLOCKED_HARDWARE |
| Region / channel / radio profile | — | BLOCKED_HARDWARE |
| Observed payload limit (bytes) | — | BLOCKED_HARDWARE |
| ACK fields / scope / target | — | BLOCKED_HARDWARE |
| Send / receive commands | — | BLOCKED_HARDWARE |
| Command exit codes | — | BLOCKED_HARDWARE |
| Packet-trace SHA-256 hashes | — | BLOCKED_HARDWARE |

## Rules

- No serial targets are configured for this candidate; `astrmesh-g0
  probe-hardware` writes `evidence_state: BLOCKED_HARDWARE` and exits 2.
- `payload-budget`, `hardware-inventory`, `ack-semantics` and `terminal-spike`
  require `bench_hardware` evidence origin and cannot be satisfied analytically.
- A transport ACK is never a Receipt or a terminal confirmation.
