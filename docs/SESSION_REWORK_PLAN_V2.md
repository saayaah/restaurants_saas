# Dining session rework, version 2: analysis and plan

Status: AWAITING APPROVAL. No application code has been changed.
Replaces: docs/SESSION_IMPLEMENTATION_PLAN.md, in the parts listed in section 2.
Decisions: D-002, D-008, D-012, D-013, D-013a, D-014 (corrected), D-016, D-025, D-027 (superseded), D-028 (amended), D-029, D-030, D-031, D-033 (incorporated), and new proposals D-041 to D-051. Open: D-032.

## 1. Requirement, restated

- A table can have several independent dining sessions at the same time.
- Each session belongs to one verified phone identity (one guest, D-042).
- A session has one persistent, HttpOnly cookie token. Browser closure, refresh and return visits restore it with no phone or code (D-043, D-046).
- A session holds all of its guest's orders, each as its own order record.
- Sessions are never merged or split automatically.
- Sessions expire after 24 hours of inactivity, or when completed (D-029, D-045).
- No customer accounts. No raw phone number stored in the session. Only a restaurant-scoped keyed HMAC, kept until the session ends (D-013, D-028).

## 2. Conflicts with the current code and the old plan

| # | Where | Current state | Required | Severity |
|---|---|---|---|---|
| C1 | `dining/models.py` | One OPEN session per table (database constraint) | Several ACTIVE sessions per table, one per identity (D-041) | High |
| C2 | `customers` and `ordering` (place_order) | A fresh phone code for every order | One code per session establishment or restore (D-014, D-046) | High |
| C3 | `ordering/services.py` | Dine-in table taken from the request body on every order | Table comes from the session only, so a guest cannot order for another table | High (security) |
| C4 | `dining/models.py` | No identity, expiry or activity fields | Identity HMAC, last activity, expiry (D-028, D-029) | High |
| C5 | `ordering/views.py` | Order tracking uses a per-order token in the URL (`?t=`) | Session cookie only (D-043) | Medium |
| C6 | `ordering/services.py` | Repeat submissions create duplicate orders | Idempotency keys (D-048) | Medium |
| C7 | `ordering/services.py` | Self-service orders have no session | Open (D-032, recommended D-051) | Open |
| C8 | Frontend `CartPage` | Asks for phone and code on every checkout | Asks once per session (D-014 corrected) | High (same problem, UI side) |
| C9 | Frontend `cart` and `customer` services | Plan v1 proposed storing the session token in localStorage | Cookie only. Browser storage must not hold the token (your requirement; D-043) | High |
| C10 | `customers/services.py` | Verification returns a signed token that is used once per order | Verification establishes or restores a session and sets the cookie. The token is not used for orders. | High |
| C11 | Old plan section 9.1 | Several guests share one session | Withdrawn (D-042) | Resolved by D-042 |
| C12 | Old plan section 9 (item 4) | Only one ACTIVE session per table | Withdrawn (D-041) | Resolved by D-041 |
| C13 | Old plan section 4 | `X-Session-Token` header | Cookie (D-043) | High |
| C14 | Table model | Table has no occupancy or cleaning state | Derived occupancy and owner-controlled availability (D-047) | Medium |
| C15 | Old plan section 5 | Restoring a closed browser asks for phone and code | With a cookie, no phone or code. Without a cookie, phone and code (D-046) | Medium (clarified) |

Also noted: the old plan's sequence and test plan remain useful and are reused below, with the changes above.

## 3. Data model

### 3.1 `dining.DiningSession` (changed)
- `status`: ACTIVE, COMPLETED, EXPIRED (D-045). Migrate OPEN to ACTIVE and CLOSED to COMPLETED.
- `identity_hmac`: 64 hex characters, HMAC of the verified phone, scoped to the restaurant (D-028 amended, D-049). Nullable only for self-service sessions if D-051 is adopted, and then set to a restaurant-scoped HMAC too.
- `session_token_hash`: SHA-256 of the cookie token (D-043). The raw token is never stored.
- `last_activity_at`, `expires_at` (last activity + 24 hours), `completed_at`, `expired_at`.
- Keep: `restaurant`, `table` (nullable for self-service only under D-051), `opened_at`.
- Constraint A: unique (restaurant, table, identity_hmac) where status = ACTIVE and identity_hmac is not null (D-041). This is the rule that stops one guest holding two ACTIVE sessions at one table.
- Constraint B: a session's table belongs to its restaurant (checked in the service, and in a database check where possible).

### 3.2 `dining.DiningSessionGuest` (removed)
Not needed under D-042. One session has one identity. The table is removed before any migration is written.

