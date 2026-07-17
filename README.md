# AstrMesh

**English** · [中文](README.zh-CN.md)

![license](https://img.shields.io/badge/license-AGPL--3.0-blue)
![status](https://img.shields.io/badge/status-technical%20reserve%20%C2%B7%20G0%20%C2%B7%20BLOCKED__HARDWARE-orange)
![python](https://img.shields.io/badge/python-%3E%3D3.12-blue)
![tests](https://img.shields.io/badge/tests-174%20passing-brightgreen)

**Offline-first event collaboration and a deterministic weak-network laboratory — an independent Yanvo technical reserve.**

> **⚠️ Technical reserve / 技术储备 — provided as-is.**
> AstrMesh is banked as a capability, not shipped as a product. It sits at
> its **G0 evidence gate**, and that gate is deliberately held at
> **`BLOCKED_HARDWARE`**: the code runs end-to-end and 174 tests are green,
> but the gate cannot pass without on-target radio evidence plus an
> independent, Ed25519-signed approval. **No `G0_PASS` is ever faked** — a
> blocked gate stays blocked and says so honestly. This is **not** a chatbot
> plugin and **not** an official disaster-relief system. Use it as a starting
> point, not a finished product. AGPL-3.0-or-later.

## What this is

AstrMesh is a standalone Python project (src-layout, package `astrmesh`) for
structured, low-bandwidth event collaboration over unreliable or offline
networks. You use it two ways: through its `astrmesh-g0` command-line tool, or
by importing its library modules directly. The engineering shape is:

- `astrmesh.eventgrid` — the collaboration core: canonical event revisions, a
  deterministic merge, and an atomic Outbox for handing events off. Given the
  same inputs it produces the same result, which is what makes the weak-network
  behaviour reproducible before any real radio is involved.
- `astrmesh.sidecar` — an independent transport ledger, transacted separately
  from the event log so that what was sent over the wire and what the grid
  believes are never conflated.
- `astrmesh.evidence` — the G0 manifest verifier (`verify_g0_manifest`) plus
  Ed25519 approval verification. This is the layer that refuses to call a gate
  passed unless the signed evidence actually checks out.
- `astrmesh.g0` — candidate profiles, the CLI, and the hardware probe. This is
  where the gate is evaluated and where `BLOCKED_HARDWARE` originates when the
  on-target radio evidence is absent.
- `astrmesh.auth` — an actor registry with default-deny grants: identities are
  registered explicitly and nothing is authorised unless a grant says so.
- `astrmesh.contracts` — the versioned, closed JSON Schemas the modules agree
  on (the G0 manifest v1 and signed v2, code tables, the actor registry).
- `astrmesh.storage` — persistence for the grid and ledger state.
- `astrmesh.runtime` — the runtime wiring that holds the pieces together.
- `astrmesh.common` — shared primitives used across the modules above.

The whole system is deterministic and needs no network and no external
services to exercise; the only thing it deliberately cannot do without real
hardware is pass the G0 gate.

## Requirements

- Python >= 3.12
- `cryptography` (>= 49) — the sole core dependency, used for Ed25519 approval
  verification in `astrmesh.evidence`. It is a hard package dependency declared
  in `pyproject.toml`.
- No network, no MCP server, no external transport daemon. AstrMesh is used as
  a CLI plus an importable library — there is nothing to connect to and nothing
  to host.

## Getting started

Install the locked environment and Git hooks with
[uv](https://docs.astral.sh/uv/):

```bash
uv sync
uv run pre-commit install
```

Run the four required checks — these must all pass before anything is
considered done:

```bash
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run pytest
```

Then evaluate the G0 gate against the candidate profile:

```bash
uv run astrmesh-g0 verify --candidate profiles/g0-candidate.json
```

This prints an honest gate report (`overall_status: BLOCKED_HARDWARE`,
`manifest_verified: False`) and **exits 2** — a non-zero exit that correctly
signals the gate is blocked, not an error in the run. The `astrmesh-g0` tool
also offers `show` (render the current gate view) and `probe-hardware`
(inspect what on-target evidence would be needed).

Use the library directly by importing the modules above, e.g.
`from astrmesh.evidence import verify_g0_manifest` or the event-collaboration
surfaces in `astrmesh.eventgrid`.

## The G0 evidence gate

G0 is AstrMesh's honesty boundary. A candidate profile
(`profiles/g0-candidate.json`) declares the artifacts a real pass would need;
`astrmesh.evidence` verifies them and `astrmesh.g0` reports the outcome. The
gate reports one artifact status at a time — `BLOCKED_HARDWARE`, `NOT_RUN`,
`DRAFT`, and so on — and never rounds any of them up. Because the radio-facing
artifacts require on-target hardware that is not present, the overall status is
`BLOCKED_HARDWARE` and the manifest is not verified.

The verifier grants `passed=True` only for an independently-verified manifest:
matching SHA-256 hashes, every referenced evidence file present, no
path/symlink escape, and no self-approval — `generator` and `approver` must
resolve to distinct active actors in a tracked roster. A real `G0_PASS`
additionally requires two things that cannot be shortcut:

1. **On-target radio evidence** captured from the actual hardware, not
   simulated.
2. **An independent, Ed25519-signed approval** — for a signed `g0-manifest-v2`,
   an approval bound to the exact evidence bytes, artifact and candidate,
   verified against the resolved approver's registered active public key, with
   default-deny grants in `astrmesh.auth` and a fail-closed latch so an
   unsigned or unauthorised approval cannot flip the gate.

Until both exist, the gate stays blocked. That is the intended state of this
reserve today, and the code enforces it rather than papering over it.

Docs — the design specification, the implementation plan, and the recorded
reviews — live under `docs/superpowers/`.

## License

AGPL-3.0-or-later — see `LICENSE`. If you run a modified version as a network
service, the AGPL requires you to offer that service's users the corresponding
source.

## Disclaimer

AstrMesh is an independent Yanvo technical reserve, provided as-is with **no
support and no stability guarantees**. It is **not** a chatbot plugin and
**not** an official disaster-relief or rescue system, and must not be deployed
or relied upon as one. It sits at a deliberately blocked G0 gate; nothing here
is a certified product or an operational guarantee of message delivery. Treat
it as banked engineering, and own any risk of using it yourself.
