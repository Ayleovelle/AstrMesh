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
