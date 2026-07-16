# AstrMesh G0 Foundation And P0.1 Domain Core Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (- [ ]) syntax for tracking.

**Goal:** Establish an honest G0 evidence system and implement the wire-independent EventGrid/Sidecar persistence core for the standalone Yanvo technical-reserve project.

**Architecture:** Build one Python src-layout distribution with explicit EventGrid and Sidecar ownership over one SQLite Runtime database, plus future independent Terminal storage. Runtime will eventually serve its own API, auth, notifications and WebUI; this plan stops before production MeshCAP because hardware-dependent fields and security profiles are not yet frozen.

**Tech Stack:** Python 3.12, uv, standard-library dataclasses/enums/hashlib/json/sqlite3, pytest, ruff, pyright, pre-commit.

---

## Gate State Machine

~~~text
B0
→ G0_CANDIDATE
→ G0_HARDWARE_VERIFIED
→ G0_PASS
→ P0.1
~~~

Only G0_PASS unlocks production MeshCAP and the complete P0.1 transport slice.

Before G0_PASS, allowed systems under test are limited to repository/tooling, evidence verification, hardware/ACK probes, candidate profiles and threat model, an independent tools/g0 reference codec, disposable spikes, and wire-independent ledger code. Production src code must not import tools/g0 or spikes. Every final P0 candidate repeats resource, security, UX and hardware tests; a spike cannot certify the product.

Manifest states are DRAFT, NOT_RUN, BLOCKED_HARDWARE, FAIL and PASS. Each entry records evidence_origin as analytic, simulation or bench_hardware. A generator may write measurements but may never approve its own PASS. Self-certification is blocked by resolving generator and approver to distinct active identities in the shared actor registry (`contracts/actors/actor-registry-v1.json`); no G0_PASS may be declared until the manifest-v2 signed-approval protocol (Ed25519 over the approval statement) is implemented and tested, and until then the verifier fails closed with `UNSIGNED_APPROVAL_PROTOCOL` on any PASS (design: `docs/superpowers/decisions/2026-07-17-g0-approver-identity-hardening.md`).

### Task 1: Initialize Git And The Python Baseline

**Files:**
- Create: pyproject.toml
- Create: .python-version
- Create: .gitignore
- Create: .pre-commit-config.yaml
- Create: README.md
- Create: src/astrmesh/__init__.py
- Create: tests/__init__.py
- Generate: uv.lock

- [x] **Step 1: initialize the feature branch**

Confirm the existing .git directory is empty, then run:

~~~powershell
git init -b work/astrmesh-p0
git status --short --branch
~~~

Expected: work/astrmesh-p0 is current and approved specs/plans are untracked. Do not initialize on main.

- [x] **Step 2: install uv only if absent**

The current machine has Python 3.13.14 but uv is absent. Use the official Windows package entry:

~~~powershell
winget install --id=astral-sh.uv -e
uv --version
~~~

Expected: a concrete uv version. If WinGet is unavailable, record the actual failure rather than substituting another project package manager.

- [x] **Step 3: generate the current uv_build stanza**

~~~powershell
uv init --build-backend uv
~~~

Expected: uv writes its current supported build-system version. Retain that generated stanza verbatim.

- [x] **Step 4: set exact project/tool sections**

~~~toml
[project]
name = "astrmesh"
version = "0.1.0.dev1"
description = "Offline event collaboration and deterministic weak-network laboratory."
readme = "README.md"
requires-python = ">=3.12"
dependencies = []

[dependency-groups]
dev = [
    "pre-commit>=4.0",
    "pyright>=1.1",
    "pytest>=8.0",
    "ruff>=0.8",
]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E4", "E7", "E9", "F", "I", "UP"]

[tool.pyright]
typeCheckingMode = "standard"
include = ["src", "tests"]
pythonVersion = "3.12"

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = ["--strict-config", "--strict-markers"]
~~~

Set .python-version to 3.12. Ignore .venv and generated caches/raw evidence, but track uv.lock, contracts, profiles, manifests and curated fixtures.

README states that AstrMesh is a standalone Yanvo technical reserve, not a plugin; it is not an official rescue system; G0/P0 claims require verified manifests.

- [x] **Step 5: lock, validate and commit**

~~~powershell
uv lock
uv sync
uv run pre-commit autoupdate
uv run pre-commit install
uv lock --check
uv run ruff check .
uv run ruff format --check .
uv run pyright
git add .gitignore .pre-commit-config.yaml .python-version README.md pyproject.toml uv.lock src tests docs
git commit -m "chore: initialize standalone AstrMesh baseline"
~~~

Expected: all checks exit 0; uv.lock exists and is tracked.

### Task 2: Enforce Package And Ownership Boundaries

**Files:**
- Create: src/astrmesh/auth/__init__.py
- Create: src/astrmesh/common/__init__.py
- Create: src/astrmesh/contracts/__init__.py
- Create: src/astrmesh/eventgrid/__init__.py
- Create: src/astrmesh/evidence/__init__.py
- Create: src/astrmesh/g0/__init__.py
- Create: src/astrmesh/lab/__init__.py
- Create: src/astrmesh/meshcap/__init__.py
- Create: src/astrmesh/notifications/__init__.py
- Create: src/astrmesh/runtime/__init__.py
- Create: src/astrmesh/sidecar/__init__.py
- Create: src/astrmesh/storage/__init__.py
- Create: src/astrmesh/terminal/__init__.py
- Create: src/astrmesh/transport/__init__.py
- Create: tests/architecture/test_dependency_boundaries.py

- [x] **Step 1: write the failing package-layout test**

