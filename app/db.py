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
    return conn


def init_db() -> None:
    conn = connect()
    try:
        conn.executescript(SCHEMA)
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
