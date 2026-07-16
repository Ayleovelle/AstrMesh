# Decision: Harden G0 `approver` identity against self-certification (Q2-1)

- Status: **accepted design, implementation pending** (Phase A ready to build; Phase B gated on the auth module + an offline `cryptography` provisioning window)
- Date: 2026-07-17
- Trigger: 2718lab review finding **Q2-1 (MAJOR)** — the G0 verifier's only anti-self-certification guard is a `generator != approver` string check, so a lone operator can mint a PASS by writing two different free-text strings.
- Owner input still required: the real **actor registry** contents (who may generate vs. approve). If the project has a single operator, honest independent approval is **not code-enforceable** — see §6; the fail-closed latch keeps G0 PASS blocked rather than faking it.

---

## 1. Trust model

"Manual approval" means a second human, out-of-band-known to the team, examined the evidence bytes and consented to the PASS. Code on an offline single box can enforce exactly three things: (a) `generator` and `approver` resolve to declared, active identities in one tracked roster instead of free text invented at manifest-writing time; (b) they resolve to *different* roster identities even when spelled differently (alias/Unicode tricks); (c) the approval is cryptographically bound to the exact evidence bytes, source hash and artifact, so it cannot be fabricated, replayed onto other evidence, or minted by anyone lacking the approver's private key. Code can never enforce that two roster identities are two distinct humans, or that the approver actually read the evidence — that residue is a process control (roster entries and key registration require a recorded out-of-band ceremony), stated as residue rather than pretended closed.

Current code enforces only (b)-lite: a normalized string inequality (`src/astrmesh/evidence/manifest.py` SELF_APPROVAL block, `normalize_identity`). Two arbitrary distinct strings pass — exactly Q2-1.

## 2. Recommended mechanism (phased)

**Phase A — NOW, zero crypto, zero new dependencies: roster-membership resolution + a fail-closed latch.**

- One tracked actor registry `contracts/actors/actor-registry-v1.json`, owned by the auth package — the SAME identity source Task 6's auth module will load; evidence does not grow a second parallel list. Policy stays in Python (mirroring the existing `G0_ARTIFACT_REGISTRY` single-source decision), not duplicated into JSON Schema.
- Verifier change: for a PASS entry, `generator` and `approver` must each resolve (via `normalize_identity` over `actor_id` and aliases) to an *active* registry actor; the approver's entry must carry the `approve` capability; the two resolved `actor_id`s must differ. `SELF_APPROVAL` moves from string comparison to resolved-actor comparison.
- The latch: while Phase B is unbuilt, any manifest with `overall_status: PASS` gets a mandatory `UNSIGNED_APPROVAL_PROTOCOL` issue. This makes "no G0 PASS before signed approval" code-enforced, not prose-enforced, and is honest — today no PASS is expected anyway (everything is BLOCKED_HARDWARE). Fail-closed, never fail-open.

**Phase B — after/with Task 6: Ed25519 detached approval signatures, manifest schema v2.**

- Ed25519 signature over a canonical approval statement; public keys stored per-actor in the same registry; private keys held personally off the build box. Verifier verifies with the registry public key only.
- Why not stdlib HMAC: HMAC verification requires the verifier to hold the signing secret, so anyone who can run the verifier on the shared box can mint approvals — self-certification with extra steps. **Disqualified**, not merely weaker. Ed25519 gives verify-without-sign.
- Dependency honesty: Python 3.12 stdlib has no asymmetric crypto. Phase B needs the `cryptography` package, provisioned in a declared network window (download the CPython-3.12/win wheel + declared deps into a local wheelhouse, pin via `uv.lock`, record wheel SHA-256s as a G0-adjacent artifact). Do not hand-roll Ed25519. If the window never happens, the latch keeps G0 closed.
- Canonical signed bytes (`astrmesh-g0-approval-v1`): UTF-8 of `json.dumps(..., sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)` (same canonicalization discipline as the domain model) over exactly: `statement_id, profile_id, sut_id, source_sha256, artifact_id, evidence_origin, unresolved_critical_high, files (path+sha256, sorted by path), generator_actor_id, approver_actor_id, approved_at`. File hashes + `source_sha256` bind the approval to the exact bytes; `artifact_id` + `profile_id` kill cross-entry/cross-candidate replay.

## 3. Concrete changes

**New tracked file** `contracts/actors/actor-registry-v1.json` (+ `actor-registry-v1.schema.json` for shape only; policy semantics in the Python loader). EXAMPLE — real identities pending owner input:

```json
{
  "schema_version": "actor-registry-v1",
  "actors": [
    {
      "actor_id": "<owner-real-id>",
      "display_name": "<name>",
      "aliases": ["hardware-integrator"],
      "status": "active",
      "evidence_capabilities": ["generate", "approve"],
      "verified": {"method": "in-person", "by": "<who>", "on": "2026-07-17"},
      "keys": []
    }
  ]
}
```

Phase B adds per-actor `keys: [{"key_id", "algorithm": "ed25519", "public_key": "<64-hex>", "status": "active|revoked"}]`.

