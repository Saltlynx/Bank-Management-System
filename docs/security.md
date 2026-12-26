# Security

## Implemented
- Argon2 password hashing, with automatic re-hash when settings change
- Short-lived access tokens and separate refresh tokens (a refresh token cannot
  be used as an access token)
- Role is read from the database on every request, so a deactivated or demoted
  user loses access immediately
- One generic message for every login failure, plus a dummy hash check so
  response time does not reveal which emails exist
- Login rate limit (10 attempts per minute per address)
- Idempotency keys on every money-moving request
- Row locks in a fixed order, so concurrent transfers cannot overspend or deadlock
- Database CHECK constraints as the last line of defense
- Append-only ledger and audit log, enforced by database triggers
- Audit log of logins (successful and failed), money movements, KYC, account
  status and user changes. Passwords and tokens are never stored in it.
- Unexpected errors return a generic message. Details go only to the logs.
- Every request gets a server-generated ID in the `X-Request-ID` header
- `.env` is ignored by Git and blocked by a pre-commit hook
- The container runs as a non-root user and contains no `.env`

## Known limits (planned)
- The rate limiter keeps counts in memory, so it works for one server process.
  Redis will replace it when the API runs on several processes.
- Behind a reverse proxy, the real client address needs to be forwarded.
- No HTTPS yet. It arrives with the Nginx and deployment step.
- No token revocation list. Access tokens simply expire.
- Single currency.

This is an educational project and must never hold real customer funds.

- The frontend keeps the refresh token in `localStorage`, which a cross-site
  scripting (XSS) bug could read. An httpOnly cookie set by the backend would
  be safer, and is planned.

- Account lockout (5 wrong passwords, 15 minutes), with admin unlock
- Login sessions: logout, logout-all, and password change end the affected sessions
- Refresh token rotation, with reuse detection that revokes the session
- Idle timeout with a one-minute warning

- Customer activation: staff register an email, the customer proves they own it
  with a one-time code and chooses their own password. Staff never see it.
- Step-up confirmation for customer transfers of 10,000 or more. The emailed code
  is bound to the exact source, destination and amount, works once, and is saved
  as used only if the transfer itself succeeds.
