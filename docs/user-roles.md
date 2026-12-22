# User roles

Permissions are defined in one place: `server/app/core/permissions.py`.

## Customer
- Sees only their own profile, accounts, statements and transactions
- Can transfer money from their own accounts
- Someone else's data returns `404`, so its existence is not revealed

## Teller
- Registers and edits customers
- Opens accounts
- Views any account, statement and transaction
- Makes deposits and withdrawals, and transfers from any account

## Manager
- Everything a teller can do
- Verifies customer identity (KYC)
- Freezes, unfreezes and closes accounts

## Admin
- Everything a manager can do
- Creates, edits and deactivates users
- Reads the audit log
- Cannot deactivate or change the role of their own account
