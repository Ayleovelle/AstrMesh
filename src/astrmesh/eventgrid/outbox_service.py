"""EventGrid Outbox handoff service (T1 producer, T3 settler).

Reads eligible outbox intents without holding a transaction across Sidecar and
settles them in an independent EventGrid transaction. Settling only transitions
eg_outbox; it never touches eg_revision or eg_head.
"""

import json
import sqlite3
from dataclasses import dataclass
from enum import Enum
from typing import Any


class OutboxState(Enum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    RETRYABLE = "RETRYABLE"
    PERMANENT = "PERMANENT"


@dataclass(frozen=True)
class OutboxRecord:
    outbox_id: str
    canonical_event_id: str
    revision: int
    normalized_hash: str
    intent: dict[str, Any]


class EventGridOutboxService:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def next_eligible(self) -> OutboxRecord | None:
        row = self._connection.execute(
            "SELECT outbox_id, canonical_event_id, revision, normalized_hash, intent_json "
            "FROM eg_outbox WHERE state = 'PENDING' ORDER BY created_at, outbox_id LIMIT 1"
        ).fetchone()
        if row is None:
            return None
        return OutboxRecord(
            outbox_id=row["outbox_id"],
            canonical_event_id=row["canonical_event_id"],
            revision=int(row["revision"]),
            normalized_hash=row["normalized_hash"],
            intent=json.loads(row["intent_json"]),
        )

    def outbox_state(self, outbox_id: str | None = None) -> OutboxState:
        if outbox_id is None:
            row = self._connection.execute("SELECT state FROM eg_outbox LIMIT 1").fetchone()
        else:
            row = self._connection.execute(
                "SELECT state FROM eg_outbox WHERE outbox_id = ?", (outbox_id,)
            ).fetchone()
        if row is None:
            raise LookupError("no outbox record")
        return OutboxState(row["state"])

    def _settle(self, outbox_id: str, target: OutboxState) -> None:
        self._connection.execute("BEGIN")
        try:
            self._connection.execute(
                "UPDATE eg_outbox SET state = ? WHERE outbox_id = ? AND state = 'PENDING'",
                (target.value, outbox_id),
            )
            self._connection.execute("COMMIT")
        except BaseException:
            self._connection.execute("ROLLBACK")
            raise

    def mark_accepted(self, outbox_id: str) -> None:
        self._settle(outbox_id, OutboxState.ACCEPTED)

    def mark_permanent(self, outbox_id: str) -> None:
        self._settle(outbox_id, OutboxState.PERMANENT)

    def head_count(self) -> int:
        row = self._connection.execute("SELECT count(*) FROM eg_head").fetchone()
        return int(row[0])

    def revision_count(self) -> int:
        row = self._connection.execute("SELECT count(*) FROM eg_revision").fetchone()
        return int(row[0])
