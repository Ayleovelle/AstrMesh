-- EventGrid-owned ledger. No sc_ tables and no cross-ledger foreign key.

CREATE TABLE eg_revision (
    canonical_event_id TEXT NOT NULL,
    source_id          TEXT NOT NULL,
    event_id           TEXT NOT NULL,
    revision           INTEGER NOT NULL,
    normalized_hash    TEXT NOT NULL,
    operation          TEXT NOT NULL,
    payload_json       TEXT NOT NULL,
    recorded_at        TEXT NOT NULL,
    PRIMARY KEY (source_id, event_id, revision, normalized_hash)
);

CREATE INDEX eg_revision_by_event ON eg_revision (canonical_event_id);

CREATE TABLE eg_head (
    canonical_event_id TEXT PRIMARY KEY,
    revision           INTEGER NOT NULL,
    state              TEXT NOT NULL,
    normalized_hash    TEXT NOT NULL,
    head_json          TEXT NOT NULL,
    updated_at         TEXT NOT NULL
);

CREATE TABLE eg_audit (
    audit_id                INTEGER PRIMARY KEY AUTOINCREMENT,
    command_id              TEXT NOT NULL UNIQUE,
    normalized_command_hash TEXT NOT NULL,
    canonical_event_id      TEXT NOT NULL,
    revision                INTEGER NOT NULL,
    normalized_hash         TEXT NOT NULL,
    actor_id                TEXT NOT NULL,
    area                    TEXT NOT NULL,
    action                  TEXT NOT NULL,
    environment             TEXT NOT NULL,
    outbox_id               TEXT NOT NULL,
    recorded_at             TEXT NOT NULL
);

CREATE TABLE eg_outbox (
    outbox_id          TEXT PRIMARY KEY,
    canonical_event_id TEXT NOT NULL,
    revision           INTEGER NOT NULL,
    normalized_hash    TEXT NOT NULL,
    state              TEXT NOT NULL,
    intent_json        TEXT NOT NULL,
    created_at         TEXT NOT NULL
);
