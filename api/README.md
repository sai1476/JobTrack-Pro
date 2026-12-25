# REST API & Postman Guide

This directory contains the API overview and an importable Postman collection for testing every backend endpoint in **JobTrack Pro**.

## Base URL

```
http://127.0.0.1:5000
```

## Authentication & CSRF Protection

The API uses secure HTTP-only Flask session cookies paired with CSRF token validation:

1. Call `POST /api/auth/register` or `POST /api/auth/login` with JSON credentials.
2. The response sets your session cookie AND returns a `csrf_token` field (also in the `X-CSRF-Token` response header).
3. Include the header `X-CSRF-Token: <csrf_token>` on all subsequent mutating requests (`POST`, `PUT`, `DELETE`).
4. Postman automatically saves `csrf_token` and `application_id` using the built-in test scripts in `postman_collection.json`.

## Endpoints Summary

### Authentication
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/api/auth/csrf` | Public | Fetch session CSRF token |
| `POST` | `/api/auth/register` | Public | Register a new user and start session |
| `POST` | `/api/auth/login` | Public | Authenticate user and start session |
| `POST` | `/api/auth/logout` | Session + CSRF | Terminate the current session |
| `GET` | `/api/auth/me` | Session | Get current authenticated user profile |

### Applications
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/api/applications` | Session | List/search/filter/sort user applications |
| `POST` | `/api/applications` | Session + CSRF | Create a new job application |
| `GET` | `/api/applications/<id>` | Session | Retrieve a single user-owned application |
| `PUT` | `/api/applications/<id>` | Session + CSRF | Update fields (or status) of an application |
| `DELETE` | `/api/applications/<id>` | Session + CSRF | Delete a user-owned application |

Query parameters supported on `GET /api/applications`:
- `q` — search by company name or job title
- `status` — `Applied`, `Assessment`, `Interview`, `Offer`, `Rejected`, `Withdrawn`
- `job_type` — `Full-time`, `Part-time`, `Internship`, `Contract`, `Remote`, `Hybrid`
- `sort` — `date_desc`, `date_asc`, `company_asc`, `company_desc`, `status`

### Dashboard & Analytics
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/api/dashboard/stats` | Session | Real KPI counts, status distribution, pipeline, rates |
| `GET` | `/api/dashboard/activity` | Session | Monthly application counts (default `?months=6`) |
| `GET` | `/api/dashboard/recent-applications` | Session | Latest applications (default `?limit=5`) |

## Importing into Postman

1. Open Postman → **Import**.
2. Select `api/postman_collection.json`.
3. Ensure the Flask server is running (`python backend/app.py`).
4. Run **Auth → Register** (or **Login**) first. Postman will store the cookie and `csrf_token` automatically.
5. Run **Applications → Create Application** to populate `{{application_id}}`, then test Get, Update, Dashboard endpoints, and Delete.
