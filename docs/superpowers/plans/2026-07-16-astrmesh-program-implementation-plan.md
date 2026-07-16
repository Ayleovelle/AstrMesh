# AstrMesh Complete Product Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver AstrMesh as a standalone Yanvo technical-reserve project with reproducible evidence for the offline `RESOURCE_LOW -> receipt -> task -> CLEAR -> reconciliation` journey, while keeping DBJD behind its P1 entry gate.

**Architecture:** Use one installable `astrmesh` Python package for the local Runtime, built-in auth/notifications, EventGrid domain, Sidecar, MeshCAP, Lab, Terminal Agent, storage, and evidence tooling. Runtime directly serves the versioned API and EventGrid WebUI; EventGrid and Sidecar remain separate logical ledgers inside one local SQLite runtime database, with a separate Terminal process and database.

**Tech Stack:** Python 3.12, uv, SQLite, pytest, ruff, pyright, FastAPI/uvicorn for Runtime and Terminal APIs, React 19 + TypeScript + Vite for EventGrid and Terminal web clients, Playwright for browser acceptance.

---

## 1. Authority And Non-Negotiable Gates

The authoritative product specification is:

- `docs/superpowers/specs/2026-07-16-astrmesh-complete-product-design.md`
- SHA-256: `BF50D64A2B3A61C6EE35465F0BDBF6AE506B8FB0F22CBAB6F364C5DB6C170339`
- `docs/superpowers/specs/2026-07-16-astrmesh-standalone-design-amendment.md` supersedes every AstrBot/plugin clause in v0.2.
- Standalone amendment SHA-256: `5EBC9A5B8A6C57601074D55C1B60D711A0F52713B6DE032E37835AF35235FED6`

The following gates are release blockers, not documentation suggestions:

1. A transport ACK, a terminal application confirmation, a human Receipt, and a Task state are different facts in the database, API, UI, notifications, metrics, and evidence.
2. G0 is not PASS until every required artifact exists, hashes verify, all entries are manually approved, and there are no unresolved Critical/High findings.
3. Missing target hardware, firmware, radio region/profile, packet traces, or 24-hour resource evidence must remain explicitly `PENDING`; code may not synthesize a PASS result.
4. Production `MeshCAP wire-v0` field widths, authentication algorithm/tag length, and payload budget may not be frozen before the joint hardware, threat-model, and payload-budget evidence exists.
5. DBJD is not a P0 runtime dependency. P1 work begins only after every entry-gate item in specification section 23 passes.
6. Lab and Meshtastic transports implement the same raw-frame `TransportPort`; Lab is not allowed to call EventGrid domain services directly.
7. Every production behavior is implemented test-first and each RED failure is observed before its corresponding production code is added.

## 2. Repository And Ownership Map

```text
contracts/                     Language-neutral schemas and frozen contract snapshots
profiles/                      Candidate and active immutable profile references
artifacts/g0/                  G0 evidence, one directory per profile id
artifacts/verification/        Candidate verification manifests and evidence
fixtures/                      Contract, wire, security, hardware replay, and scenario inputs
migrations/runtime/            EventGrid-owned and Sidecar-owned tables in one Runtime DB
migrations/terminal/           Terminal Agent database migrations
src/astrmesh/common/           clocks, canonical serialization, ids, shared errors
src/astrmesh/auth/             local actors, sessions and four-dimensional authorization
src/astrmesh/notifications/    NotificationIntent, inbox and NotificationSink port
src/astrmesh/evidence/         manifest parsing, hashing, verification, evidence records
src/astrmesh/g0/               probes and G0 evidence CLI; never fabricates measurements
src/astrmesh/contracts/        typed Sidecar, observation, and ACTION_RESULT contracts
src/astrmesh/eventgrid/        canonical revisions, merge rules, Receipts, Tasks, Outbox
src/astrmesh/meshcap/          production codec/auth/replay only after G0 wire freeze
src/astrmesh/sidecar/          durable ingress, queue, attempts, verified inbound facts
src/astrmesh/transport/        raw-frame port and Lab/Meshtastic adapters
src/astrmesh/lab/              deterministic clock, nodes, scenarios, trace and replay
src/astrmesh/terminal/         durable inbox, proposals, ACTION_RESULT projection
src/astrmesh/runtime/          composition root, loopback API and CLI
tools/g0/                      independent reference codec and evidence helpers; src cannot import it
web/eventgrid/                 five-view EventGrid React client
web/terminal/                  compact offline Terminal React client
tests/                         architecture, unit, contract, golden, integration, e2e and G0 tests
```

Ownership invariants are enforced with architecture tests:

