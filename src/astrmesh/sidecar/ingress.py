"""Sidecar ingress: one independent transaction, idempotent on the intent key.

Sidecar never reads eventgrid tables. It consumes the typed SubmitDeliveryIntent
boundary copy and commits its own dedup + job + INTENT_ACCEPTED observation.
"""

import sqlite3
from collections.abc import Callable

from astrmesh.common.canonical_json import canonical_hash
from astrmesh.contracts.observations_v0 import ObservationKind
from astrmesh.contracts.sidecar_v0 import (
    Accepted,
    PermanentReject,
    RejectCode,
    RetryableReject,
    SubmitDeliveryIntent,
    check_intent,
    normalized_intent_hash,
)
from astrmesh.sidecar.repositories import SidecarRepository


def _job_id(intent: SubmitDeliveryIntent) -> str:
    return f"job-{canonical_hash({'idempotency_key': intent.idempotency_key})[:24]}"


class SidecarIngress:
    def __init__(
        self,
        connection: sqlite3.Connection,
        *,
        before_commit: Callable[[], None] | None = None,
        capacity: int | None = None,
    ) -> None:
        self._connection = connection
        self._before_commit = before_commit
        self._capacity = capacity
        self._repository = SidecarRepository(connection)

    def submit(self, intent: SubmitDeliveryIntent) -> Accepted | RetryableReject | PermanentReject:
        check_intent(intent)
        content_hash = normalized_intent_hash(intent)

        existing = self._repository.load_dedup(intent.idempotency_key)
        if existing is not None:
            if existing.normalized_command_hash == content_hash:
                return existing.accepted
            return PermanentReject(
                RejectCode.IDEMPOTENCY_CONFLICT,
                "idempotency key reused with different content",
            )

        if self._capacity is not None and self._repository.job_count() >= self._capacity:
            return RetryableReject(RejectCode.CAPACITY, "sidecar queue at capacity")

        job_id = _job_id(intent)
        accepted = Accepted(
            job_id=job_id,
            idempotency_key=intent.idempotency_key,
            correlation_id=intent.correlation_id,
        )
        watermark = self._repository.next_watermark()

        self._connection.execute("BEGIN")
        try:
            self._repository.insert_dedup(intent, content_hash, accepted)
            self._repository.insert_job(job_id, intent)
            self._repository.insert_observation(
                ObservationKind.INTENT_ACCEPTED, watermark, intent, job_id
            )
            if self._before_commit is not None:
                self._before_commit()
            self._connection.execute("COMMIT")
        except BaseException:
            self._connection.execute("ROLLBACK")
            raise

        return accepted

    def job_count(self) -> int:
        return self._repository.job_count()

    def close(self) -> None:
        self._connection.close()
