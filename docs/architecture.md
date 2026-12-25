# System Architecture

JobTrack Pro follows a clean, layered **Routes → Services → Models → SQLite** architecture using Flask Blueprints. This separation keeps HTTP handling, business logic, validation, and SQL queries independent and easy to test.

## Architecture Diagram

```
Browser / Postman / Pytest Test Client
                 │
                 ▼
┌────────────────────────────────────┐
│        Flask App Factory           │
│  (CSRF check, security headers,    │
│   Jinja2 globals, error handlers)  │
└────────────────┬───────────────────┘
                 │
    ┌────────────┼────────────┐
    ▼            ▼            ▼
auth_bp    application_bp  dashboard_bp   ← backend/routes/
    │            │            │
    ▼            ▼            ▼
auth_svc   application_svc dashboard_svc  ← backend/services/
    │            │            │
    └───────┬────┴────────────┘
            ▼
   User & Application Models              ← backend/models/
            │
            ▼
    SQLite (instance/job_tracker.db)      ← database/
```

## Layer Responsibilities

1. **Routes (`backend/routes/`)**
   - `auth_routes.py`: Public landing page, login/register/logout, profile & settings, `/api/auth/*`.
   - `application_routes.py`: CRUD HTML pages, quick status endpoint, `/api/applications/*`.
   - `dashboard_routes.py`: Dashboard & analytics pages, `/api/dashboard/*`.

2. **Services (`backend/services/`)**
   - `auth_service.py`: Password hashing, verification, session lifecycle, CSRF tokens, `@login_required` & `@api_login_required` decorators, profile/password updates.
   - `application_service.py`: Filter normalization, ownership checks, application CRUD coordination.
   - `dashboard_service.py`: KPI calculations, honest month-over-month deltas, pipeline stage metrics (excluding Rejected/Withdrawn), 6-month activity aggregation, and real DB-derived reminders.

3. **Models (`backend/models/`)**
   - `user.py`: `User` dataclass and parameterized SQL queries.
   - `application.py`: `Application` dataclass and parameterized SQL queries for filtering, sorting, counting, and monthly grouping.

4. **Utilities (`backend/utils/validators.py`)**
   - Shared enums (`VALID_STATUSES`, `VALID_JOB_TYPES`, `PIPELINE_STATUSES`).
   - Strict server-side validation, email format validation, safe URL (`http/https`) validation, safe relative redirect validation, and display date formatting.

5. **Frontend (`frontend/`)**
   - `templates/`: Semantic Jinja2 templates inheriting from `base.html`.
   - `static/css/`: Modular CSS split into `style.css`, `dashboard.css`, `applications.css`, `forms.css`, and `responsive.css`.
   - `static/js/`: Lightweight vanilla JS modules (`main.js`, `dashboard.js`, `applications.js`) with Chart.js for data visualization.

## Security Design

- Passwords hashed with `pbkdf2:sha256` and 16-byte random salts via Werkzeug.
- Constant-time CSRF verification (`hmac.compare_digest`) on all mutating form and API requests.
- `HttpOnly` and `SameSite=Lax` session cookies (`Secure=True` in production).
- 100% parameterized SQLite queries (`?` placeholders) preventing SQL injection.
- Every query touching application data includes `WHERE user_id = ?` so users can never view, modify, or delete another user's records.
- Jinja2 auto-escaping enabled by default; posting URLs restricted to `http://` and `https://`.
