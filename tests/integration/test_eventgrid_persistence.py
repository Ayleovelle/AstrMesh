import sqlite3
from dataclasses import replace
from pathlib import Path

import pytest

from astrmesh.eventgrid.service import CommandConflictError, EventGridError, EventGridService
from astrmesh.storage.database import open_runtime_database
from tests.factories import local_resource_low_command


def table_count(connection: sqlite3.Connection, table: str) -> int:
    row = connection.execute(f"SELECT count(*) FROM {table}").fetchone()
    assert row is not None
    return int(row[0])


def test_create_commits_revision_head_audit_and_outbox(tmp_path: Path) -> None:
    connection = open_runtime_database(tmp_path / "runtime.db")
    result = EventGridService(connection).create_local_event(local_resource_low_command())

    assert result.outbox_id
    assert {
        table: table_count(connection, table)
        for table in ("eg_revision", "eg_head", "eg_audit", "eg_outbox")
    } == {"eg_revision": 1, "eg_head": 1, "eg_audit": 1, "eg_outbox": 1}


def test_failure_before_commit_leaves_no_partial_fact(tmp_path: Path) -> None:
    connection = open_runtime_database(tmp_path / "runtime.db")

    def fail() -> None:
        raise RuntimeError("injected-before-eventgrid-commit")

    service = EventGridService(connection, before_commit=fail)
    with pytest.raises(RuntimeError, match="injected-before-eventgrid-commit"):
        service.create_local_event(local_resource_low_command())

    for table in ("eg_revision", "eg_head", "eg_audit", "eg_outbox"):
        assert table_count(connection, table) == 0


def test_same_command_same_content_is_idempotent(tmp_path: Path) -> None:
    connection = open_runtime_database(tmp_path / "runtime.db")
    service = EventGridService(connection)

    first = service.create_local_event(local_resource_low_command())
    second = service.create_local_event(local_resource_low_command())

    assert first == second
    assert table_count(connection, "eg_revision") == 1
    assert table_count(connection, "eg_outbox") == 1


def test_same_command_different_content_conflicts(tmp_path: Path) -> None:
    connection = open_runtime_database(tmp_path / "runtime.db")
    service = EventGridService(connection)

    service.create_local_event(local_resource_low_command())
    tampered = replace(local_resource_low_command(), short_text="different content")

    with pytest.raises(CommandConflictError):
        service.create_local_event(tampered)

    assert table_count(connection, "eg_revision") == 1


def test_same_content_under_new_command_id_raises_domain_error(tmp_path: Path) -> None:
    connection = open_runtime_database(tmp_path / "runtime.db")
    service = EventGridService(connection)
    service.create_local_event(local_resource_low_command("cmd-a"))

    with pytest.raises(EventGridError):
        service.create_local_event(local_resource_low_command("cmd-b"))

    for table in ("eg_revision", "eg_head", "eg_audit", "eg_outbox"):
        assert table_count(connection, table) == 1
