import itertools
from datetime import UTC, datetime, timedelta

import pytest

from astrmesh.eventgrid.merge import merge_revisions
from astrmesh.eventgrid.models import (
    CanonicalEventRevision,
    EventOperation,
    EventState,
    RevisionError,
)

ISSUED = datetime(2026, 7, 16, tzinfo=UTC)


def revision(
    number: int = 1,
    operation: EventOperation = EventOperation.CREATE,
    short_text: str = "B 区饮水点需要补水",
    category: str = "RESOURCE_LOW",
) -> CanonicalEventRevision:
    return CanonicalEventRevision.local(
        canonical_event_id="evt-water-b-001",
        source_id="astrmesh.local",
        event_id="water-b-001",
        revision=number,
        operation=operation,
        category=category,
        severity="IMPORTANT",
        area="B_ZONE",
        issued_at=ISSUED,
        effective_at=ISSUED,
        expires_at=ISSUED + timedelta(hours=2),
        title="B 区饮水点断供",
        short_text=short_text,
        drill=False,
        actor_id="operator-001",
    )


def test_create_r1_becomes_active_head() -> None:
    result = merge_revisions([revision()])
    assert result.head is not None
    assert result.head.revision == 1
    assert result.head.state is EventState.ACTIVE
    assert result.conflicting_revisions == ()


def test_category_absent_from_code_table_is_rejected() -> None:
    with pytest.raises(RevisionError):
        revision(category="NOT_IN_TABLE")


def test_identical_revision_is_idempotent() -> None:
    result = merge_revisions([revision(), revision()])

    assert result.head is not None
    assert result.head.revision == 1
    assert result.conflicting_revisions == ()
    assert result.quarantined_revisions == ()


def test_lower_revision_never_rolls_back_head() -> None:
    forward = merge_revisions([revision(1), revision(2, EventOperation.UPDATE)])
    backward = merge_revisions([revision(2, EventOperation.UPDATE), revision(1)])

    assert forward.head is not None
    assert forward.head.revision == 2
    assert forward.head.state is EventState.ACTIVE
    assert forward == backward


def test_same_revision_different_hash_is_conflict() -> None:
    variant_a = revision(2, EventOperation.UPDATE, short_text="variant A")
    variant_b = revision(2, EventOperation.UPDATE, short_text="variant B")

    result = merge_revisions([revision(1), variant_a, variant_b])

    assert result.head is not None
    assert result.head.revision == 1
    assert set(result.conflicting_revisions) == {variant_a, variant_b}


def test_merge_is_independent_of_arrival_order() -> None:
    variant_a = revision(2, EventOperation.UPDATE, short_text="variant A")
    variant_b = revision(2, EventOperation.UPDATE, short_text="variant B")
    facts = [revision(1), variant_a, variant_b, revision(3, EventOperation.CLEAR)]

    results = {merge_revisions(list(order)) for order in itertools.permutations(facts)}

    assert len(results) == 1


def test_clear_before_create_is_cleared_with_gap() -> None:
    result = merge_revisions([revision(3, EventOperation.CLEAR), revision(1)])

    assert result.head is not None
    assert result.head.state is EventState.CLEARED
    assert result.head.revision == 3
    assert result.revision_gap is True


def test_higher_create_after_terminal_is_quarantined() -> None:
    later = revision(3, EventOperation.UPDATE, short_text="attempted revive")
    result = merge_revisions([revision(1), revision(2, EventOperation.CLEAR), later])

    assert result.head is not None
    assert result.head.state is EventState.CLEARED
    assert result.head.revision == 2
    assert later in result.quarantined_revisions


def test_later_same_kind_terminal_updates_explanation_without_reviving() -> None:
    result = merge_revisions(
        [
            revision(2, EventOperation.CLEAR, short_text="cleared v1"),
            revision(4, EventOperation.CLEAR, short_text="cleared v2"),
        ]
    )

    assert result.head is not None
    assert result.head.state is EventState.CLEARED
    assert result.head.revision == 4
    assert result.head.short_text == "cleared v2"


def test_natural_expiry_never_creates_clear() -> None:
    expired = CanonicalEventRevision.local(
        canonical_event_id="evt-water-b-001",
        source_id="astrmesh.local",
        event_id="water-b-001",
        revision=1,
        operation=EventOperation.CREATE,
        category="RESOURCE_LOW",
        severity="IMPORTANT",
        area="B_ZONE",
        issued_at=ISSUED,
        effective_at=ISSUED,
        expires_at=ISSUED + timedelta(seconds=1),
        title="B 区饮水点断供",
        short_text="already expired",
        drill=False,
        actor_id="operator-001",
    )

    result = merge_revisions([expired])

    assert result.head is not None
    assert result.head.state is EventState.ACTIVE
    assert result.head.operation is EventOperation.CREATE
