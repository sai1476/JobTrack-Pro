# Database Layer

This directory manages the SQLite database schema and initialization scripts for the Job Application Management System.

## Files

- `schema.sql` — Relational table definitions (`users` and `applications`), constraints, foreign keys, and indexes.
- `init_db.py` — Connection helper and CLI script to initialize a clean SQLite database.

## Setup

Initialize the default database at `instance/job_tracker.db`:

```bash
python database/init_db.py
```

Initialize at a custom path:

```bash
python database/init_db.py --db-path path/to/custom.db
```

## Notes

- Foreign key enforcement (`PRAGMA foreign_keys = ON`) is enabled on every connection.
- Deleting a user automatically removes their associated job applications (`ON DELETE CASCADE`).
- Email uniqueness is enforced case-insensitively (`COLLATE NOCASE`).
- Status and job type values are constrained at both the application layer and database layer.
- No fake or demo records are inserted automatically, ensuring new accounts start with a clean empty state.
