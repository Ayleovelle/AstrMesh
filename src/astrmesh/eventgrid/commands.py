"""EventGrid command inputs.

A command is a fully explicit request. It never inherits production defaults
for source facts; the caller supplies every field.
"""

from dataclasses import dataclass
from datetime import datetime

from astrmesh.auth.models import ActorAuthorization

PUBLISH_EVENT = "PUBLISH_EVENT"


@dataclass(frozen=True)
class CreateLocalEvent:
    command_id: str
    actor: ActorAuthorization
    environment: str
    canonical_event_id: str
    source_id: str
    event_id: str
    revision: int
    category: str
    severity: str
    area: str
    issued_at: datetime
    effective_at: datetime
    expires_at: datetime | None
    title: str
    short_text: str
    drill: bool


@dataclass(frozen=True)
class CreateResult:
    command_id: str
    canonical_event_id: str
    revision: int
    state: str
    outbox_id: str
    normalized_hash: str
    conflict: bool
