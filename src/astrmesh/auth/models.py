"""Immutable authorization facts.

Roles are display/grouping metadata only; they never imply grants. A grant is
an exact area + action + environment capability with an optional expiry.
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Grant:
    area: str
    action: str
    environment: str
    expires_at: datetime | None = None


@dataclass(frozen=True)
class ActorAuthorization:
    actor_id: str
    roles: tuple[str, ...]
    grants: tuple[Grant, ...]
    projection_revision: int


@dataclass(frozen=True)
class AuthorizationDecision:
    allowed: bool
    reason: str
