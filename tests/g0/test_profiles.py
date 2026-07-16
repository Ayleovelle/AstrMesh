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