~~~python
from pathlib import Path

ROOT = Path(__file__).parents[2]
REQUIRED = {
    "auth", "common", "contracts", "eventgrid", "evidence", "g0", "lab",
    "meshcap", "notifications", "runtime", "sidecar", "storage", "terminal",
    "transport",
}


def test_required_packages_exist() -> None:
    package_root = ROOT / "src" / "astrmesh"
    actual = {
        path.name
        for path in package_root.iterdir()
        if path.is_dir() and (path / "__init__.py").is_file()
    }
    assert REQUIRED <= actual
~~~

- [x] **Step 2: run RED**

~~~powershell
uv run pytest tests/architecture/test_dependency_boundaries.py::test_required_packages_exist -q
~~~

Expected: FAIL because package markers are missing.

- [x] **Step 3: create only package markers**

Each __init__.py contains one module docstring and no behavior.

- [x] **Step 4: add AST boundary tests**

~~~python
import ast


def imports_under(path: Path) -> set[str]:
    imported: set[str] = set()
    for source in path.rglob("*.py"):
        tree = ast.parse(source.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module)
    return imported


def test_sidecar_does_not_import_eventgrid() -> None:
    imported = imports_under(ROOT / "src" / "astrmesh" / "sidecar")
    assert not any(name.startswith("astrmesh.eventgrid") for name in imported)


def test_production_does_not_import_g0_or_spike_oracles() -> None:
    imported = imports_under(ROOT / "src")
    forbidden = ("tools.g0", "spikes")
    assert not any(
        name == root or name.startswith(root + ".")
        for name in imported
        for root in forbidden
    )


def test_auth_and_notifications_do_not_import_transport_internals() -> None:
    imported = imports_under(ROOT / "src" / "astrmesh" / "auth")
    imported |= imports_under(ROOT / "src" / "astrmesh" / "notifications")
    assert not any(
        name.startswith(("astrmesh.sidecar", "astrmesh.transport", "astrmesh.meshcap"))
        for name in imported
    )
~~~

- [x] **Step 5: run GREEN and commit**

~~~powershell
uv run pytest tests/architecture -q
uv run ruff check .
uv run pyright
git add src/astrmesh tests/architecture
git commit -m "test: enforce AstrMesh ownership boundaries"
~~~

Expected: all commands pass.

### Task 3: Verify G0 Evidence Without Self-Certification

**Files:**
- Create: contracts/evidence/g0-manifest-v1.schema.json
- Create: src/astrmesh/evidence/models.py
- Create: src/astrmesh/evidence/hashes.py
- Create: src/astrmesh/evidence/manifest.py
- Create: tests/unit/evidence/test_manifest.py

- [ ] **Step 1: write the failing bad-hash test**

~~~python
import hashlib
import json
from pathlib import Path

from astrmesh.evidence.manifest import verify_g0_manifest


def test_pass_requires_matching_bench_artifact_hash(tmp_path: Path) -> None:
    report = tmp_path / "report.txt"
    report.write_text("measured", encoding="utf-8")
    manifest = {
        "schema_version": "g0-manifest-v1",
        "profile_id": "g0-test",
        "overall_status": "PASS",
        "entries": [{
            "artifact_id": "ack-semantics",
            "status": "PASS",
            "evidence_origin": "bench_hardware",
            "responsible_role": "hardware-integrator",
            "approver": "independent-reviewer",
            "generator": "hardware-integrator",
            "unresolved_critical_high": 0,
            "files": [{
                "path": "report.txt",
                "sha256": hashlib.sha256(b"different").hexdigest()
            }]
        }]
    }
    path = tmp_path / "g0-manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")

    result = verify_g0_manifest(path)

    assert result.passed is False
    assert "HASH_MISMATCH" in {issue.code for issue in result.issues}
~~~

- [ ] **Step 2: run RED**

~~~powershell
uv run pytest tests/unit/evidence/test_manifest.py::test_pass_requires_matching_bench_artifact_hash -q
~~~

Expected: FAIL because astrmesh.evidence.manifest is missing.

- [ ] **Step 3: add immutable result models and SHA-256 streaming**

~~~python
# models.py
from dataclasses import dataclass


@dataclass(frozen=True)
class VerificationIssue:
    code: str
    artifact_id: str
    detail: str


@dataclass(frozen=True)
class VerificationResult:
    passed: bool
    issues: tuple[VerificationIssue, ...]
~~~

~~~python
# hashes.py
import hashlib
from pathlib import Path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
~~~

- [ ] **Step 4: implement the minimum verifier**

The verifier parses JSON, requires schema/profile/status/entries, rejects duplicate artifact ids, resolves every evidence path inside the profile artifact directory, verifies hashes, rejects generator == approver, rejects unresolved Critical/High findings, and permits overall PASS only when every entry is PASS.

Never derive PASS from file presence alone. Reject path traversal and symlinks that resolve outside the artifact directory.

- [ ] **Step 5: run GREEN**

~~~powershell
uv run pytest tests/unit/evidence/test_manifest.py::test_pass_requires_matching_bench_artifact_hash -q
~~~

Expected: PASS.

- [ ] **Step 6: add one RED test per remaining invariant**

Cover missing file, path traversal, duplicate artifact id, missing responsible role/approver, self-approval, open Critical/High risk, NOT_RUN/BLOCKED_HARDWARE with false overall PASS, hardware PASS with non-hardware origin, changed source/SUT hash, and one valid independent PASS fixture.

Observe the expected RED before each implementation increment.

- [ ] **Step 7: add the closed JSON Schema**

