import os
import sqlite3
from pathlib import Path

DB_PATH = os.getenv("UDYOGKART_DB", str(Path(__file__).with_name("udyogkart.db")))

def connect():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 30000")
    return conn

def apply_migration():
    migration = Path(__file__).with_name("migration.sql").read_text(encoding="utf-8")
    with connect() as conn:
        conn.executescript(migration)

def table_exists(table):
    with connect() as conn:
        return conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
            (table,)
        ).fetchone() is not None
