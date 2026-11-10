# API Design (REST, JSON, prefix /api/v1)

Owner, kitchen and admin endpoints require a JWT. The restaurant is derived from the membership, never from the request. Super Admin endpoints check is_platform_admin. There are no DELETE endpoints for orders, ledger rows, status history, support messages or audit rows. No cancellation or refund endpoints exist in V1 (see V2_BACKLOG.md).

## Auth
- POST /auth/register/start (owner registration: phone and email; sends OTP; restaurant created in PENDING_APPROVAL)
- POST /auth/register/verify-phone
- POST /auth/register/verify-email
- POST /auth/login: phone + password (D-013b). Allowed in every restaurant status; status is returned with the session.
- POST /auth/refresh, /auth/logout
- POST /auth/recovery/start: phone. Sends OTP to the registered number (generic response, no account enumeration). Returns the same response whether or not the account exists.
- POST /auth/recovery/confirm: phone, code. Returns a password-reset token (single use, 10 minutes).
- POST /account/phone/change/start: body {password, new_phone}. Sends OTP to new_phone. Notifies the old number.
- POST /account/phone/change/confirm: body {code}. Updates User.phone.

## Public customer (scoped by QR token)
- GET /public/r/{token}: restaurant info, enabled modes, menu, bill_request_enabled, accepting_orders (true only when status is ACTIVE and accepts_orders is on). When not accepting orders, ordering actions return 403 RESTAURANT_NOT_ACCEPTING_ORDERS with the reason code.
- POST /public/r/{token}/verification: body {phone}. Creates an attempt and sends the OTP. Returns {verification_id, expires_in: 300, resend_in: 60}. Never returns the code.
- POST /public/r/{token}/verification/{verification_id}/resend: allowed 60 seconds after the last send, up to 3 sends per attempt.
- POST /public/r/{token}/verification/{verification_id}/confirm: body {code}. Errors: OTP_EXPIRED (5 min), OTP_INCORRECT (returns attempts left), ATTEMPTS_EXCEEDED (5 wrong entries, must restart). Success returns {verification_token} valid 10 minutes, single use. The token carries only attempt_id, restaurant_id and expiry; it holds no personal data (D-013a rule 6).
Every verification endpoint first runs the D-013a cleanup for expired attempts, so an expired attempt never returns its phone number or OTP hash.
- POST /public/r/{token}/cart/validate
- POST /public/r/{token}/orders: items, mode, table_number, verification_token. Returns order_id, display_number, status RECEIVED. No phone number is sent with the order.
- GET /public/orders/{order_id}?t={order_token}
- POST /public/sessions/{session_id}/bill-requests?t={session_token}: creates a PENDING request (D-015). Refused if the feature is disabled or a request is open.
- GET /public/sessions/{session_id}/bill-requests/current?t={session_token}: status and accumulated total.

## Owner
- GET /account/profile: returns masked phone (+91 ******1234), email, role. Full phone never returned.
- POST /support-requests with category RECONSIDERATION: allowed for a REJECTED restaurant's owner. Body {subject, body}. Does not create a registration. Response includes request ID and status OPEN.
- GET /support-requests (own restaurant, all categories).
- GET /restaurant/registration-status: status (PENDING_APPROVAL, ACTIVE, REJECTED, SUSPENDED, RESTRICTED), submitted_at, decided_at, rejection_reason or suspension_reason. Owner can read this in any status.
- Profile, settings (including bill_request_enabled), categories, items, modifiers, tables, QR, kitchen accounts
- GET /restaurant/orders?status=&from=&to=
- GET /restaurant/orders/{id}
- GET /restaurant/orders/{id}/history
- POST /restaurant/orders/{id}/status: body {to_status}. Owner may perform RECEIVED → PREPARING, PREPARING → READY and READY → COMPLETED (COMPLETED is owner-only, D-025).
- POST /restaurant/orders/{id}/reject: body {reason}. Only from RECEIVED.
- GET /restaurant/sessions/{id}: orders and accumulated total
- GET /restaurant/bill-requests?status=
- POST /restaurant/bill-requests/{id}/status: body {to_status}. PENDING → PROCESSING → COMPLETED.
- POST /restaurant/bills/{id}/payments
- GET /restaurant/commissions/summary
- GET /restaurant/commissions/ledger
- GET /restaurant/commissions/statements
- POST /restaurant/commissions/statements/{id}/payments: submit reference
- GET /restaurant/support-requests, POST /restaurant/support-requests, POST /restaurant/support-requests/{id}/messages

