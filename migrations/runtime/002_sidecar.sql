-- Sidecar-owned ledger. Only sc_ tables; no eg_ identifiers, no cross ledger.

CREATE TABLE sc_inbox_dedup (
    idempotency_key         TEXT PRIMARY KEY,
    normalized_command_hash TEXT NOT NULL,
    job_id                  TEXT NOT NULL,
    correlation_id          TEXT NOT NULL,
    result_json             TEXT NOT NULL,
    created_at              TEXT NOT NULL
);

CREATE TABLE sc_delivery_job (
    job_id             TEXT PRIMARY KEY,
    idempotency_key    TEXT NOT NULL,
    correlation_id     TEXT NOT NULL,
    canonical_event_id TEXT NOT NULL,
    event_revision     INTEGER NOT NULL,
    operation          TEXT NOT NULL,
    priority           INTEGER NOT NULL,
    queue_state        TEXT NOT NULL,
    intent_json        TEXT NOT NULL,
    created_at         TEXT NOT NULL
);

CREATE TABLE sc_delivery_attempt (
    attempt_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id       TEXT NOT NULL,
    attempted_at TEXT NOT NULL,
    outcome      TEXT NOT NULL
);

CREATE TABLE sc_observation (
    observation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    watermark      INTEGER NOT NULL UNIQUE,
    kind           TEXT NOT NULL,
    job_id         TEXT,
    correlation_id TEXT NOT NULL,
    payload_json   TEXT NOT NULL,
    observed_at    TEXT NOT NULL
);
