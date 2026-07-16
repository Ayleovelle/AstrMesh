import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from astrmesh.auth.registry import Actor, ActorRegistry
from astrmesh.evidence import hashes as evidence_hashes
from astrmesh.evidence import manifest as manifest_module
from astrmesh.evidence.manifest import verify_g0_manifest

SOURCE_HASH = "1" * 64
REPORT_BYTES = b"measured"
REPORT_HASH = hashlib.sha256(REPORT_BYTES).hexdigest()
ROOT = Path(__file__).parents[3]
SCHEMA_PATH = ROOT / "contracts" / "evidence" / "g0-manifest-v1.schema.json"
REQUIRED_ARTIFACT_IDS = (
    "payload-budget",
    "resource-budget",
    "wire-vectors",
    "threat-model",
    "code-tables",
    "runtime-profile",
    "hardware-inventory",
    "ack-semantics",
    "terminal-spike",
    "product-profile",
)
HARDWARE_ARTIFACT_IDS = frozenset(
    {
        "payload-budget",
        "hardware-inventory",
        "ack-semantics",
        "terminal-spike",
    }
)
TEST_REGISTRY = ActorRegistry.from_actors(
    (
        Actor("hardware-integrator", "Hardware Integrator", (), "active", ("generate", "approve")),
        Actor(
            "independent-reviewer", "Independent Reviewer", (), "active", ("generate", "approve")
        ),
    )
)


def pass_entry(**overrides: object) -> dict[str, object]:
    entry: dict[str, object] = {
        "artifact_id": "ack-semantics",
        "status": "PASS",
        "evidence_origin": "bench_hardware",
        "responsible_role": "hardware-integrator",
        "generator": "hardware-integrator",
        "approver": "independent-reviewer",
        "unresolved_critical_high": 0,
        "started_at": "2026-07-16T00:00:00Z",
        "finished_at": "2026-07-16T00:01:00Z",
        "command": "astrmesh-g0 probe-ack",
        "exit_code": 0,
        "sut_id": "meshtastic-pair-a-b",
        "source_sha256": SOURCE_HASH,
        "environment": {
            "os": "windows",
            "minimum_host": "x86_64-python-3.12",
        },
        "files": [{"path": "report.txt", "sha256": REPORT_HASH}],
    }
    entry.update(overrides)
    return entry


def required_pass_entries() -> list[dict[str, object]]:
    return [
        pass_entry(
            artifact_id=artifact_id,
            evidence_origin=(
                "bench_hardware" if artifact_id in HARDWARE_ARTIFACT_IDS else "analytic"
            ),
        )
        for artifact_id in REQUIRED_ARTIFACT_IDS
    ]


def write_manifest(
    tmp_path: Path,
    entries: list[dict[str, object]],
    **overrides: object,
) -> Path:
    report = tmp_path / "report.txt"
    if not report.exists():
        report.write_bytes(REPORT_BYTES)
    manifest: dict[str, object] = {
        "schema_version": "g0-manifest-v1",
        "profile_id": "g0-test",
        "overall_status": "PASS",
        "generated_at": "2026-07-16T00:02:00Z",
        "source_sha256": SOURCE_HASH,
        "sut_id": "meshtastic-pair-a-b",
        "tool_versions": {"astrmesh": "0.1.0.dev1"},
        "entries": entries,
    }
    manifest.update(overrides)
    path = tmp_path / "g0-manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    return path


def test_pass_requires_matching_bench_artifact_hash(tmp_path: Path) -> None:
    report = tmp_path / "report.txt"
    report.write_text("measured", encoding="utf-8")
    entry = pass_entry(
        files=[
            {
                "path": "report.txt",
                "sha256": hashlib.sha256(b"different").hexdigest(),
            }
        ]
    )

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]))

    assert result.passed is False
    assert "HASH_MISMATCH" in {issue.code for issue in result.issues}


