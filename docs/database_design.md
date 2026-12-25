# Database Design

The application uses **SQLite** with foreign key integrity enforced (`PRAGMA foreign_keys = ON`) on every connection.

## Entity Relationship

```
users (1) ────────< (N) applications
```

One user owns zero or more job applications. Deleting a user cascades to delete their associated applications (`ON DELETE CASCADE`).

## Table: `users`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Unique user ID |
| `name` | `TEXT` | `NOT NULL`, `length(trim(name)) >= 2` | Display name |
| `email` | `TEXT` | `NOT NULL UNIQUE COLLATE NOCASE` | Unique email address (case-insensitive) |
| `password_hash` | `TEXT` | `NOT NULL` | Salted PBKDF2-SHA256 hash |
| `created_at` | `TEXT` | `NOT NULL DEFAULT UTC ISO-8601` | Account creation timestamp |

## Table: `applications`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Unique application ID |
| `user_id` | `INTEGER` | `NOT NULL REFERENCES users(id) ON DELETE CASCADE` | Owning user |
| `company_name` | `TEXT` | `NOT NULL`, non-empty | Company name |
| `job_title` | `TEXT` | `NOT NULL`, non-empty | Role title |
| `location` | `TEXT` | `NOT NULL DEFAULT ''` | City / Remote / Hybrid location |
| `job_type` | `TEXT` | `NOT NULL CHECK IN (...)` | `Full-time`, `Part-time`, `Internship`, `Contract`, `Remote`, `Hybrid` |
| `application_date` | `TEXT` | `NOT NULL` | Date applied (`YYYY-MM-DD`) |
| `status` | `TEXT` | `NOT NULL CHECK IN (...)` | `Applied`, `Assessment`, `Interview`, `Offer`, `Rejected`, `Withdrawn` |
| `description` | `TEXT` | `NOT NULL DEFAULT ''` | Job description |
| `job_url` | `TEXT` | `NOT NULL DEFAULT ''` | Safe `http/https` posting URL |
| `notes` | `TEXT` | `NOT NULL DEFAULT ''` | Personal notes |
| `created_at` | `TEXT` | `NOT NULL DEFAULT UTC ISO-8601` | Record creation timestamp |
| `updated_at` | `TEXT` | `NOT NULL DEFAULT UTC ISO-8601` | Last modification timestamp |

## Indexes

- `idx_applications_user_id` on `(user_id)`
- `idx_applications_user_status` on `(user_id, status)`
- `idx_applications_user_date` on `(user_id, application_date DESC)`
- `idx_applications_user_job_type` on `(user_id, job_type)`

These indexes keep dashboard aggregations, status filtering, and date sorting fast as a user's application history grows.
