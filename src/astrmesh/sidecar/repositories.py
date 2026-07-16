"""Sidecar persistence. Only sc_ tables; no eventgrid identifiers."""

import json
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from astrmesh.contracts.observations_v0 import ObservationKind
from astrmesh.contracts.sidecar_v0 import Accepted, SubmitDeliveryIntent
from astrmesh.sidecar.models import QueueState


@dataclass(frozen=True)
class StoredDedup:
    normalized_command_hash: str
    accepted: Accepted


def _intent_json(intent: SubmitDeliveryIntent) -> dict[str, Any]:
    return {
        "contract_version": intent.contract_version,
        "command_id": intent.command_id,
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


class SidecarRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    @staticmethod
    def _now() -> str:
        return datetime.now(UTC).isoformat()

    def load_dedup(self, idempotency_key: str) -> StoredDedup | None:
        row = self._connection.execute(
            "SELECT normalized_command_hash, result_json FROM sc_inbox_dedup "
            "WHERE idempotency_key = ?",
            (idempotency_key,),
        ).fetchone()
        if row is None:
            return None
        result = json.loads(row["result_json"])
        return StoredDedup(
            normalized_command_hash=row["normalized_command_hash"],
            accepted=Accepted(
                job_id=result["job_id"],
                idempotency_key=result["idempotency_key"],
                correlation_id=result["correlation_id"],
            ),
        )

    def job_count(self) -> int:
        row = self._connection.execute("SELECT count(*) FROM sc_delivery_job").fetchone()
        return int(row[0])

    def next_watermark(self) -> int:
        row = self._connection.execute(
            "SELECT COALESCE(MAX(watermark), 0) + 1 FROM sc_observation"
        ).fetchone()
        return int(row[0])

    def insert_dedup(
        self, intent: SubmitDeliveryIntent, normalized_hash: str, accepted: Accepted
    ) -> None:
        self._connection.execute(
            "INSERT INTO sc_inbox_dedup (idempotency_key, normalized_command_hash, job_id, "
            "correlation_id, result_json, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                intent.idempotency_key,
                normalized_hash,
                accepted.job_id,
                intent.correlation_id,
                json.dumps(
                    {
                        "job_id": accepted.job_id,
                        "idempotency_key": accepted.idempotency_key,
                        "correlation_id": accepted.correlation_id,
                    },
                    ensure_ascii=False,
                    sort_keys=True,
                ),
                self._now(),
            ),
        )

    def insert_job(self, job_id: str, intent: SubmitDeliveryIntent) -> None:
        self._connection.execute(
            "INSERT INTO sc_delivery_job (job_id, idempotency_key, correlation_id, "
            "canonical_event_id, event_revision, operation, priority, queue_state, "
            "intent_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                job_id,
                intent.idempotency_key,
                intent.correlation_id,
                intent.canonical_event_id,
                intent.event_revision,
                intent.operation,
                intent.priority,
                QueueState.QUEUED,
                json.dumps(_intent_json(intent), ensure_ascii=False, sort_keys=True),
                self._now(),
            ),
        )

    def insert_observation(
        self,
        kind: ObservationKind,
        watermark: int,
        intent: SubmitDeliveryIntent,
        job_id: str,
    ) -> None:
        self._connection.execute(
            "INSERT INTO sc_observation (watermark, kind, job_id, correlation_id, "
            "payload_json, observed_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                watermark,
                kind.value,
                job_id,
                intent.correlation_id,
                json.dumps(
                    {"canonical_event_id": intent.canonical_event_id, "job_id": job_id},
                    ensure_ascii=False,
                    sort_keys=True,
                ),
                self._now(),
            ),
        )