def test_evidence_path_cannot_escape_manifest_directory(tmp_path: Path) -> None:
    outside = tmp_path.parent / f"{tmp_path.name}-outside.txt"
    outside.write_text("outside", encoding="utf-8")
    entry = pass_entry(
        files=[
            {
                "path": f"../{outside.name}",
                "sha256": hashlib.sha256(b"outside").hexdigest(),
            }
        ]
    )

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]))

    assert result.passed is False
    assert "PATH_ESCAPE" in {issue.code for issue in result.issues}


def test_pass_entry_cannot_approve_its_own_evidence(tmp_path: Path) -> None:
    entry = pass_entry(approver="hardware-integrator")

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]), registry=TEST_REGISTRY)

    assert result.passed is False
    assert "SELF_APPROVAL" in {issue.code for issue in result.issues}


def test_artifact_ids_must_be_unique(tmp_path: Path) -> None:
    entries = [pass_entry(), pass_entry()]

    result = verify_g0_manifest(write_manifest(tmp_path, entries))

    assert result.passed is False
    assert "DUPLICATE_ARTIFACT" in {issue.code for issue in result.issues}


def test_pass_rejects_open_critical_or_high_findings(tmp_path: Path) -> None:
    entry = pass_entry(unresolved_critical_high=1)

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]))

    assert result.passed is False
    assert "OPEN_HIGH_RISK" in {issue.code for issue in result.issues}


def test_overall_pass_requires_every_entry_to_pass(tmp_path: Path) -> None:
    entry = pass_entry(
        status="BLOCKED_HARDWARE",
        approver="",
        files=[],
    )

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]))

    assert result.passed is False
    assert "FALSE_OVERALL_PASS" in {issue.code for issue in result.issues}


def test_hardware_artifact_requires_bench_hardware_origin(tmp_path: Path) -> None:
    entry = pass_entry(evidence_origin="simulation")

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]))

    assert result.passed is False
    assert "INVALID_EVIDENCE_ORIGIN" in {issue.code for issue in result.issues}


@pytest.mark.parametrize(
    ("field", "value", "issue_code"),
    (
        ("source_sha256", "2" * 64, "SOURCE_MISMATCH"),
        ("sut_id", "different-sut", "SUT_MISMATCH"),
    ),
)
def test_pass_entry_must_match_manifest_identity(
    tmp_path: Path,
    field: str,
    value: str,
    issue_code: str,
) -> None:
    entry = pass_entry(**{field: value})

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]))

    assert result.passed is False
    assert issue_code in {issue.code for issue in result.issues}


@pytest.mark.parametrize(
    ("field", "issue_code"),
    (
        ("responsible_role", "MISSING_RESPONSIBLE_ROLE"),
        ("generator", "MISSING_GENERATOR"),
        ("approver", "MISSING_APPROVER"),
    ),
)
def test_pass_requires_accountable_roles(
    tmp_path: Path,
    field: str,
    issue_code: str,
) -> None:
    entry = pass_entry(**{field: ""})

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]))

    assert result.passed is False
    assert issue_code in {issue.code for issue in result.issues}


@pytest.mark.parametrize(
    ("field", "value"),
    (
        ("schema_version", "g0-manifest-v2"),
        ("profile_id", ""),
        ("overall_status", "UNKNOWN"),
        ("generated_at", ""),
        ("source_sha256", "not-a-sha256"),
        ("sut_id", ""),
        ("tool_versions", {}),
    ),
)
def test_manifest_metadata_is_validated(
    tmp_path: Path,
    field: str,
    value: object,
) -> None:
    result = verify_g0_manifest(write_manifest(tmp_path, [pass_entry()], **{field: value}))

    assert result.passed is False
    assert "INVALID_MANIFEST" in {issue.code for issue in result.issues}


@pytest.mark.parametrize(
    ("field", "value"),
    (
        ("artifact_id", ""),
        ("status", "UNKNOWN"),
        ("evidence_origin", "unknown"),
        ("responsible_role", ""),
        ("started_at", ""),
        ("finished_at", ""),
        ("command", ""),
        ("exit_code", "0"),
        ("environment", {}),
        ("files", []),
    ),
)
def test_pass_entry_metadata_is_validated(
    tmp_path: Path,
    field: str,
    value: object,
) -> None:
    result = verify_g0_manifest(write_manifest(tmp_path, [pass_entry(**{field: value})]))

    assert result.passed is False
    assert "INVALID_ENTRY" in {issue.code for issue in result.issues}


