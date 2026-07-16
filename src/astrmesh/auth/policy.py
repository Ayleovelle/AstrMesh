"""Default-deny authorization policy.

Access is granted only by an unexpired grant that matches area, action and
environment exactly, evaluated for an actor at a positive projection revision.
Roles never imply grants.
"""

from datetime import UTC, datetime

from astrmesh.auth.models import ActorAuthorization, AuthorizationDecision


def authorize(
    actor: ActorAuthorization,
    *,
    area: str,
    action: str,
    environment: str,
    now: datetime | None = None,
) -> AuthorizationDecision:
    revision = actor.projection_revision
    if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
        return AuthorizationDecision(False, "actor projection revision is not positive")

    evaluated_at = now if now is not None else datetime.now(UTC)
    for grant in actor.grants:
        if grant.area == area and grant.action == action and grant.environment == environment:
            if grant.expires_at is not None and grant.expires_at <= evaluated_at:
                continue
            return AuthorizationDecision(True, "exact unexpired grant")
    return AuthorizationDecision(False, "no matching unexpired grant")
