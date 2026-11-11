# Product Requirements

## 1. Product summary
A multi-tenant SaaS where each restaurant location is an independent tenant. Customers order through a shared QR code at the table and pay at the counter. There is no online payment in v1.

## 2. Actors
- **Restaurant owner:** full control of their restaurant tenant.
- **Kitchen staff:** sees and advances orders. Nothing else.
- **Customer:** anonymous. Scans the QR code, orders, views the bill. No account and no stored personal details.
- **Platform super admin:** scope to be confirmed (see DECISION_LOG, D-011).

## 3. Business rules
- Registration is free. No monthly subscription in v1.
- A **commissionable order** is one that reaches COMPLETED. Each completed order creates exactly one commission entry of ₹1 (D-016). RECEIVED, PREPARING, READY and REJECTED orders generate no commission.
- Settlement runs weekly, Monday to Sunday.
- Restaurants get a 3-day grace period after a statement is issued. Unpaid restaurants can have new order acceptance restricted.
- Cancellations, refunds, refund disputes and commission reversals are deferred to V2 (D-012).

## 4. Owner dashboard (complete)
1. Overview.
2. Restaurant profile, logo and description.
3. Settings: enable or disable ordering modes (dine-in, self-service, delivery) and other operating options.
4. Categories: create, edit, deactivate.
5. Food items: create, edit, price, description, availability, images (placeholder until uploaded), customization options and add-ons.
6. Tables: add, rename, activate/deactivate, view status and sessions.
7. Shared QR: view, download, print, regenerate (authorized action only).
8. Orders: incoming list, detail, status management.
9. Dining sessions: active sessions, consolidated bill, close session after payment.
10. Billing: generate bill, record counter payment, mark paid.
11. Commission statements: view ledger and weekly statements, submit payment reference.
12. Staff (kitchen accounts): create and deactivate kitchen logins.

## 5. Kitchen interface
- Live list of orders with status: received, preparing, completed.
- Each card shows items, quantities, special instructions, table number and order time.
- Large text, minimal navigation.
- Updates arrive live over WebSocket.

## 6. Customer application
- Mobile-first, opened from the shared QR URL.
- Browse categories, search, view food details, customize, add to cart, edit cart.
- Choose an ordering mode the restaurant has enabled.
- Enter the physical table number. The backend validates it.
- Confirm each order with a phone OTP, delivered by SMS through a free-tier gateway.
- Order confirmation and live status (received, preparing, completed).
- View the bill for the active session.
- No order history and no retrieval of past orders in v1.

## 7. Registration and identity
- Owners register with a phone number, which is verified by OTP.
- A verified email is also required.
- Customers verify a phone number once per dining session (D-014 as corrected, D-031). The raw number is not stored; a keyed HMAC is held in the session until it completes or expires (D-028).

## 8. Delivery (deferred)
Address and location form only. Built after the dine-in MVP.

## 9. Out of scope for v1
Online payments, customer accounts, order history, diner data storage, Docker, Redis, Celery, paid SMS providers.

## 10. Acceptance highlights
- Restaurant A cannot read or change Restaurant B's data.
- Backend recalculates all prices and totals.
- Unavailable items and inactive tables cannot be ordered.
- Each successful order creates exactly one commission entry.
- Kitchen status changes appear on screen without refresh.


## Order tracking and commission integrity (V1)
- Every order has a server-generated UUID, a per-restaurant display number, a restaurant ID and a dining session ID, stored in the central database.
- Order statuses: RECEIVED, PREPARING, READY, COMPLETED, REJECTED (D-022).
- Owners may reject an order only while RECEIVED, with a recorded reason. After PREPARING, the order cannot be cancelled through the application.
- Commission: ₹1 per order that reaches COMPLETED, exactly one entry per completed order, enforced by the database (D-016).
- Restaurants cannot delete orders or edit commission or history. Every change is audited with user and timestamp (D-019).
- Super admin sees, per restaurant and platform-wide: total received, completed, rejected, in progress, commissionable orders, commission generated, paid and outstanding. Super admin has full read access to order, status and ledger history (D-020).
- Phone OTP is required once to establish or restore a dining session, not for every order (D-014 corrected, D-031).
- Commission is calculated by the backend only.

