"""Strict, fail-closed loading of the G0 candidate profile.

The loader never treats a pending candidate as active. A gate state of
G0_PASS is honored only when its manifest independently verifies; missing
hardware and unverified evidence keep the gate closed.
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from astrmesh.evidence.manifest import verify_g0_manifest
from astrmesh.evidence.models import VerificationResult

GATE_STATES = (
    "B0",
    "G0_CANDIDATE",
    "G0_HARDWARE_VERIFIED",
    "G0_PASS",
    "P0.1",
)


class CandidateProfileError(ValueError):
    """Raised when a candidate profile is malformed or cannot satisfy a
    required gate state."""


@dataclass(frozen=True)
class CandidateProfile:
    profile_id: str
    gate_state: str
    artifact_dir: Path
    manifest_path: Path
    hardware_ready: bool
    verification: VerificationResult


def _read_json_object(path: Path, description: str) -> dict[str, Any]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise CandidateProfileError(f"cannot read {description}: {error}") from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CandidateProfileError(f"invalid {description} JSON: {error}") from error
    if not isinstance(raw, dict):
        raise CandidateProfileError(f"{description} must be a JSON object")
    return cast(dict[str, Any], raw)


def _resolve_under_root(root: Path, relative: str, description: str) -> Path:
    candidate = Path(relative)
    if candidate.is_absolute():
        raise CandidateProfileError(f"{description} must be a repository-relative path")
    resolved_root = root.resolve()
    resolved = (resolved_root / candidate).resolve()
    try:
        resolved.relative_to(resolved_root)
    except ValueError as error:
        raise CandidateProfileError(f"{description} escapes the repository root") from error
    return resolved


def _hardware_ready(inventory: dict[str, Any]) -> bool:
    return (
        inventory.get("evidence_state") != "BLOCKED_HARDWARE"
        and inventory.get("gateway_a") is not None
        and inventory.get("terminal_b") is not None
    )


def load_candidate(
    path: Path,
    require_gate_state: str | None = None,
) -> CandidateProfile:
    document = _read_json_object(path, "candidate profile")

    if document.get("schema_version") != "g0-candidate-v1":
        raise CandidateProfileError("candidate schema_version must be g0-candidate-v1")
    profile_id = document.get("profile_id")
    if not isinstance(profile_id, str) or not profile_id.strip():
        raise CandidateProfileError("candidate profile_id must be a non-empty string")
    gate_state = document.get("gate_state")
    if gate_state not in GATE_STATES:
        raise CandidateProfileError(f"candidate gate_state must be one of {GATE_STATES}")
    artifact_dir_rel = document.get("artifact_dir")
    manifest_rel = document.get("manifest")
    if not isinstance(artifact_dir_rel, str) or not isinstance(manifest_rel, str):
        raise CandidateProfileError("candidate artifact_dir and manifest must be strings")

    repo_root = path.resolve().parent.parent
    artifact_dir = _resolve_under_root(repo_root, artifact_dir_rel, "artifact_dir")
    manifest_path = _resolve_under_root(repo_root, manifest_rel, "manifest")

    inventory = _read_json_object(artifact_dir / "hardware-inventory.json", "hardware inventory")
    hardware_ready = _hardware_ready(inventory)

    # Bind the candidate to its own manifest: the evidence a candidate points at
    # must be for this profile, so a candidate cannot borrow another profile's
    # signed manifest and claim its gate signal.
    manifest_document = _read_json_object(manifest_path, "manifest")
    if manifest_document.get("profile_id") != profile_id:
        raise CandidateProfileError(
            f"candidate profile_id {profile_id!r} does not match its manifest profile_id"
        )

    verification = verify_g0_manifest(manifest_path)

    if require_gate_state is not None and (
        gate_state != require_gate_state
        or (require_gate_state == "G0_PASS" and not verification.passed)
    ):
        raise CandidateProfileError(f"candidate {profile_id} is not a verified G0_PASS")

    return CandidateProfile(
        profile_id=profile_id,
        gate_state=gate_state,
        artifact_dir=artifact_dir,
        manifest_path=manifest_path,
        hardware_ready=hardware_ready,
        verification=verification,
    )
