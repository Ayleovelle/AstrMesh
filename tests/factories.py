"""Explicit test fixtures. No production defaults supply source facts."""

from datetime import UTC, datetime, timedelta

from astrmesh.auth.models import ActorAuthorization, Grant
from astrmesh.contracts.sidecar_v0 import SubmitDeliveryIntent
from astrmesh.eventgrid.commands import PUBLISH_EVENT, CreateLocalEvent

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