## Deferred to V2
Cancellation, refunds, refund disputes and commission reversals. See docs/V2_BACKLOG.md.


## V1 confirmations (D-011, D-013, D-015) — supersede earlier text
- Phone: OTP required for every order. The number is discarded after verification. No HMAC or 24-hour retention (superseded by the simplified D-013 below).
- Request Bill: customer button, only when the restaurant has enabled it. Notifies the owner dashboard with table number, session, all orders and accumulated total. Owner moves the request PENDING → PROCESSING → COMPLETED. Customer sees status live.
- Super Admin V1: platform overview, registration approval and rejection, activation, suspension and reactivation, order monitoring (read), commission tracking and statements, commission payment verification, support requests. Advanced analytics and enterprise administration are excluded.
- Super Admin refund monitoring: read-only (D-011a). Disputes not in V1. Shows an empty state until V2 adds refunds.
- Restaurant registration requires Super Admin approval before accepting orders.


## Kitchen interface (D-024) — supersedes earlier kitchen text
- The kitchen user sees one screen: the list of orders to prepare.
- Each order shows items, quantities, special instructions, table number, display number and order time.
- Kitchen can do exactly two things: mark an order as started (PREPARING) and mark it as finished preparing (READY).
- Kitchen cannot reject orders, mark orders COMPLETED, or see anything else in the restaurant dashboard.
- Live updates arrive over WebSocket so the kitchen screen stays current.
- Moving READY → COMPLETED is owner only (D-025).


## Customer phone verification (D-013, simplified V1) — supersedes earlier phone text
- Phone number is entered at checkout only to confirm an order.
- Flow: enter phone, receive OTP, enter OTP, backend verifies, customer confirms order.
- OTP expires after 5 minutes. After 5 wrong entries the attempt is locked. Resend is allowed after 60 seconds, up to 3 sends per attempt.
- Phone number and OTP are discarded after successful verification.
- No customer accounts, profiles, HMAC storage, 24-hour retention or scheduled cleanup for phone data.
- Restaurant order counting and commission use order IDs and the central ledger only.


## Restaurant registration approval (D-011, CONFIRMED)
- Owner registers. Restaurant is PENDING_APPROVAL.
- Owner can log in, see status, and complete setup. Owner cannot accept orders.
- Super Admin reviews the registration and approves (ACTIVE) or rejects (REJECTED, reason required).
- Only ACTIVE restaurants accept new orders. PENDING_APPROVAL, REJECTED and SUSPENDED restaurants (and RESTRICTED in Phase 7) are blocked by the backend.
- Rejected restaurants are terminal in V1; the owner contacts support.


## Owner phone and rejection policy (CONFIRMED for V1)
- Owner phone number: stored permanently as the login identity. Used for password login, OTP recovery and secure changes. Unique among active accounts. Masked in all views except the owner's own profile. Never public.
- Customer phone number: used for OTP verification. The raw number is discarded after success; a keyed HMAC is kept only inside the dining session (D-013, D-028).
- Rejection is final in V1. The owner requests reconsideration from platform support. Only Super Admin can change a REJECTED registration. Rejection reason and decision time are recorded.


## Reconsideration and owner phone access (CONFIRMED for V1)
- A rejected owner submits an in-app RECONSIDERATION request. No new registration is created.
- Super Admin approves or rejects, with a reason. Approval updates the existing restaurant record. The decision, reason and timestamp are recorded.
- Only Super Admin can change a REJECTED restaurant's status.
- Super Admin can view a full owner phone number during registration review only. Every access is logged with administrator ID and timestamp.
- Owner phone numbers are masked in listings, dashboards, support threads and exports, and never shown publicly.


## Dining session rules (CONFIRMED 2026-11-10, D-026 to D-031)
- One shared QR per restaurant. Customers enter their table number; the backend validates it.
- One ACTIVE dining session per table. All orders during that session belong to it.
- Phone OTP is required once to establish or restore a session. Later orders use the session token.
- Sessions expire 24 hours after last activity, and are checked on every request.
- Completion happens through the billing workflow (Phase 6). Cancelled sessions are not in V1.
- Customers see only their own active session's orders. No history after the session ends.
- Self-service ordering and sessions: OPEN (D-032).
