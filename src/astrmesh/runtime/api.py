"""Runtime HTTP API (loopback) over the EventGrid domain ledger.

This layer only calls the existing EventGrid service — it owns no ledger and
performs no radio delivery. Publishing over the MeshCAP/Meshtastic wire stays
G0-gated; this API just lets a local adapter publish domain events into the
Canonical ledger and read them back. Bind it to loopback only.
"""

import sqlite3
import threading
from datetime import datetime

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict

from astrmesh.auth.models import ActorAuthorization
from astrmesh.eventgrid.commands import CreateLocalEvent
from astrmesh.eventgrid.service import (
    CommandConflictError,
    EventGridAuthorizationError,
    EventGridError,
    EventGridService,
)


class CreateEventRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    command_id: str
    environment: str
    canonical_event_id: str
    source_id: str
    event_id: str
    revision: int
    category: str
    severity: str
    area: str
    issued_at: datetime
    effective_at: datetime
    expires_at: datetime | None
    title: str
    short_text: str
    drill: bool


class CreateEventResponse(BaseModel):
    command_id: str
    canonical_event_id: str
    revision: int
    state: str
    outbox_id: str
    normalized_hash: str
    conflict: bool


def build_app(connection: sqlite3.Connection, *, publisher: ActorAuthorization) -> FastAPI:
    app = FastAPI(title="AstrMesh Runtime API", version="v1")
    service = EventGridService(connection)
    # The connection is shared across FastAPI's threadpool workers; serialize
    # writes so a single loopback Runtime never interleaves two transactions.
    write_lock = threading.Lock()

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok", "gate": "G0_BLOCKED_HARDWARE"}

    @app.post("/api/v1/events", status_code=201, response_model=CreateEventResponse)
    def create_event(body: CreateEventRequest) -> CreateEventResponse:
        command = CreateLocalEvent(
            command_id=body.command_id,
            actor=publisher,
            environment=body.environment,
            canonical_event_id=body.canonical_event_id,
            source_id=body.source_id,
            event_id=body.event_id,
            revision=body.revision,
            category=body.category,
            severity=body.severity,
            area=body.area,
            issued_at=body.issued_at,
            effective_at=body.effective_at,
            expires_at=body.expires_at,
            title=body.title,
            short_text=body.short_text,
            drill=body.drill,
        )
        try:
            with write_lock:
                result = service.create_local_event(command)
        except EventGridAuthorizationError as error:
            raise HTTPException(status_code=403, detail=str(error)) from error
        except CommandConflictError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
        except (ValueError, EventGridError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return CreateEventResponse(
            command_id=result.command_id,
            canonical_event_id=result.canonical_event_id,
            revision=result.revision,
            state=result.state,
            outbox_id=result.outbox_id,
            normalized_hash=result.normalized_hash,
            conflict=result.conflict,
        )

    return app
