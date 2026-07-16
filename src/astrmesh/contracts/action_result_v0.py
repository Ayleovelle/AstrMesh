"""Terminal ACTION_RESULT Contract v0 (typed, immutable).

An ACTION_RESULT carries a proposal id, a result category and a durable result
id, plus either an accepted_at time or a reject reason. It contains no safety or
rescue inference; it only reports what a terminal actor durably recorded.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum


class ResultCategory(Enum):
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"


class ActionResultError(ValueError):
    """Raised when an ACTION_RESULT violates a construction invariant."""


@dataclass(frozen=True)
class ActionResult:
    proposal_id: str
    result_id: str
    category: ResultCategory
    accepted_at: datetime | None
    reject_reason: str | None

    def __post_init__(self) -> None:
        for name, value in (("proposal_id", self.proposal_id), ("result_id", self.result_id)):
            if not isinstance(value, str) or not value:
                raise ActionResultError(f"{name} must be a non-empty string")
        if self.category is ResultCategory.ACCEPTED:
            if self.accepted_at is None:
                raise ActionResultError("accepted ACTION_RESULT requires accepted_at")
            if self.accepted_at.tzinfo is None or self.accepted_at.utcoffset() != timedelta(0):
                raise ActionResultError("accepted_at must be a UTC-aware datetime")
        elif not self.reject_reason:
            raise ActionResultError("rejected ACTION_RESULT requires a reject_reason")
