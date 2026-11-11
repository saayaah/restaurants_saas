# Dining session rework: analysis and implementation plan

Status: PARTLY SUPERSEDED on 2026-11-10. See docs/SESSION_REWORK_PLAN_V2.md.
Superseded parts: section 2 items C1, C2, C9 and C10; section 4 (X-Session-Token header); section 5 (localStorage session token); section 9 item 1 (multiple guests per session) and item 4 (token location); the one-OPEN-session rule in section 2 and 3.1.
Still valid: sections 3.3 (order changes), 6 (scheduled cleanup intent), 7 (security baseline), 8 (edge cases, reread against V2), 10 (test plan, reused).

Original status: AWAITING APPROVAL. No application code has been changed.
Decisions: D-002, D-008, D-012, D-013, D-014 (corrected), D-016, D-026 to D-031. Open: D-032.

## 1. What the existing code already does

- One shared QR per restaurant. The table number is entered by the customer and checked by the backend (`tables.services.resolve_token`, `ordering.services._table_for`). This matches D-002 and D-026.
- `DiningSession` exists with a database rule of one OPEN session per table. Dine-in orders join that session automatically when placed (`dining.services.get_or_open_session`). This matches D-027 in principle.
- Orders have UUIDs, display numbers, item and modifier price snapshots and status history. Prices are calculated on the server.
- Phone verification exists (`customers` app) with the D-013 and D-013a rules: 5-minute codes, 5 wrong tries, resend limits, hashed codes, phone cleared on success or expiry.
- Commission is not implemented yet, so D-016 is not yet in code.

## 2. Contradictions with the approved decisions

| # | Where in the code | What it does now | Approved rule | Severity |
|---|---|---|---|---|
| C1 | `customers` app, `place_order` path | Requires a fresh phone code for every order (`verification_token` per order) | D-014 corrected and D-031: one code per session | High. Directly the problem described. |
| C2 | `ordering/services.py` | Dine-in table comes from the request body (`table_number`) on every order | Orders must use the session's table; customers must not order for another table by changing parameters | High (security) |
| C3 | `dining/models.py` | Status values are OPEN and CLOSED | ACTIVE, COMPLETED, EXPIRED (no CANCELLED in V1, D-030) | Medium (rename and migration) |
| C4 | `dining/models.py` | No expiry, no last-activity time, no session token, no identity hash | D-028, D-029, D-031 | High (missing feature) |
| C5 | `ordering/views.py` | Order tracking uses a per-order token in the URL (`?t=`) | Session token validated on every request (D-031). Token in the URL is weaker. | Medium |
| C6 | `ordering/services.py` | Placing the same request twice creates two orders | Duplicate submissions must be handled safely (earlier spec item 9) | Medium (not in the decision log yet; treated as a requirement) |
| C7 | `ordering/services.py` | Self-service orders have no session | D-027 says all orders belong to a session; D-032 is open | Open (needs D-032) |
| C8 | `DECISION_LOG` D-008 wording | "No customer order history" | Customers see their session's orders while it is active | Resolved by the D-008 clarification |
| C9 | Scheduled cleanup | Current design uses inline cleanup only (D-013a) | D-029 requires a scheduled cleanup for sessions | Needs a scheduler for sessions. Attempts keep the inline cleanup. |
| C10 | Frontend `CartPage` | Asks for phone and code on every checkout | Once per session; "Place another order" uses the session | High (UX of the same problem) |
| C11 | Identity model | Nothing links a session to the guest, so a returning guest cannot be recognised | D-028 keyed HMAC of verified phone | High (missing feature) |

Notes on C9: D-013a's "no scheduler" applied to phone attempts. Sessions need a scheduled cleanup (D-029). The plan keeps the attempt cleanup as it is.

Notes on multiple guests: D-027 allows several guests at one table to share a session. D-028 is written for one phone. The plan stores one HMAC per verified guest, so the session can recognise each guest who has verified. This is an interpretation. Please confirm it (see section 9).

## 3. Proposed database changes

### 3.1 `dining.DiningSession` (changed)
- `status`: ACTIVE, COMPLETED, EXPIRED. Migrate existing OPEN → ACTIVE and CLOSED → COMPLETED.
- `session_token_hash`: SHA-256 of the session token (64 hex). The raw token is never stored.
- `last_activity_at`: updated on every accepted request.
- `expires_at`: last_activity_at + 24 hours. Recalculated on activity.
- `completed_at`, `expired_at`: null until set.
- Keep: `restaurant` (FK), `table` (FK), `opened_at`.
- Constraint: unique ACTIVE session per table (condition changes from OPEN to ACTIVE).
- Constraint: a session belongs to one restaurant and one table (the table already belongs to the restaurant; add a check in the service).