- EventGrid code cannot query Sidecar-owned tables.
- Sidecar code cannot import `astrmesh.eventgrid`.
- Production `src/` code cannot import `tools.g0`.
- Auth and notification modules cannot read Sidecar tables or reinterpret transport observations as human actions.
- Future external adapters can use only the versioned API/ports; they cannot import Runtime internals, read databases, or hold serial handles.
- The transport layer accepts and emits raw frames and observations only.

## 3. Program Sequence

### Milestone A: Engineering Baseline And Honest G0 Candidate

Detailed execution plan:

- `docs/superpowers/plans/2026-07-16-astrmesh-g0-p01-core-implementation-plan.md`

Deliverables:

- [ ] Valid Git feature branch, Python src-layout, locked uv environment, and four quality gates.
- [ ] G0 manifest schema, SHA-256 verifier, candidate profile loader, and a verifier that refuses false PASS states.
- [ ] Versioned code-table candidates, Runtime/Product profile candidates, and threat-model evidence structure.
- [ ] Hardware/firmware/profile inventory probe that records absence as evidence instead of guessing.
- [ ] Pure EventGrid revision/merge and persistence behavior that does not depend on a frozen wire format.

Exit command:

```powershell
uv lock --check
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run pytest tests/architecture tests/unit/evidence tests/g0 tests/unit/eventgrid -q
```

Expected result: all listed checks pass; `astrmesh-g0 verify` remains non-zero with explicit missing-hardware evidence until real G0 inputs exist.

### Milestone B: G0 Risk Freeze

Use the same detailed core plan. Execute wire/security/resource tasks only after target hardware facts are available.

Deliverables:

- [ ] Target device A/B inventory, Meshtastic firmware, region, channel/profile, and application payload limit.
- [ ] ACK scope/target/failure semantics packet-trace report.
- [ ] Independent reference-codec vectors for every P0 message family.
- [ ] Threat model and security profile jointly frozen with the payload budget.
- [ ] Terminal spike proving `EVENT -> TERMINAL_CONFIRM -> RECEIPT -> ACTION_RESULT` across both host/device pairs.
- [ ] Six-node airtime/collision report and 24-hour storage/CPU evidence.
- [ ] `g0-manifest.json` PASS with verified hashes and named manual approvers.

Exit command:

```powershell
uv run astrmesh-g0 verify --candidate profiles/g0-candidate.json
```

Expected result: exit 0 only when every G0 entry is PASS and every referenced file hash matches.

### Milestone C: P0.1 Thin Real Slice

Execute the P0.1 tasks in the core plan after the relevant G0 profiles are active.

Deliverables:

- [ ] `RESOURCE_LOW CREATE r1` atomically commits Canonical revision, EventHead, audit, and Outbox.
- [ ] Sidecar independently commits InboxDedup, DeliveryJob, and `INTENT_ACCEPTED`.
- [ ] Frozen single-frame EVENT bytes traverse one Lab node and the Terminal durable inbox.
- [ ] Terminal emits `TERMINAL_CONFIRM`, then a `SEEN` or structured `NEED` proposal.
- [ ] EventGrid persists one Receipt before returning `ACTION_RESULT=ACCEPTED`.
- [ ] Runtime and Terminal restart/replay preserves Head, Receipt, proposal result, and idempotency.
- [ ] EventGrid event desk/field/Lab and Terminal inbox/receipt views consume real Runtime APIs.

Exit command:

```powershell
uv run astrmesh-e2e p01 --scenario fixtures/scenarios/p01-resource-low.json --evidence-dir artifacts/verification/p01-local
```

Expected result: exit 0, one correlation id spans the full chain, and the generated verification manifest hashes every trace/evidence file.

### Milestone D: P0.2 Closed Loop And Recovery

Create `docs/superpowers/plans/2026-07-16-astrmesh-p02-recovery-implementation-plan.md` only after P0.1 contracts and evidence formats are frozen. That plan must preserve the exact contract names established in P0.1 and cover:

- [ ] UPDATE/CANCEL/CLEAR, TTL, tombstones, revision gaps, deterministic conflicts, and terminal state non-revival.
- [ ] Six deterministic nodes, loss, duplication, reordering, partitions, capacity faults, Runtime/Sidecar/node restart, and replay.
- [ ] Immutable OBSERVE/CORRECT/RETRACT Receipts.
- [ ] Task proposal/CAS flow, unique assignee, START/TRANSFER/COMPLETE/CANCEL, stale and unauthorized results.
- [ ] Reconciliation outcomes: applied, duplicate, rejected, conflict.
- [ ] EventGrid overview and minimum settings views, completing the five-page P0 information architecture.

Required evidence: `MERGE-001`, `RECOVERY-001`, `LAB-E2E-001`, `SECURITY-001`, `METRIC-001`.