**New module** `src/astrmesh/auth/registry.py`: `load_actor_registry(path) -> frozen ActorRegistry`; rejects duplicate `actor_id`, duplicate normalized alias, unknown capability, unknown status. Task 6's `ActorAuthorization.actor_id` must exist and be active in this same registry via this same loader (single source). Evidence importing `astrmesh.auth.registry` violates no Task 2 boundary test.

**Verifier edits** `src/astrmesh/evidence/manifest.py`:
- `verify_g0_manifest(path)` gains `registry: ActorRegistry | None = None`; default resolves `contracts/actors/actor-registry-v1.json` from repo root; tests inject fixtures.
- In the PASS block: after non-empty checks, resolve generator/approver against the registry → new issues `UNKNOWN_GENERATOR`, `UNKNOWN_APPROVER`, `APPROVER_NOT_AUTHORIZED`. Replace string-equality `SELF_APPROVAL` with resolved-`actor_id` equality (same issue code).
- Phase A latch: where `requested_pass` is computed, append `UNSIGNED_APPROVAL_PROTOCOL` unconditionally; Phase B replaces it with real signature verification.
- Phase B: `schema_version: g0-manifest-v2`; entry gains a required-when-PASS `approval` object `{approver_key_id, approved_at, signature}` (new `contracts/evidence/g0-manifest-v2.schema.json`, still `additionalProperties: false`; v1 stays frozen). Verifier recomputes the canonical statement from the entry, looks up `approver_key_id` under the *resolved approver's* keys (any other actor's key, incl. generator's → `APPROVAL_KEY_MISMATCH`), requires active key, verifies → else `APPROVAL_SIGNATURE_INVALID`; absent block → `MISSING_APPROVAL`.

**No schema change in Phase A** — roster membership is verifier policy, exactly like `G0_ARTIFACT_REGISTRY`.

## 4. RED tests (test-first)

Phase A (extend `tests/unit/evidence/test_manifest.py`; new `tests/unit/auth/test_registry.py`):
1. Q2-1 attack verbatim: PASS entry, valid hash, generator/approver = two distinct strings, neither in registry → `UNKNOWN_GENERATOR` + `UNKNOWN_APPROVER`, not passed.
2. Approver in registry but lacking `approve` → `APPROVER_NOT_AUTHORIZED`.
3. Approver `status: revoked` → rejected.
4. Two different strings that alias-resolve to the same actor → `SELF_APPROVAL` (upgrades existing alias tests to actor-level).
5. Registry with duplicate normalized alias / duplicate `actor_id` → loader raises.
6. Distinct active generator + approver with capability → no identity issues (positive; overall PASS still blocked by test 7).
7. Fully valid v1 PASS → `UNSIGNED_APPROVAL_PROTOCOL`, not passed (the latch).

Phase B:
8. v2 PASS without `approval` → `MISSING_APPROVAL`.
9. Valid signature, then one file `sha256` swapped in the entry → `APPROVAL_SIGNATURE_INVALID`.
10. Signature made with generator's key while approver names someone else → `APPROVAL_KEY_MISMATCH`.
11. Signature copied from a different `artifact_id` entry → invalid.
12. Signature by a revoked key → rejected (fail-closed; no trusted offline time).
13. Distinct roster generator/approver, correct approver key, untampered files → passed (the one positive end-to-end fixture).

## 5. G0-PASS gate wording

Added to the g0-p01 plan's Plan Exit Review item 5 and Gate State Machine: "manifest approval is independent" is satisfied only when the verifier resolves generator and approver to distinct active actors in `contracts/actors/actor-registry-v1.json` AND verifies an Ed25519 approval signature (bound to the entry's artifact_id, source_sha256 and evidence-file hashes) against the resolved approver's registered active public key (g0-manifest-v2); until that verification exists with observed-RED coverage, the verifier emits `UNSIGNED_APPROVAL_PROTOCOL` for any `overall_status: PASS` and no G0_PASS may be declared.

## 6. Adversarial self-check (honest residual)

- **Phase A residual:** a lone operator with repo write access can add a fictitious second actor to the registry JSON and self-approve. Phase A does not stop this; it converts an untraceable free-text field into deliberate fabrication of a human in a git-tracked, review-visible roster with a `verified` provenance record — auditable fraud instead of an invisible shortcut. And the latch means Phase A alone never yields PASS anyway.
- **Phase B residual:** the same operator can generate a keypair for the fictitious actor and register its public key — the signature verifies. Ed25519 proves only "the holder of the private key registered to actor X approved exactly these bytes"; the key-to-distinct-human binding is the out-of-band ceremony (process, not code). Also: `approved_at` is self-reported (no offline trusted time); the verifier runs on the same box and could be patched (guarded only by git history + the 2718lab review loop); one human holding two identities' keys is undetectable.
- **What Phase B *does* mechanically close:** free-text approver invention, alias-disguised self-approval, approval replay across artifacts/candidates, approval surviving evidence tampering, and approval minted by anyone who can merely *run* the verifier (the failure mode that disqualified HMAC).

> If AstrMesh has a single operator, honest independent G0 approval requires a real second person; absent that, this stays permanently BLOCKED at G0 PASS by the latch, and that limitation must be stated in the report rather than worked around.
