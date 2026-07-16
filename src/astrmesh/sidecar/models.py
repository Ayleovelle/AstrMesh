"""Immutable Sidecar queue projection models."""

from dataclasses import dataclass


class QueueState:
    QUEUED = "QUEUED"
    LEASED = "LEASED"
    SETTLED = "SETTLED"


@dataclass(frozen=True)
class DeliveryJob:
    job_id: str
    idempotency_key: str
    correlation_id: str
    canonical_event_id: str
    event_revision: int
    operation: str
    priority: int
    queue_state: str
