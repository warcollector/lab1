"""Шар доступу до даних (SQLite зі стандартної бібліотеки)."""
import os
import sqlite3
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS paper_grades (
    id         TEXT PRIMARY KEY,
    name       TEXT NOT NULL,
    gsm        INTEGER NOT NULL,
    available  INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS orders (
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
CREATE TABLE IF NOT EXISTS transitions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id    TEXT NOT NULL REFERENCES orders(id),
    from_status TEXT,
    to_status   TEXT NOT NULL,
    at          TEXT NOT NULL,
    actor       TEXT NOT NULL,
    reason      TEXT
);
CREATE TABLE IF NOT EXISTS idempotency_keys (
    key         TEXT NOT NULL,
    owner       TEXT NOT NULL,
    order_id    TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    body_hash   TEXT NOT NULL,                 -- той самий ключ з іншим тілом -> 409
    PRIMARY KEY (key, owner)
);
CREATE TABLE IF NOT EXISTS processed_events (
    event_id    TEXT PRIMARY KEY,
    received_at TEXT NOT NULL
);
"""

SEED_PAPER = [
    ("offset-80", "Офсетний 80", 80, 1),
    ("coated-130", "Крейдований 130", 130, 1),
    ("coated-300", "Крейдований 300", 300, 0),   # є в довіднику, але недоступний
]


def db_path() -> str:
    return os.getenv("DB_PATH", "print_orders.db")


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(db_path(), isolation_level=None)  # транзакції керуємо вручну
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    # SQLite LIKE ігнорує регістр лише для ASCII; для кирилиці згортаємо регістр самі
    conn.create_function("casefold", 1, lambda s: s.casefold() if isinstance(s, str) else s, deterministic=True)
    return conn


MIGRATIONS = {
    1: SCHEMA,                                           # v1: таблиці
    2: """                                               -- v2: індекси під фільтр і стабільну пагінацію
        CREATE INDEX IF NOT EXISTS idx_orders_status_created ON orders(status, created_at, seq);
        CREATE INDEX IF NOT EXISTS idx_orders_owner_created  ON orders(owner, created_at, seq);
        CREATE INDEX IF NOT EXISTS idx_transitions_order     ON transitions(order_id, id);
    """,
    3: """                                               -- v3: журнал подій обладнання та курсор опитування
        ALTER TABLE processed_events ADD COLUMN source   TEXT;   -- webhook | poll
        ALTER TABLE processed_events ADD COLUMN type     TEXT;
        ALTER TABLE processed_events ADD COLUMN job_id   TEXT;
        ALTER TABLE processed_events ADD COLUMN order_id TEXT;
        ALTER TABLE processed_events ADD COLUMN outcome  TEXT;   -- applied | ignored:<код> | recorded
        CREATE TABLE IF NOT EXISTS sync_state (key TEXT PRIMARY KEY, value TEXT NOT NULL);
    """,
}


def schema_version() -> int:
    with read() as conn:
        return conn.execute("PRAGMA user_version").fetchone()[0]


def init_db() -> None:
    """Ініціалізація = застосування міграцій, яких ще немає (версія зберігається в PRAGMA user_version)."""
    conn = connect()
    try:
        current = conn.execute("PRAGMA user_version").fetchone()[0]
        for version in sorted(MIGRATIONS):
            if version > current:
                conn.executescript(MIGRATIONS[version])
                conn.execute(f"PRAGMA user_version = {version}")
        conn.executemany("INSERT OR IGNORE INTO paper_grades VALUES (?,?,?,?)", SEED_PAPER)
    finally:
        conn.close()


@contextmanager
def read():
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def transaction():
    """Одна транзакція: або всі зміни (стан + історія), або жодної."""
    conn = connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()