@pytest.mark.parametrize("scope", ("manifest", "entry"))
def test_unknown_fields_are_rejected(tmp_path: Path, scope: str) -> None:
    entry = pass_entry()
    manifest_overrides: dict[str, object] = {}
    if scope == "manifest":
        manifest_overrides["unexpected"] = True
    else:
        entry["unexpected"] = True

    result = verify_g0_manifest(write_manifest(tmp_path, [entry], **manifest_overrides))

    assert result.passed is False
    assert "UNKNOWN_FIELD" in {issue.code for issue in result.issues}


def test_missing_evidence_file_is_rejected(tmp_path: Path) -> None:
    entry = pass_entry(
        files=[{"path": "missing.txt", "sha256": "0" * 64}],
    )

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]))

    assert result.passed is False
    assert "MISSING_FILE" in {issue.code for issue in result.issues}


def test_valid_manifest_is_blocked_by_unsigned_approval_latch(tmp_path: Path) -> None:
    report = tmp_path / "report.txt"
    report.write_text("measured", encoding="utf-8")

    result = verify_g0_manifest(
        write_manifest(tmp_path, required_pass_entries()), registry=TEST_REGISTRY
    )

    # An otherwise fully-valid PASS manifest still cannot verify: the signed-approval
    # protocol (actor-registry resolution + Ed25519 approval, g0-manifest-v2) is not yet
    # implemented, so the verifier fails closed. Generator and approver resolve to distinct
    # active registered actors, so the latch is the SOLE remaining issue, proving the
    # manifest is valid on every other axis and only the approval gate blocks it.
    assert result.passed is False
    assert {issue.code for issue in result.issues} == {"UNSIGNED_APPROVAL_PROTOCOL"}


def test_json_schema_closes_every_object_shape() -> None:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

    assert schema["additionalProperties"] is False
    assert schema["$defs"]["entry"]["additionalProperties"] is False
    assert schema["$defs"]["environment"]["additionalProperties"] is False
    assert schema["$defs"]["evidence_file"]["additionalProperties"] is False
    assert schema["properties"]["overall_status"]["enum"] == [
        "DRAFT",
        "NOT_RUN",
        "BLOCKED_HARDWARE",
        "FAIL",
        "PASS",
    ]
    assert schema["$defs"]["entry"]["properties"]["evidence_origin"]["enum"] == [
        "analytic",
        "simulation",
        "bench_hardware",
    ]


def test_manifest_generated_at_must_be_utc(tmp_path: Path) -> None:
    result = verify_g0_manifest(
        write_manifest(
            tmp_path,
            [pass_entry()],
            generated_at="2026-07-16T01:02:00+01:00",
        )
    )

    assert result.passed is False
    assert "INVALID_MANIFEST" in {issue.code for issue in result.issues}


@pytest.mark.parametrize("field", ("started_at", "finished_at"))
def test_entry_timestamps_must_be_utc(tmp_path: Path, field: str) -> None:
    entry = pass_entry(**{field: "not-a-timestamp"})

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]))

    assert result.passed is False
    assert "INVALID_ENTRY" in {issue.code for issue in result.issues}


def test_evidence_times_must_be_monotonic(tmp_path: Path) -> None:
    entry = pass_entry(
        started_at="2026-07-16T00:02:00Z",
        finished_at="2026-07-16T00:01:00Z",
    )

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]))

    assert result.passed is False
    assert "INVALID_TIME_ORDER" in {issue.code for issue in result.issues}


def test_manifest_is_generated_after_evidence_finishes(tmp_path: Path) -> None:
    entry = pass_entry(finished_at="2026-07-16T00:03:00Z")

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]))

    assert result.passed is False
    assert "INVALID_TIME_ORDER" in {issue.code for issue in result.issues}


def test_pass_requires_zero_command_exit_code(tmp_path: Path) -> None:
    entry = pass_entry(exit_code=1)

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]))

    assert result.passed is False
    assert "NONZERO_PASS_EXIT" in {issue.code for issue in result.issues}


