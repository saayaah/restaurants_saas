# Decision Log

Status values: APPROVED, CONFIRMED (for V1), PROPOSED, OPEN, SUPERSEDED, DEFERRED (V2).

| ID | Date | Decision | Status |
|---|---|---|---|
| D-001 | 2026-11-09 | Separate product from FEXONIC. Django modular monolith with React frontend. | APPROVED |
| D-002 | 2026-11-10 | One shared QR code per restaurant. Customer scans it, enters the table number manually, and the backend validates that the table belongs to the restaurant and is active. No individual table QR codes. Re-confirmed for session design. | CONFIRMED |
| D-003 | 2026-11-09 | Originally: successful order = confirmed from cart and bill generated, ₹1 each. | SUPERSEDED by D-016 |
| D-004 | 2026-11-09 | Staff roles: owner (full dashboard) and kitchen. Kitchen sees only the order screen and can mark an order PREPARING (started) and READY (finished preparing). No waiter or cashier role. | AMENDED by D-024 |
| D-005 | 2026-11-09 | OTP via a free-tier SMS gateway. Provider chosen in Phase 1 after a per-region cost check. Paid provider only with approval. | APPROVED, provider PENDING |
| D-006 | 2026-11-09 | WebSocket channel layer is Postgres-based, so no Redis. Revisit if load grows. | APPROVED |
| D-007 | 2026-11-09 | Owner registration: phone (OTP) and verified email. The restaurant is created in PENDING_APPROVAL and cannot accept orders until a Super Admin approves it (D-011). | CONFIRMED |
| D-008 | 2026-11-10 | No customer accounts and no customer profiles. Customers may see only the orders of their own active dining session (see D-028, D-031). No order history beyond the active session. | CONFIRMED (clarified) |
| D-009 | 2026-11-09 | Delivery: address and location form only, built after the dine-in MVP. | APPROVED |
| D-010 | 2026-11-09 | Ordering modes and operating options are configurable by each restaurant in settings. | APPROVED |
| D-011 | 2026-11-09 | Super Admin scope for V1 (platform overview, registration review and decisions, activation, suspension, reactivation, order monitoring, commission tracking and statements, commission payment verification, support requests). Mandatory approval before operating; only ACTIVE restaurants accept orders. Rejection is final for registration, but reconsideration is handled in-app: owners submit a RECONSIDERATION support request; Super Admin approves or rejects it; an approved request updates the existing restaurant record (no duplicate registration); only Super Admin can change a REJECTED status. Super Admin can view full owner phone numbers during registration review, under the access controls in D-011b. Refund monitoring held as D-011a. | CONFIRMED for V1 |
| D-011a | 2026-11-10 | Super Admin refund monitoring is read-only in V1. Super Admin can view refund records but cannot process, dispute or resolve them. V1 has no refund processing (D-012), so the screen shows an empty state until V2 adds refund records. No refund table is created in V1. | CONFIRMED for V1 (read-only) |
| D-012 | 2026-11-09 | Cancellations and refunds deferred to V2. V1 has no customer cancellation, no restaurant cancellation workflow, no refund processing, no refund disputes, no automated commission reversals. Owner rejection while RECEIVED is the only exception (D-022). | CONFIRMED for V1; DEFERRED to V2 |
| D-013 | 2026-11-10 | Customer phone verification. Phone number is used only to verify the customer. The raw number is discarded after verification. The only retained identity value is a keyed HMAC of the number, scoped to the restaurant and dining session, held until the session completes or expires (D-028). Verification codes: 5-minute expiry, 5 wrong tries then lock, one resend per minute, single use, hashed at rest. Expired pending attempts are cleared on access (D-013a). | CONFIRMED (clarified 2026-11-10) |
| D-014 | 2026-11-10 | CORRECTED. Phone verification (OTP) is required once when establishing or restoring an eligible dining session, NOT for every order. Subsequent orders in an ACTIVE session are authenticated by the session token (D-031). The earlier wording 'OTP for every order' is superseded. | CORRECTED (supersedes earlier wording) |
| D-015 | 2026-11-09 | Request Bill button in the customer interface. Notifies the restaurant dashboard, shows table number, active session, all orders and accumulated bill amount. Request status: PENDING, PROCESSING, COMPLETED. Customer sees confirmation and status. Restaurants can enable or disable it in settings. | CONFIRMED |
| D-016 | 2026-11-09 | Commission is ₹1 per order that reaches COMPLETED. Other statuses generate no commission. Exactly one entry per completed order. Replaces D-003. | APPROVED |
| D-017 | 2026-11-09 | Order IDs are server-generated UUIDs, plus a per-restaurant display number. | APPROVED |
| D-018 | 2026-11-09 | Commission ledger and audit trail are append-only, enforced in the database. | APPROVED |
| D-019 | 2026-11-09 | Restaurants cannot delete orders, ledger rows, status history or audit rows. | APPROVED |
| D-020 | 2026-11-09 | Super Admin has full read access to every restaurant's orders, status history, commission ledger and audit log, plus per-restaurant and platform statistics. | APPROVED |
| D-021 | 2026-11-09 | Commission adjustments only by Super Admin, with reason, audit logged. | APPROVED |
| D-022 | 2026-11-09 | Order statuses: RECEIVED, PREPARING, READY, COMPLETED, REJECTED. Owner may reject only while RECEIVED, with reason. Kitchen transitions limited per D-024. | APPROVED |
| D-024 | 2026-11-09 | Kitchen role is limited to the order screen. Kitchen may move RECEIVED → PREPARING and PREPARING → READY only. Kitchen cannot reject, complete, see bills, bill requests, commission or support data. | APPROVED (user instruction) |
| D-025 | 2026-11-10 | Only the owner can move an order from READY to COMPLETED. The kitchen cannot mark orders COMPLETED. COMPLETED triggers the single ₹1 commission entry. | CONFIRMED for V1 |
| D-023 | 2026-11-09 | Architecture stays extensible for V2 (cancellation, refunds, reversals) without major restructuring. | APPROVED |
| D-011b | 2026-11-09 | Super Admin access to full owner phone numbers, during registration review only. Access restricted to authorized Super Admin accounts; every access logged with administrator ID and timestamp; masked in general restaurant listings; never public; excluded from routine exports and reports. | CONFIRMED for V1 |
| D-013b | 2026-11-09 | Owner phone number storage (labelled D-013 in the approval message; renumbered to avoid clashing with customer D-013). Owner phone is stored permanently as the account login identity, used for authentication and recovery, unique among active accounts, protected as sensitive account data, changeable only through a secure OTP verification, and never exposed publicly. Separate from the customer rules in D-013. | CONFIRMED for V1 |
| D-026 | 2026-11-10 | Shared QR per restaurant, table number entered by the customer, validated by the backend. Same as D-002. | CONFIRMED |
| D-027 | 2026-11-10 | (superseded) One ACTIVE dining session per table. All orders placed during that session belong to it. Separate sessions per customer at the same table are NOT created. | SUPERSEDED by D-041 (final requirement 2026-11-10) |
| D-028 | 2026-11-10 | Customer identity inside a session: keyed HMAC of the verified phone number, scoped to restaurant and session. The raw phone number is never stored in the session. The HMAC is used only to recognise a returning guest. It is cleared when the session completes or expires. Follows D-013. | AMENDED by D-042 and D-049 (scope and key) |
| D-029 | 2026-11-10 | Idle dining sessions expire 24 hours after last activity. Expiry is enforced at every backend session lookup, and a scheduled cleanup closes expired sessions. Never relies only on frontend timers. Session completion otherwise happens through the billing workflow (Phase 6). | CONFIRMED |
| D-030 | 2026-11-10 | No cancelled dining session workflow in V1. Cancellation and refunds remain deferred to V2 (D-012). Order rejection and commission rules (D-016, D-022) are unchanged. | CONFIRMED |
| D-031 | 2026-11-10 | OTP verification happens once when establishing or restoring a session. A successful verification issues a session token (hashed server-side, expires with the session). Further orders need only the valid token, which the backend checks on every request. New orders are refused once the session expires or completes. | CONFIRMED |
| D-032 | 2026-11-10 | OPEN QUESTION: self-service orders have no table and therefore no dining session. D-027 says all orders belong to a session. Decision needed: open a session for self-service too, or keep the exception. | CONFIRMED: self-service opens a restaurant-scoped session without a table (D-051) |
| D-033 | 2026-11-10 | PROPOSED: persistent dining session token delivered as an HttpOnly cookie, scoped per restaurant, Secure in production, SameSite=Lax when frontend and API share a site. Token stored only as a hash. Replaces the localStorage/header design in SESSION_IMPLEMENTATION_PLAN.md section 4-5 for the customer session only. Staff JWTs are unchanged. Restore by cookie shows the session's table for one-tap confirmation before use. | PROPOSED, incorporated into D-043 (cookie approved in principle, awaiting approval) |
| D-041 | 2026-11-10 | PROPOSED. Multiple independent dining sessions per table. A table may have several ACTIVE sessions at once. Each verified phone identity may hold at most one ACTIVE session per restaurant and table. Different identities get separate sessions at the same table. Sessions are never merged or split automatically. Enforced by a database constraint on (restaurant, table, identity) for ACTIVE sessions, plus a table lock during session creation. Supersedes D-027. | CONFIRMED (final requirement, approved 2026-11-10) |
| D-042 | 2026-11-10 | PROPOSED. One verified guest per session: the phone that opened the session. The multi-guest reading in the old plan (section 9.1) is withdrawn. A family ordering together uses one phone, so the family's orders share one session and one bill. Amends D-028. | CONFIRMED (approved 2026-11-10) |
| D-043 | 2026-11-10 | PROPOSED. Persistent session token delivered only as an HttpOnly cookie, one cookie per restaurant, Secure in production, SameSite=Lax. The raw token is never stored in localStorage, never placed in a URL, and is returned only by the response that sets the cookie. Only its hash is stored. Replaces the localStorage and X-Session-Token design in SESSION_IMPLEMENTATION_PLAN.md sections 4, 5 and 7. Incorporates D-033. Public POST endpoints add an Origin check against CSRF. | CONFIRMED (approved 2026-11-10). Cookie per restaurant, HttpOnly, Origin check on POST |
| D-044 | 2026-11-10 | PROPOSED. One active session per browser per restaurant. A browser that already holds an ACTIVE session at a restaurant is refused a new session there, with a message naming its table. The customer must finish or leave that session first. | CONFIRMED (approved 2026-11-10) |
| D-045 | 2026-11-10 | PROPOSED. Session states: ACTIVE, COMPLETED (after bill settlement, Phase 6), EXPIRED (24 hours of inactivity, D-029). The token works while the session is ACTIVE. Closing the browser does not end the session. Completed or expired sessions refuse new orders. Only the owner can close a session (Phase 6), following D-025. | CONFIRMED (approved 2026-11-10) |
| D-046 | 2026-11-10 | PROPOSED. Restore rules. With a valid cookie: no phone and no code, the session is restored and its table is shown for one-tap confirmation. Without a cookie (new device or cleared cookies): phone and code are required. If the verified phone matches the restaurant's ACTIVE session at that table, that session is restored and a new cookie is issued; the old token is invalidated (rotation). Otherwise a new session is created. | CONFIRMED (approved 2026-11-10). Rotation on new-device restore accepted |
| D-047 | 2026-11-10 | PROPOSED. Table occupancy and cleaning. Occupied means the table has at least one ACTIVE session (derived, not stored). New sessions are allowed at an occupied table. The owner can mark a table AVAILABLE only when it has no ACTIVE sessions. The owner dashboard lists active sessions per table. | CONFIRMED (approved 2026-11-10) |
| D-048 | 2026-11-10 | PROPOSED. Idempotency. Each order submission carries a client-generated key. A repeat with the same key returns the original order and creates nothing. Keys are unique per session. | CONFIRMED (approved 2026-11-10) |
| D-049 | 2026-11-10 | PROPOSED. The identity HMAC uses its own secret (environment variable DINING_IDENTITY_KEY), separate from the Django SECRET_KEY. Rotating it means returning guests verify again. The key is never logged. | CONFIRMED (approved 2026-11-10). Separate DINING_IDENTITY_KEY |
| D-050 | 2026-11-10 | PROPOSED. Concurrency. Session creation and restore lock the table row. The database constraint is the final guard. On a constraint clash, the request re-reads the winning session. The same rule applies to duplicate order submissions (D-048). | CONFIRMED (approved 2026-11-10) |
| D-051 | 2026-11-10 | PROPOSED. Expiry runs on two layers: every session request checks expiry, and a scheduled job closes expired sessions. Method: pg_cron on Supabase, Windows Task Scheduler locally. The request-time check means late jobs cannot extend a session. Also recommended for D-032: self-service sessions have no table (table NULL) and are keyed to the verified phone within the restaurant. | CONFIRMED (approved 2026-11-10) |