### Milestone E: P0.3 Standalone Web And Hardware Candidate

Create `docs/superpowers/plans/2026-07-16-astrmesh-standalone-hardware-implementation-plan.md` after the Runtime API snapshot and P0.2 state contracts are frozen.

The plan must enforce:

- [ ] One-time bootstrap creates the first local administrator and then permanently expires.
- [ ] System administration never implies EventGrid publish permission.
- [ ] Built-in actor + area + action + environment authorization defaults to deny.
- [ ] HttpOnly/SameSite sessions, CSRF, Origin validation and rate limits protect all mutations.
- [ ] Runtime owns NotificationIntent, the in-app inbox and the NotificationSink retry journal.
- [ ] Runtime Web/API restart preserves facts, queues and notification recovery without treating a session as authority.
- [ ] Device A is the Sidecar gateway and device B is hosted by Terminal Agent; both replay the same vectors as Lab.
- [ ] Ten-minute clean-start demonstration and all P0 verification manifests.

Required evidence: `WEB-AUTH-E2E-001`, `NOTIFICATION-E2E-001`, `RUNTIME-RESTART-001`, `TERMINAL-E2E-001`, `HARDWARE-E2E-001`, `UX-SEMANTICS-001`.

### Milestone F: P1 DBJD Connector Beta

Do not create or execute a runtime Connector plan until specification section 23 is fully evidenced. Contract fixtures may exist in P0, but P0 code cannot import DBJD or consume `/ws`, `/api/events`, DBJD internals, or its database.

When the gate passes, create `docs/superpowers/plans/2026-07-16-astrmesh-p1-dbjd-connector-implementation-plan.md` with one source, one region, one hazard type, HMAC canonical bytes, nonce/delivery-id replay rules, dead letter/side-channel alerts, per-revision human approval for real events, and automatic dispatch only for isolated DRILL channels.

## 4. Frontend Decision Gate

Before creating either frontend application:

1. Generate exactly three independent 1440x1024 bitmap concepts.
2. Show all three concepts to the user and obtain a 1/2/3 selection.
3. Save the chosen image as the visual target.
4. Create `docs/superpowers/plans/2026-07-16-astrmesh-ui-implementation-plan.md` with exact components, routes, responsive states, accessibility checks, and Playwright screenshot assertions.

No frontend scaffold is allowed before step 2. Backend/core implementation may continue in parallel.

## 5. Cross-Milestone Verification Matrix

| Evidence ID | First milestone | Final P0 requirement |
|---|---|---|
| `G0-PROFILE-001` | B | all profile artifacts PASS and hashes match |
| `CONTRACT-001` | C | Sidecar v0 and ACTION_RESULT normal/error/idempotency cases |
| `MERGE-001` | D | revision, tombstone, conflict, Receipt and Task permutation invariants |
| `WIRE-001` | B/C | every message family, budget, unknown profile, Lab/hardware byte equality |
| `RECOVERY-001` | D | ledgers, Outbox/Inbox, restart and capacity failures |
| `SECURITY-001` | B/D | key/action binding, replay, authorization, Origin/CSRF and rate limits |
| `LAB-E2E-001` | D | six-node ten-minute golden journey with one correlation id |
| `WEB-AUTH-E2E-001` | E | bootstrap, local identity, four-dimensional authorization, sessions and CSRF |
| `NOTIFICATION-E2E-001` | E | in-app notifications, sink retries and non-blocking failure |
| `RUNTIME-RESTART-001` | E | Web/API restart without fact, queue or notification loss |
| `TERMINAL-E2E-001` | C/E | inbox, proposals, ACTION_RESULT and restart |
| `HARDWARE-E2E-001` | B/E | fixed A/B topology and end-to-end result |
| `UX-SEMANTICS-001` | C/E | desktop/mobile evidence, WCAG, ACK/expiry/DRILL wording |
| `METRIC-001` | D | frozen measurement profile and hand-calculated comparison |

P0 is complete only when every required verification manifest entry is PASS, every evidence file exists and hashes correctly, and the specification section 22 checklist is proven item by item. Passing a narrow unit-test subset never marks the program complete.

## 6. Execution Method

Use subagent-driven development with one implementation task at a time. After each task:

1. The implementer reports the observed RED failure, GREEN command, changed files, and self-review.
2. A fresh spec reviewer checks only conformance to this plan and the product specification.
3. A fresh quality reviewer checks maintainability, tests, security, and ownership boundaries.
4. Open findings return to the implementer and are re-reviewed before the next task.

At milestone boundaries, run an independent red-team and verification pass. Never leave completed or idle subagents open after their result is integrated.
