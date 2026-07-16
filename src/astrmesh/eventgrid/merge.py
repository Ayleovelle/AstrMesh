"""Deterministic, order-independent merge of canonical event revisions.

Restart recovery and online processing must call this one merger; there is no
second recovery path. Natural expiry is never an input here and never creates a
CLEAR (product design section 9).
"""

from collections import defaultdict
from collections.abc import Iterable

from astrmesh.eventgrid.models import (
    TERMINAL_OPERATIONS,
    TERMINAL_STATE,
    CanonicalEventRevision,
    EventHead,
    EventState,
    MergeResult,
)


def _sort_key(revision: CanonicalEventRevision) -> tuple[int, str]:
    return (revision.revision, revision.normalized_hash)


def merge_revisions(revisions: Iterable[CanonicalEventRevision]) -> MergeResult:
    grouped: dict[int, list[CanonicalEventRevision]] = defaultdict(list)
    for revision in revisions:
        grouped[revision.revision].append(revision)

    eligible: dict[int, CanonicalEventRevision] = {}
    conflicting: list[CanonicalEventRevision] = []
    for number, group in grouped.items():
        if len({item.normalized_hash for item in group}) > 1:
            # A second variant at one revision retires every variant there.
            conflicting.extend(group)
        else:
            eligible[number] = group[0]

    head: EventHead | None = None
    quarantined: list[CanonicalEventRevision] = []
    revision_gap = False

    if eligible:
        terminals = {
            number: revision
            for number, revision in eligible.items()
            if revision.operation in TERMINAL_OPERATIONS
        }
        if terminals:
            governing_number = min(terminals)
            governing = terminals[governing_number]
            state = TERMINAL_STATE[governing.operation]
            # A later same-kind tombstone may correct the explanation; a
            # different op above the tombstone is quarantined and never revives.
            same_kind = {
                number: revision
                for number, revision in terminals.items()
                if revision.operation == governing.operation
            }
            head_revision = same_kind[max(same_kind)]
            head = EventHead.from_revision(head_revision, state)
            quarantined = [
                revision
                for number, revision in eligible.items()
                if number > governing_number and revision.operation != governing.operation
            ]
        else:
            head_revision = eligible[max(eligible)]
            head = EventHead.from_revision(head_revision, EventState.ACTIVE)

        quarantined_ids = {id(revision) for revision in quarantined}
        lineage = {
            number
            for number, revision in eligible.items()
            if number <= head.revision and id(revision) not in quarantined_ids
        }
        revision_gap = lineage != set(range(1, head.revision + 1))

    return MergeResult(
        head=head,
        conflicting_revisions=tuple(sorted(conflicting, key=_sort_key)),
        quarantined_revisions=tuple(sorted(quarantined, key=_sort_key)),
        revision_gap=revision_gap,
    )