At every object level set additionalProperties false. Enumerate states DRAFT/NOT_RUN/BLOCKED_HARDWARE/FAIL/PASS and origins analytic/simulation/bench_hardware. Require timestamps, source hash, tool versions, command/exit code, SUT id, environment/minimum-host data, files and lowercase SHA-256.

- [ ] **Step 8: run checks and commit**

~~~powershell
uv run pytest tests/unit/evidence -q
uv run ruff check .
uv run pyright
git add contracts/evidence src/astrmesh/evidence tests/unit/evidence
git commit -m "feat: verify independent G0 evidence"
~~~

### Task 4: Create A Fail-Closed G0 Candidate

**Files:**
- Create: profiles/g0-candidate.json
- Create: contracts/codes/code-tables-v0.schema.json
- Create: contracts/codes/code-tables-v0.json
- Create: artifacts/g0/g0-pending-local-v1/runtime-profile-v0.json
- Create: artifacts/g0/g0-pending-local-v1/product-profile-v0.json
- Create: artifacts/g0/g0-pending-local-v1/security-profile-v0.json
- Create: artifacts/g0/g0-pending-local-v1/hardware-inventory.json
- Create: artifacts/g0/g0-pending-local-v1/g0-manifest.json
- Create: src/astrmesh/g0/profiles.py
- Create: tests/g0/test_profiles.py

- [ ] **Step 1: write failing candidate-state tests**

~~~python
from pathlib import Path

import pytest

from astrmesh.g0.profiles import CandidateProfileError, load_candidate

ROOT = Path(__file__).parents[2]


def test_missing_hardware_cannot_be_active() -> None:
    candidate = load_candidate(ROOT / "profiles" / "g0-candidate.json")
    assert candidate.profile_id == "g0-pending-local-v1"
    assert candidate.gate_state == "G0_CANDIDATE"
    assert candidate.hardware_ready is False


def test_pending_manifest_cannot_be_required_as_active() -> None:
    with pytest.raises(CandidateProfileError, match="verified G0_PASS"):
        load_candidate(
            ROOT / "profiles" / "g0-candidate.json",
            require_gate_state="G0_PASS",
        )
~~~

- [ ] **Step 2: run RED**

~~~powershell
uv run pytest tests/g0/test_profiles.py -q
~~~

Expected: FAIL because astrmesh.g0.profiles does not exist.

- [ ] **Step 3: write explicit candidate inputs**

profiles/g0-candidate.json:

~~~json
{
  "schema_version": "g0-candidate-v1",
  "profile_id": "g0-pending-local-v1",
  "gate_state": "G0_CANDIDATE",
  "artifact_dir": "artifacts/g0/g0-pending-local-v1",
  "manifest": "artifacts/g0/g0-pending-local-v1/g0-manifest.json"
}
~~~

hardware-inventory.json contains null gateway_a and terminal_b and evidence_state BLOCKED_HARDWARE.

The manifest contains all ten G0 artifact groups from specification section 21. Hardware inventory, ACK semantics, payload budget and Terminal spike are BLOCKED_HARDWARE. Wire vectors and final resource holdout are NOT_RUN. Threat model, code tables, runtime profile and product/auth/UX profile are DRAFT. No entry has an approver or invented hash.

Do not create profiles/active-g0.json.

- [ ] **Step 4: implement strict profile loading**

Use a frozen CandidateProfile dataclass. Resolve artifact paths under repository root, verify the manifest with the independent verifier, read the hardware state, and reject require_gate_state=G0_PASS unless the manifest verifies and the candidate gate state is exactly G0_PASS.

- [ ] **Step 5: add candidate code-table tests before data**

The P0 candidate symbolic values are:

- area: B_ZONE;
- category: RESOURCE_LOW;
- severity: INFO, ADVISORY, IMPORTANT;
- receipt: SEEN, SAFE, NEED;
- need: WATER;
- task action: REPLENISH_WATER;
- task state: OPEN, CLAIMED, IN_PROGRESS, COMPLETED, CANCELLED.

Write one RED test each for duplicate numeric code, duplicate symbolic value, zero/negative/out-of-range code and unknown lookup. Then add the smallest versioned schema/data loader that passes.

- [ ] **Step 6: add policy formula tests**

Test:

~~~text
tombstone_minimum_seconds >=
  max_event_lifetime_seconds
  + max_offline_retry_seconds
  + clock_tolerance_seconds
  + reconciliation_window_seconds
~~~

The product profile must explicitly include minimum_terminal_confirmations, authorization_projection_offline_seconds, metric late-arrival grace, notification coalescing and queue/backlog thresholds. These are policy candidates, not measured radio facts.

- [ ] **Step 7: prove the gate stays closed**

~~~powershell
uv run pytest tests/g0/test_profiles.py -q
uv run python -c "from pathlib import Path; from astrmesh.evidence.manifest import verify_g0_manifest; r=verify_g0_manifest(Path('artifacts/g0/g0-pending-local-v1/g0-manifest.json')); print(r.passed); raise SystemExit(0 if not r.passed else 1)"
~~~

Expected: tests PASS and the command prints False while exiting 0.

- [ ] **Step 8: commit**

~~~powershell
git add profiles contracts/codes artifacts/g0/g0-pending-local-v1 src/astrmesh/g0 tests/g0
git commit -m "feat: add fail-closed G0 candidate profiles"
~~~

### Task 5: Merge Canonical RESOURCE_LOW Revisions Deterministically

