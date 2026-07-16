from pathlib import Path

import pytest

from astrmesh.eventgrid.outbox_service import OutboxState
from astrmesh.runtime.handoff import HandoffCoordinator, build_intent_from_outbox
from tests.factories import committed_resource_low


def test_sidecar_commit_then_response_loss_converges_to_one_job(tmp_path: Path) -> None:
    runtime = committed_resource_low(tmp_path / "runtime.db")
    coordinator = HandoffCoordinator(runtime.eventgrid, runtime.sidecar)

    with pytest.raises(RuntimeError, match="after-sidecar-commit"):
        coordinator.process_one(fail_at="after-sidecar-commit")

    assert runtime.sidecar.job_count() == 1
    assert runtime.eventgrid.outbox_state() is OutboxState.PENDING

    result = coordinator.process_one()

    assert result is not None
    assert result.job_id
    assert runtime.sidecar.job_count() == 1
    assert runtime.eventgrid.outbox_state() is OutboxState.ACCEPTED


def test_retryable_reject_keeps_outbox_pending(tmp_path: Path) -> None:
    runtime = committed_resource_low(tmp_path / "runtime.db", sidecar_capacity=0)
    coordinator = HandoffCoordinator(runtime.eventgrid, runtime.sidecar)

    result = coordinator.process_one()

    assert result is not None
    assert result.outcome == "RETRYABLE"
    assert runtime.sidecar.job_count() == 0
    assert runtime.eventgrid.outbox_state() is OutboxState.PENDING


def test_permanent_settle_never_touches_canonical_or_head(tmp_path: Path) -> None:
    runtime = committed_resource_low(tmp_path / "runtime.db")
    record = runtime.eventgrid.next_eligible()
    assert record is not None

    runtime.eventgrid.mark_permanent(record.outbox_id)

    assert runtime.eventgrid.outbox_state() is OutboxState.PERMANENT
    assert runtime.eventgrid.revision_count() == 1
    assert runtime.eventgrid.head_count() == 1


def test_crash_after_t1_before_t2_leaves_pending_outbox_and_no_job(tmp_path: Path) -> None:
    runtime = committed_resource_low(tmp_path / "runtime.db")
    coordinator = HandoffCoordinator(runtime.eventgrid, runtime.sidecar)

    with pytest.raises(RuntimeError, match="before-sidecar-submit"):
        coordinator.process_one(fail_at="before-sidecar-submit")

    assert runtime.sidecar.job_count() == 0
    assert runtime.eventgrid.outbox_state() is OutboxState.PENDING

    result = coordinator.process_one()

    assert result is not None
    assert runtime.sidecar.job_count() == 1
    assert runtime.eventgrid.outbox_state() is OutboxState.ACCEPTED


def test_two_racing_workers_still_create_one_job(tmp_path: Path) -> None:
    runtime = committed_resource_low(tmp_path / "runtime.db")

    # Both workers read the same PENDING outbox before either settles it.
    record_a = runtime.eventgrid.next_eligible()
    record_b = runtime.eventgrid.next_eligible()
    assert record_a is not None and record_b is not None
    assert record_a.outbox_id == record_b.outbox_id

    accepted_a = runtime.sidecar.submit(build_intent_from_outbox(record_a))
    accepted_b = runtime.sidecar.submit(build_intent_from_outbox(record_b))
    assert accepted_a == accepted_b

    runtime.eventgrid.mark_accepted(record_a.outbox_id)
    runtime.eventgrid.mark_accepted(record_b.outbox_id)

    assert runtime.sidecar.job_count() == 1
    assert runtime.eventgrid.outbox_state() is OutboxState.ACCEPTED
