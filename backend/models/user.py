"""User data model and parameterized SQLite queries."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class User:
    """Represents a registered application user."""

    id: int
    name: str
    email: str
    password_hash: str
    created_at: str

    @classmethod
    def from_row(cls, row: sqlite3.Row | None) -> User | None:
        if row is None:
            return None
        return cls(
            id=int(row["id"]),
            name=str(row["name"]),
            email=str(row["email"]),
            password_hash=str(row["password_hash"]),
            created_at=str(row["created_at"]),
        )

    @property
    def initials(self) -> str:
        """Return 1-2 uppercase initials for avatar display."""
        parts = [part for part in self.name.strip().split() if part]
        if not parts:
            return "U"
        if len(parts) == 1:
            return parts[0][:2].upper()
        return (parts[0][0] + parts[-1][0]).upper()

    def to_dict(self) -> dict[str, Any]:
        """Serialize safe user fields (never exposes password_hash)."""
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "initials": self.initials,
            "created_at": self.created_at,
        }

    @staticmethod
    def create(conn: sqlite3.Connection, name: str, email: str, password_hash: str) -> User:
        cursor = conn.execute(
            """
            INSERT INTO users (name, email, password_hash)
            VALUES (?, ?, ?)
            """,
            (name, email.lower(), password_hash),
        )
        conn.commit()
        user = User.find_by_id(conn, int(cursor.lastrowid))
        if user is None:
            raise RuntimeError("Failed to retrieve newly created user.")
        return user

    @staticmethod
    def find_by_id(conn: sqlite3.Connection, user_id: int) -> User | None:
        row = conn.execute(
            "SELECT id, name, email, password_hash, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        return User.from_row(row)

    @staticmethod
    def find_by_email(conn: sqlite3.Connection, email: str) -> User | None:
        row = conn.execute(
            "SELECT id, name, email, password_hash, created_at FROM users WHERE email = ? COLLATE NOCASE",
            (email.strip().lower(),),
        ).fetchone()
        return User.from_row(row)

    @staticmethod
    def update_profile(conn: sqlite3.Connection, user_id: int, name: str, email: str) -> User | None:
        conn.execute(
            """
            UPDATE users
            SET name = ?, email = ?
            WHERE id = ?
            """,
            (name, email.lower(), user_id),
        )
        conn.commit()
        return User.find_by_id(conn, user_id)

    @staticmethod
    def update_password(conn: sqlite3.Connection, user_id: int, password_hash: str) -> bool:
        cursor = conn.execute(
            """
            UPDATE users
            SET password_hash = ?
            WHERE id = ?
            """,
            (password_hash, user_id),
        )
        conn.commit()
        return cursor.rowcount > 0
