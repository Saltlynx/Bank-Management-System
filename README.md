# Bank Management System

[![Backend CI](https://github.com/Saltlynx/Bank-Management-System/actions/workflows/backend-ci.yml/badge.svg)](https://github.com/Saltlynx/Bank-Management-System/actions/workflows/backend-ci.yml)

A full-stack Bank Management System built with Python, FastAPI, PostgreSQL, React, and TypeScript.

This is a practical software engineering learning project. It follows professional practices: a modular architecture, a double-entry ledger, database migrations, automated tests, CI, and containers.

**Project Status:** Backend core complete. Frontend in progress.

> **Disclaimer:** This is an educational project, not a production banking platform. It must never be used to hold or process real customer funds.

---

## Table of Contents

1. [Features](#1-features)
2. [Technology Stack](#2-technology-stack)
3. [Architecture](#3-architecture)
4. [Project Structure](#4-project-structure)
5. [User Roles](#5-user-roles)
6. [API Overview](#6-api-overview)
7. [Getting Started](#7-getting-started)
8. [Make Commands](#8-make-commands)
9. [Running with Docker](#9-running-with-docker)
10. [Testing and Code Quality](#10-testing-and-code-quality)
11. [Security](#11-security)
12. [Documentation](#12-documentation)
13. [Roadmap](#13-roadmap)
14. [License](#14-license)

---

## 1. Features

### Implemented (backend)
- Login with JWT access and refresh tokens
- Role-based access control (customer, teller, manager, admin)
- User management by admins, with deactivation instead of deletion
- Customer profiles with KYC status, verified by managers
- Bank accounts with unique 12-digit numbers and a check digit
- Freeze, unfreeze, and close accounts, with a zero-balance rule for closing
- Double-entry ledger: every movement is a balanced debit and credit journal
- Deposits, withdrawals, and transfers in a single database transaction
- Idempotency keys, so a retried request never moves money twice
- Account statements with opening balance, totals, and closing balance
- Audit log of logins, money movements, KYC, account status, and user changes
- Append-only ledger and audit tables, enforced by database triggers
- Request IDs, request logging, and login rate limiting

### Planned
- React frontend (login, dashboard, customers, accounts, transfers)
- Loans, cards, branches, and notifications
- Redis-backed rate limiting and background jobs
- Nginx, HTTPS, and a production deployment

---

## 2. Technology Stack

### Backend
- Python 3.13 and FastAPI
- SQLAlchemy 2 and Alembic (migrations)
- Pydantic and pydantic-settings
- PyJWT and Argon2 (authentication)
- uv (dependency management)

### Frontend (planned)
- React, TypeScript, and Vite
- Tailwind CSS
- TanStack Query, React Router, and Axios

### Database
- PostgreSQL 18
- DBeaver (database client)

### DevOps and Quality
- Docker and Docker Compose
- GitHub Actions (CI)
- Ruff (lint and format) and pytest
- pre-commit (blocks `.env` files and style errors)
- Bruno (API testing)

---

## 3. Architecture

The backend is a **modular monolith**: one application, with one folder per business domain.

```text
Browser (React)  ->  FastAPI  ->  PostgreSQL

Inside every module:
router  ->  service  ->  repository  ->  models
(HTTP)      (rules)      (queries)       (tables)
```

### Design rules
1. Routers never touch the database. They call services.
2. Modules talk to each other only through services.
3. Money is always `Decimal` in code and `Numeric(18,2)` in the database, never `float`.
4. Every money movement runs in one database transaction, with row locks taken in a fixed order.
5. Financial records are never edited or deleted. A correction is a new, opposite entry.
6. The database enforces its own rules with `CHECK` constraints and triggers.

### How a transfer works
1. The router checks the user and requires an `Idempotency-Key` header.
2. A repeated key returns the first result and moves no money.
3. Both accounts are locked, then a balanced ledger journal is posted.
4. The transaction row, the idempotency key, and the audit row are added.
5. One commit saves everything. Any error rolls everything back.

---

## 4. Project Structure

```text
bank-management-system/
├── server/                    # FastAPI backend
│   ├── app/
│   │   ├── main.py
│   │   ├── core/              # config, database, security, permissions, middleware
│   │   ├── modules/           # one folder per business domain
│   │   │   ├── auth/
│   │   │   ├── users/
│   │   │   ├── customers/
│   │   │   ├── accounts/
│   │   │   ├── ledger/
│   │   │   ├── transactions/  # deposit, withdraw, transfer, idempotency
│   │   │   ├── audit/
│   │   │   └── reports/
│   │   ├── api/v1.py          # the only place routers are combined
│   │   └── utils/             # money, account numbers, pagination
│   ├── migrations/            # Alembic
│   ├── scripts/               # create_admin.py, seed_data.py
│   ├── tests/
│   ├── Dockerfile
│   └── pyproject.toml
├── client/                    # React frontend (in progress)
├── docs/                      # architecture, database, roles, security
├── .github/workflows/         # CI
├── docker-compose.yml
├── Makefile
├── .pre-commit-config.yaml
└── README.md
```

---

## 5. User Roles

- **Customer:** sees only their own profile, accounts, statements, and transactions. Can transfer from their own accounts.
- **Teller:** registers customers, opens accounts, makes deposits and withdrawals, and views any account.
- **Manager:** everything a teller can do, plus verifying KYC and freezing or closing accounts.
- **Admin:** everything a manager can do, plus managing users and reading the audit log.

Someone else's data returns `404`, so its existence is never revealed.

---

## 6. API Overview

All routes start with `/api/v1`. Full interactive docs are at `/docs` when the server runs.

- **Auth:** `POST /auth/login`, `POST /auth/refresh`, `GET /auth/me`
- **Users (admin):** `POST /users`, `GET /users`, `GET /users/{id}`, `PATCH /users/{id}`
- **Customers:** `POST /customers`, `GET /customers`, `GET /customers/me`, `GET /customers/{id}`, `PATCH /customers/{id}`, `PATCH /customers/{id}/kyc`
- **Accounts:** `POST /accounts`, `GET /accounts`, `GET /accounts/me`, `GET /accounts/{id}`, `PATCH /accounts/{id}/status`
- **Transactions:** `POST /transactions/deposit`, `/withdraw`, `/transfer` (each needs an `Idempotency-Key` header), `GET /transactions/{id}`, `GET /transactions/accounts/{id}`
- **Ledger:** `GET /ledger/accounts/{id}/entries`
- **Reports:** `GET /reports/accounts/{id}/statement?date_from=...&date_to=...`
- **Audit (admin):** `GET /audit/logs`
- **Health:** `GET /health`, `GET /health/db`

---

## 7. Getting Started

### Prerequisites
- Git
- Python 3.12 or newer, and [uv](https://docs.astral.sh/uv/)
- Docker and Docker Compose
- Node.js (LTS), only for the frontend

### Step 1: Clone

```bash
git clone git@github.com:Saltlynx/Bank-Management-System.git
cd Bank-Management-System
```

### Step 2: Configure

There are two `.env` files. Neither is committed.

**Root `.env`** (used by Docker Compose):

```bash
cp .env.example .env
```

Set a password (letters and numbers only) and a secret key:

```env
POSTGRES_USER=bank
POSTGRES_PASSWORD=your-password
POSTGRES_DB=bank_db
POSTGRES_PORT=5433
SECRET_KEY=your-long-random-key
```

Generate a key with:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
```

**`server/.env`** (used when running the API on your computer):

```env
APP_NAME=Bank Management System API
DEBUG=false
DATABASE_URL=postgresql+psycopg://bank:your-password@localhost:5433/bank_db
SECRET_KEY=another-long-random-key
```

The database is exposed on port **5433**, so it does not clash with a PostgreSQL service installed on your computer.

### Step 3: Start the database and migrate

```bash
make up
make migrate
```

### Step 4: Create the first admin

```bash
cd server
uv sync
uv run python -m scripts.create_admin
```

### Step 5: Run the API

```bash
make run
```

- API: http://localhost:8000
- Interactive docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

### Optional: demo data

```bash
make seed
```

This creates a demo teller, a manager, two customers with accounts, and a few transactions. Every demo user has the password `Demo12345!`. Use it for development only.

---

## 8. Make Commands

- `make up`: start PostgreSQL
- `make down`: stop PostgreSQL (data is kept)
- `make run`: start the API with auto-reload
- `make migrate`: apply database migrations
- `make revision m="message"`: create a new migration
- `make test`: run the tests
- `make lint`: check code style
- `make format`: fix code style
- `make seed`: create demo data
- `make stack`: build and run the database, migrations, and API in containers
- `make stack-down`: stop everything
- `make stack-logs`: follow the API logs
- `make help`: list all commands

---

## 9. Running with Docker

```bash
make stack
curl http://localhost:8000/health/db
```

This starts PostgreSQL, runs the migrations once, and then starts the API. The API image is built in two stages and runs as a non-root user. It contains no `.env` file, because settings come from environment variables.

Stop it with `make stack-down`. Your data is kept in a Docker volume.

---

## 10. Testing and Code Quality

```bash
make test
make lint
```

- Tests run against a separate `bank_test` database, built by the Alembic migrations, so they also prove the migrations work. Your development data is never touched.
- Each test runs inside a transaction that is rolled back.
- If `bank_test` cannot be created automatically, create it once:
  `docker compose exec db psql -U bank -d postgres -c "CREATE DATABASE bank_test;"`
- **pre-commit** runs Ruff before every commit and blocks any `.env` file. Install it once with `uv run --project server pre-commit install`.
- **GitHub Actions** runs Ruff, applies the migrations to an empty database, checks that the models and migrations agree, runs the tests, and builds the Docker image on every push.

---

## 11. Security

- Argon2 password hashing
- Short-lived access tokens, and separate refresh tokens that cannot be used as access tokens
- The user's role is read from the database on every request, so a deactivated or demoted user loses access immediately
- The same error message for every login failure, so attackers learn nothing
- Login rate limiting
- Idempotency keys on every money-moving request
- Row locks in a fixed order, so concurrent transfers cannot overspend or deadlock
- `CHECK` constraints for non-negative balances and positive amounts
- Append-only ledger and audit log, enforced by database triggers
- Unexpected errors return a generic message, and details go only to the logs
- Secrets stay in `.env`, which Git ignores and pre-commit blocks

See [`docs/security.md`](docs/security.md) for the known limits.

---

## 12. Documentation

- [`docs/architecture.md`](docs/architecture.md)
- [`docs/database-design.md`](docs/database-design.md)
- [`docs/user-roles.md`](docs/user-roles.md)
- [`docs/security.md`](docs/security.md)

---

## 13. Roadmap

- [x] Repository, tooling, and Docker database
- [x] Configuration, database connection, and migrations
- [x] Authentication and role-based access
- [x] Users, customers, and accounts
- [x] Double-entry ledger and transactions with idempotency
- [x] Audit log and append-only tables
- [x] Account statements
- [x] Isolated test database, Makefile, and pre-commit
- [x] Docker image and container stack
- [x] CI with GitHub Actions
- [ ] React frontend
- [ ] Loans, cards, branches, and notifications
- [ ] Redis, Nginx, HTTPS, and deployment

---

## 14. License

MIT. See the [LICENSE](LICENSE) file.
