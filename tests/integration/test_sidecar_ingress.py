from dataclasses import replace
from pathlib import Path

import pytest

from astrmesh.contracts.sidecar_v0 import PermanentReject, RejectCode, RetryableReject
from astrmesh.sidecar.ingress import SidecarIngress
from astrmesh.storage.database import open_runtime_database
from tests.factories import submit_delivery_intent


def test_same_intent_returns_original_job_after_restart(tmp_path: Path) -> None:
    database = tmp_path / "runtime.db"
    first = SidecarIngress(open_runtime_database(database))
    accepted = first.submit(submit_delivery_intent())
    first.close()

    restarted = SidecarIngress(open_runtime_database(database))
    duplicate = restarted.submit(submit_delivery_intent())

    assert duplicate == accepted
    assert restarted.job_count() == 1


def test_same_key_different_content_is_idempotency_conflict(tmp_path: Path) -> None:
    ingress = SidecarIngress(open_runtime_database(tmp_path / "runtime.db"))
    ingress.submit(submit_delivery_intent())

    conflict = ingress.submit(replace(submit_delivery_intent(), priority=1))

    assert isinstance(conflict, PermanentReject)
    assert conflict.code is RejectCode.IDEMPOTENCY_CONFLICT
    assert ingress.job_count() == 1


def test_hard_capacity_is_retryable(tmp_path: Path) -> None:
    ingress = SidecarIngress(open_runtime_database(tmp_path / "runtime.db"), capacity=1)
    ingress.submit(submit_delivery_intent("cmd-1"))

    second = replace(
        submit_delivery_intent("cmd-2"),
        idempotency_key="idem-water-b-002",
        correlation_id="corr-water-b-002",
    )
    result = ingress.submit(second)

    assert isinstance(result, RetryableReject)
    assert result.code is RejectCode.CAPACITY
    assert ingress.job_count() == 1


def test_crash_before_commit_leaves_no_sidecar_fact(tmp_path: Path) -> None:
    def fail() -> None:
        raise RuntimeError("before-sidecar-commit")

    ingress = SidecarIngress(open_runtime_database(tmp_path / "runtime.db"), before_commit=fail)

    with pytest.raises(RuntimeError, match="before-sidecar-commit"):
        ingress.submit(submit_delivery_intent())

    assert ingress.job_count() == 0
