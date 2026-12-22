# Bank Management System

A full-stack Bank Management System built with Python, FastAPI, React, TypeScript, and PostgreSQL.

This is a practical software engineering learning project. It follows professional development practices: modular architecture, database management, API development, testing, version control, and deployment.

**Project Status:** Under Development

> **Disclaimer:** This is an educational project, not a production-ready banking platform. It must never be used to hold or process real customer funds.

---

## Table of Contents

1. [Overview](#1-overview)
2. [Technology Stack](#2-technology-stack)
3. [Architecture](#3-architecture)
4. [Project Structure](#4-project-structure)
5. [Planned Features](#5-planned-features)
6. [User Roles](#6-user-roles)
7. [Getting Started](#7-getting-started)
8. [Development Environment](#8-development-environment)
9. [Development Workflow](#9-development-workflow)
10. [Git and GitHub Workflow](#10-git-and-github-workflow)
11. [Security Considerations](#11-security-considerations)
12. [Project Goals](#12-project-goals)
13. [Project Status](#13-project-status)

---

## 1. Overview

The Bank Management System provides a centralized application for managing banking operations: customers, accounts, staff, and financial transactions.

It has three parts:

- A web-based frontend built with React and TypeScript
- A backend REST API built with FastAPI
- A relational database built with PostgreSQL

### Main Objectives

- Develop a modular full-stack application
- Implement secure authentication and authorization
- Manage customers and bank accounts
- Handle deposits, withdrawals, and fund transfers
- Maintain accurate financial records using a double-entry ledger
- Apply proper database relationships and constraints
- Develop and test RESTful APIs
- Use containers for consistent development and deployment
- Use Git and GitHub for version control

---

## 2. Technology Stack

### Backend
- Python 3.12 or newer: main programming language
- FastAPI: backend framework and REST API
- SQLAlchemy: database ORM
- Alembic: database migrations
- Pydantic: data validation and settings
- Uvicorn: ASGI server
- uv: Python project and dependency management
- JWT and Argon2: authentication and password hashing

### Frontend
- TypeScript: typed JavaScript
- Node.js (LTS) and npm: runtime and package management
- React: user interface
- Vite: development server and build tool
- Tailwind CSS: styling
- Axios: HTTP communication with the backend
- TanStack Query: server state management
- React Router: page routing

### Database
- PostgreSQL: main relational database
- Redis: rate limiting and background jobs
- DBeaver Community Edition: graphical database client

### Containerization and Deployment
- Docker and Docker Compose: containers for development and deployment
- Nginx: reverse proxy and web server (planned)
- GitHub Actions: CI/CD automation (planned)

### Testing and Code Quality
- Bruno: primary tool for testing REST APIs
- Swagger UI: FastAPI's built-in API documentation
- Pytest: backend testing (planned)
- Ruff: Python linting and formatting
- mypy: Python type checking
- ESLint and Prettier: JavaScript and TypeScript quality

### Version Control
- Git: local version control
- GitHub: remote repository hosting
- SSH: secure authentication with GitHub

---

## 3. Architecture

The project is a **modular monolith** in a single repository. Each business domain has its own folder, and the frontend talks to the backend through a REST API.

```text
                 USER
                   |
             WEB BROWSER
                   |
        REACT + TYPESCRIPT FRONTEND
                   |
               REST API
                   |
             FASTAPI BACKEND
                   |
        Router -> Service -> Repository
                   |
              POSTGRESQL
```

### Flow inside every module

- **Router:** handles HTTP requests and responses
- **Service:** contains the business rules
- **Repository:** contains the database queries
- **Models:** define the database tables
- **Schemas:** define the data going in and out of the API

### Design Rules

1. Routers never touch the database. They call services.
2. Modules talk to each other only through services.
3. Money is always `Decimal` / `Numeric(18,2)`, never `float`.
4. Every transfer runs in one database transaction, with row locking and an idempotency key.
5. Financial records are never hard-deleted. Use a status or soft-delete flag.

---

## 4. Project Structure

This is the planned structure. Folders and files are created progressively during development.

```text
Bank-Management-System/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/                 # config, database, security, middleware
│   │   ├── modules/              # one folder per business domain
│   │   │   ├── auth/
│   │   │   ├── users/
│   │   │   ├── customers/
│   │   │   ├── accounts/
│   │   │   ├── ledger/
│   │   │   ├── transactions/     # deposit, withdraw, transfer
│   │   │   ├── loans/
│   │   │   ├── cards/
│   │   │   ├── branches/
│   │   │   ├── notifications/
│   │   │   ├── audit/
│   │   │   └── reports/
│   │   ├── api/                  # v1.py combines all routers
│   │   ├── integrations/         # email, SMS
│   │   ├── tasks/                # background jobs
│   │   └── utils/
│   ├── migrations/               # Alembic
│   ├── tests/
│   ├── scripts/
│   ├── pyproject.toml
│   └── Dockerfile
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   ├── features/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── lib/
│   │   ├── types/
│   │   └── styles/
│   ├── public/
│   ├── package.json
│   └── Dockerfile
│
├── infrastructure/               # nginx, database init, backup scripts
├── docs/                         # architecture notes and diagrams
├── .github/workflows/            # CI/CD pipelines
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

---

## 5. Planned Features

### Authentication and Authorization
- User login and logout
- Password hashing
- JWT access and refresh tokens
- Role-based access control
- Staff accounts created by an admin (no public staff registration)

### Customer Management
- Register customers
- View and update customer details
- Search customers
- Manage customer status and KYC status

### Bank Account Management
- Open bank accounts
- View account details and balances
- Freeze and close accounts
- Support different account types

### Ledger
- Double-entry bookkeeping: every movement has a debit and a credit
- Balances that can be verified from ledger entries

### Transaction Management
- Deposits and withdrawals
- Internal fund transfers
- Idempotency keys so a retried request is never processed twice
- Transaction history and status tracking
- Transaction validation

### Users, Employees, and Branches
- Staff users with roles
- Branch registration and information
- Assigning staff to branches

### Loan Management
- Loan applications
- Approval workflow
- Repayment records
- Loan status tracking

### Cards
- Debit and credit card records
- Card status management

### Reports and Auditing
- Account statements
- Transaction, customer, and administrative reports
- Audit log: who did what, and when

### Notifications
- Email and SMS alerts
- Background jobs for statements and interest calculation

---

## 6. User Roles

- **Customer:** views own accounts and makes transfers
- **Teller:** handles deposits and withdrawals for customers
- **Manager:** approves accounts and loans, views branch reports
- **Admin:** manages staff, roles, and system settings

---

## 7. Getting Started

### Prerequisites

- Git
- Python 3.12 or newer, and [uv](https://docs.astral.sh/uv/)
- Node.js (LTS) and npm
- Docker and Docker Compose

### Step 1: Clone and configure

```bash
git clone git@github.com:Saltlynx/Bank-Management-System.git
cd Bank-Management-System
cp .env.example .env
```

Edit `.env` with your own values. Never commit this file.

### Step 2: Start the database

```bash
docker compose up -d db redis
```

**Port note:** if PostgreSQL is also installed on your computer as a system service, it already uses port 5432 and will conflict with the Docker database. Choose one of these:

- Map the Docker database to another port in `docker-compose.yml` (for example `"5433:5432"`) and use port 5433 in `DATABASE_URL` and DBeaver. This is the recommended option.
- Or stop the local service: `sudo systemctl disable --now postgresql`

### Step 3: Run the backend

```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload
```

- API: http://localhost:8000
- Interactive docs: http://localhost:8000/docs
- Health check: http://localhost:8000/health

### Step 4: Run the frontend

```bash
cd frontend
npm install
npm run dev
```

### Run the tests

```bash
cd backend
uv run pytest
```

---

## 8. Development Environment

The project is developed on Ubuntu Linux with Visual Studio Code.

### Tools

- Git and GitHub (SSH authentication)
- Python and uv
- Node.js (installed with NVM) and npm
- Docker Engine and Docker Compose
- PostgreSQL
- DBeaver Community Edition
- Bruno

### Visual Studio Code Extensions

- Python, Pylance, and Python Debugger
- Ruff
- Prettier and ESLint
- Docker
- PostgreSQL

### Useful Verification Commands

```bash
git --version
python3 --version
uv --version
node --version
npm --version
docker --version
docker compose version
ssh -T git@github.com
```

### Notes

- Check which tool versions you have with the commands above. Exact versions are defined in `pyproject.toml`, `package.json`, and the lock files, not in this README.
- If a Python dependency fails to install on a very new Python release, pin an older one with `uv python pin 3.13`.
- Bruno is the primary API testing tool for this project.

---

## 9. Development Workflow

1. Design the database and application architecture
2. Set up the project, Docker, and the database connection
3. Build users and authentication
4. Build customers and accounts
5. Build the ledger and transactions
6. Test every endpoint with Bruno
7. Build the React frontend and connect it to the backend
8. Add automated tests
9. Add audit logs, reports, and middleware
10. Build loans, cards, and branches
11. Containerize everything and set up CI/CD
12. Deploy

---

## 10. Git and GitHub Workflow

Git tracks changes locally, and GitHub stores the remote repository.

- Check changes: `git status`
- Stage changes: `git add .`
- Commit changes: `git commit -m "Describe your changes"`
- Upload changes: `git push`
- Download changes: `git pull`

Commit message style:

- `feat:` for a new feature
- `fix:` for a bug fix
- `docs:` for documentation changes
- `chore:` for setup and maintenance
- `test:` for tests

---

## 11. Security Considerations

Because this project models banking operations, security and data integrity are top priorities.

Planned security practices:

- Argon2 password hashing
- Role-based access control
- Input validation on every endpoint
- Secure API authentication with short-lived tokens
- Secrets kept in `.env`, never committed
- Database access control
- Database transactions and row locking for money movement
- Idempotency keys on transfers
- Audit logging of sensitive actions
- Rate limiting on login and transfers
- Safe error messages that never leak internals
- Regular database backups

---

## 12. Project Goals

- Backend engineering
- Frontend engineering
- Relational database design
- REST API development
- Authentication and authorization
- Handling financial data safely
- Software testing
- Version control
- Containerization
- Application deployment

---

## 13. Project Status

### Completed
- Ubuntu development environment
- VS Code setup
- Git configuration
- GitHub SSH authentication
- Python and uv setup
- Node.js and npm setup
- PostgreSQL and DBeaver installation
- Docker installation and verification
- Bruno installation

### In Progress
- Project structure and repository setup

### Not Started
- Database schema design
- Backend development
- API development
- Frontend development
- Testing
- Deployment

---

**Repository:** Bank-Management-System
**GitHub Owner:** Saltlynx
**Development Environment:** Ubuntu Linux
**Project Status:** Under Development
