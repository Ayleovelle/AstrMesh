# G0 / P0.1 Core Plan — Plan Exit Review Record

- Date: 2026-07-17
- Branch: `work/astrmesh-p0`
- Plan: `docs/superpowers/plans/2026-07-16-astrmesh-g0-p01-core-implementation-plan.md`
- Method: adversarial multi-lens review (approval-security, ledger-persistence, domain-merge,
  honesty/fail-closed, acceptance-criteria) with an independent verify pass on every finding.

## Verdict

The pre-G0 plan is **accepted**. The gate is honestly and code-enforced **closed**: no real
`G0_PASS` can be produced, and none is faked. Reaching an actual `G0_PASS` still requires real
target hardware evidence and an independent second approver holding a private key — deliberately
out of scope for this plan.

## Verification snapshot (reproduced this session)

```
uv run pytest                 -> 174 passed
uv run ruff check .           -> All checks passed
uv run ruff format --check .  -> clean
uv run pyright                -> 0 errors
uv lock --check               -> consistent (cryptography==49.0.0 pinned)
python-engineering validate_project.py -> 0 errors, 0 warnings
uv run astrmesh-g0 verify --candidate profiles/g0-candidate.json -> exit 2 (BLOCKED_HARDWARE)
profiles/active-g0.json       -> absent
```

## Acceptance criteria

1. **Observed RED before each production behavior** — met. The evidence verifier, the fail-closed
   candidate, the run-only-field honesty refinement, and both signed-approval phases were built
   test-first (RED observed, then GREEN). Tasks 5–9 follow the plan's per-step RED/GREEN structure.
2. **Package and SQL ownership tests pass** — met (`tests/architecture`, EventGrid/Sidecar table
   ownership).
3. **T1/T2/T3 crash and concurrency converge without duplicate facts** — met (Outbox handoff crash
   matrix; no duplicate revision/head/outbox/job under injected faults).
4. **Profile/vector artifacts immutable; a changed value requires a new profile id** — partial /
   accepted residual. PASS evidence files are hash-bound and tamper-evident; the "new profile id on
   any change" rule remains versioning discipline (not a machine invariant) for mutable DRAFT
   profile inputs. Post-G0 provenance work.
5. **Manifest approval is independent; hardware evidence cannot use analytic/simulation origin** —
   met. `generator`/`approver` resolve to distinct active registered actors with the right
   capabilities; a fail-closed `UNSIGNED_APPROVAL_PROTOCOL` latch blocks every v1 PASS; v2 verifies
   an Ed25519 approval signature bound to the evidence bytes, artifact and candidate against the
   resolved approver's registered active key. The four hardware artifacts require `bench_hardware`
   origin.
6. **G0 remains BLOCKED_HARDWARE with no `active-g0.json`** — met (verify exits 2; no
   `profiles/active-g0.json`).
7. **No production MeshCAP codec, Meshtastic adapter or Lab shortcut** — met. `meshcap`,
   `transport` and `lab` are package markers only; no Meshtastic library is imported.

## Findings (5, all minor; verified)

| # | Area | Finding | Resolution |
|---|---|---|---|
| 1 | approval-security | generator `generate` capability never checked | Fixed (`GENERATOR_NOT_AUTHORIZED`), commit 84871e2 |
| 2 | approval-security | candidate `profile_id` not bound to its manifest | Fixed (binding + `CandidateProfileError`), 84871e2 |
| 3 | ledger-persistence | content-identical resubmit under a new command id leaked raw `sqlite3.IntegrityError` | Fixed (typed `EventGridError`, clean rollback), 84871e2 |
| 4 | honesty/fail-closed | duplicate-key (malformed) manifest exited 2 instead of 1 | Fixed (CLI treats `DUPLICATE_JSON_KEY` as malformed), 84871e2 |
| 5 | acceptance-criteria | "changed value requires a new profile id" is prose, not enforced | Accepted residual (criterion 4); DRAFT inputs are mutable by design, PASS files are hash-bound |

No blocker or major findings. The `domain-merge` lens surfaced nothing. The gate never yields a
false PASS on any path examined.

## Honest residual (stated, not worked around)

If AstrMesh has a single operator, honest independent G0 approval is not code-enforceable: it
requires a real second person and the key-to-human binding is an out-of-band ceremony. Until real
hardware evidence and an independent signed approval exist, the gate stays `BLOCKED` by design, and
that limitation is reported rather than engineered away.
