"""Open a configured Runtime SQLite connection.

The connection runs in explicit-transaction mode (isolation_level=None) so
callers own their transaction boundaries. Foreign keys, WAL, synchronous FULL
and a busy timeout are enabled, then migrations are applied.
"""

import sqlite3
from pathlib import Path

from astrmesh.storage.migrations import apply_migrations


def open_runtime_database(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(path, isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA synchronous = FULL")
    connection.execute("PRAGMA busy_timeout = 5000")
    apply_migrations(connection)
    return connection
