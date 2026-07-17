# AstrMesh P0.1 Production Implementation Plan (Post-G0)

> **Status: BLOCKED — pre-hardware planning only.** This plan must not begin until the G0 gate is
> `G0_PASS` with an immutable `profiles/active-g0.json`. Every profile hash, field width, algorithm
> id and expected binary byte below is a **placeholder** (`<FILL FROM VERIFIED G0 ARTIFACT …>`) and
> MUST be copied verbatim from verified G0 artifacts — never inferred in advance. Writing a real
> value here before G0 verification is the exact dishonesty the G0 gate exists to prevent.

**Goal:** Implement the thinnest real P0.1 vertical slice —
`RESOURCE_LOW CREATE r1 → Canonical/Head/Outbox → MeshCAP → Sidecar → Lab → Terminal confirm →
Receipt` — over the frozen G0 wire/profile artifacts, without re-deriving any frozen value.

**Predecessor:** `docs/superpowers/plans/2026-07-16-astrmesh-g0-p01-core-implementation-plan.md`
(complete; see `docs/superpowers/reviews/2026-07-17-g0-p01-plan-exit-review.md`).

## Gate precondition (must all hold before Task 1)

- [ ] `profiles/active-g0.json` exists and is immutable, referencing a `G0_PASS` profile id
      `<FILL: active G0 profile id>`.
- [ ] `astrmesh-g0 verify --candidate profiles/<active>.json` exits 0 (independently verified,
      signed `g0-manifest-v2`).
- [ ] The wire, payload, code-table, security, runtime and product profiles are frozen with recorded
      SHA-256s `<FILL FROM VERIFIED G0 ARTIFACT: profile sha256s>`.

## Exact post-G0 bench sequence (from the G0 plan — run first, produces the frozen inputs)

1. inventory and ACK bench probe;
2. metric/auth/retention policy plus threat model;
3. code-table/security/wire joint candidate;
4. all seven message families with minimum, maximum, invalid and single-bit-tamper reference vectors;
5. Terminal spike EVENT → TERMINAL_CONFIRM → RECEIPT → ACTION_RESULT;
6. calibration resource run, then an independent-seed holdout run;
7. final candidate 24-hour WAL/checkpoint, full-queue, full-disk and legal-node-overrate test;
8. independent approval and immutable `active-g0.json`.

## Tasks (each is RED-first; do not start until the precondition holds)

### Task 1 — MeshCAP codec/auth/replay/short-id against fixed vectors
- Files: `src/astrmesh/meshcap/{codec.py,auth.py,frames.py}`, `tests/wire/test_meshcap_vectors.py`.
- Load the frozen golden vectors and field widths from the G0 wire artifact
  `<FILL FROM VERIFIED G0 ARTIFACT: wire-v0 vectors + field table>`; assert encode/decode round-trip,
  unknown-version/profile fail-closed, and byte-identical output. Do **not** invent frame layouts —
  the layout is whatever the frozen vectors say. Auth: key/action binding, replay window
  `<FILL: replay window from security profile>`, short-id scheme `<FILL: short-id width>`.

### Task 2 — raw-frame TransportPort + deterministic one-node Lab
- Files: `src/astrmesh/transport/port.py`, `src/astrmesh/lab/{node.py,clock.py}`,
  `tests/integration/test_lab_one_node.py`.
- Virtual clock, fault injection, trace; one Lab node delivers a frame deterministically under a
  fixed seed. No Meshtastic import in production paths yet.

### Task 3 — Terminal database, inbox, proposal, ACTION_RESULT projection
- Files: `migrations/terminal/001_terminal.sql`, `src/astrmesh/terminal/{database.py,inbox.py,
  proposal.py}`, `tests/integration/test_terminal_inbox.py`.
- Independent Terminal DB/key domain (separate from Runtime). Durable inbox; proposal state machine;
  restart does not duplicate or lose proposals.

### Task 4 — Sidecar compile/attempt/inbound pipeline
- Files: `src/astrmesh/sidecar/{compile.py,attempt.py,inbound.py}`,
  `tests/integration/test_sidecar_pipeline.py`.
- Compile a DeliveryJob to a MeshCAP frame using the frozen codec; append-only attempts; inbound
  observation with monotonic watermark. `PERMANENT_COMPILE_FAILURE` on an un-encodable command.

### Task 5 — full P0.1 chain (single correlation id)
- Files: `src/astrmesh/runtime/pipeline.py`, `tests/integration/test_p01_chain.py`.
- `Outbox → Job → Attempt → Transport → Terminal durable receive → VerifiedInbound →
  Receipt/ProposalDedup + ACTION_RESULT Outbox → Terminal result`, one correlation id end to end,
  convergent under crash/retry. ACK is never a Receipt.

### Task 6 — Runtime/Terminal versioned APIs
- Files: `src/astrmesh/runtime/api.py`, `src/astrmesh/terminal/api.py`, OpenAPI snapshots,
  `tests/contract/test_api_v1.py`.
- Whitelisted resources/commands only; no secrets/handles/db paths to the browser; CSRF/Origin,
  idempotency key, base revision on every mutation.

### Task 7 — standalone EventGrid/Terminal frontend + Playwright acceptance
- Files: `web/eventgrid/**`, `web/terminal/**`, `tests/e2e/**`.
- Event desk, field, Lab minimal surfaces; Terminal compact views; source/trust/DRILL always layered
  in UI. Playwright drives the real flow (the project `verify` skill covers driving the app).

### Task 8 — P0.1-scoped evidence
- Files: `artifacts/verification/<p01-candidate-id>/verification-manifest.json`.
- Emit P0.1-specific evidence ids. **Do not** claim Task, CLEAR, six-node or full `LAB-E2E`
  completion — those are P0.2. Map to design-spec section 22 Test IDs `CONTRACT-001`, `MERGE-001`,
  `WIRE-001` (subset), `RECOVERY-001` (subset).

## Honesty guards (carry over from G0)

- No frozen value is re-derived here; a mismatch against a frozen G0 artifact is a hard failure.
- `active-g0.json` is immutable; any numeric change requires a new profile id and full re-verify.
- The four required verification gates plus `astrmesh-g0 verify` must stay green throughout.