def test_overall_pass_requires_every_v1_artifact(tmp_path: Path) -> None:
    entries = [
        entry for entry in required_pass_entries() if entry["artifact_id"] != "payload-budget"
    ]

    result = verify_g0_manifest(write_manifest(tmp_path, entries))

    assert result.passed is False
    assert ("MISSING_REQUIRED_ARTIFACT", "payload-budget") in {
        (issue.code, issue.artifact_id) for issue in result.issues
    }


def test_overall_pass_rejects_unknown_artifact(tmp_path: Path) -> None:
    entries = required_pass_entries()
    entries.append(pass_entry(artifact_id="future-artifact", evidence_origin="analytic"))

    result = verify_g0_manifest(write_manifest(tmp_path, entries))

    assert result.passed is False
    assert ("UNKNOWN_ARTIFACT", "future-artifact") in {
        (issue.code, issue.artifact_id) for issue in result.issues
    }


@pytest.mark.parametrize(
    ("generator", "approver"),
    (
        ("Hardware-Integrator", "hardware-integrator"),
        (" hardware-integrator", "hardware-integrator"),
        ("hardware-integrator", "hardware-integrator "),
    ),
)
def test_self_approval_normalizes_identity(
    tmp_path: Path,
    generator: str,
    approver: str,
) -> None:
    entry = pass_entry(generator=generator, approver=approver)

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]), registry=TEST_REGISTRY)

    assert result.passed is False
    assert "SELF_APPROVAL" in {issue.code for issue in result.issues}


@pytest.mark.parametrize(
    "approver",
    (
        "hardware-integrator​",
        "hardware-‌integrator",
        "hardware-integrator﻿",
    ),
)
def test_self_approval_resists_invisible_evasion(tmp_path: Path, approver: str) -> None:
    entry = pass_entry(generator="hardware-integrator", approver=approver)

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]), registry=TEST_REGISTRY)

    assert result.passed is False
    assert "SELF_APPROVAL" in {issue.code for issue in result.issues}


def test_unregistered_generator_and_approver_are_rejected(tmp_path: Path) -> None:
    empty = ActorRegistry.from_actors(())
    entry = pass_entry(generator="mallory", approver="mallory-two")

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]), registry=empty)

    codes = {issue.code for issue in result.issues}
    assert result.passed is False
    assert "UNKNOWN_GENERATOR" in codes
    assert "UNKNOWN_APPROVER" in codes


def test_approver_without_approve_capability_is_rejected(tmp_path: Path) -> None:
    registry = ActorRegistry.from_actors(
        (
            Actor("gen-actor", "Gen", (), "active", ("generate",)),
            Actor("rev-actor", "Rev", (), "active", ("generate",)),
        )
    )
    entry = pass_entry(generator="gen-actor", approver="rev-actor")

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]), registry=registry)

    assert result.passed is False
    assert "APPROVER_NOT_AUTHORIZED" in {issue.code for issue in result.issues}


def test_revoked_approver_is_rejected(tmp_path: Path) -> None:
    registry = ActorRegistry.from_actors(
        (
            Actor("gen-actor", "Gen", (), "active", ("generate",)),
            Actor("rev-actor", "Rev", (), "revoked", ("approve",)),
        )
    )
    entry = pass_entry(generator="gen-actor", approver="rev-actor")

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]), registry=registry)

    assert result.passed is False
    assert "UNKNOWN_APPROVER" in {issue.code for issue in result.issues}


def test_alias_resolved_self_approval_is_rejected(tmp_path: Path) -> None:
    registry = ActorRegistry.from_actors(
        (
            Actor(
                "solo-operator",
                "Solo",
                ("hardware-integrator", "independent-reviewer"),
                "active",
                ("generate", "approve"),
            ),
        )
    )
    entry = pass_entry(generator="hardware-integrator", approver="independent-reviewer")

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]), registry=registry)

    assert result.passed is False
    assert "SELF_APPROVAL" in {issue.code for issue in result.issues}