**Files:**
- Create: src/astrmesh/common/canonical_json.py
- Create: src/astrmesh/eventgrid/models.py
- Create: src/astrmesh/eventgrid/merge.py
- Create: tests/unit/eventgrid/test_merge.py

- [ ] **Step 1: write the failing CREATE r1 test**

~~~python
from datetime import UTC, datetime, timedelta

from astrmesh.eventgrid.merge import merge_revisions
from astrmesh.eventgrid.models import CanonicalEventRevision, EventOperation, EventState


def revision(
    number: int = 1,
    operation: EventOperation = EventOperation.CREATE,
    short_text: str = "B 区饮水点需要补水",
) -> CanonicalEventRevision:
    issued = datetime(2026, 7, 16, tzinfo=UTC)
    return CanonicalEventRevision.local(
        canonical_event_id="evt-water-b-001",
        source_id="astrmesh.local",
        event_id="water-b-001",
        revision=number,
        operation=operation,
        category="RESOURCE_LOW",
        severity="IMPORTANT",
        area="B_ZONE",
        issued_at=issued,
        effective_at=issued,
        expires_at=issued + timedelta(hours=2),
        title="B 区饮水点断供",
        short_text=short_text,
        drill=False,
        actor_id="operator-001",
    )


def test_create_r1_becomes_active_head() -> None:
    result = merge_revisions([revision()])
    assert result.head is not None
    assert result.head.revision == 1
    assert result.head.state is EventState.ACTIVE
    assert result.conflicting_revisions == ()
~~~

- [ ] **Step 2: run RED**

~~~powershell
uv run pytest tests/unit/eventgrid/test_merge.py::test_create_r1_becomes_active_head -q
~~~

Expected: FAIL because the model/merge modules do not exist.

- [ ] **Step 3: add immutable domain models**

Define closed enums EventOperation CREATE/UPDATE/CANCEL/CLEAR, EventState ACTIVE/CANCELLED/CLEARED, and SourceKind LOCAL_ADMIN/VERIFIED_SOURCE/FIELD_UNVERIFIED.

Define frozen CanonicalEventRevision, EventHead and MergeResult dataclasses. The local constructor requires a positive revision, UTC-aware timestamps, expires_at after effective_at for CREATE/UPDATE, a complete snapshot, and a normalized_hash. It never fills missing source facts. The constructor also loads `contracts/codes/code-tables-v0.json` (the versioned source of truth from Task 4) and rejects any category, severity, area, receipt, need or task value absent from it, so the domain model can never silently drift from the code table. Write this as a RED test first: constructing a revision with category "NOT_IN_TABLE" must raise before any code-table validation code is added.

- [ ] **Step 4: implement canonical internal bytes**

Use json.dumps with sort_keys=True, separators=(",", ":"), ensure_ascii=False and allow_nan=False, followed by UTF-8 encoding. Normalize enums and datetimes to stable strings.

This is internal idempotency serialization, not the future MeshCAP or DBJD signature format.

- [ ] **Step 5: implement only one-CREATE merge and run GREEN**

~~~powershell
uv run pytest tests/unit/eventgrid/test_merge.py::test_create_r1_becomes_active_head -q
~~~

Expected: PASS.

- [ ] **Step 6: add one RED test per merge invariant**

Implement only after observing each intended RED:

1. same source/event/revision/hash is idempotent;
2. lower revision may fill history but cannot roll back Head;
3. same revision with a different normalized hash makes every variant at that revision ineligible and produces a conflict overlay;
4. every permutation of one fact set yields the same Head and conflict set;
5. CLEAR r3 before CREATE r1 yields CLEARED with a revision gap;
6. higher CREATE/UPDATE after CLEAR/CANCEL is quarantined and never revives the event;
7. a later same-kind terminal revision may update terminal explanation but cannot revive;
8. natural expiry is absent from merge and never creates CLEAR.

- [ ] **Step 7: run domain checks and commit**

~~~powershell
uv run pytest tests/unit/eventgrid/test_merge.py -q
uv run ruff check src/astrmesh/common src/astrmesh/eventgrid tests/unit/eventgrid
uv run pyright src/astrmesh/common src/astrmesh/eventgrid tests/unit/eventgrid
git add src/astrmesh/common src/astrmesh/eventgrid tests/unit/eventgrid
git commit -m "feat: merge canonical revisions deterministically"
~~~

### Task 6: Commit EventGrid Facts And Outbox Atomically

**Files:**
- Create: migrations/runtime/001_eventgrid.sql
- Create: src/astrmesh/auth/models.py
- Create: src/astrmesh/auth/policy.py
- Create: src/astrmesh/storage/database.py
- Create: src/astrmesh/storage/migrations.py
- Create: src/astrmesh/eventgrid/commands.py
- Create: src/astrmesh/eventgrid/repositories.py
- Create: src/astrmesh/eventgrid/service.py
- Create: tests/factories.py
- Create: tests/unit/auth/test_policy.py
- Create: tests/integration/test_eventgrid_persistence.py

- [ ] **Step 1: write the failing default-deny authorization test**

~~~python
from astrmesh.auth.models import ActorAuthorization, Grant
from astrmesh.auth.policy import authorize


def test_system_admin_without_publish_grant_is_denied() -> None:
    actor = ActorAuthorization(
        actor_id="admin-001",
        roles=("SYSTEM_ADMIN",),
        grants=(Grant(area="B_ZONE", action="CONFIGURE_SYSTEM", environment="PRODUCTION"),),
        projection_revision=1,
    )
    decision = authorize(
        actor,
        area="B_ZONE",
        action="PUBLISH_EVENT",
        environment="PRODUCTION",
    )
    assert decision.allowed is False


