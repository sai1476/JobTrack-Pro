# API Documentation

All REST API endpoints return JSON with a consistent top-level `success` boolean field and standard HTTP status codes (`200`, `201`, `400`, `401`, `403`, `404`, `409`, `500`).

## Authentication

Session cookies authenticate protected endpoints. Mutating endpoints require the `X-CSRF-Token` header returned by `/api/auth/register`, `/api/auth/login`, or `/api/auth/csrf`.

### `POST /api/auth/register`
Creates a new account and starts an authenticated session.

Request body:
```json
{
  "name": "Alex Rivera",
  "email": "alex@example.com",
  "password": "Password123",
  "confirm_password": "Password123"
}
```
Response (`201 Created`):
```json
{
  "success": true,
  "message": "Account created successfully.",
  "user": {
    "id": 1,
    "name": "Alex Rivera",
    "email": "alex@example.com",
    "initials": "AR",
    "created_at": "2026-12-25T10:00:00Z"
  },
  "csrf_token": "<token>"
}
```
Errors: `400` validation error, `409` duplicate email.

### `POST /api/auth/login`
Authenticates an existing user. Returns `200 OK` with `user` and `csrf_token`, or `401 Unauthorized` on invalid credentials.

### `POST /api/auth/logout`
Clears the authenticated session (`200 OK`). Requires session + `X-CSRF-Token`.

### `GET /api/auth/me`
Returns the current authenticated user object (`200 OK`) or `401`.

---

## Applications

### `GET /api/applications`
Returns all applications owned by the authenticated user. Supports query params:
- `q` (search company name or job title)
- `status` (`Applied` | `Assessment` | `Interview` | `Offer` | `Rejected` | `Withdrawn`)
- `job_type` (`Full-time` | `Part-time` | `Internship` | `Contract` | `Remote` | `Hybrid`)
- `sort` (`date_desc` | `date_asc` | `company_asc` | `company_desc` | `status`)

Response (`200 OK`):
```json
{
  "success": true,
  "count": 1,
  "applications": [
    {
      "id": 1,
      "user_id": 1,
      "company_name": "Stripe",
      "job_title": "Software Engineer",
      "location": "San Francisco, CA",
      "job_type": "Full-time",
      "application_date": "2026-12-20",
      "status": "Applied",
      "description": "...",
      "job_url": "https://stripe.com/jobs",
      "notes": "...",
      "company_initials": "ST",
      "created_at": "2026-12-20T12:00:00Z",
      "updated_at": "2026-12-20T12:00:00Z"
    }
  ]
}
```

### `POST /api/applications`
Creates a new application (`201 Created`). Requires `company_name` and `job_title`. Defaults `application_date` to today, `job_type` to `Full-time`, and `status` to `Applied`.

### `GET /api/applications/<id>`
Returns a single application owned by the user (`200 OK`) or `404 Not Found` if missing or owned by another user.

### `PUT /api/applications/<id>`
Updates one or more fields (partial updates supported, e.g. `{"status": "Interview"}`) on a user-owned application (`200 OK`).

### `DELETE /api/applications/<id>`
Permanently deletes a user-owned application (`200 OK`) or returns `404 Not Found`.

---

## Dashboard & Analytics

### `GET /api/dashboard/stats`
Returns real-time KPI statistics, status distribution, active pipeline stages (excluding `Rejected` and `Withdrawn`), response/offer rates, and month-over-month delta.

### `GET /api/dashboard/activity?months=6`
Returns trailing calendar month labels, ISO keys (`YYYY-MM`), counts, and `total_in_period`. Supports `months` between `1` and `24`.

### `GET /api/dashboard/recent-applications?limit=5`
Returns the latest `limit` applications sorted by `application_date DESC, created_at DESC`.