## D-011 reconsideration (CONFIRMED for V1)
- Owner of a REJECTED restaurant submits a support request in category RECONSIDERATION, with a written explanation.
- The request does not create a Restaurant, User or membership record.
- Super Admin reviews the request with the rejection reason and the registration details.
- Super Admin decision: APPROVE or REJECT, with a required reason. Decision and timestamp recorded.
- APPROVE: the existing restaurant moves REJECTED → PENDING_APPROVAL (then normal approval) or REJECTED → ACTIVE, as the Super Admin chooses. The same restaurant ID, owner account and history are kept.
- REJECT: the restaurant stays REJECTED. The owner is notified in-app.
- Only Super Admin can change a REJECTED restaurant's status.

## D-011b detail (CONFIRMED for V1): Super Admin access to owner phone numbers
- The full owner phone is shown only in the registration review screen and in the reconsideration review screen.
- Access requires an authorized Super Admin account (is_platform_admin with the registration-review permission).
- Each access writes a PhoneAccessLog row: administrator ID, restaurant ID, owner user ID, accessed_at, screen, and request ID. Append-only.
- Masked (e.g. +91 ******1234) in restaurant listings, dashboards, order screens, support threads and exports.
- Full numbers are excluded from CSV exports and reports. Export files carry masked values only.
- Never exposed publicly or to other restaurants.

