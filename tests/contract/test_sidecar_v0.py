from dataclasses import replace

import pytest

from astrmesh.contracts.sidecar_v0 import (
    RETRYABLE_CODES,
    ContractError,
    RejectCode,
    check_intent,
    normalized_intent_hash,
)
from tests.factories import submit_delivery_intent


def test_reject_codes_are_closed() -> None:
    assert {code.value for code in RejectCode} == {
        "INVALID",
        "UNAUTHORIZED",
        "UNSUPPORTED_PROFILE",
        "IDEMPOTENCY_CONFLICT",
        "CAPACITY",
        "TEMPORARY_UNAVAILABLE",
        "PERMANENT_COMPILE_FAILURE",
    }


def test_submit_delivery_intent_carries_required_fields() -> None:
    intent = submit_delivery_intent()

    check_intent(intent)
    assert intent.contract_version == "0"
    assert intent.canonical_event_id == "evt-water-b-001"
    assert intent.event_revision == 1
    assert intent.operation == "CREATE"
    assert intent.priority == 100
    assert intent.expires_at is not None
    assert intent.tombstone_horizon_seconds > 0


def test_unknown_contract_major_is_rejected() -> None:
    with pytest.raises(ContractError, match="contract major"):
        check_intent(replace(submit_delivery_intent(), contract_version="1"))


@pytest.mark.parametrize(
    "field",
    (
        "command_id",
        "idempotency_key",
        "actor_id",
        "correlation_id",
        "canonical_event_id",
        "target_policy",
        "codec_profile",
        "transport_profile",
    ),
)
def test_missing_required_id_is_rejected(field: str) -> None:
    with pytest.raises(ContractError):
        check_intent(replace(submit_delivery_intent(), **{field: ""}))


def test_unsupported_operation_is_rejected() -> None:
    with pytest.raises(ContractError, match="operation"):
        check_intent(replace(submit_delivery_intent(), operation="TELEPORT"))


def test_normalized_command_ignores_command_id_but_tracks_content() -> None:
    base = submit_delivery_intent()
    same_content = replace(base, command_id="cmd-deliver-002")
    different_content = replace(base, priority=1)

    assert normalized_intent_hash(base) == normalized_intent_hash(same_content)
    assert normalized_intent_hash(base) != normalized_intent_hash(different_content)


def test_retryability_is_deterministic() -> None:
    assert RejectCode.CAPACITY in RETRYABLE_CODES
    assert RejectCode.TEMPORARY_UNAVAILABLE in RETRYABLE_CODES
    assert RejectCode.IDEMPOTENCY_CONFLICT not in RETRYABLE_CODES
    assert RejectCode.PERMANENT_COMPILE_FAILURE not in RETRYABLE_CODES
