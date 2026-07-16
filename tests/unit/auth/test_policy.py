from datetime import UTC, datetime, timedelta

from astrmesh.auth.models import ActorAuthorization, Grant
from astrmesh.auth.policy import authorize


def test_system_admin_without_publish_grant_is_denied() -> None:
    actor = ActorAuthorization(
        actor_id="admin-001",
        roles=("SYSTEM_ADMIN",),
        grants=(Grant(area="B_ZONE", action="CONFIGURE_SYSTEM", environment="PRODUCTION"),),
        projection_revision=1,
    )
    decision = authorize(
        actor,
        area="B_ZONE",
        action="PUBLISH_EVENT",
        environment="PRODUCTION",
    )
    assert decision.allowed is False


def test_expired_grant_is_denied() -> None:
    evaluated_at = datetime(2026, 7, 16, tzinfo=UTC)
    actor = ActorAuthorization(
        actor_id="operator-001",
        roles=("VALET",),
        grants=(
            Grant(
                area="B_ZONE",
                action="PUBLISH_EVENT",
                environment="PRODUCTION",
                expires_at=evaluated_at - timedelta(hours=1),
            ),
        ),
        projection_revision=1,
    )
    decision = authorize(
        actor,
        area="B_ZONE",
        action="PUBLISH_EVENT",
        environment="PRODUCTION",
        now=evaluated_at,
    )
    assert decision.allowed is False


def test_non_positive_projection_revision_is_denied() -> None:
    actor = ActorAuthorization(
        actor_id="operator-001",
        roles=("VALET",),
        grants=(Grant(area="B_ZONE", action="PUBLISH_EVENT", environment="PRODUCTION"),),
        projection_revision=0,
    )
    decision = authorize(
        actor,
        area="B_ZONE",
        action="PUBLISH_EVENT",
        environment="PRODUCTION",
    )
    assert decision.allowed is False


def test_exact_unexpired_grant_is_allowed() -> None:
    evaluated_at = datetime(2026, 7, 16, tzinfo=UTC)
    actor = ActorAuthorization(
        actor_id="operator-001",
        roles=("VALET",),
        grants=(
            Grant(
                area="B_ZONE",
                action="PUBLISH_EVENT",
                environment="PRODUCTION",
                expires_at=evaluated_at + timedelta(hours=1),
            ),
        ),
        projection_revision=1,
    )
    decision = authorize(
        actor,
        area="B_ZONE",
        action="PUBLISH_EVENT",
        environment="PRODUCTION",
        now=evaluated_at,
    )
    assert decision.allowed is True
