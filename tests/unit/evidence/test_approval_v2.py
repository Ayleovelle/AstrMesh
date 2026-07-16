import hashlib
import json
from pathlib import Path
from typing import Any

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from astrmesh.auth.registry import Actor, ActorKey, ActorRegistry
from astrmesh.evidence.approval import approval_message, approval_statement
from astrmesh.evidence.manifest import verify_g0_manifest

SOURCE_HASH = "1" * 64
REPORT_BYTES = b"measured"
REPORT_HASH = hashlib.sha256(REPORT_BYTES).hexdigest()
PROFILE_ID = "g0-signed"
SUT_ID = "meshtastic-pair-a-b"
APPROVED_AT = "2026-07-16T00:01:30Z"
APPROVER_KEY_ID = "rev-key-1"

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
    {"payload-budget", "hardware-inventory", "ack-semantics", "terminal-spike"}
)


def _pass_entry(artifact_id: str) -> dict[str, Any]:
    origin = "bench_hardware" if artifact_id in HARDWARE_ARTIFACT_IDS else "analytic"
    return {
        "artifact_id": artifact_id,
        "status": "PASS",
        "evidence_origin": origin,
        "responsible_role": "hardware-integrator",
        "generator": "gen-operator",
        "approver": "rev-operator",
        "unresolved_critical_high": 0,
        "started_at": "2026-07-16T00:00:00Z",
        "finished_at": "2026-07-16T00:01:00Z",
        "command": "astrmesh-g0 probe",
        "exit_code": 0,
        "sut_id": SUT_ID,
        "source_sha256": SOURCE_HASH,
        "environment": {"os": "windows", "minimum_host": "x86_64-python-3.12"},
        "files": [{"path": "report.txt", "sha256": REPORT_HASH}],
    }


def _sign(private_key: Ed25519PrivateKey, entry: dict[str, Any]) -> str:
    statement = approval_statement(
        profile_id=PROFILE_ID,
        sut_id=SUT_ID,
        source_sha256=SOURCE_HASH,
        artifact_id=entry["artifact_id"],
        evidence_origin=entry["evidence_origin"],
        unresolved_critical_high=entry["unresolved_critical_high"],
        files=entry["files"],
        generator_actor_id="gen-operator",
        approver_actor_id="rev-operator",
        approved_at=APPROVED_AT,
    )
    return private_key.sign(approval_message(statement)).hex()


def _registry(public_key_hex: str, *, key_status: str = "active") -> ActorRegistry:
    return ActorRegistry.from_actors(
        (
            Actor("gen-operator", "Gen", (), "active", ("generate",)),
            Actor(
                "rev-operator",
                "Rev",
                (),
                "active",
                ("generate", "approve"),
                (ActorKey(APPROVER_KEY_ID, "ed25519", public_key_hex, key_status),),
            ),
        )
    )


def _write_manifest(tmp_path: Path, entries: list[dict[str, Any]]) -> Path:
    (tmp_path / "report.txt").write_bytes(REPORT_BYTES)
    manifest = {
        "schema_version": "g0-manifest-v2",
        "profile_id": PROFILE_ID,
        "overall_status": "PASS",
        "generated_at": "2026-07-16T00:02:00Z",
        "source_sha256": SOURCE_HASH,
        "sut_id": SUT_ID,
        "tool_versions": {"astrmesh": "0.1.0.dev1"},
        "entries": entries,
    }
    path = tmp_path / "g0-manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    return path


def _signed_entries(private_key: Ed25519PrivateKey) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for artifact_id in REQUIRED_ARTIFACT_IDS:
        entry = _pass_entry(artifact_id)
        entry["approval"] = {
            "approver_key_id": APPROVER_KEY_ID,
            "approved_at": APPROVED_AT,
            "signature": _sign(private_key, entry),
        }
        entries.append(entry)
    return entries


def test_fully_signed_v2_manifest_verifies(tmp_path: Path) -> None:
    private_key = Ed25519PrivateKey.generate()
    registry = _registry(private_key.public_key().public_bytes_raw().hex())

    result = verify_g0_manifest(
        _write_manifest(tmp_path, _signed_entries(private_key)), registry=registry
    )

    assert result.passed is True
    assert result.issues == ()


