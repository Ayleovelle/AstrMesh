"""Runtime handoff coordinator across three independent transactions.

T1 (EventGrid create) is already committed when a record becomes eligible. The
coordinator reads one eligible outbox, converts it to a typed intent, lets
Sidecar commit T2 independently, then settles the outbox in a separate
EventGrid transaction (T3). No direct cross-ledger SQL is used.
"""

from dataclasses import dataclass
from datetime import UTC, datetime

from astrmesh.contracts.sidecar_v0 import Accepted, PermanentReject, SubmitDeliveryIntent
from astrmesh.eventgrid.outbox_service import EventGridOutboxService, OutboxRecord
from astrmesh.sidecar.ingress import SidecarIngress


@dataclass(frozen=True)
class HandoffResult:
    outbox_id: str
    outcome: str
    job_id: str


def build_intent_from_outbox(record: OutboxRecord) -> SubmitDeliveryIntent:
    intent = record.intent
    expires_raw = intent.get("expires_at")
    return SubmitDeliveryIntent(
        contract_version="0",
        command_id=f"cmd-handoff-{record.outbox_id}",
        idempotency_key=f"idem-{record.outbox_id}",
        actor_id="astrmesh.runtime",
        auth_projection_revision=1,
        requested_at=datetime.now(UTC),
        correlation_id=f"corr-{record.canonical_event_id}",
        canonical_event_id=record.canonical_event_id,
        event_revision=record.revision,
        operation=str(intent["operation"]),
        target_policy="terminal-candidate-v0",
        codec_profile="meshcap-candidate-v0",
        transport_profile="meshtastic-candidate-v0",
        priority=100,
        expires_at=datetime.fromisoformat(str(expires_raw)) if expires_raw else None,
        tombstone_horizon_seconds=14400,
    )


class HandoffCoordinator:
    def __init__(self, eventgrid: EventGridOutboxService, sidecar: SidecarIngress) -> None:
        self._eventgrid = eventgrid
        self._sidecar = sidecar

    def process_one(self, fail_at: str | None = None) -> HandoffResult | None:
        record = self._eventgrid.next_eligible()
        if record is None:
            return None

        intent = build_intent_from_outbox(record)

        if fail_at == "before-sidecar-submit":
            raise RuntimeError("before-sidecar-submit")

        result = self._sidecar.submit(intent)

        if fail_at == "after-sidecar-commit":
            raise RuntimeError("after-sidecar-commit")

        if isinstance(result, Accepted):
            self._eventgrid.mark_accepted(record.outbox_id)
            return HandoffResult(record.outbox_id, "ACCEPTED", result.job_id)
        if isinstance(result, PermanentReject):
            self._eventgrid.mark_permanent(record.outbox_id)
            return HandoffResult(record.outbox_id, "PERMANENT", "")
        # Retryable: leave the outbox eligible (PENDING) for a later pass.
        return HandoffResult(record.outbox_id, "RETRYABLE", "")
