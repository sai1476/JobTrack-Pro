"""Job application data model and parameterized SQLite queries."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Any

from backend.utils.validators import VALID_SORT_OPTIONS, VALID_STATUSES


@dataclass(slots=True)
class Application:
    """Represents a single user-owned job application."""

    id: int
    user_id: int
    company_name: str
    job_title: str
    location: str
    job_type: str
    application_date: str
    status: str
    description: str
    job_url: str
    notes: str
    created_at: str
    updated_at: str

    @classmethod
    def from_row(cls, row: sqlite3.Row | None) -> Application | None:
        if row is None:
            return None
        return cls(
            id=int(row["id"]),
            user_id=int(row["user_id"]),
            company_name=str(row["company_name"]),
            job_title=str(row["job_title"]),
            location=str(row["location"] or ""),
            job_type=str(row["job_type"]),
            application_date=str(row["application_date"]),
            status=str(row["status"]),
            description=str(row["description"] or ""),
            job_url=str(row["job_url"] or ""),
            notes=str(row["notes"] or ""),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    @property
    def company_initials(self) -> str:
        words = [w for w in self.company_name.strip().split() if w]
        if not words:
            return "CO"
        if len(words) == 1:
            return words[0][:2].upper()
        return (words[0][0] + words[1][0]).upper()

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "company_name": self.company_name,
            "job_title": self.job_title,
            "location": self.location,
            "job_type": self.job_type,
            "application_date": self.application_date,
            "status": self.status,
            "description": self.description,
            "job_url": self.job_url,
            "notes": self.notes,
            "company_initials": self.company_initials,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @staticmethod
    def create(conn: sqlite3.Connection, user_id: int, data: dict[str, str]) -> Application:
        cursor = conn.execute(
            """
            INSERT INTO applications (
                user_id, company_name, job_title, location, job_type,
                application_date, status, description, job_url, notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                data["company_name"],
                data["job_title"],
                data.get("location", ""),
                data.get("job_type", "Full-time"),
                data["application_date"],
                data.get("status", "Applied"),
                data.get("description", ""),
                data.get("job_url", ""),
                data.get("notes", ""),
            ),
        )
        conn.commit()
        app = Application.find_by_id_and_user(conn, int(cursor.lastrowid), user_id)
        if app is None:
            raise RuntimeError("Failed to retrieve newly created application.")
        return app

    @staticmethod
    def find_by_id_and_user(
        conn: sqlite3.Connection,
        application_id: int,
        user_id: int,
    ) -> Application | None:
        row = conn.execute(
            """
            SELECT id, user_id, company_name, job_title, location, job_type,
                   application_date, status, description, job_url, notes,
                   created_at, updated_at
            FROM applications
            WHERE id = ? AND user_id = ?
            """,
            (application_id, user_id),
        ).fetchone()
        return Application.from_row(row)

    @staticmethod
    def find_all_by_user(
        conn: sqlite3.Connection,
        user_id: int,
        search: str = "",
        status: str = "",
        job_type: str = "",
        sort_by: str = "date_desc",
        limit: int | None = None,
    ) -> list[Application]:
        clauses = ["user_id = ?"]
        params: list[Any] = [user_id]

        if search:
            like_term = f"%{search}%"
            clauses.append("(company_name LIKE ? COLLATE NOCASE OR job_title LIKE ? COLLATE NOCASE)")
            params.extend([like_term, like_term])

        if status:
            clauses.append("status = ?")
            params.append(status)

        if job_type:
            clauses.append("job_type = ?")
            params.append(job_type)

        order_clause = VALID_SORT_OPTIONS.get(sort_by, VALID_SORT_OPTIONS["date_desc"])
        sql = f"""
            SELECT id, user_id, company_name, job_title, location, job_type,
                   application_date, status, description, job_url, notes,
                   created_at, updated_at
            FROM applications
            WHERE {' AND '.join(clauses)}
            ORDER BY {order_clause}
        """

        if limit is not None:
            sql += " LIMIT ?"
            params.append(int(limit))

        rows = conn.execute(sql, tuple(params)).fetchall()
        return [app for row in rows if (app := Application.from_row(row)) is not None]

    @staticmethod
    def update(
        conn: sqlite3.Connection,
        application_id: int,
        user_id: int,
        data: dict[str, str],
    ) -> Application | None:
        allowed_fields = {
            "company_name",
            "job_title",
            "location",
            "job_type",
            "application_date",
            "status",
            "description",
            "job_url",
            "notes",
        }
        updates = {k: v for k, v in data.items() if k in allowed_fields}
        if not updates:
            return Application.find_by_id_and_user(conn, application_id, user_id)

        set_parts = [f"{col} = ?" for col in updates]
        set_parts.append("updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')")
        params: list[Any] = list(updates.values())
        params.extend([application_id, user_id])

        cursor = conn.execute(
            f"""
            UPDATE applications
            SET {', '.join(set_parts)}
            WHERE id = ? AND user_id = ?
            """,
            tuple(params),
        )
        conn.commit()
        if cursor.rowcount == 0:
            return None
        return Application.find_by_id_and_user(conn, application_id, user_id)

    @staticmethod
    def delete(conn: sqlite3.Connection, application_id: int, user_id: int) -> bool:
        cursor = conn.execute(
            "DELETE FROM applications WHERE id = ? AND user_id = ?",
            (application_id, user_id),
        )
        conn.commit()
        return cursor.rowcount > 0

    @staticmethod
    def count_total(conn: sqlite3.Connection, user_id: int) -> int:
        row = conn.execute(
            "SELECT COUNT(*) AS total FROM applications WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        return int(row["total"]) if row else 0

    @staticmethod
    def count_by_status(conn: sqlite3.Connection, user_id: int) -> dict[str, int]:
        counts = {status: 0 for status in VALID_STATUSES}
        rows = conn.execute(
            """
            SELECT status, COUNT(*) AS count
            FROM applications
            WHERE user_id = ?
            GROUP BY status
            """,
            (user_id,),
        ).fetchall()
        for row in rows:
            status = str(row["status"])
            if status in counts:
                counts[status] = int(row["count"])
        return counts

    @staticmethod
    def count_in_month(conn: sqlite3.Connection, user_id: int, year_month: str) -> int:
        row = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM applications
            WHERE user_id = ? AND strftime('%Y-%m', application_date) = ?
            """,
            (user_id, year_month),
        ).fetchone()
        return int(row["count"]) if row else 0

    @staticmethod
    def get_monthly_counts(
        conn: sqlite3.Connection,
        user_id: int,
        start_date: str,
    ) -> dict[str, int]:
        rows = conn.execute(
            """
            SELECT strftime('%Y-%m', application_date) AS ym, COUNT(*) AS count
            FROM applications
            WHERE user_id = ? AND application_date >= ?
            GROUP BY ym
            ORDER BY ym ASC
            """,
            (user_id, start_date),
        ).fetchall()
        return {str(row["ym"]): int(row["count"]) for row in rows if row["ym"]}

    @staticmethod
    def get_stale_applied(
        conn: sqlite3.Connection,
        user_id: int,
        cutoff_date: str,
        limit: int = 3,
    ) -> list[Application]:
        rows = conn.execute(
            """
            SELECT id, user_id, company_name, job_title, location, job_type,
                   application_date, status, description, job_url, notes,
                   created_at, updated_at
            FROM applications
            WHERE user_id = ? AND status = 'Applied' AND application_date <= ?
            ORDER BY application_date ASC
            LIMIT ?
            """,
            (user_id, cutoff_date, limit),
        ).fetchall()
        return [app for row in rows if (app := Application.from_row(row)) is not None]
