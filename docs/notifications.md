# Notifications

## How they work
- A notification is a row for one user. Services create it in the same database
  transaction as the event that caused it.
- After a successful commit, the server pushes a small message to the user's open
  browser tabs. The browser then refreshes its list. A rolled-back event sends nothing.
- The browser reads the stream with `fetch` and an `Authorization` header, so the
  access token never appears in a URL.
- The stream closes every 20 minutes. The client reconnects, which re-checks that
  the user and session are still valid.

## Rules
- Users see only their own notifications. Anyone else's returns `404`.
- Notification text must never contain passwords, OTP codes, tokens or full account numbers.
- `data.link` may hold an in-app path such as `/customers/<id>`. The client ignores
  any link that does not start with a single `/`.

## Known limits
- The live hub lives in one server process. Several processes need Redis (Step 78).
- The bell also refreshes every 60 seconds, in case the stream is down.

## Events (Step 54b)
- A teller submits a customer for verification: every active manager and admin
  (everyone with the verify-KYC permission) gets "Verification needed".
- A reviewer verifies or rejects: the teller who submitted gets the decision,
  including the reviewer's note.
- A deposit, withdrawal or transfer: the owner of each affected account gets
  "Cash deposit", "Cash withdrawal", "Money received" or "Money sent", with the
  last four digits of the account and the new balance.
- Customers without an online login are skipped.

## Channels (Step 55b)
- Money alerts also go to email (on by default) and SMS (off by default). Users can
  change this on the Notifications page. In-app alerts are always on.
- Email and SMS are sent after the commit, in a small thread pool. A rolled-back
  transfer sends nothing, and a slow mail server never slows a transfer.
- SMS is simulated: the message arrives in Mailpit as `<phone>@sms.local`.
