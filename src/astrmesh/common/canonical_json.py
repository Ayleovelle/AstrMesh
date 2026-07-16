"""Canonical JSON bytes for internal revision identity hashing.

This is internal idempotency serialization only. It is NOT the MeshCAP wire
format or the DBJD signature format, and must not be reused for either.
"""

import hashlib
import json
from typing import Any


def canonical_bytes(payload: Any) -> bytes:
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def canonical_hash(payload: Any) -> str:
    return hashlib.sha256(canonical_bytes(payload)).hexdigest()
