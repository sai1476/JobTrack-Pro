# JobTrack Pro — Job Application Management System

A full-stack **Job Application Management System** built with **Python, Flask, SQLite, HTML5, CSS3, JavaScript, and Jinja2**. Designed as a portfolio-ready SaaS productivity application with a polished analytics dashboard, modular backend architecture, CSRF & session security, documented REST APIs, and automated Pytest coverage.

---

## Features

- **Authentication & Account Security**
  - User registration, login, and logout with salted PBKDF2-SHA256 password hashing.
  - Session-based authentication with `HttpOnly` & `SameSite=Lax` cookies.
  - CSRF protection enforced on all mutating HTML forms and JSON API endpoints.
  - Profile management (update name/email) and password change settings.
  - Strict per-user data isolation across every query and route.

- **Job Application Management**
  - Full CRUD: add, view details, edit, delete, and quick-update application status.
  - Fields: company name, job title, location, job type, application date, status, description, posting URL (`http/https` validated), and personal notes.
  - Six statuses with distinct badges: `Applied`, `Assessment`, `Interview`, `Offer`, `Rejected`, `Withdrawn`.
  - Search by company or job title, filter by status or job type, sort by date/company/status, and clear all filters.

- **SaaS Analytics Dashboard**
  - Collapsible desktop sidebar & responsive mobile drawer, topbar search shortcut (`Ctrl+K` / `/`), and real DB-driven notifications (offers, interviews, assessments, 14-day follow-ups).
  - 6 KPI summary cards: Total Applications, Applied, Assessments, Interviews, Offers, Rejected (with real percentage shares & month-over-month deltas).
  - Active Application Progress Pipeline (`Applied → Assessment → Interview → Offer`) excluding rejected and withdrawn roles.
  - Interactive Chart.js Status Distribution doughnut chart & 6-month Application Activity chart (Bar/Line toggle).
  - Latest 5 Recent Applications table with View, Edit, and Delete actions.
  - Quick Actions panel including an instant Status Update modal.
  - Clean empty state with zero counts and no fake charts or sample rows for new accounts.

- **REST API & Testing**
  - JSON REST API endpoints under `/api/auth/*`, `/api/applications/*`, and `/api/dashboard/*`.
  - Importable Postman v2.1 collection (`api/postman_collection.json`).
  - Automated Pytest suite covering authentication, CSRF, CRUD, filtering, unauthorized access, and dashboard analytics.

---

## Technology Stack

| Layer | Technologies |
|-------|-------------|
| Frontend | HTML5, CSS3, JavaScript (ES6+), Jinja2, Chart.js, Bootstrap Icons |
| Backend | Python 3.11+, Flask 3.0, Werkzeug |
| Database | SQLite 3 (parameterized queries, foreign keys, check constraints) |
| Testing | Pytest, Flask Test Client, Postman v2.1 |
| Version Control | Git & GitHub |

---

## Project Structure

```text
Job Management System/
├── frontend/
│   ├── templates/
│   │   ├── base.html
│   │   ├── index.html
│   │   ├── login.html
│   │   ├── register.html
│   │   ├── dashboard.html
│   │   ├── applications.html
│   │   ├── add_application.html
│   │   ├── edit_application.html
│   │   ├── application_details.html
│   │   └── profile.html
│   └── static/
│       ├── css/
│       │   ├── style.css
│       │   ├── dashboard.css
│       │   ├── applications.css
│       │   ├── forms.css
│       │   └── responsive.css
│       ├── js/
│       │   ├── main.js
│       │   ├── dashboard.js
│       │   └── applications.js
│       └── images/
│           ├── logo.svg
│           └── empty-state.svg
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── routes/
│   │   ├── auth_routes.py
│   │   ├── application_routes.py
│   │   └── dashboard_routes.py
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── application_service.py
│   │   └── dashboard_service.py
│   ├── models/
│   │   ├── user.py
│   │   └── application.py
│   └── utils/
│       └── validators.py
├── api/
│   ├── README.md
│   └── postman_collection.json
├── database/
│   ├── schema.sql
│   ├── init_db.py
│   └── README.md
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_applications.py
│   └── test_dashboard.py
├── docs/
│   ├── project_overview.md
│   ├── architecture.md
│   ├── database_design.md
│   └── api_documentation.md
├── instance/
│   └── .gitkeep
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Installation & Setup

1. **Clone or open the project directory**
   ```bash
   cd "Job Management System"
   ```

2. **Create and activate a virtual environment (recommended)**
   ```bash
   python -m venv venv
   # Windows PowerShell
   venv\Scripts\Activate.ps1
   # macOS / Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   Copy `.env.example` to `.env` and set a strong random `SECRET_KEY`:
   ```bash
   # Windows PowerShell
   Copy-Item .env.example .env
   ```

5. **Initialize the SQLite database**
   ```bash
   python database/init_db.py
   ```
   This creates a clean database at `instance/job_tracker.db` using `database/schema.sql`.

---

## Running the Application

Start the Flask development server:

```bash
python backend/app.py
```

Open your browser at: **http://127.0.0.1:5000**

---

## Running Automated Tests

Execute the Pytest suite:

```bash
pytest -v
```

Every test runs against an isolated temporary SQLite database with CSRF protection enabled.

---

## Documentation

- [Project Overview](docs/project_overview.md)
- [System Architecture](docs/architecture.md)
- [Database Design](docs/database_design.md)
- [API Documentation](docs/api_documentation.md)
- [API & Postman Guide](api/README.md)
- [Database Guide](database/README.md)