def test_expired_grant_is_denied() -> None:
    from datetime import UTC, datetime, timedelta

    evaluated_at = datetime(2026, 7, 16, tzinfo=UTC)
    actor = ActorAuthorization(
        actor_id="operator-001",
        roles=("VALET",),
        grants=(
            Grant(
                area="B_ZONE",
                action="PUBLISH_EVENT",
                environment="PRODUCTION",
                expires_at=evaluated_at - timedelta(hours=1),
            ),
        ),
        projection_revision=1,
    )
    decision = authorize(
        actor,
        area="B_ZONE",
        action="PUBLISH_EVENT",
        environment="PRODUCTION",
        now=evaluated_at,
    )
    assert decision.allowed is False


def test_non_positive_projection_revision_is_denied() -> None:
    actor = ActorAuthorization(
        actor_id="operator-001",
        roles=("VALET",),
        grants=(Grant(area="B_ZONE", action="PUBLISH_EVENT", environment="PRODUCTION"),),
        projection_revision=0,
    )
    decision = authorize(
        actor,
        area="B_ZONE",
        action="PUBLISH_EVENT",
        environment="PRODUCTION",
    )
    assert decision.allowed is False
~~~

- [ ] **Step 2: run authorization RED**

~~~powershell
uv run pytest tests/unit/auth/test_policy.py -q
~~~

Expected: FAIL because the auth policy does not exist.

- [ ] **Step 3: implement exact-grant authorization and run GREEN**

Use frozen ActorAuthorization, Grant and AuthorizationDecision dataclasses. authorize allows only an unexpired, exact area + action + environment grant at a positive projection revision. Grant carries an optional expires_at (None means non-expiring); authorize takes an evaluation time (now, defaulting to current UTC) and denies both expired grants and any actor whose projection_revision is not a positive integer. Observe a RED failure for the expired-grant and non-positive-projection cases before implementing either check. Roles are display/grouping metadata and never imply grants.

~~~powershell
uv run pytest tests/unit/auth/test_policy.py -q
~~~

Expected: PASS.

- [ ] **Step 4: define the test factory**

tests/factories.py exposes local_resource_low_command(command_id="cmd-create-001") returning a fully explicit CreateLocalEvent with the same B_ZONE/RESOURCE_LOW facts and UTC times used in Task 5. No production defaults supply source facts.

- [ ] **Step 5: write the failing atomic transaction test**

~~~python
from pathlib import Path

import pytest

from astrmesh.eventgrid.service import EventGridService
from astrmesh.storage.database import open_runtime_database
from tests.factories import local_resource_low_command


def table_count(connection, table: str) -> int:
    row = connection.execute(f"SELECT count(*) FROM {table}").fetchone()
    assert row is not None
    return int(row[0])


def test_create_commits_revision_head_audit_and_outbox(tmp_path: Path) -> None:
    connection = open_runtime_database(tmp_path / "runtime.db")
    result = EventGridService(connection).create_local_event(local_resource_low_command())

    assert result.outbox_id
    assert {
        table: table_count(connection, table)
        for table in ("eg_revision", "eg_head", "eg_audit", "eg_outbox")
    } == {"eg_revision": 1, "eg_head": 1, "eg_audit": 1, "eg_outbox": 1}


def test_failure_before_commit_leaves_no_partial_fact(tmp_path: Path) -> None:
    connection = open_runtime_database(tmp_path / "runtime.db")

    def fail() -> None:
        raise RuntimeError("injected-before-eventgrid-commit")

    service = EventGridService(connection, before_commit=fail)
    with pytest.raises(RuntimeError, match="injected-before-eventgrid-commit"):
        service.create_local_event(local_resource_low_command())

    for table in ("eg_revision", "eg_head", "eg_audit", "eg_outbox"):
        assert table_count(connection, table) == 0
~~~

- [ ] **Step 6: run persistence RED**

~~~powershell
uv run pytest tests/integration/test_eventgrid_persistence.py -q
~~~

Expected: FAIL because storage/service modules do not exist.

- [ ] **Step 7: add only EventGrid-owned migration**

Create:

- eg_revision: immutable facts with a uniqueness key over source/event/revision/hash;
- eg_head: rebuildable current projection;
- eg_audit: append-only actor/area/action/environment/idempotency fact;
- eg_outbox: immutable delivery intent plus handoff projection;
- schema_migration: migration id and checksum.

Enable foreign_keys, WAL, synchronous=FULL and busy_timeout. The migration contains no sc_ table and no cross-ledger foreign key.

- [ ] **Step 8: implement migration checks**

open_runtime_database returns a configured sqlite3.Connection. apply_migrations stores SHA-256 for every migration and refuses an already-applied migration whose bytes changed.

- [ ] **Step 9: implement the EventGrid transaction**

Inside one explicit transaction:

1. call the shared auth policy and reject any non-allowed decision before opening a write transaction;
2. build CanonicalEventRevision;
3. apply the shared merge function;
4. insert immutable revision;
5. upsert the rebuildable Head;
6. append audit;
7. append one eg_outbox intent;
8. invoke the injected test hook immediately before commit.

Return only after SQLite commit succeeds.

- [ ] **Step 10: run GREEN, then add RED recovery cases**

~~~powershell
uv run pytest tests/integration/test_eventgrid_persistence.py -q
~~~

Expected: PASS.

Next add and observe RED for: same command id/same content returns original result; same id/different content conflicts; deleting eg_head and rebuilding yields the same serialized Head hash; failure after commit but before caller receives response returns the original result on retry.

