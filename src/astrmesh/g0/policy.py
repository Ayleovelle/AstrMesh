"""Validate G0 candidate policy profiles.

These are policy candidates, not measured radio facts. The tombstone floor
must dominate the event lifetime, offline retry, clock tolerance and
reconciliation window (product design section 9.4), and the product profile
must declare its confirmation, offline-authorization, metric and notification
policies explicitly.
"""

import json
from pathlib import Path
from typing import Any, cast

RUNTIME_TOMBSTONE_TERMS = (
    "max_event_lifetime_seconds",
    "max_offline_retry_seconds",
    "clock_tolerance_seconds",
    "reconciliation_window_seconds",
)

PRODUCT_REQUIRED_FIELDS = (
    "minimum_terminal_confirmations",
    "authorization_projection_offline_seconds",
    "metric_late_arrival_grace_seconds",
    "notification_coalescing_seconds",
    "notification_backlog_threshold",
    "queue_backlog_threshold",
)


class PolicyProfileError(ValueError):
    """Raised when a policy profile is malformed or violates a policy floor."""


def _read_object(path: Path, description: str) -> dict[str, Any]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise PolicyProfileError(f"cannot read {description}: {error}") from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise PolicyProfileError(f"invalid {description} JSON: {error}") from error
    if not isinstance(raw, dict):
        raise PolicyProfileError(f"{description} must be a JSON object")
    return cast(dict[str, Any], raw)


def _require_non_negative_int(data: dict[str, Any], field: str, description: str) -> int:
    value = data.get(field)
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise PolicyProfileError(f"{description} {field} must be a non-negative integer")
    return value


def load_runtime_profile(path: Path) -> dict[str, Any]:
    data = _read_object(path, "runtime profile")
    floor = 0
    for term in RUNTIME_TOMBSTONE_TERMS:
        floor += _require_non_negative_int(data, term, "runtime profile")
    tombstone = _require_non_negative_int(data, "tombstone_minimum_seconds", "runtime profile")
    if tombstone < floor:
        raise PolicyProfileError(
            f"tombstone_minimum_seconds {tombstone} is below the required floor {floor}"
        )
    return data


def load_product_profile(path: Path) -> dict[str, Any]:
    data = _read_object(path, "product profile")
    invalid = [
        field
        for field in PRODUCT_REQUIRED_FIELDS
        if not isinstance(data.get(field), int) or isinstance(data.get(field), bool)
    ]
    if invalid:
        raise PolicyProfileError(
            f"product profile missing/invalid policy fields: {', '.join(invalid)}"
        )
    return data