### 3.2 `dining.DiningSessionGuest` (new)
- `id`, `session` (FK, CASCADE for cleanup only), `identity_hmac` (64 hex), `verified_at`, `created_at`.
- Unique (session, identity_hmac).
- Rows are deleted when the session completes or expires (D-028). Deletion is the only way they leave.
- The raw phone number is never stored here.

### 3.3 `ordering.Order` (changed)
- `dining_session`: required for dine-in orders (non-null in code, nullable for self-service until D-032 is decided).
- `idempotency_key` (CharField 64, nullable). Unique per session where not null.
- `access_token_hash` and `phone_verified_at`: removed in favour of the session. Migrate existing data (Phase 4 is not released, so the plan drops them).
- No link from an order to a guest row. This keeps orders free of personal identity.

### 3.4 `customers.PhoneVerificationAttempt` (changed)
- Add `purpose`: ESTABLISH (new session) or RESTORE (existing session). Both need OTP.
- Add `table` (FK) so the attempt is bound to the table the customer typed.
- On success, the attempt is marked used and the session token is issued. The attempt keeps only verified_at and used_at (D-013a).

### 3.5 Removed from the design
- The per-order verification token (`redeem_token` for each order).
- The per-order order token. Tracking moves to the session.

### 3.6 Unchanged
- `Restaurant`, `Table`, `RestaurantQR`, `MenuItem`, `OrderItem`, `OrderItemModifier`, `OrderStatusHistory`, `AuditLog`.
- Commission ledger (not built yet, Phase 7).

## 4. Proposed API changes

Customer (public, scoped by the shared QR token):

| Method and path | Purpose | Auth |
|---|---|---|
| `POST /public/r/{token}/session/checks/` | Body: table_number, phone. Validates the table, checks the restaurant is accepting orders, sends an OTP. Returns check_id. | None (the table and restaurant are validated) |
| `POST /public/r/{token}/session/checks/{check_id}/resend/` | Resend (60 s, max 3). | None |
| `POST /public/r/{token}/session/checks/{check_id}/confirm/` | Body: code. On success, establishes a new session or restores the table's ACTIVE session if the guest's HMAC matches. Returns session_token once, and the session summary. | None |
| `GET /public/session/` | Current session: table, orders, running total, expires_at. | `X-Session-Token` header |
| `POST /public/session/orders/` | Body: items, idempotency_key. Table comes from the session (C2). Returns the order. | `X-Session-Token` header |
| `POST /public/session/cart/validate/` | Re-prices a cart for the session's restaurant. | `X-Session-Token` header |

Removed (not released, so no compatibility needed):
- `POST /public/r/{token}/orders/` (per-order verification and table number)
- `GET /public/orders/{id}/?token=` (per-order tracking)
- `POST /public/r/{token}/cart/validate/` (replaced by the session version)
- `POST /public/r/{token}/verification/...` (replaced by `session/checks/...`)

Staff (owner, Phase 5, read-only in this rework):
- `GET /restaurant/sessions/?status=ACTIVE` — active sessions with table and totals.
- `GET /restaurant/sessions/{id}/` — the session and all its orders, each shown separately.
- Phase 6 adds bill request, bill and completion. Not built here.

Expiry and cleanup:
- Every `/public/session/...` request loads the session, refuses it if expired or not ACTIVE, and refreshes last_activity_at when it is accepted.
- A management command `expire_dining_sessions` marks expired sessions EXPIRED, deletes their guest rows, and clears their token hashes. It runs on a schedule (see section 6).

Errors (new codes):
- `SESSION_REQUIRED` (401) — no or invalid token.
- `SESSION_EXPIRED` (401) — past 24 hours of inactivity.
- `SESSION_CLOSED` (409) — completed or expired.
- `DUPLICATE_ORDER` (200 with the original order) — same idempotency key.

## 5. Proposed frontend changes

- **Table and phone step.** Replace the per-order phone step with: enter table number, enter phone, enter code. This runs once when no session is held.
- **Session storage.** Keep the session token in localStorage, keyed by the restaurant token. The browser is not trusted: every request is checked by the backend. On SESSION_EXPIRED or SESSION_CLOSED, clear the token and start the table and phone step again.
- **Menu.** Shows the active table number and a "Your session" link. Items can be added without verification.
- **Cart.** "Place another order" uses the session token and sends an idempotency key generated when the cart is opened. A retry sends the same key. No code is requested.
- **Session page.** Replaces the per-order status page. Shows all orders in the session with their statuses and the running total. Polls every 10 seconds until Phase 5 adds live updates.
- **Removed.** The `?t=` order token in the URL. The per-order confirmation step.
- **Restoring after a closed browser.** The customer scans the QR, enters the table number and phone, and confirms a code. If their HMAC matches the table's ACTIVE session, the session returns with a new token and the old token is replaced (rotation).

