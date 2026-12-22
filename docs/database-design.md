# Database design

PostgreSQL 18. Every change goes through an Alembic migration.

## Relationships

```mermaid
erDiagram
    USERS ||--o| CUSTOMERS : "may log in as"
    CUSTOMERS ||--o{ ACCOUNTS : owns
    ACCOUNTS ||--o{ LEDGER_ENTRIES : "has lines"
    ACCOUNTS ||--o{ TRANSACTIONS : "source or destination"
    USERS ||--o{ TRANSACTIONS : "created by"
    TRANSACTIONS ||--o| IDEMPOTENCY_KEYS : "remembered by"
    USERS ||--o{ AUDIT_LOGS : performs
```

## Tables

- **users:** email (unique), password hash (Argon2), role, `is_active`
- **customers:** national ID (unique), KYC status, optional unique `user_id`
- **accounts:** unique 12-digit number, `balance Numeric(18,2)`, status
- **ledger_entries:** one journal line. Groups share a `journal_id`.
- **transactions:** the business record, linked to one ledger journal
- **idempotency_keys:** unique per `(user_id, key)`
- **audit_logs:** action, entity, details (JSONB), request ID

## Rules the database enforces itself

- `accounts.balance >= 0`
- `ledger_entries.amount > 0`, and each line targets exactly one account or system account
- `transactions.amount > 0`, at least one account, and source differs from destination
- `ledger_entries` and `audit_logs` reject `UPDATE`, `DELETE` and `TRUNCATE` (trigger)
- Unique email, national ID, account number, and idempotency key per user

## Ledger convention

A **credit** adds money to a customer account and a **debit** removes it.
The bank's side of a deposit or withdrawal uses the system account `cash`.
For every journal, total debits equal total credits.