## D-011 rejection policy (CONFIRMED for V1)
- Rejection is final. A REJECTED restaurant cannot submit another registration through the app.
- The owner requests reconsideration in-app through a RECONSIDERATION support request (see the reconsideration section above). It does not create a new registration.
- Only Super Admin can review a rejected registration and change its status. Allowed: REJECTED → PENDING_APPROVAL (reconsideration) or REJECTED → ACTIVE (overturn), each with a reason.
- Rejection reason and decided_at are stored in the restaurant row and RestaurantStatusHistory for administrative reference.

## D-011 detail (CONFIRMED)
Registration approval workflow:
1. Owner registers: owner account, restaurant profile (name, description, contact, logo, operating settings), phone and email verification. Restaurant status = PENDING_APPROVAL.
2. Super Admin reviews the registration information.
3. Super Admin approves (→ ACTIVE) or rejects (→ REJECTED, reason required).
4. Only ACTIVE restaurants accept new orders.

Status rules (enforced in the backend API, not only the frontend):
- PENDING_APPROVAL: owner can log in, view registration status, and complete setup (profile, menu, tables, QR). Cannot accept orders.
- ACTIVE: can accept orders when accepts_orders is on.
- REJECTED: cannot accept orders. Owner can log in and see the rejection reason. Final in V1 except for Super Admin reconsideration.
- SUSPENDED: cannot accept new orders. Existing in-progress orders may finish.
- RESTRICTED (unpaid commission, Phase 7): cannot accept new orders.

