"""Sidecar Control Contract v0 (typed, immutable).

The intent payload is the boundary copy handed from EventGrid to Sidecar. It
carries no eg_ storage detail. Only contract major 0 is supported; unknown
majors fail closed.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

from astrmesh.common.canonical_json import canonical_hash

SUPPORTED_CONTRACT_MAJOR = 0
SUPPORTED_OPERATIONS = ("CREATE", "UPDATE", "CANCEL", "CLEAR")


class ContractError(ValueError):
    """Raised when a typed contract violates a construction invariant."""


class RejectCode(Enum):
    INVALID = "INVALID"
    UNAUTHORIZED = "UNAUTHORIZED"
    UNSUPPORTED_PROFILE = "UNSUPPORTED_PROFILE"
    IDEMPOTENCY_CONFLICT = "IDEMPOTENCY_CONFLICT"
    CAPACITY = "CAPACITY"
    TEMPORARY_UNAVAILABLE = "TEMPORARY_UNAVAILABLE"
    PERMANENT_COMPILE_FAILURE = "PERMANENT_COMPILE_FAILURE"


RETRYABLE_CODES = frozenset({RejectCode.CAPACITY, RejectCode.TEMPORARY_UNAVAILABLE})


@dataclass(frozen=True)
class SubmitDeliveryIntent:
    contract_version: str
    command_id: str
    idempotency_key: str
    actor_id: str
    auth_projection_revision: int
    requested_at: datetime
    correlation_id: str
    canonical_event_id: str
    event_revision: int
    operation: str
    target_policy: str
    codec_profile: str
    transport_profile: str
    priority: int
    expires_at: datetime | None
    tombstone_horizon_seconds: int


@dataclass(frozen=True)
class Accepted:
    job_id: str
    idempotency_key: str
    correlation_id: str


@dataclass(frozen=True)
class RetryableReject:
    code: RejectCode
    detail: str


@dataclass(frozen=True)
class PermanentReject:
    code: RejectCode
    detail: str


def parse_major(contract_version: str) -> int | None:
    if not isinstance(contract_version, str) or not contract_version:
        return None
    head = contract_version.split(".", 1)[0]
    try:
        return int(head)
    except ValueError:
        return None


def _require_utc(name: str, value: datetime) -> None:
    if value.tzinfo is None or value.utcoffset() != timedelta(0):
        raise ContractError(f"{name} must be a UTC-aware datetime")


def check_intent(intent: SubmitDeliveryIntent) -> None:
    major = parse_major(intent.contract_version)
    if major != SUPPORTED_CONTRACT_MAJOR:
        raise ContractError(f"unsupported contract major: {intent.contract_version!r}")
    for name, value in (
        ("command_id", intent.command_id),
        ("idempotency_key", intent.idempotency_key),
        ("actor_id", intent.actor_id),
        ("correlation_id", intent.correlation_id),
        ("canonical_event_id", intent.canonical_event_id),
        ("target_policy", intent.target_policy),
        ("codec_profile", intent.codec_profile),
        ("transport_profile", intent.transport_profile),
    ):
        if not isinstance(value, str) or not value:
            raise ContractError(f"{name} must be a non-empty string")
    if intent.operation not in SUPPORTED_OPERATIONS:
        raise ContractError(f"unsupported operation: {intent.operation!r}")
    for name, number in (
        ("auth_projection_revision", intent.auth_projection_revision),
        ("event_revision", intent.event_revision),
    ):
        if not isinstance(number, int) or isinstance(number, bool) or number < 1:
            raise ContractError(f"{name} must be a positive integer")
    if not isinstance(intent.priority, int) or isinstance(intent.priority, bool):
        raise ContractError("priority must be an integer")
    if (
        not isinstance(intent.tombstone_horizon_seconds, int)
        or isinstance(intent.tombstone_horizon_seconds, bool)
        or intent.tombstone_horizon_seconds < 0
    ):
        raise ContractError("tombstone_horizon_seconds must be a non-negative integer")
    _require_utc("requested_at", intent.requested_at)
    if intent.expires_at is not None:
        _require_utc("expires_at", intent.expires_at)


def normalized_intent_hash(intent: SubmitDeliveryIntent) -> str:
    # Delivery content identity; excludes the volatile requested_at wall time.
    return canonical_hash(
        {
            "idempotency_key": intent.idempotency_key,
            "actor_id": intent.actor_id,
            "auth_projection_revision": intent.auth_projection_revision,
            "correlation_id": intent.correlation_id,
            "canonical_event_id": intent.canonical_event_id,
            "event_revision": intent.event_revision,
            "operation": intent.operation,
            "target_policy": intent.target_policy,
            "codec_profile": intent.codec_profile,
            "transport_profile": intent.transport_profile,
            "priority": intent.priority,
            "expires_at": intent.expires_at.isoformat() if intent.expires_at is not None else None,
            "tombstone_horizon_seconds": intent.tombstone_horizon_seconds,
        }
    )