### 3.3 `ordering.Order` (changed)
- `dining_session`: required for every order once D-032 is decided. Until then, non-null for dine-in.
- `idempotency_key`: 64 characters, unique per session (D-048).
- `access_token_hash` and `phone_verified_at`: removed. Access to orders is through the session cookie.
- No link from an order to the phone or the HMAC. Orders stay free of personal identity.

### 3.4 `customers.PhoneVerificationAttempt` (changed)
- Add `purpose`: ESTABLISH or RESTORE.
- Add `table` (FK), so the check is bound to the table typed by the customer.
- On success: phone and code hash are cleared (D-013a). The attempt keeps verified_at and used_at only.

### 3.5 `tables.Table` (changed, D-047)
- Add `cleaned_at` (nullable) and an owner action to mark the table AVAILABLE. The action is refused while any ACTIVE session exists at the table.
- Occupancy is derived: OCCUPIED when an ACTIVE session exists, otherwise AVAILABLE. Unless the table is deactivated, new sessions are allowed in either state (Scenario B).

### 3.6 Removed
- The per-order verification token and its redeem step.
- The per-order `?t=` tracking token.

### 3.7 Unchanged
Restaurant, RestaurantQR, MenuItem, ModifierGroup, ModifierOption, OrderItem, OrderItemModifier, OrderStatusHistory, AuditLog, commission ledger (Phase 7).

## 4. Session establishment and restore

### 4.1 First visit (no cookie)
1. Customer scans the shared QR. The menu opens (QR identifies the restaurant only, D-002).
2. Customer enters table number and phone, then requests a code (`POST .../session/checks/`).
3. Backend checks: restaurant ACTIVE and accepting orders; table exists, active and belongs to the restaurant.
4. Customer enters the code (`POST .../checks/{id}/confirm/`).
5. Backend, in one transaction with the table row locked:
   a. Computes identity_hmac from the verified phone and restaurant.
   b. If an ACTIVE session exists for (restaurant, table, identity): restores it (rotation, D-046).
   c. Otherwise creates a new ACTIVE session with that identity.
   d. Generates a 32-byte token, stores its SHA-256 hash, sets last_activity_at.
6. Response sets the HttpOnly cookie (D-043) and returns the session summary (table number, orders, total). The raw token is not in the body.
7. The phone number and code are cleared from the check.

### 4.2 Return with cookie (browser closed, page refreshed, QR scanned again)
1. Browser sends the cookie automatically.
2. Backend loads the session by token hash. Checks: restaurant ACTIVE and accepting orders; session ACTIVE; not expired.
3. Backend refreshes last_activity_at and expires_at.
4. Customer sees the table number and confirms it (one tap). Then ordering continues with no phone and no code (D-046).
5. New orders attach to the same session. No new session is created.

### 4.3 Return without cookie (new device, cookies cleared)
Phone and code are required. The restore rule in 4.1 step 5b applies. If a matching ACTIVE session is found, its token rotates and the old cookie stops working.

### 4.4 Browser holds a session at another table (D-044)
Refused with a message naming the table. The customer must finish that session first.

## 5. Order placement (inside a session)
- Request carries the cookie and an idempotency key (D-048). The table comes from the session, not the request (C3).
- Transaction: lock the session row; check the session is ACTIVE and not expired; check the restaurant is ACTIVE, accepting orders, and offers dine-in; price the cart on the server; create the order and items; set display number from the restaurant counter; record status history; update last_activity_at.
- Duplicate key: returns the original order and creates nothing (D-048, D-050).
- Several orders per session stay separate records (Scenario A and section 5 of your requirement).

## 6. Order tracking and session view
- Session page lists all orders in the session with status and running total. It uses the cookie, not a token in the URL.
- Customer sees only orders in their own session (token is bound to one session, D-043).
- Polls every 10 seconds until Phase 5 live updates.

## 7. Expiry and completion
- Request-time check on every session request (D-051).
- Scheduled job closes sessions idle for 24 hours (pg_cron on Supabase; Task Scheduler locally). Sets EXPIRED, clears session_token_hash and identity_hmac, and clears the table's session link for the guest.
- Completion (Phase 6): owner closes the session after the bill is settled. Completed sessions clear identity and token hash the same way. Orders and bills are kept (commission and billing records).
- Not built now: bill request, bill, payment, closing actions. These belong to Phase 6 and are not implemented in this rework.

## 8. Table management (D-047)
- Owner dashboard (read-only in this rework): each table with its ACTIVE sessions, their order counts and running totals. Each session is listed separately; totals are never merged.
- Mark available: enabled only when the table has no ACTIVE sessions. Refused otherwise with a clear message.
- New customers cannot see another guest's session: the cookie is bound to one session and nothing else exposes session data.

