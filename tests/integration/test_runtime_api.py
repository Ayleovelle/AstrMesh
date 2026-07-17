from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from astrmesh.auth.models import ActorAuthorization, Grant
from astrmesh.eventgrid.commands import PUBLISH_EVENT
from astrmesh.runtime.api import build_app
from astrmesh.storage.database import open_runtime_database


def _publisher() -> ActorAuthorization:
    return ActorAuthorization(
        actor_id="operator-001",
        roles=("OPERATOR",),
        grants=(Grant(area="B_ZONE", action=PUBLISH_EVENT, environment="PRODUCTION"),),
        projection_revision=1,
    )


def _payload(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "command_id": "cmd-create-001",
        "environment": "PRODUCTION",
        "canonical_event_id": "evt-water-b-001",
        "source_id": "astrmesh.local",
        "event_id": "water-b-001",
        "revision": 1,
        "category": "RESOURCE_LOW",
        "severity": "IMPORTANT",
        "area": "B_ZONE",
        "issued_at": "2026-07-16T00:00:00Z",
        "effective_at": "2026-07-16T00:00:00Z",
        "expires_at": "2026-07-16T02:00:00Z",
        "title": "B 区饮水点断供",
        "short_text": "B 区饮水点需要补水",
        "drill": False,
    }
    body.update(overrides)
    return body


def _client(tmp_path: Path, publisher: ActorAuthorization) -> TestClient:
    connection = open_runtime_database(tmp_path / "runtime.db", check_same_thread=False)
    return TestClient(build_app(connection, publisher=publisher))


def test_publish_resource_low_event(tmp_path: Path) -> None:
    client = _client(tmp_path, _publisher())

    response = client.post("/api/v1/events", json=_payload())

    assert response.status_code == 201
    data = response.json()
    assert data["canonical_event_id"] == "evt-water-b-001"
    assert data["revision"] == 1
    assert data["state"] == "ACTIVE"
    assert data["outbox_id"]


def test_publish_is_idempotent_on_command_id(tmp_path: Path) -> None:
    client = _client(tmp_path, _publisher())

    first = client.post("/api/v1/events", json=_payload()).json()
    second = client.post("/api/v1/events", json=_payload()).json()

    assert second["outbox_id"] == first["outbox_id"]
    assert second["canonical_event_id"] == first["canonical_event_id"]


def test_publish_without_grant_is_forbidden(tmp_path: Path) -> None:
    nobody = ActorAuthorization(actor_id="nobody", roles=(), grants=(), projection_revision=1)
    client = _client(tmp_path, nobody)

    response = client.post("/api/v1/events", json=_payload())

    assert response.status_code == 403


def test_conflicting_command_id_returns_409(tmp_path: Path) -> None:
    client = _client(tmp_path, _publisher())

    client.post("/api/v1/events", json=_payload())
    response = client.post("/api/v1/events", json=_payload(title="different title"))

    assert response.status_code == 409


def test_healthz_reports_blocked_gate(tmp_path: Path) -> None:
    client = _client(tmp_path, _publisher())

    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json()["gate"] == "G0_BLOCKED_HARDWARE"
