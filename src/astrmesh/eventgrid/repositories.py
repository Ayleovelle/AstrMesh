"""EventGrid persistence. Only eg_ tables; no sc_ identifiers, no cross ledger."""

import json
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from astrmesh.eventgrid.commands import PUBLISH_EVENT, CreateLocalEvent
from astrmesh.eventgrid.models import CanonicalEventRevision, EventHead


@dataclass(frozen=True)
class StoredCommand:
    command_id: str
    normalized_command_hash: str
    canonical_event_id: str
    revision: int
    normalized_hash: str
    outbox_id: str


def _head_json(head: EventHead) -> dict[str, Any]:
    return {
        "canonical_event_id": head.canonical_event_id,
        "revision": head.revision,
        "state": head.state.value,
        "operation": head.operation.value,
        "category": head.category,
        "severity": head.severity,
        "area": head.area,
        "title": head.title,
        "short_text": head.short_text,
        "effective_at": head.effective_at.isoformat(),
        "expires_at": head.expires_at.isoformat() if head.expires_at is not None else None,
        "drill": head.drill,
        "source_kind": head.source_kind.value,
        "actor_id": head.actor_id,
        "normalized_hash": head.normalized_hash,
    }


def _intent_json(head: EventHead, revision: CanonicalEventRevision) -> dict[str, Any]:
    return {
        "canonical_event_id": head.canonical_event_id,
        "revision": revision.revision,
        "operation": revision.operation.value,
        "normalized_hash": revision.normalized_hash,
        "area": head.area,
        "category": head.category,
        "severity": head.severity,
        "expires_at": head.expires_at.isoformat() if head.expires_at is not None else None,
    }


class EventGridRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    @staticmethod
    def _now() -> str:
        return datetime.now(UTC).isoformat()

    def load_command(self, command_id: str) -> StoredCommand | None:
        row = self._connection.execute(
            "SELECT command_id, normalized_command_hash, canonical_event_id, revision, "
            "normalized_hash, outbox_id FROM eg_audit WHERE command_id = ?",
            (command_id,),
        ).fetchone()
        if row is None:
            return None
        return StoredCommand(
            command_id=row["command_id"],
            normalized_command_hash=row["normalized_command_hash"],
            canonical_event_id=row["canonical_event_id"],
            revision=int(row["revision"]),
            normalized_hash=row["normalized_hash"],
            outbox_id=row["outbox_id"],
        )

    def load_revisions(self, canonical_event_id: str) -> list[CanonicalEventRevision]:
        rows = self._connection.execute(
            "SELECT payload_json, normalized_hash FROM eg_revision WHERE canonical_event_id = ?",
            (canonical_event_id,),
        ).fetchall()
        return [
            CanonicalEventRevision.from_stored_payload(
                json.loads(row["payload_json"]), row["normalized_hash"]
            )
            for row in rows
        ]

    def head_state(self, canonical_event_id: str) -> str | None:
        row = self._connection.execute(
            "SELECT state FROM eg_head WHERE canonical_event_id = ?",
            (canonical_event_id,),
        ).fetchone()
        return row["state"] if row is not None else None

    def insert_revision(self, revision: CanonicalEventRevision) -> None:
        self._connection.execute(
            "INSERT OR IGNORE INTO eg_revision (canonical_event_id, source_id, event_id, "
            "revision, normalized_hash, operation, payload_json, recorded_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                revision.canonical_event_id,
                revision.source_id,
                revision.event_id,
                revision.revision,
                revision.normalized_hash,
                revision.operation.value,
                json.dumps(revision.canonical_payload(), ensure_ascii=False, sort_keys=True),
                self._now(),
            ),
        )

    def upsert_head(self, head: EventHead) -> None:
        self._connection.execute(
            "INSERT INTO eg_head (canonical_event_id, revision, state, normalized_hash, "
            "head_json, updated_at) VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(canonical_event_id) DO UPDATE SET revision = excluded.revision, "
            "state = excluded.state, normalized_hash = excluded.normalized_hash, "
            "head_json = excluded.head_json, updated_at = excluded.updated_at",
            (
                head.canonical_event_id,
                head.revision,
                head.state.value,
                head.normalized_hash,
                json.dumps(_head_json(head), ensure_ascii=False, sort_keys=True),
                self._now(),
            ),
        )

    def append_audit(
        self, command: CreateLocalEvent, revision: CanonicalEventRevision, outbox_id: str
    ) -> None:
        self._connection.execute(
            "INSERT INTO eg_audit (command_id, normalized_command_hash, canonical_event_id, "
            "revision, normalized_hash, actor_id, area, action, environment, outbox_id, "
            "recorded_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                command.command_id,
                revision.normalized_hash,
                revision.canonical_event_id,
                revision.revision,
                revision.normalized_hash,
                command.actor.actor_id,
                command.area,
                PUBLISH_EVENT,
                command.environment,
                outbox_id,
                self._now(),
            ),
        )

    def append_outbox(
        self, outbox_id: str, head: EventHead, revision: CanonicalEventRevision
    ) -> None:
        self._connection.execute(
            "INSERT INTO eg_outbox (outbox_id, canonical_event_id, revision, normalized_hash, "
            "state, intent_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                outbox_id,
                revision.canonical_event_id,
                revision.revision,
                revision.normalized_hash,
                "PENDING",
                json.dumps(_intent_json(head, revision), ensure_ascii=False, sort_keys=True),
                self._now(),
            ),
        )
