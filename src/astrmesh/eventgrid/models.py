"""Immutable EventGrid domain models and the canonical revision constructor.

The local constructor validates its own facts against the versioned code
tables so the domain model can never silently drift from Task 4's source of
truth. It never fills missing source facts.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from functools import lru_cache
from pathlib import Path

from astrmesh.common.canonical_json import canonical_hash
from astrmesh.contracts.code_tables import CodeTableError, CodeTables, load_code_tables


class EventOperation(Enum):
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    CANCEL = "CANCEL"
    CLEAR = "CLEAR"


class EventState(Enum):
    ACTIVE = "ACTIVE"
    CANCELLED = "CANCELLED"
    CLEARED = "CLEARED"


class SourceKind(Enum):
    LOCAL_ADMIN = "LOCAL_ADMIN"
    VERIFIED_SOURCE = "VERIFIED_SOURCE"
    FIELD_UNVERIFIED = "FIELD_UNVERIFIED"


TERMINAL_OPERATIONS = (EventOperation.CANCEL, EventOperation.CLEAR)
TERMINAL_STATE = {
    EventOperation.CANCEL: EventState.CANCELLED,
    EventOperation.CLEAR: EventState.CLEARED,
}

_CODE_TABLES_PATH = (
    Path(__file__).resolve().parents[3] / "contracts" / "codes" / "code-tables-v0.json"
)


@lru_cache(maxsize=1)
def _code_tables() -> CodeTables:
    return load_code_tables(_CODE_TABLES_PATH)


class RevisionError(ValueError):
    """Raised when a canonical revision violates a construction invariant."""


def _require_utc(name: str, value: datetime) -> None:
    if value.tzinfo is None or value.utcoffset() != timedelta(0):
        raise RevisionError(f"{name} must be a UTC-aware datetime")


def _require_non_empty(name: str, value: str) -> None:
    if not isinstance(value, str) or not value:
        raise RevisionError(f"{name} must be a non-empty string")


@dataclass(frozen=True)
class CanonicalEventRevision:
    canonical_event_id: str
    source_id: str
    event_id: str
    revision: int
    operation: EventOperation
    source_kind: SourceKind
    category: str
    severity: str
    area: str
    issued_at: datetime
    effective_at: datetime
    expires_at: datetime | None
    title: str
    short_text: str
    drill: bool
    actor_id: str
    normalized_hash: str

    @classmethod
    def local(
        cls,
        *,
        canonical_event_id: str,
        source_id: str,
        event_id: str,
        revision: int,
        operation: EventOperation,
        category: str,
        severity: str,
        area: str,
        issued_at: datetime,
        effective_at: datetime,
        expires_at: datetime | None,
        title: str,
        short_text: str,
        drill: bool,
        actor_id: str,
    ) -> "CanonicalEventRevision":
        source_kind = SourceKind.LOCAL_ADMIN
        if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
            raise RevisionError("revision must be a positive integer")
        _require_utc("issued_at", issued_at)
        _require_utc("effective_at", effective_at)
        if expires_at is not None:
            _require_utc("expires_at", expires_at)
        if operation in (EventOperation.CREATE, EventOperation.UPDATE):
            if expires_at is None or expires_at <= effective_at:
                raise RevisionError("expires_at must be after effective_at for CREATE/UPDATE")
        for name, value in (
            ("canonical_event_id", canonical_event_id),
            ("source_id", source_id),
            ("event_id", event_id),
            ("title", title),
            ("short_text", short_text),
            ("actor_id", actor_id),
        ):
            _require_non_empty(name, value)

        tables = _code_tables()
        for table_name, value in (
            ("category", category),
            ("severity", severity),
            ("area", area),
        ):
            try:
                tables.table(table_name).code_for(value)
            except CodeTableError as error:
                raise RevisionError(str(error)) from error

        payload = {
            "canonical_event_id": canonical_event_id,
            "source_id": source_id,
            "event_id": event_id,
            "revision": revision,
            "operation": operation.value,
            "source_kind": source_kind.value,
            "category": category,
            "severity": severity,
            "area": area,
            "issued_at": issued_at.isoformat(),
            "effective_at": effective_at.isoformat(),
            "expires_at": expires_at.isoformat() if expires_at is not None else None,
            "title": title,
            "short_text": short_text,
            "drill": drill,
            "actor_id": actor_id,
        }
        return cls(
            canonical_event_id=canonical_event_id,
            source_id=source_id,
            event_id=event_id,
            revision=revision,
            operation=operation,
            source_kind=source_kind,
            category=category,
            severity=severity,
            area=area,
            issued_at=issued_at,
            effective_at=effective_at,
            expires_at=expires_at,
            title=title,
            short_text=short_text,
            drill=drill,
            actor_id=actor_id,
            normalized_hash=canonical_hash(payload),
        )


@dataclass(frozen=True)
class EventHead:
    canonical_event_id: str
    revision: int
    state: EventState
    operation: EventOperation
    category: str
    severity: str
    area: str
    title: str
    short_text: str
    effective_at: datetime
    expires_at: datetime | None
    drill: bool
    source_kind: SourceKind
    actor_id: str
    normalized_hash: str

    @classmethod
    def from_revision(cls, revision: CanonicalEventRevision, state: EventState) -> "EventHead":
        return cls(
            canonical_event_id=revision.canonical_event_id,
            revision=revision.revision,
            state=state,
            operation=revision.operation,
            category=revision.category,
            severity=revision.severity,
            area=revision.area,
            title=revision.title,
            short_text=revision.short_text,
            effective_at=revision.effective_at,
            expires_at=revision.expires_at,
            drill=revision.drill,
            source_kind=revision.source_kind,
            actor_id=revision.actor_id,
            normalized_hash=revision.normalized_hash,
        )


@dataclass(frozen=True)
class MergeResult:
    head: EventHead | None
    conflicting_revisions: tuple[CanonicalEventRevision, ...] = ()
    quarantined_revisions: tuple[CanonicalEventRevision, ...] = ()
    revision_gap: bool = False
