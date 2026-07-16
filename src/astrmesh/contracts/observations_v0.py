"""Sidecar Observation Contract v0 (append-only, monotonic watermark).

An observation is a durable fact about delivery progress. TRANSPORT_ACK_OBSERVED
records only wire scope/target/packet facts; it is never a Receipt or a terminal
confirmation. Observations never carry safety or rescue inference.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum


class ObservationKind(Enum):
    INTENT_ACCEPTED = "INTENT_ACCEPTED"
    ATTEMPT_STARTED = "ATTEMPT_STARTED"
    TRANSPORT_ACK_OBSERVED = "TRANSPORT_ACK_OBSERVED"
    DELIVERY_FAILED = "DELIVERY_FAILED"
    ACTION_RESULT = "ACTION_RESULT"


class ObservationError(ValueError):
    """Raised when an observation violates a construction invariant."""


@dataclass(frozen=True)
class Observation:
    kind: ObservationKind
    watermark: int
    correlation_id: str
    job_id: str | None
    observed_at: datetime

    def __post_init__(self) -> None:
        if (
            not isinstance(self.watermark, int)
            or isinstance(self.watermark, bool)
            or self.watermark < 0
        ):
            raise ObservationError("watermark must be a non-negative integer")
        if not isinstance(self.correlation_id, str) or not self.correlation_id:
            raise ObservationError("correlation_id must be a non-empty string")
        if self.observed_at.tzinfo is None or self.observed_at.utcoffset() != timedelta(0):
            raise ObservationError("observed_at must be a UTC-aware datetime")
