# Architecture

The backend is a **modular monolith**: one deployable application, with one
folder per business domain under `server/app/modules/`.

## Layers inside every module

```
router.py  ->  service.py  ->  repository.py  ->  models.py
(HTTP)         (rules)         (queries)          (tables)
```

- `schemas.py` defines what goes in and out of the API.
- Routers never touch the database. They call services.
- Services hold the business rules and decide when to commit.
- Repositories hold queries only. They never commit.

## Rules

1. Modules talk to each other only through services, never through another
   module's tables or repository.
2. Money is always `Decimal` in the code and `Numeric(18,2)` in the database.
3. Every money movement runs in one database transaction, with row locks.
4. Financial records are never hard-deleted. Corrections are new, opposite entries.

## Modules

- **auth:** login, token refresh, `/auth/me`
- **users:** staff, admins and customer logins
- **customers:** profiles and KYC status
- **accounts:** accounts, account numbers, status changes
- **ledger:** double-entry journals (append-only)
- **transactions:** deposit, withdraw, transfer, idempotency keys
- **audit:** who did what, and when (append-only)
- **reports:** account statements computed from the ledger

## How a transfer works

1. The router checks the user, validates the body, and requires an `Idempotency-Key`.
2. The service checks the key. A retry returns the stored result and moves no money.
3. The ledger locks both accounts in a fixed order, so opposite transfers cannot deadlock.
4. It posts a balanced journal (debit the sender, credit the receiver) and updates both balances.
5. The transaction row, the idempotency key, and the audit row are added.
6. One commit saves everything. Any error rolls everything back.

## Folders

- `server/app/core/`: settings, database, security, permissions, middleware
- `server/app/modules/`: the business domains
- `server/app/utils/`: money, account numbers, pagination
- `server/migrations/`: Alembic migrations
- `server/tests/`: tests, run against a separate `bank_test` database
- `server/scripts/`: `create_admin.py`, `seed_data.py`