def test_generator_without_generate_capability_is_rejected(tmp_path: Path) -> None:
    private_key = Ed25519PrivateKey.generate()
    public_hex = private_key.public_key().public_bytes_raw().hex()
    registry = ActorRegistry.from_actors(
        (
            Actor("gen-operator", "Gen", (), "active", ("approve",)),
            Actor(
                "rev-operator",
                "Rev",
                (),
                "active",
                ("generate", "approve"),
                (ActorKey(APPROVER_KEY_ID, "ed25519", public_hex, "active"),),
            ),
        )
    )

    result = verify_g0_manifest(
        _write_manifest(tmp_path, _signed_entries(private_key)), registry=registry
    )

    assert result.passed is False
    assert "GENERATOR_NOT_AUTHORIZED" in {issue.code for issue in result.issues}


def test_v2_pass_without_approval_is_rejected(tmp_path: Path) -> None:
    private_key = Ed25519PrivateKey.generate()
    registry = _registry(private_key.public_key().public_bytes_raw().hex())
    entries = _signed_entries(private_key)
    del entries[0]["approval"]

    result = verify_g0_manifest(_write_manifest(tmp_path, entries), registry=registry)

    assert result.passed is False
    assert "MISSING_APPROVAL" in {issue.code for issue in result.issues}


def test_tampered_file_hash_breaks_signature(tmp_path: Path) -> None:
    private_key = Ed25519PrivateKey.generate()
    registry = _registry(private_key.public_key().public_bytes_raw().hex())
    entries = _signed_entries(private_key)
    entries[0]["files"] = [{"path": "report.txt", "sha256": "0" * 64}]

    result = verify_g0_manifest(_write_manifest(tmp_path, entries), registry=registry)

    assert result.passed is False
    assert "APPROVAL_SIGNATURE_INVALID" in {issue.code for issue in result.issues}


def test_approval_key_not_owned_by_approver_is_rejected(tmp_path: Path) -> None:
    private_key = Ed25519PrivateKey.generate()
    registry = _registry(private_key.public_key().public_bytes_raw().hex())
    entries = _signed_entries(private_key)
    entries[0]["approval"]["approver_key_id"] = "gen-key-not-registered"

    result = verify_g0_manifest(_write_manifest(tmp_path, entries), registry=registry)

    assert result.passed is False
    assert "APPROVAL_KEY_MISMATCH" in {issue.code for issue in result.issues}


def test_signature_copied_from_other_artifact_is_rejected(tmp_path: Path) -> None:
    private_key = Ed25519PrivateKey.generate()
    registry = _registry(private_key.public_key().public_bytes_raw().hex())
    entries = _signed_entries(private_key)
    # Splice the signature bound to entries[1]'s artifact_id onto entries[0].
    entries[0]["approval"]["signature"] = entries[1]["approval"]["signature"]

    result = verify_g0_manifest(_write_manifest(tmp_path, entries), registry=registry)

    assert result.passed is False
    assert "APPROVAL_SIGNATURE_INVALID" in {issue.code for issue in result.issues}


def test_revoked_key_is_rejected(tmp_path: Path) -> None:
    private_key = Ed25519PrivateKey.generate()
    registry = _registry(private_key.public_key().public_bytes_raw().hex(), key_status="revoked")

    result = verify_g0_manifest(
        _write_manifest(tmp_path, _signed_entries(private_key)), registry=registry
    )

    assert result.passed is False
    assert "APPROVAL_KEY_MISMATCH" in {issue.code for issue in result.issues}


@pytest.mark.parametrize("registry_arg", (None,))
def test_v1_manifest_still_latched(tmp_path: Path, registry_arg: object) -> None:
    del registry_arg
    (tmp_path / "report.txt").write_bytes(REPORT_BYTES)
    entry = _pass_entry("ack-semantics")
    manifest = {
        "schema_version": "g0-manifest-v1",
        "profile_id": PROFILE_ID,
        "overall_status": "PASS",
        "generated_at": "2026-07-16T00:02:00Z",
        "source_sha256": SOURCE_HASH,
        "sut_id": SUT_ID,
        "tool_versions": {"astrmesh": "0.1.0.dev1"},
        "entries": [entry],
    }
    path = tmp_path / "g0-manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    registry = ActorRegistry.from_actors(
        (
            Actor("gen-operator", "Gen", (), "active", ("generate",)),
            Actor("rev-operator", "Rev", (), "active", ("generate", "approve")),
        )
    )

    result = verify_g0_manifest(path, registry=registry)

    assert result.passed is False
    assert "UNSIGNED_APPROVAL_PROTOCOL" in {issue.code for issue in result.issues}
