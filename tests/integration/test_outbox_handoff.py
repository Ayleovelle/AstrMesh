from pathlib import Path

import pytest

from astrmesh.eventgrid.outbox_service import OutboxState
from astrmesh.runtime.handoff import HandoffCoordinator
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
