# Changelog

All notable changes to this project are documented here. Format loosely
follows [Keep a Changelog](https://keepachangelog.com/); versions follow
[SemVer](https://semver.org/).

## [0.1.0.dev1]

First development snapshot. AstrMesh lands as an offline-first event
collaboration core plus a deliberately honest G0 evidence gate — a standalone
`astrmesh` package (src-layout, Python >= 3.12, AGPL-3.0-or-later), packaged as
an importable library with an `astrmesh-g0` command-line entry point. There is
no chat-bot plugin, no MCP server, and no disaster-relief deployment: this is
an independent Yanvo technical reserve held at the gate on purpose.

### Added

- **`evidence/` — an independent G0 manifest verifier** (`verify_g0_manifest`)
  that forbids self-certification. Every referenced evidence file must exist
  and every recorded SHA-256 must match; the `generator` and `approver` must
  resolve to two distinct active actors in a tracked roster. Ships closed JSON
  Schemas for both the v1 manifest and the signed v2 manifest.
- **Ed25519 signed-approval (manifest v2)**: a `G0_PASS` requires a valid
  Ed25519 signature over the manifest from an independent approver, verified
  with `cryptography`. Approvals that are missing, malformed, or signed by the
  generator are rejected.
- **`auth/` — an actor registry with default-deny grants**: exact
  `area × action × environment` grants, where roles never imply grants. Backs
  the "two distinct actors" and approver-identity checks with a fail-closed
  latch that blocks any PASS until a valid signed approval exists.
- **Fail-closed G0 candidate**: `profiles/g0-candidate.json` is registered as a
  `G0_CANDIDATE` and stays honestly closed. No `active-g0.json` is written and
  no PASS is fabricated to look "done".
- **`eventgrid/` — the persistence core**: canonical event revisions, a
  deterministic merge / conflict-resolution rule, an append-only audit log and
  an atomic **Outbox**, all persisted in one SQLite runtime database.
- **`sidecar/` — an independent transport ledger** (inbox dedup, delivery
  jobs, attempts, observations) that never shares a transaction with EventGrid,
  keeping domain state and transport state separately recoverable.
- **`g0/` — candidate profiles, the `astrmesh-g0` CLI** (`verify` /
  `probe-hardware` / `show`) and a hardware probe. `astrmesh-g0 verify
  --candidate profiles/g0-candidate.json` exits `2` — the correct
  `BLOCKED_HARDWARE` result before any real radio is attached.
- **`contracts/`** — versioned, closed JSON Schemas for the G0 manifest (v1 and
  signed v2), code tables, the actor registry and Sidecar v0; plus supporting
  `storage`, `runtime` and `common` modules.
- Core dependency: `cryptography` (Ed25519 approval verification). Dev tooling:
  `ruff`, `pyright`, `pytest`, `pre-commit`, wired to the four required checks
  (`uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright`,
  `uv run pytest`).

### Known limitations

- **No real `G0_PASS` is possible yet.** The gate is intentionally
  `BLOCKED_HARDWARE`: a genuine pass requires on-target radio evidence produced
  on real hardware **and** an independent Ed25519-signed approval from an actor
  distinct from the generator. Neither exists at this pre-hardware stage, and
  the verifier is built to refuse — not fake — a pass until both do.
- This is a pre-hardware development snapshot (`0.1.0.dev1`). Public APIs
  (`astrmesh.evidence`, `astrmesh.eventgrid`, `astrmesh.sidecar`,
  `astrmesh.g0`, `astrmesh.auth`, `astrmesh.contracts`) may still change before
  a stable `0.1.0`.