- [ ] **Step 11: run checks and commit**

~~~powershell
uv run pytest tests/integration/test_eventgrid_persistence.py -q
uv run ruff check .
uv run pyright
git add migrations/runtime/001_eventgrid.sql src/astrmesh/auth src/astrmesh/storage src/astrmesh/eventgrid tests
git commit -m "feat: persist EventGrid facts and outbox atomically"
~~~

### Task 7: Define And Persist Sidecar v0 Ingress

**Files:**
- Create: contracts/sidecar/v0/commands.schema.json
- Create: contracts/sidecar/v0/observations.schema.json
- Create: contracts/terminal/action-result-v0.schema.json
- Create: migrations/runtime/002_sidecar.sql
- Create: src/astrmesh/contracts/sidecar_v0.py
- Create: src/astrmesh/contracts/observations_v0.py
- Create: src/astrmesh/contracts/action_result_v0.py
- Create: src/astrmesh/sidecar/models.py
- Create: src/astrmesh/sidecar/repositories.py
- Create: src/astrmesh/sidecar/ingress.py
- Create: tests/contract/test_sidecar_v0.py
- Create: tests/integration/test_sidecar_ingress.py

- [ ] **Step 1: write failing closed-enum contract tests**

~~~python
from astrmesh.contracts.sidecar_v0 import RejectCode


def test_reject_codes_are_closed() -> None:
    assert {code.value for code in RejectCode} == {
        "INVALID",
        "UNAUTHORIZED",
        "UNSUPPORTED_PROFILE",
        "IDEMPOTENCY_CONFLICT",
        "CAPACITY",
        "TEMPORARY_UNAVAILABLE",
        "PERMANENT_COMPILE_FAILURE",
    }
~~~

Add a SubmitDeliveryIntent construction test requiring contract_version, command_id, idempotency_key, actor_id, auth_projection_revision, requested_at, correlation_id, canonical_event_id, event_revision, operation, target policy, codec/transport profile, priority and expires_at/tombstone horizon.

- [ ] **Step 2: run RED**

~~~powershell
uv run pytest tests/contract/test_sidecar_v0.py -q
~~~

Expected: FAIL because typed contracts are absent.

- [ ] **Step 3: implement immutable contracts**

Use frozen dataclasses and closed enums. Validate UTC times, positive revisions, non-empty ids and supported contract major 0. Define durable Accepted, RetryableReject and PermanentReject variants.

Observation variants are append-only and have monotonic watermarks. TRANSPORT_ACK_OBSERVED requires scope, target, packet id and firmware/profile; it is never a Receipt or terminal confirmation.

ACTION_RESULT requires proposal id, result category, durable result id, accepted_at or reject reason, and contains no safety/rescue inference.

- [ ] **Step 4: add compatibility RED tests**

Cover unknown major rejection, same-major optional JSON field tolerance, required-field rejection, deterministic retryability and same idempotency key/same versus different normalized command.

After each observed RED, add the minimum implementation and rerun the focused test.

- [ ] **Step 5: add the exact Sidecar intent factory**

Extend tests/factories.py with submit_delivery_intent() returning the typed command for evt-water-b-001 revision 1, CREATE, B_ZONE, correlation corr-water-b-001, actor operator-001, authorization projection 1, candidate codec/transport profile ids, priority 100 and the same UTC expiry as the Canonical revision.

- [ ] **Step 6: write the failing durable ingress restart test**

~~~python
from pathlib import Path

from astrmesh.sidecar.ingress import SidecarIngress
from astrmesh.storage.database import open_runtime_database
from tests.factories import submit_delivery_intent


def test_same_intent_returns_original_job_after_restart(tmp_path: Path) -> None:
    database = tmp_path / "runtime.db"
    first = SidecarIngress(open_runtime_database(database))
    accepted = first.submit(submit_delivery_intent())
    first.close()

    restarted = SidecarIngress(open_runtime_database(database))
    duplicate = restarted.submit(submit_delivery_intent())

    assert duplicate == accepted
    assert restarted.job_count() == 1
~~~

- [ ] **Step 7: run ingress RED**

~~~powershell
uv run pytest tests/integration/test_sidecar_ingress.py -q
~~~

Expected: FAIL because Sidecar ingress/storage are missing.

- [ ] **Step 8: add only Sidecar-owned tables**

Use sc_ prefixes:

- sc_inbox_dedup: key, normalized command hash and durable result;
- sc_delivery_job: immutable intent identity and mutable queue projection;
- sc_delivery_attempt: append-only attempt facts;
- sc_observation: append-only facts with watermark.

No table or query references eg_ names. The intent payload is the boundary copy.

- [ ] **Step 9: implement one independent Sidecar transaction**

On submit:

1. canonicalize the typed command;
2. return stored result for same key + same hash;
3. return IDEMPOTENCY_CONFLICT for same key + different hash;
4. otherwise insert sc_inbox_dedup, one sc_delivery_job and one INTENT_ACCEPTED observation;
5. invoke a before_commit fault hook;
6. commit before returning Accepted(job_id).

- [ ] **Step 10: add RED failure/concurrency cases**

Cover same key/different content, configured hard capacity, crash before commit, response loss after commit, two consumers submitting the same intent, lease recovery and append-only attempts.

- [ ] **Step 11: add SQL ownership architecture checks**

Scan migrations and production SQL strings. EventGrid files must contain no sc_ identifiers; Sidecar files must contain no eg_ identifiers. Cross-ledger communication occurs only through typed payloads and public service methods.

- [ ] **Step 12: run and commit**

