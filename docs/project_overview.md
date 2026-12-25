# Project Overview

## Problem Statement

Job seekers often track dozens of applications across disconnected spreadsheets, emails, and bookmarks. That makes it hard to remember follow-ups, see which stage applications are stuck in, or measure real job search momentum.

## Solution

**JobTrack Pro** is a full-stack **Job Application Management System** built with Python, Flask, SQLite, HTML5, CSS3, JavaScript, and Jinja2. It provides a private, SaaS-style workspace where each user can securely log, search, filter, update, and analyze their job applications.

## Target Audience

- Students and new graduates applying to internships and entry-level roles.
- Software engineers managing active technical interview pipelines.
- Portfolio reviewers evaluating clean full-stack architecture and testing discipline.

## Key Features

- **Secure Authentication**: Registration, login, logout, PBKDF2-SHA256 salted password hashing, session cookies, CSRF protection, and profile/password settings.
- **Full Application CRUD**: Create, view, edit, delete, and quick-update status across six clear stages (`Applied`, `Assessment`, `Interview`, `Offer`, `Rejected`, `Withdrawn`).
- **Search, Filtering & Sorting**: Search by company or job title, filter by status or job type, sort by date/company/status, and clear filters in one click.
- **SaaS Analytics Dashboard**:
  - 6 KPI summary cards with real counts and month-over-month deltas.
  - Visual active progression pipeline (`Applied → Assessment → Interview → Offer`), excluding rejected and withdrawn roles.
  - Status Distribution doughnut chart (Chart.js).
  - 6-month Application Activity chart (Bar/Line toggle, Chart.js).
  - Latest 5 applications table with View, Edit, Delete actions.
  - Quick Actions panel including an instant status-update modal.
  - Real database-driven activity notifications (offers, interviews, assessments, 14-day follow-ups).
  - Welcoming empty state for brand-new accounts (zero fake data).
- **REST API & Automated Tests**: Modular JSON endpoints, Postman v2.1 collection, and Pytest coverage for auth, applications, and dashboard analytics.
