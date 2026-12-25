"""Database initialization utility for the Job Application Management System.

Usage:
    python database/init_db.py
    python database/init_db.py --db-path instance/job_tracker.db
"""

from __future__ import annotations

import argparse
import os
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "instance" / "job_tracker.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def get_db_connection(db_path: str | os.PathLike[str] | None = None) -> sqlite3.Connection:
    """Create and configure a SQLite database connection."""
    target_path = Path(db_path) if db_path else DEFAULT_DB_PATH
    if str(target_path) != ":memory:":
        target_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(target_path), detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str | os.PathLike[str] | None = None) -> Path:
    """Initialize the SQLite database using schema.sql."""
    target_path = Path(db_path) if db_path else DEFAULT_DB_PATH
    if str(target_path) != ":memory:":
        target_path.parent.mkdir(parents=True, exist_ok=True)

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn = get_db_connection(target_path)
    try:
        conn.executescript(schema_sql)
        conn.commit()
    finally:
        conn.close()

    return target_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize the Job Application Management System database.")
    parser.add_argument(
        "--db-path",
        default=os.environ.get("DATABASE_PATH", str(DEFAULT_DB_PATH)),
        help="Path to the SQLite database file.",
    )
    args = parser.parse_args()

    resolved_path = Path(args.db_path)
    if not resolved_path.is_absolute():
        resolved_path = BASE_DIR / resolved_path

    db_file = init_db(resolved_path)
    print(f"Database initialized successfully at: {db_file}")


if __name__ == "__main__":
    main()
