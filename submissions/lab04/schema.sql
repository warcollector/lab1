-- PRAGMA user_version = 2
CREATE TABLE idempotency_keys (
    key         TEXT NOT NULL,
    owner       TEXT NOT NULL,
    order_id    TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    body_hash   TEXT NOT NULL,                 -- той самий ключ з іншим тілом -> 409
    PRIMARY KEY (key, owner)
);

CREATE TABLE orders (
    seq              INTEGER PRIMARY KEY AUTOINCREMENT,   -- внутрішній ключ
    id               TEXT NOT NULL UNIQUE,                -- зовнішній стабільний ID: ord_001
    job_name         TEXT NOT NULL,
    customer         TEXT NOT NULL,
    format           TEXT NOT NULL,
    paper_grade_id   TEXT NOT NULL REFERENCES paper_grades(id),
    quantity         INTEGER NOT NULL CHECK (quantity > 0),
    printed_quantity INTEGER CHECK (printed_quantity >= 0),
    note             TEXT,
    status           TEXT NOT NULL DEFAULT 'draft',
    owner            TEXT NOT NULL,
    created_at       TEXT NOT NULL,
    updated_at       TEXT NOT NULL,
    version          INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE paper_grades (
    id         TEXT PRIMARY KEY,
    name       TEXT NOT NULL,
    gsm        INTEGER NOT NULL,
    available  INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE processed_events (
    event_id    TEXT PRIMARY KEY,
    received_at TEXT NOT NULL
);

CREATE TABLE sqlite_sequence(name,seq);

CREATE TABLE transitions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id    TEXT NOT NULL REFERENCES orders(id),
    from_status TEXT,
    to_status   TEXT NOT NULL,
    at          TEXT NOT NULL,
    actor       TEXT NOT NULL,
    reason      TEXT
);

CREATE INDEX idx_orders_owner_created  ON orders(owner, created_at, seq);

CREATE INDEX idx_orders_status_created ON orders(status, created_at, seq);

CREATE INDEX idx_transitions_order     ON transitions(order_id, id);