~~~powershell
uv run pytest tests/architecture tests/contract tests/integration/test_sidecar_ingress.py -q
uv run ruff check .
uv run pyright
git add contracts migrations/runtime/002_sidecar.sql src/astrmesh/contracts src/astrmesh/sidecar tests
git commit -m "feat: persist Sidecar v0 ingress independently"
~~~

### Task 8: Prove The Three-Transaction Outbox Handoff

**Files:**
- Create: src/astrmesh/eventgrid/outbox_service.py
- Create: src/astrmesh/runtime/handoff.py
- Create: tests/integration/test_outbox_handoff.py

The three commits are:

~~~text
T1 EventGrid: Canonical + Head + audit + Outbox
T2 Sidecar: InboxDedup + DeliveryJob + INTENT_ACCEPTED
T3 EventGrid: mark Outbox accepted/retryable/permanent
~~~

They never share one SQLite transaction or connection context.

- [ ] **Step 1: add the exact committed-runtime test harness**

Extend tests/factories.py with committed_resource_low(database_path). It opens two independent SQLite connections to the same Runtime database, applies EventGrid and Sidecar migrations, explicitly grants operator-001 PUBLISH_EVENT for B_ZONE/PRODUCTION, commits local_resource_low_command through EventGridService, and returns a small test-only container with eventgrid and sidecar public service objects.

- [ ] **Step 2: write the failing T2-response-loss test**

~~~python
from pathlib import Path

import pytest

from astrmesh.eventgrid.outbox_service import OutboxState
from astrmesh.runtime.handoff import HandoffCoordinator
from tests.factories import committed_resource_low


def test_sidecar_commit_then_response_loss_converges_to_one_job(tmp_path: Path) -> None:
    runtime = committed_resource_low(tmp_path / "runtime.db")
    coordinator = HandoffCoordinator(runtime.eventgrid, runtime.sidecar)

    with pytest.raises(RuntimeError, match="after-sidecar-commit"):
        coordinator.process_one(fail_at="after-sidecar-commit")

    assert runtime.sidecar.job_count() == 1
    assert runtime.eventgrid.outbox_state() is OutboxState.PENDING

    result = coordinator.process_one()

    assert result.job_id
    assert runtime.sidecar.job_count() == 1
    assert runtime.eventgrid.outbox_state() is OutboxState.ACCEPTED
~~~

- [ ] **Step 3: run RED**

~~~powershell
uv run pytest tests/integration/test_outbox_handoff.py::test_sidecar_commit_then_response_loss_converges_to_one_job -q
~~~

Expected: FAIL because handoff/outbox services do not exist.

- [ ] **Step 4: implement the minimum coordinator**

The coordinator:

1. reads one eligible EventGrid Outbox record without holding a transaction across Sidecar;
2. converts it to SubmitDeliveryIntent;
3. calls SidecarIngress, which commits T2 independently;
4. optionally triggers a named test fault after T2;
5. opens a new EventGrid transaction for T3;
6. updates Outbox by expected current state and intent id;
7. returns the durable Sidecar result.

No direct cross-ledger SQL is allowed.

- [ ] **Step 5: run GREEN**

~~~powershell
uv run pytest tests/integration/test_outbox_handoff.py::test_sidecar_commit_then_response_loss_converges_to_one_job -q
~~~

Expected: PASS.

- [ ] **Step 6: add one RED test per crash window**

Cover:

1. crash before T1 commit leaves no facts;
2. crash after T1/before T2 leaves PENDING Outbox and no Job;
3. crash before T2 commit leaves PENDING Outbox and no partial Sidecar fact;
4. crash after T2/before T3 leaves one Job and PENDING Outbox;
5. crash before T3 commit leaves one Job and PENDING Outbox;
6. retry after every crash converges to one revision, one Outbox and one Job;
7. retryable Sidecar rejection preserves eligible Outbox;
8. permanent rejection marks Outbox terminal but never changes Canonical/EventHead;
9. two handoff workers race and still create one Job.

- [ ] **Step 7: run all persistence checks and commit**

~~~powershell
uv run pytest tests/architecture tests/integration -q
uv run ruff check .
uv run pyright
git add src/astrmesh/eventgrid/outbox_service.py src/astrmesh/runtime/handoff.py tests/integration/test_outbox_handoff.py
git commit -m "feat: prove independent Outbox handoff transactions"
~~~

### Task 9: Expose G0 Status And Stop At Missing Hardware

**Files:**
- Create: src/astrmesh/g0/cli.py
- Create: src/astrmesh/g0/hardware_probe.py
- Create: docs/grounding/meshtastic.md
- Create: tests/g0/test_cli.py
- Modify: pyproject.toml
- Generate: uv.lock

- [ ] **Step 1: write failing CLI tests**

~~~python
from pathlib import Path

from astrmesh.g0.cli import main


def test_verify_pending_candidate_returns_blocked_exit(capsys) -> None:
    code = main(["verify", "--candidate", "profiles/g0-candidate.json"])
    output = capsys.readouterr().out
    assert code == 2
    assert "BLOCKED_HARDWARE" in output


def test_probe_without_devices_records_missing_input(tmp_path: Path) -> None:
    code = main([
        "probe-hardware",
        "--candidate", "profiles/g0-candidate.json",
        "--output-dir", str(tmp_path),
    ])
    assert code == 2
    inventory = (tmp_path / "hardware-inventory.json").read_text(encoding="utf-8")
    assert "BLOCKED_HARDWARE" in inventory