Staff dashboard (Phase 5): a session view that groups orders by table.

## 6. Scheduled cleanup

- `python manage.py expire_dining_sessions` closes sessions inactive for 24 hours and deletes guest rows (D-028, D-029).
- It runs on a schedule. On Supabase, the planned method is `pg_cron`, calling the same logic. On a local computer, it can be run by hand or from Windows Task Scheduler.
- The request-time check (section 4) means expiry is enforced even if the job is late.

## 7. Security plan

- Session tokens are random (32 bytes), returned once, and stored only as SHA-256 hashes.
- Tokens are bound to one restaurant and one table. A token cannot be used at another table or restaurant.
- The table for each order comes from the session, never from the request (C2).
- Every session request checks: token valid, restaurant ACTIVE and accepting orders, session ACTIVE, not expired.
- Rotation: a successful restore issues a new token and invalidates the old one.
- Idempotency keys prevent duplicate orders from double taps or retries (C6).
- The raw phone number is never stored in the session. Only the keyed HMAC is kept, and only until completion or expiry (D-028).
- Verification codes keep the D-013 limits: 5 wrong tries, one resend per minute, three sends per check.
- Logs never contain the token, the code or the phone number.
- Open risk: the table number is a shared secret printed on the table. Anyone sitting at the table can join. Accepted as the design of D-027.

## 8. Edge cases

1. Double tap on "Place order": the same idempotency key returns the original order. No duplicate.
2. Order placed after expiry: refused (SESSION_EXPIRED). The customer restores the session.
3. Browser closed mid-session: restore by table, phone and code. Same session returns if the HMAC matches.
4. Second guest at the same table: they verify their own phone and join the same ACTIVE session. Their HMAC is added.
5. Restaurant suspended or restricted during a session: existing orders stay; new orders are refused with the existing rule.
6. Table deactivated during a session: the session continues until it is completed or expires. New sessions for that table are refused.
7. Session completed by staff (Phase 6): tokens stop working and guest rows are deleted.
8. Expired session with an unfinished bill: orders stay recorded; the bill is handled in Phase 6.
9. Customer enters the wrong phone: the HMAC does not match, so a new session would be opened. Not possible while a session is ACTIVE for that table because the table has only one ACTIVE session: the guest joins it as a new guest. Staff see the same table.
10. Wrong table number: refused with TABLE_NOT_FOUND, no session created.
11. Old tokens from before the rework: invalid after release (no release yet).

## 9. Points to confirm before development

1. **Multiple guests per session.** Each verified guest adds an HMAC to the same session. Confirm this reading of D-027 and D-028.
2. **Self-service (D-032).** Choose: open a session for self-service (recommended, so every order has a session), or keep the exception.
3. **Scheduler.** Approve `pg_cron` on Supabase for production, and Task Scheduler locally for development.
4. **Session token location.** Localstorage (recommended, with backend checks), or an httpOnly cookie (more secure, but needs a same-site setup).
5. **Idempotency window.** Keys are kept for the life of the session.

## 10. Test plan (for approval)

- One OTP per session: the second order in a session needs no code.
- Two orders at the same table share one session; display numbers stay per restaurant.
- Customer cannot choose another table by changing the request body.
- Expired session refused; expiry enforced without the scheduler.
- Restore after browser close: same session, rotated token, old token refused.
- Duplicate idempotency key returns the same order once.
- HMAC stored, raw phone never stored (database check).
- Session completion (Phase 6) deletes guest rows and invalidates tokens.
- Cross-restaurant and cross-table token misuse refused.
- Existing Phase 4 tests updated to the session flow.

## 11. Sequence (after approval)

1. Migrations and data mapping for the session status change.
2. Session service: establish, restore, expiry, rotation, HMAC.
3. Session API and removal of per-order verification.
4. Order placement from the session, with idempotency.
5. Expiry command and scheduler setup.
6. Tests for each rule above.
7. Frontend session flow, session page and cart changes.
8. Manual test on the owner's machine.

Phase 5 (kitchen) and Phase 6 (bills) start only after this rework is accepted.


## Addendum (2026-11-10): persistent session token
Proposed D-033 changes section 4-5 for the customer session:
- Token is an HttpOnly cookie, one cookie per restaurant (name includes a restaurant identifier), Secure in production, SameSite=Lax if the frontend and API are on the same site.
- Restoring by cookie shows the session's table and asks the customer to confirm it before ordering, so a browser moved to another table cannot order for the wrong table.
- Public order endpoints need CSRF protection because they accept cookies. Use an Origin check on POST, plus SameSite.
- Expiry stays server-side at 24 hours of inactivity. The cookie lifetime is refreshed on activity; the server decides validity.
- Existing code has no cookies. Staff JWTs remain in localStorage (Phase 2); reviewing that is a separate item.