## Kitchen
- GET /kitchen/orders?status=RECEIVED,PREPARING (returns only the fields listed in D-024)
- POST /kitchen/orders/{id}/status: body {to_status}. Only RECEIVED → PREPARING and PREPARING → READY (D-024). Any other target is refused with 403 KITCHEN_TRANSITION_NOT_ALLOWED.
- Kitchen has no other endpoints. Bill, bill-request, commission, support and settings endpoints return 403 for kitchen users.

## Super Admin
- GET /admin/registrations?status=PENDING_APPROVAL (list, read-only details: restaurant profile, owner name, contact details, submitted_at)
- GET /admin/registrations/{restaurant_id}: registration details with masked owner phone.
- GET /admin/registrations/{restaurant_id}/owner-phone: full owner phone. Requires registration-review permission. Writes PhoneAccessLog and audit log in the same transaction. Response includes access_id.
- GET /admin/support-requests?category=RECONSIDERATION&status=OPEN
- POST /admin/support-requests/{id}/decision: body {decision (APPROVE or REJECT), reason (required), to_status (for APPROVE: PENDING_APPROVAL or ACTIVE)}. Approve updates the existing restaurant; reject leaves it REJECTED. Writes RestaurantStatusHistory, audit log and the decision fields.
- POST /admin/restaurants/{id}/approve: PENDING_APPROVAL → ACTIVE
- POST /admin/restaurants/{id}/reject: body {reason} (required). PENDING_APPROVAL → REJECTED
- POST /admin/restaurants/{id}/suspend: body {reason} (required). ACTIVE → SUSPENDED
- POST /admin/restaurants/{id}/reactivate: body {reason}. SUSPENDED → ACTIVE
- POST /admin/restaurants/{id}/reconsider: body {to_status (PENDING_APPROVAL or ACTIVE), reason}. REJECTED → PENDING_APPROVAL or ACTIVE. Only used through an approved RECONSIDERATION request (see above).
- GET /admin/overview: platform totals, pending registrations, open support requests
- GET /admin/registrations?status=PENDING_APPROVAL
- POST /admin/restaurants/{id}/approve
- POST /admin/restaurants/{id}/reject: body {reason}
- GET /admin/restaurants?status=
- GET /admin/restaurants/{id}/orders (read)
- GET /admin/restaurants/{id}/orders/{order_id}/history (read)
- GET /admin/restaurants/{id}/commissions/summary
- GET /admin/restaurants/{id}/ledger
- POST /admin/restaurants/{id}/ledger/adjustments: body {amount_paise, reason}
- GET /admin/restaurants/{id}/statements
- POST /admin/settlements/{id}/verify, POST /admin/settlements/{id}/reject
- GET /admin/support-requests?status=
- POST /admin/support-requests/{id}/messages
- POST /admin/support-requests/{id}/status: body {to_status (IN_PROGRESS, CLOSED)}
- GET /admin/refunds?restaurant=: read-only. Returns an empty list in V1 (D-011a, D-012).
- GET /admin/audit-logs?restaurant=&entity=
- GET /admin/phone-access-logs?restaurant=&administrator= (read-only)
- Exports: all export endpoints return masked owner phone numbers only.

## WebSocket
- ws /ws/kitchen/?token=<JWT>: restaurant group. Events: order.received, order.status_changed, order.rejected.
- ws /ws/owner/?token=<JWT>: restaurant group. Events: order.* above, bill_request.created, bill_request.status_changed.
- ws /ws/session/?t=<session_token>: customer group for one session. Events: order.status_changed, bill_request.status_changed.
Clients only receive events. Commands go through REST.

## Status error codes
- 403 RESTAURANT_NOT_ACCEPTING_ORDERS, with field status: PENDING_APPROVAL, REJECTED, SUSPENDED or RESTRICTED
- 409 INVALID_STATUS_TRANSITION (for example, approving an ACTIVE restaurant, or a registration attempt from a REJECTED restaurant)
- 403 REGISTRATION_REJECTED on any owner attempt to resubmit a registration
- 422 REASON_REQUIRED (reject or suspend without a reason)

## Error format
{ "error": { "code": "INVALID_TRANSITION", "message": "...", "fields": {} } }