@pytest.mark.parametrize(
    ("field", "value"),
    (
        ("responsible_role", " hardware-integrator"),
        ("generator", "hardware-integrator "),
        ("approver", " independent-reviewer "),
    ),
)
def test_pass_identity_rejects_surrounding_whitespace(
    tmp_path: Path,
    field: str,
    value: str,
) -> None:
    entry = pass_entry(**{field: value})

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]))

    assert result.passed is False
    assert "INVALID_ENTRY" in {issue.code for issue in result.issues}


def test_non_utf8_manifest_is_invalid(tmp_path: Path) -> None:
    path = tmp_path / "g0-manifest.json"
    path.write_bytes(b"\xff")

    result = verify_g0_manifest(path)

    assert result.passed is False
    assert "INVALID_MANIFEST" in {issue.code for issue in result.issues}


def test_evidence_file_read_error_is_reported(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_read(_: Path) -> str:
        raise OSError("simulated evidence read failure")

    monkeypatch.setattr(manifest_module, "sha256_file", fail_read)

    result = verify_g0_manifest(write_manifest(tmp_path, [pass_entry()]))

    assert result.passed is False
    assert "FILE_READ_ERROR" in {issue.code for issue in result.issues}


@pytest.mark.parametrize(
    ("scope", "needle"),
    (
        ("manifest", '"profile_id": "g0-test"'),
        ("entry", '"artifact_id": "ack-semantics"'),
        ("environment", '"os": "windows"'),
        ("evidence_file", '"path": "report.txt"'),
    ),
)
def test_duplicate_json_key_is_rejected_at_any_object_depth(
    tmp_path: Path,
    scope: str,
    needle: str,
) -> None:
    del scope
    path = write_manifest(tmp_path, [pass_entry()])
    encoded = path.read_text(encoding="utf-8")
    assert encoded.count(needle) == 1
    path.write_text(encoded.replace(needle, f"{needle}, {needle}"), encoding="utf-8")

    result = verify_g0_manifest(path)

    assert result.passed is False
    assert "DUPLICATE_JSON_KEY" in {issue.code for issue in result.issues}


@pytest.mark.parametrize(
    ("field", "value", "issue_code"),
    (
        ("generated_at", "2026-07-16T00:02:00+00:00", "INVALID_MANIFEST"),
        ("started_at", "2026-07-16T00:00:00+00:00", "INVALID_ENTRY"),
        ("finished_at", "2026-07-16T00:01:00+00:00", "INVALID_ENTRY"),
    ),
)
def test_runtime_requires_strict_z_timestamp_syntax(
    tmp_path: Path,
    field: str,
    value: str,
    issue_code: str,
) -> None:
    entry = pass_entry()
    manifest_overrides: dict[str, object] = {}
    if field == "generated_at":
        manifest_overrides[field] = value
    else:
        entry[field] = value

    result = verify_g0_manifest(write_manifest(tmp_path, [entry], **manifest_overrides))

    assert result.passed is False
    assert issue_code in {issue.code for issue in result.issues}


def test_schema_and_runtime_share_strict_utc_timestamp_pattern() -> None:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    timestamp_ref = {"$ref": "#/$defs/utc_timestamp"}
    expected_pattern = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$"

    assert schema["properties"]["generated_at"] == timestamp_ref
    assert schema["$defs"]["entry"]["properties"]["started_at"] == timestamp_ref
    assert schema["$defs"]["entry"]["properties"]["finished_at"] == timestamp_ref
    assert schema["$defs"]["utc_timestamp"]["pattern"] == expected_pattern
    assert manifest_module.UTC_TIMESTAMP_PATTERN.pattern == expected_pattern


def test_schema_pass_requires_zero_exit_code() -> None:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    pass_properties = schema["$defs"]["entry"]["allOf"][0]["then"]["properties"]

    assert pass_properties["exit_code"] == {"const": 0}


def test_schema_pass_requires_zero_unresolved_findings() -> None:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    pass_properties = schema["$defs"]["entry"]["allOf"][0]["then"]["properties"]

    assert pass_properties["unresolved_critical_high"] == {"const": 0}


def test_g0_artifact_registry_is_single_policy_source() -> None:
    expected = {
        artifact_id: artifact_id in HARDWARE_ARTIFACT_IDS for artifact_id in REQUIRED_ARTIFACT_IDS
    }

    assert manifest_module.G0_ARTIFACT_REGISTRY == expected
    assert not hasattr(manifest_module, "HARDWARE_ARTIFACTS")


@pytest.mark.parametrize("artifact_id", sorted(HARDWARE_ARTIFACT_IDS))
def test_every_hardware_artifact_requires_bench_evidence(
    tmp_path: Path,
    artifact_id: str,
) -> None:
    entry = pass_entry(artifact_id=artifact_id, evidence_origin="simulation")

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]))

    assert result.passed is False
    assert "INVALID_EVIDENCE_ORIGIN" in {issue.code for issue in result.issues}