Allowed transitions:
- PENDING_APPROVAL → ACTIVE (approve)
- PENDING_APPROVAL → REJECTED (reject, reason required)
- ACTIVE → SUSPENDED (reason required)
- SUSPENDED → ACTIVE (reactivate)
- ACTIVE → RESTRICTED and RESTRICTED → ACTIVE (Phase 7 payment rules)
Every transition writes RestaurantStatusHistory and an audit log entry.

Owner phone number is governed by D-013b.

## D-011a (CONFIRMED read-only): refund monitoring
Super Admin sees a read-only refund screen. Disputes are not available in V1. Because V1 has no refunds, the screen shows an empty state, and no refund table is created until V2.

## D-013b detail (owner phone storage, CONFIRMED for V1)
- Stored in User.phone in E.164 format. Unique among active users (partial unique index).
- Used for password login identity (phone + password), OTP-based account recovery, and owner-initiated changes.
- Change flow: owner re-enters password, enters new number, receives OTP on the new number, confirms. Old number receives a notification. OTP attempts are limited and expire in 5 minutes. The change is recorded in the audit log.
- Protection: API responses show a masked number (e.g. +91 ******1234) except to the owner themselves. Never shown on public pages, never in logs, never in customer-facing screens.
- Super Admin sees the full number on registration review only, and every such view is written to the audit log.
- Customer phone rules (D-013) do not apply to owners. Owner OTP challenges use a separate table linked to the user account, never to PhoneVerificationAttempt.

