"""Apply and checksum-guard runtime SQL migrations.

Every migration's SHA-256 is recorded. An already-applied migration whose
bytes changed is refused rather than silently re-run.
"""

import hashlib
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).resolve().parents[3] / "migrations" / "runtime"


class MigrationError(RuntimeError):
    """Raised when a recorded migration's bytes no longer match."""


def apply_migrations(
    connection: sqlite3.Connection,
    migrations_dir: Path = MIGRATIONS_DIR,
) -> None:
    connection.execute(
        "CREATE TABLE IF NOT EXISTS schema_migration ("
        "migration_id TEXT PRIMARY KEY, checksum TEXT NOT NULL, applied_at TEXT NOT NULL)"
    )
    for path in sorted(migrations_dir.glob("*.sql")):
        migration_id = path.name
        sql = path.read_text(encoding="utf-8")
        checksum = hashlib.sha256(sql.encode("utf-8")).hexdigest()
        row = connection.execute(
            "SELECT checksum FROM schema_migration WHERE migration_id = ?",
            (migration_id,),
        ).fetchone()
        if row is not None:
            if row[0] != checksum:
                raise MigrationError(f"migration {migration_id} changed after being applied")
            continue
        connection.executescript(sql)
        connection.execute(
            "INSERT INTO schema_migration (migration_id, checksum, applied_at) VALUES (?, ?, ?)",
            (migration_id, checksum, datetime.now(UTC).isoformat()),
        )
