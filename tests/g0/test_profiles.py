import json
from pathlib import Path

import pytest

from astrmesh.g0.policy import (
    RUNTIME_TOMBSTONE_TERMS,
    PolicyProfileError,
    load_product_profile,
    load_runtime_profile,
)
from astrmesh.g0.profiles import CandidateProfileError, load_candidate

ROOT = Path(__file__).parents[2]
ARTIFACT_DIR = ROOT / "artifacts" / "g0" / "g0-pending-local-v1"
RUNTIME_PROFILE = ARTIFACT_DIR / "runtime-profile-v0.json"
PRODUCT_PROFILE = ARTIFACT_DIR / "product-profile-v0.json"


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


def _write_candidate_tree(
    root: Path, *, candidate_profile_id: str, manifest_profile_id: str
) -> Path:
    profiles_dir = root / "profiles"
    profiles_dir.mkdir()
    artifact_dir = root / "artifacts" / "g0" / candidate_profile_id
    artifact_dir.mkdir(parents=True)
    (artifact_dir / "hardware-inventory.json").write_text(
        json.dumps(
            {
                "schema_version": "hardware-inventory-v0",
                "profile_id": candidate_profile_id,
                "evidence_state": "BLOCKED_HARDWARE",
                "gateway_a": None,
                "terminal_b": None,
                "notes": "none",
            }
        ),
        encoding="utf-8",
    )
    (artifact_dir / "g0-manifest.json").write_text(
        json.dumps(
            {
                "schema_version": "g0-manifest-v1",
                "profile_id": manifest_profile_id,
                "overall_status": "BLOCKED_HARDWARE",
                "generated_at": "2026-07-16T00:00:00Z",
                "source_sha256": "1" * 64,
                "sut_id": "sut",
                "tool_versions": {"astrmesh": "0.1.0.dev1"},
                "entries": [
                    {
                        "artifact_id": "wire-vectors",
                        "status": "NOT_RUN",
                        "evidence_origin": "analytic",
                        "responsible_role": "owner",
                        "generator": "",
                        "approver": "",
                        "unresolved_critical_high": 0,
                        "sut_id": "sut",
                        "source_sha256": "1" * 64,
                        "environment": {"os": "windows", "minimum_host": "host"},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    candidate = profiles_dir / "g0-candidate.json"
    candidate.write_text(
        json.dumps(
            {
                "schema_version": "g0-candidate-v1",
                "profile_id": candidate_profile_id,
                "gate_state": "G0_CANDIDATE",
                "artifact_dir": f"artifacts/g0/{candidate_profile_id}",
                "manifest": f"artifacts/g0/{candidate_profile_id}/g0-manifest.json",
            }
        ),
        encoding="utf-8",
    )
    return candidate


def test_candidate_profile_id_must_match_its_manifest(tmp_path: Path) -> None:
    candidate = _write_candidate_tree(
        tmp_path, candidate_profile_id="g0-real", manifest_profile_id="g0-borrowed"
    )

    with pytest.raises(CandidateProfileError, match="does not match its manifest"):
        load_candidate(candidate)


def test_candidate_with_matching_manifest_loads(tmp_path: Path) -> None:
    candidate = _write_candidate_tree(
        tmp_path, candidate_profile_id="g0-real", manifest_profile_id="g0-real"
    )

    profile = load_candidate(candidate)

    assert profile.profile_id == "g0-real"
    assert profile.verification.passed is False


def test_runtime_tombstone_dominates_recovery_windows() -> None:
    profile = load_runtime_profile(RUNTIME_PROFILE)

    floor = sum(profile[term] for term in RUNTIME_TOMBSTONE_TERMS)
    assert profile["tombstone_minimum_seconds"] >= floor


def test_runtime_profile_rejects_short_tombstone(tmp_path: Path) -> None:
    profile = json.loads(RUNTIME_PROFILE.read_text(encoding="utf-8"))
    floor = sum(profile[term] for term in RUNTIME_TOMBSTONE_TERMS)
    profile["tombstone_minimum_seconds"] = floor - 1
    path = tmp_path / "runtime-profile-v0.json"
    path.write_text(json.dumps(profile), encoding="utf-8")

    with pytest.raises(PolicyProfileError, match="below the required floor"):
        load_runtime_profile(path)


def test_product_profile_declares_required_policies() -> None:
    profile = load_product_profile(PRODUCT_PROFILE)

    assert profile["minimum_terminal_confirmations"] >= 1
    assert profile["authorization_projection_offline_seconds"] >= 0
    assert profile["notification_coalescing_seconds"] >= 0


@pytest.mark.parametrize(
    "field",
    (
        "minimum_terminal_confirmations",
        "authorization_projection_offline_seconds",
        "metric_late_arrival_grace_seconds",
        "notification_coalescing_seconds",
        "notification_backlog_threshold",
        "queue_backlog_threshold",
    ),
)
def test_product_profile_rejects_missing_policy(tmp_path: Path, field: str) -> None:
    profile = json.loads(PRODUCT_PROFILE.read_text(encoding="utf-8"))
    del profile[field]
    path = tmp_path / "product-profile-v0.json"
    path.write_text(json.dumps(profile), encoding="utf-8")

    with pytest.raises(PolicyProfileError, match="missing/invalid policy fields"):
        load_product_profile(path)