## Dining session decisions (2026-11-10)
These decisions set the rules for the customer dining session (D-026 to D-031). They keep D-002 (shared QR), D-008 (no customer profiles), D-012 (cancellation deferred), D-013 (phone privacy) and D-016 (commission per completed order) unchanged.

Key rules:
1. One shared QR per restaurant. The table number is typed by the customer and validated by the backend.
2. One ACTIVE dining session per table. Every order placed during that session belongs to it.
3. Customer identity is a keyed HMAC of the verified phone number, scoped to restaurant and session. The raw number is never stored in the session. The HMAC is cleared at completion or expiry.
4. Sessions expire 24 hours after last activity. Expiry is checked on every backend lookup and by a scheduled cleanup job.
5. No cancelled session status in V1.
6. OTP is required once to establish or restore a session. It is not required for each order.

Final requirement (2026-11-10): multiple independent sessions per table (D-041), one verified guest per session (D-042), cookie-based persistent session (D-043), restore rules (D-046) and table occupancy (D-047). These supersede D-027 and amend D-028. Items D-041 to D-051 were approved on 2026-11-10. Implementation follows docs/SESSION_REWORK_PLAN_V2.md.

Known rule still open: D-032 (self-service orders and sessions).

## D-013 detail (CONFIRMED, simplified V1)
Applies to customers only.
- Verification attempt: a short-lived row holding the phone number and a hash of the OTP, valid for 5 minutes.
- Wrong OTP: each wrong entry increments attempts. After 5 wrong entries the attempt is locked and the customer must start again.
- Resend: at most one resend per 60 seconds and at most 3 sends per attempt. Limits are counted per attempt, so no phone-number or IP tracking is needed.
- Success: the phone number and OTP hash are cleared from the attempt. The attempt keeps only a verified flag and timestamp, and a short-lived verification token is returned.
- Order confirmation accepts the verification token once. The token is signed with a server secret and carries only the attempt ID and an expiry of 10 minutes. Single use is enforced by marking the attempt used.
- OTPs are never returned in API responses or written to logs. Only the hash is stored.
- Restaurant order counting and commission tracking use order IDs and the central commission ledger, not phone numbers.

## D-013a (APPROVED, Option A): unfinished and expired verification attempts
Rules:
1. A phone number must not remain indefinitely after an attempt is abandoned.
2. Any expired attempt that is accessed again has its phone number and OTP hash cleared before the request is answered.
3. A lightweight cleanup query removes sensitive fields from all expired attempts. It runs inline at the start of each verification endpoint, is bounded to a small batch, and needs no scheduler.
4. Only non-personal metadata is kept: attempt ID, restaurant ID, created_at, expires_at, attempts, sends, status, verified_at, used_at.
5. A verified attempt keeps only the verified flag and timestamp (plus used_at once the token is consumed).
6. The order confirmation token contains no personal information: attempt ID, restaurant ID and expiry only.

Residual risk: the cleanup runs when a verification endpoint is called. If the whole system has no verification traffic, an abandoned phone number remains until the next request. If the owner wants a hard time limit regardless of traffic, a scheduled job can be added later as a separate decision.

## D-015 detail
- Customer taps Request Bill. Only available when the restaurant has enabled it.
- Creates one BillRequest per session in PENDING. A second request while one is open is refused, so there are no duplicates.
- The restaurant dashboard receives the request live and shows table number, session, all orders and accumulated total.
- Status flow: PENDING → PROCESSING → COMPLETED, set by the owner. Kitchen users do not handle bill requests (they see no billing data).
- Customer sees status changes live.

## Commission integrity
Commission is created only by the central backend when an order reaches COMPLETED. Enabling or disabling bill requests, ordering modes or any other restaurant setting has no effect on commission. Restaurant-controlled interfaces cannot write to the ledger.

## Phase gate
Phase 7 starts only when every D-011 to D-015 item is CONFIRMED and D-011a is decided. D-011, D-013 and D-013b are CONFIRMED for V1. Phase 1 still requires owner approval of the Phase 0 documents. D-013a is now APPROVED, so Phase 4 has no remaining phone-handling gate.
