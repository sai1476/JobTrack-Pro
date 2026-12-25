-- Job Application Management System - SQLite Schema
-- Enables foreign key integrity for every connection via PRAGMA foreign_keys = ON

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL CHECK (length(trim(name)) >= 2),
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    company_name TEXT NOT NULL CHECK (length(trim(company_name)) > 0),
    job_title TEXT NOT NULL CHECK (length(trim(job_title)) > 0),
    location TEXT NOT NULL DEFAULT '',
    job_type TEXT NOT NULL DEFAULT 'Full-time' CHECK (
        job_type IN ('Full-time', 'Part-time', 'Internship', 'Contract', 'Remote', 'Hybrid')
    ),
    application_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Applied' CHECK (
        status IN ('Applied', 'Assessment', 'Interview', 'Offer', 'Rejected', 'Withdrawn')
    ),
    description TEXT NOT NULL DEFAULT '',
    job_url TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

-- Indexes for fast filtering, sorting, and dashboard aggregations
CREATE INDEX IF NOT EXISTS idx_applications_user_id ON applications (user_id);
CREATE INDEX IF NOT EXISTS idx_applications_user_status ON applications (user_id, status);
CREATE INDEX IF NOT EXISTS idx_applications_user_date ON applications (user_id, application_date DESC);
CREATE INDEX IF NOT EXISTS idx_applications_user_job_type ON applications (user_id, job_type);
