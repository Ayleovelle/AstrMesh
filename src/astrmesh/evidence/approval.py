"""G0 approval statement canonicalization and Ed25519 verification.

The signed statement binds an approval to the exact evidence bytes (file
hashes + source hash), the artifact and candidate (killing cross-entry and
cross-candidate replay), and the resolved generator/approver identities. The
verifier only ever verifies with a registered public key; it never signs.
"""

from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from astrmesh.common.canonical_json import canonical_bytes

STATEMENT_ID = "astrmesh-g0-approval-v1"


def approval_statement(
    *,
    profile_id: str,
    sut_id: str,
    source_sha256: str,
    artifact_id: str,
    evidence_origin: str,
    unresolved_critical_high: Any,
    files: list[dict[str, Any]],
    generator_actor_id: str,
    approver_actor_id: str,
    approved_at: str,
) -> dict[str, Any]:
    sorted_files = sorted(
        ({"path": str(item.get("path")), "sha256": str(item.get("sha256"))} for item in files),
        key=lambda item: item["path"],
    )
    return {
        "statement_id": STATEMENT_ID,
        "profile_id": profile_id,
        "sut_id": sut_id,
        "source_sha256": source_sha256,
        "artifact_id": artifact_id,
        "evidence_origin": evidence_origin,
        "unresolved_critical_high": unresolved_critical_high,
        "files": sorted_files,
        "generator_actor_id": generator_actor_id,
        "approver_actor_id": approver_actor_id,
        "approved_at": approved_at,
    }


def approval_message(statement: dict[str, Any]) -> bytes:
    return canonical_bytes(statement)


def verify_ed25519(public_key_hex: str, signature_hex: str, message: bytes) -> bool:
    try:
        public_key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key_hex))
        public_key.verify(bytes.fromhex(signature_hex), message)
    except (InvalidSignature, ValueError):
        return False
    return True