## 9. Security
- Session tokens: 32 random bytes, returned in a cookie only, stored as SHA-256 hashes.
- Cookies: HttpOnly; Secure in production; SameSite=Lax; one cookie per restaurant; name includes a restaurant identifier.
- CSRF: public POST endpoints check the Origin header against the allowed frontend origin, in addition to SameSite (D-043).
- Identity: HMAC key from DINING_IDENTITY_KEY, separate from SECRET_KEY, never logged (D-049).
- Every session request validates: token hash match, restaurant ACTIVE and accepting orders, session ACTIVE, not expired, and table belongs to the restaurant.
- Logs never contain the token, the cookie, the code, or the phone number.
- Accepted risk: the table number is printed on the table, so anyone at the table can type it and open their own session. The phone code is what limits access to a session, and it is per identity (D-041).

## 10. Concurrency (D-050)
- Session creation and restore lock the table row (`select_for_update`).
- The unique constraint (restaurant, table, identity) for ACTIVE sessions is the final guard.
- On a clash: the request re-reads the winning session and restores it.
- Orders lock the session row; duplicate idempotency keys are caught by a unique constraint.
- Check codes keep their existing lock and rate rules (D-013).

## 11. Frontend changes
- Cart: no phone or code step while a session cookie is active. The first checkout asks for table, phone and code.
- Token handling: nothing sensitive in localStorage. Cart contents (item IDs, options, quantities) may stay in localStorage, since they are not credentials.
- Session page: replaces the per-order status page. Shows all orders in the session, status, running total, and expiry time.
- "Place another order": uses the session cookie and a new idempotency key. No phone or code.
- On SESSION_EXPIRED or SESSION_CLOSED: clear the local cart, explain, and offer to start a new session.
- Vite proxy in development keeps the API on the same origin, so cookies work without CORS changes.

## 12. Migration strategy
- Phase 4 code is not in production, and no real orders exist yet. Migrations can be rebuilt. If your local database already has Phase 4 tables, reset the local database rather than migrate data.
- Order: drop the old dining and phone-attempt migrations, create new ones, re-run tests.
- Confirm before running: this resets local test data only.

## 13. Test plan
1. Same identity, same table: second check restores the existing session, no second session.
2. Two identities at one table: two ACTIVE sessions, separate orders and totals.
3. Simultaneous establishment (two concurrent requests, same identity): one session only.
4. Return with cookie: no phone or code asked; same session; orders attach to it.
5. Cookie missing: phone and code required; matching identity restores; old token rotated and refused.
6. Session expired after 24 hours of inactivity: refused on request; scheduler closes it.
7. Table ID or session ID changed in the request: refused; table comes from the session.
8. Token from another restaurant or table: refused.
9. Duplicate order submission with the same key: one order.
10. Session completed (Phase 6): tokens stop working, identity cleared, orders kept.
11. Mark-available refused while ACTIVE sessions exist.
12. Raw phone and raw token absent from the database and logs (database and log check).
13. CSRF: POST without a matching Origin refused.

## 14. Sequence after approval
1. Decision records confirmed (D-041 to D-051, D-032).
2. Migrations: session status, identity, token hash, constraints, check table, cleanup fields.
3. Session service: establish, restore, rotation, expiry, identity HMAC.
4. Session API with cookie and CSRF Origin check. Remove per-order verification and `?t=` tokens.
5. Order placement from the session with idempotency.
6. Expiry command and scheduler setup.
7. Tests from section 13.
8. Frontend session flow, session page and cart changes.
9. Owner dashboard session view and mark-available (read-only session list, plus the cleaned action).
10. Manual test on the owner's machine.

Phase 5 (kitchen) and Phase 6 (bills, closing sessions) start only after this rework is accepted.

## 15. Decisions needed from you
1. Approve D-041 (multiple sessions per table) and D-042 (one guest per session). These are your requirement, restated.
2. Approve D-043 (HttpOnly cookie) and withdraw the localStorage recommendation from the old plan.
3. D-044: a browser may hold one session per restaurant. Is refusal with a message acceptable, or do you want multiple tables from one browser?
4. D-046: when a phone matches an existing session on a new device, is rotation (old device loses access) acceptable?
5. D-047: is the owner's "mark available after cleaning" action the right mechanism?
6. D-032 / D-051: should self-service also open a restaurant-scoped session? Recommended yes.
7. D-049: confirm DINING_IDENTITY_KEY as a separate secret.
8. Confirm the local database reset in section 12.
