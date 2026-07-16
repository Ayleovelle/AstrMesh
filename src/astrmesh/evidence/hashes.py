"""Hash helpers for immutable evidence files."""

import hashlib
from os import fstat
from pathlib import Path


def file_identity(file_descriptor: int) -> tuple[int, int, int, int, int]:
    status = fstat(file_descriptor)
    return (
        status.st_dev,
        status.st_ino,
        status.st_size,
        status.st_mtime_ns,
        status.st_ctime_ns,
    )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        identity_before = file_identity(stream.fileno())
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
        identity_after = file_identity(stream.fileno())
        if identity_after != identity_before:
            raise OSError(f"evidence file changed while hashing: {path}")
    return digest.hexdigest()
