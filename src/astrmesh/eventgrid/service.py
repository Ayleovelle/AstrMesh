"""EventGrid write service.

create_local_event runs one explicit transaction: authorize, build the
canonical revision, merge, then insert revision + Head + audit + outbox and
commit. Authorization is checked before any write transaction opens. Duplicate
command ids are idempotent; the same id with different content is a conflict.
"""

import sqlite3
from collections.abc import Callable

from astrmesh.auth.policy import authorize
from astrmesh.common.canonical_json import canonical_hash
from astrmesh.eventgrid.commands import PUBLISH_EVENT, CreateLocalEvent, CreateResult
from astrmesh.eventgrid.merge import merge_revisions
from astrmesh.eventgrid.models import CanonicalEventRevision, EventOperation
from astrmesh.eventgrid.repositories import EventGridRepository


class EventGridError(RuntimeError):
    """Base error for EventGrid write failures."""


class EventGridAuthorizationError(EventGridError):
    """Raised when the shared auth policy denies the command."""


class CommandConflictError(EventGridError):
    """Raised when a command id is reused with different content."""


def _outbox_id(revision: CanonicalEventRevision) -> str:
    digest = canonical_hash(
        {
            "canonical_event_id": revision.canonical_event_id,
            "revision": revision.revision,
            "normalized_hash": revision.normalized_hash,
        }
    )
    return f"obx-{digest[:24]}"


class EventGridService:
    def __init__(
        self,
        connection: sqlite3.Connection,
        *,
        before_commit: Callable[[], None] | None = None,
    ) -> None:
        self._connection = connection
        self._before_commit = before_commit
        self._repository = EventGridRepository(connection)

    def create_local_event(self, command: CreateLocalEvent) -> CreateResult:
        decision = authorize(
            command.actor,
            area=command.area,
            action=PUBLISH_EVENT,
            environment=command.environment,
        )
        if not decision.allowed:
            raise EventGridAuthorizationError(decision.reason)

        revision = CanonicalEventRevision.local(
            canonical_event_id=command.canonical_event_id,
            source_id=command.source_id,
            event_id=command.event_id,
            revision=command.revision,
            operation=EventOperation.CREATE,
            category=command.category,
            severity=command.severity,
            area=command.area,
            issued_at=command.issued_at,
            effective_at=command.effective_at,
            expires_at=command.expires_at,
            title=command.title,
            short_text=command.short_text,
            drill=command.drill,
            actor_id=command.actor.actor_id,
        )

        existing = self._repository.load_command(command.command_id)
        if existing is not None:
            if existing.normalized_command_hash == revision.normalized_hash:
                state = self._repository.head_state(existing.canonical_event_id) or "ACTIVE"
                return CreateResult(
                    command_id=command.command_id,
                    canonical_event_id=existing.canonical_event_id,
                    revision=existing.revision,
                    state=state,
                    outbox_id=existing.outbox_id,
                    normalized_hash=existing.normalized_hash,
                    conflict=False,
                )
            raise CommandConflictError(
                f"command {command.command_id} resubmitted with different content"
            )

        prior = self._repository.load_revisions(command.canonical_event_id)
        merged = merge_revisions([*prior, revision])
        head = merged.head
        if head is None:
            raise EventGridError("merge produced no head")
        outbox_id = _outbox_id(revision)

        self._connection.execute("BEGIN")
        try:
            self._repository.insert_revision(revision)
            self._repository.upsert_head(head)
            self._repository.append_audit(command, revision, outbox_id)
            self._repository.append_outbox(outbox_id, head, revision)
            if self._before_commit is not None:
                self._before_commit()
            self._connection.execute("COMMIT")
        except sqlite3.IntegrityError as error:
            self._connection.execute("ROLLBACK")
            raise EventGridError(
                f"identical content was already committed under a different command id: {error}"
            ) from error
        except BaseException:
            self._connection.execute("ROLLBACK")
            raise

        return CreateResult(
            command_id=command.command_id,
            canonical_event_id=head.canonical_event_id,
            revision=head.revision,
            state=head.state.value,
            outbox_id=outbox_id,
            normalized_hash=revision.normalized_hash,
            conflict=bool(merged.conflicting_revisions),
        )