def test_show_reports_gate_state_without_mutating_evidence(capsys) -> None:
    import hashlib

    artifact_dir = Path("artifacts/g0/g0-pending-local-v1")

    def snapshot() -> dict[str, str]:
        return {
            str(path): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(artifact_dir.rglob("*"))
            if path.is_file()
        }

    before = snapshot()
    code = main(["show", "--candidate", "profiles/g0-candidate.json"])
    output = capsys.readouterr().out
    after = snapshot()

    assert code == 0
    assert "G0_CANDIDATE" in output
    assert "BLOCKED_HARDWARE" in output
    assert before == after
~~~

- [ ] **Step 2: run RED**

~~~powershell
uv run pytest tests/g0/test_cli.py -q
~~~

Expected: FAIL because the CLI is absent.

- [ ] **Step 3: implement an argparse CLI with honest exits**

Commands and exit codes:

- verify: 0 only for independently verified G0_PASS, 1 malformed/FAIL, 2 valid DRAFT/NOT_RUN/BLOCKED_HARDWARE;
- probe-hardware: inspect only explicitly configured serial targets; absent targets write BLOCKED_HARDWARE and return 2;
- show: exit 0; print gate state, artifact states and issues without mutating evidence (read-only status, proven by a RED test that snapshots artifact hashes before and after the call).

Add:

~~~toml
[project.scripts]
astrmesh-g0 = "astrmesh.g0.cli:entrypoint"
~~~

- [ ] **Step 4: ground every future Meshtastic API**

docs/grounding/meshtastic.md records target device A/B model, installed library/CLI version and local source path, firmware, region/channel/radio profile, observed payload limit, exact ACK fields/scope/target, commands, exit codes and packet-trace hashes.

For this candidate every unavailable item is explicitly BLOCKED_HARDWARE. Do not add Meshtastic imports or adapter calls until actual installed source or official documentation establishes signatures.

- [ ] **Step 5: run GREEN and prove the gate remains closed**

~~~powershell
uv run pytest tests/g0/test_cli.py -q
uv run astrmesh-g0 verify --candidate profiles/g0-candidate.json
~~~

Expected: tests PASS. The verifier exits 2 and names all blocked/not-run artifacts. That non-zero result is the correct pre-G0 outcome.

- [ ] **Step 6: run the Python engineering validator and four gates**

~~~powershell
# Resolve the 2718lab python-engineering validator via an env var so this gate is reproducible
# on any machine and not pinned to one user home or devkit version: point PYENG_VALIDATOR at that
# skill's scripts/validate_project.py. If it is not provisioned, mark this step BLOCKED in evidence
# rather than skipping it silently.
python "$env:PYENG_VALIDATOR" .
uv lock --check
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run pytest
~~~

Expected: validator and all four commands exit 0. The separate G0 verifier remains exit 2 until required evidence is supplied.

- [ ] **Step 7: commit**

~~~powershell
git add pyproject.toml uv.lock src/astrmesh/g0 docs/grounding tests/g0
git commit -m "feat: expose honest G0 status"
~~~

## Plan Exit Review

Dispatch a fresh specification reviewer, then a separate code-quality reviewer. This pre-G0 plan is accepted only when:

1. every production behavior has an observed RED before implementation;
2. package and SQL ownership tests pass;
3. T1/T2/T3 crash and concurrency tests converge without duplicate facts;
4. profile/vector artifacts are immutable and a changed value requires a new profile id;
5. manifest approval is independent — the verifier resolves generator and approver to distinct active actors in `contracts/actors/actor-registry-v1.json` and (g0-manifest-v2) verifies an Ed25519 approval signature bound to the entry's artifact_id, source_sha256 and evidence-file hashes against the resolved approver's registered active public key; until that signed-approval verification exists with observed-RED coverage, any `overall_status: PASS` yields `UNSIGNED_APPROVAL_PROTOCOL` and no G0_PASS may be declared — and hardware evidence cannot use analytic/simulation origin (design: `docs/superpowers/decisions/2026-07-17-g0-approver-identity-hardening.md`);
6. G0 remains BLOCKED_HARDWARE with no active-g0.json;
7. no production MeshCAP codec, Meshtastic adapter or Lab shortcut exists.

## Exact Post-G0 Sequence

Once target hardware exists, execute these gates in order:

1. inventory and ACK bench probe;
2. metric/auth/retention policy plus threat model;
3. code-table/security/wire joint candidate;
4. all seven message families with minimum, maximum, invalid and single-bit-tamper reference vectors;
5. Terminal spike EVENT → TERMINAL_CONFIRM → RECEIPT → ACTION_RESULT;
6. calibration resource run, then an independent-seed holdout run;
7. final candidate 24-hour WAL/checkpoint, full-queue, full-disk and legal-node-overrate test;
8. independent approval and immutable active-g0.json.

The next production plan then implements:

1. MeshCAP codec/auth/replay/short-id against fixed vectors without rewriting them;
2. raw-frame TransportPort and deterministic one-node Lab;
3. Terminal database, inbox, proposal and ACTION_RESULT projection;
4. Sidecar compile/attempt/inbound pipeline;
5. full P0.1 chain Outbox → Job → Attempt → Transport → Terminal durable receive → VerifiedInbound → Receipt/ProposalDedup + ACTION_RESULT Outbox → Terminal result;
6. Runtime/Terminal versioned APIs;
7. selected standalone EventGrid/Terminal frontend and Playwright acceptance;
8. P0.1-specific evidence ids that do not claim Task, CLEAR, six-node or full LAB-E2E completion.

Profile hashes, field widths, algorithms and expected binary bytes in that plan must be copied from verified G0 artifacts, never inferred in advance.
