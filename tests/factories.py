"""Explicit test fixtures. No production defaults supply source facts."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from astrmesh.auth.models import ActorAuthorization, Grant
from astrmesh.contracts.sidecar_v0 import SubmitDeliveryIntent
from astrmesh.eventgrid.commands import PUBLISH_EVENT, CreateLocalEvent
from astrmesh.eventgrid.outbox_service import EventGridOutboxService
from astrmesh.eventgrid.service import EventGridService
from astrmesh.sidecar.ingress import SidecarIngress
from astrmesh.storage.database import open_runtime_database

ISSUED = datetime(2026, 7, 16, tzinfo=UTC)


def publishing_actor() -> ActorAuthorization:
    return ActorAuthorization(
        actor_id="operator-001",
        roles=("VALET",),
        grants=(Grant(area="B_ZONE", action=PUBLISH_EVENT, environment="PRODUCTION"),),
        projection_revision=1,
    )


def local_resource_low_command(command_id: str = "cmd-create-001") -> CreateLocalEvent:
    return CreateLocalEvent(
        command_id=command_id,
        actor=publishing_actor(),
        environment="PRODUCTION",
        canonical_event_id="evt-water-b-001",
        source_id="astrmesh.local",
        event_id="water-b-001",
        revision=1,
        category="RESOURCE_LOW",
        severity="IMPORTANT",
        area="B_ZONE",
        issued_at=ISSUED,
        effective_at=ISSUED,
        expires_at=ISSUED + timedelta(hours=2),
        title="B 区饮水点断供",
        short_text="B 区饮水点需要补水",
        drill=False,
    )


def submit_delivery_intent(command_id: str = "cmd-deliver-001") -> SubmitDeliveryIntent:
    return SubmitDeliveryIntent(
        contract_version="0",
        command_id=command_id,
        idempotency_key="idem-water-b-001",
        actor_id="operator-001",
        auth_projection_revision=1,
        requested_at=ISSUED,
        correlation_id="corr-water-b-001",
        canonical_event_id="evt-water-b-001",
        event_revision=1,
        operation="CREATE",
        target_policy="terminal-b-zone-v0",
        codec_profile="meshcap-candidate-v0",
        transport_profile="meshtastic-candidate-v0",
        priority=100,
        expires_at=ISSUED + timedelta(hours=2),
        tombstone_horizon_seconds=14400,
    )


@dataclass
class CommittedRuntime:
    eventgrid: EventGridOutboxService
    sidecar: SidecarIngress


def committed_resource_low(
    database_path: Path, *, sidecar_capacity: int | None = None
) -> CommittedRuntime:
    # Two independent connections to one Runtime database; the ledgers never
    # share a transaction or connection context.
    eventgrid_connection = open_runtime_database(database_path)
    EventGridService(eventgrid_connection).create_local_event(local_resource_low_command())
    sidecar_connection = open_runtime_database(database_path)
    return CommittedRuntime(
        eventgrid=EventGridOutboxService(eventgrid_connection),
        sidecar=SidecarIngress(sidecar_connection, capacity=sidecar_capacity),
    )