def test_sha256_rejects_file_changed_during_read(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    report = tmp_path / "report.txt"
    report.write_bytes(REPORT_BYTES)
    before = SimpleNamespace(
        st_dev=1,
        st_ino=2,
        st_size=len(REPORT_BYTES),
        st_mtime_ns=3,
        st_ctime_ns=4,
    )
    after = SimpleNamespace(
        st_dev=1,
        st_ino=2,
        st_size=len(REPORT_BYTES) + 1,
        st_mtime_ns=3,
        st_ctime_ns=4,
    )
    snapshots = iter((before, after))
    monkeypatch.setattr(
        evidence_hashes,
        "fstat",
        lambda _: next(snapshots),
        raising=False,
    )

    with pytest.raises(OSError, match="changed while hashing"):
        evidence_hashes.sha256_file(report)


def test_changed_evidence_file_is_reported(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    before = SimpleNamespace(
        st_dev=1,
        st_ino=2,
        st_size=len(REPORT_BYTES),
        st_mtime_ns=3,
        st_ctime_ns=4,
    )
    after = SimpleNamespace(
        st_dev=1,
        st_ino=2,
        st_size=len(REPORT_BYTES),
        st_mtime_ns=5,
        st_ctime_ns=4,
    )
    snapshots = iter((before, after))
    monkeypatch.setattr(
        evidence_hashes,
        "fstat",
        lambda _: next(snapshots),
        raising=False,
    )

    result = verify_g0_manifest(write_manifest(tmp_path, [pass_entry()]))

    assert result.passed is False
    assert "FILE_READ_ERROR" in {issue.code for issue in result.issues}


RUN_ONLY_FIELDS = ("started_at", "finished_at", "command", "exit_code", "files")


def pending_entry(**overrides: object) -> dict[str, object]:
    entry: dict[str, object] = {
        "artifact_id": "wire-vectors",
        "status": "NOT_RUN",
        "evidence_origin": "analytic",
        "responsible_role": "meshcap-owner",
        "generator": "",
        "approver": "",
        "unresolved_critical_high": 0,
        "sut_id": "meshtastic-pair-a-b",
        "source_sha256": SOURCE_HASH,
        "environment": {
            "os": "windows",
            "minimum_host": "x86_64-python-3.12",
        },
    }
    entry.update(overrides)
    return entry


@pytest.mark.parametrize("status", ("DRAFT", "NOT_RUN", "BLOCKED_HARDWARE"))
def test_pending_entry_may_omit_run_only_fields(tmp_path: Path, status: str) -> None:
    entry = pending_entry(status=status)

    result = verify_g0_manifest(write_manifest(tmp_path, [entry], overall_status=status))

    assert result.passed is False
    assert result.issues == ()


@pytest.mark.parametrize("field", RUN_ONLY_FIELDS)
def test_pass_entry_still_requires_run_fields(tmp_path: Path, field: str) -> None:
    entry = pass_entry()
    del entry[field]

    result = verify_g0_manifest(write_manifest(tmp_path, [entry]))

    assert result.passed is False
    assert "INVALID_ENTRY" in {issue.code for issue in result.issues}


def test_schema_requires_run_fields_only_for_pass() -> None:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    entry = schema["$defs"]["entry"]
    run_fields = set(RUN_ONLY_FIELDS)

    assert run_fields.isdisjoint(entry["required"])
    assert run_fields <= set(entry["allOf"][0]["then"]["required"])
