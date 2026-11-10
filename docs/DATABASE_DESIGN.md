# Database Design (PostgreSQL via Django ORM)

## Conventions
- UUID primary keys on every table.
- created_at on every table. updated_at only on mutable tables (restaurant profile, menu, tables, users).
- Money in integer paise. ₹1 = 100 paise.
- Every restaurant-owned row has restaurant_id. Queries always scope by it.
- All foreign keys use on_delete=PROTECT. Nothing cascades.

## Immutability layer (D-018, D-019)
These tables are append-only. The application database role has INSERT and SELECT only. Database triggers reject UPDATE and DELETE, so the rule holds even if application code is wrong.
- order_status_history
- commission_ledger_entry
- audit_log
- settlement_payment (status changes allowed only by super admin, each change logged to audit_log)
- restaurant_status_history
- support_message
- Refund tables do not exist in V1 (deferred to V2, see V2_BACKLOG.md).

Order rows are not deleted. Their totals are locked once a bill is issued.

## Entities

**User:** custom model. phone (E.164, owner login identity, D-013b; partial unique index where is_active), phone_verified_at, email (unique, verified_at), password, is_active, is_platform_admin. Customers never have a User row.

**OwnerOtpChallenge (D-013b):** id, user (FK), purpose (PHONE_CHANGE, RECOVERY), target_phone (E.164, needed only for the change flow), code_hash, attempts, expires_at (5 minutes), used_at, created_at. Deleted after use. Separate from PhoneVerificationAttempt.

**Restaurant:** name, description, contact_phone, contact_email, logo_url, status (PENDING_APPROVAL, ACTIVE, RESTRICTED, SUSPENDED, REJECTED; default PENDING_APPROVAL), accepts_orders (bool), enabled_modes (JSON), bill_request_enabled (bool), display_sequence_counter, submitted_at, decided_at, decided_by (Super Admin, nullable), rejection_reason (required when REJECTED), suspension_reason (required when SUSPENDED or RESTRICTED).
- Check constraint: status = ACTIVE is required for accepts_orders to take effect. The order service checks status before creating any order.
- Restaurant row is locked (select_for_update) when an order is created, so a suspension cannot race an order placement.

**RestaurantStatusHistory (append-only):** restaurant, from_status, to_status, actor (Super Admin), reason, changed_at. Records every approval, rejection, suspension, restriction and reactivation. Allowed transitions are enforced in code (see DECISION_LOG D-011).

**RestaurantMembership:** user, restaurant, role (OWNER, KITCHEN), is_active. Unique (user, restaurant).

**RestaurantQR:** restaurant, token (unique, opaque), is_active. Partial unique index: one active row per restaurant.

**Table:** restaurant, number, is_active. Unique (restaurant, number) where active.

**Category, MenuItem, ModifierGroup, ModifierOption:** as before. Menu edits never change historical order snapshots.

**DiningSession:** restaurant, table, status (OPEN, BILL_ISSUED, PAID, CLOSED), opened_at, closed_at. Partial unique index: one OPEN session per table.

**Order:**
- id (UUID, server-generated, D-017)
- restaurant (FK), dining_session (FK), table (FK)
- display_number (per restaurant, sequential, shown to kitchen)
- mode, status (RECEIVED, PREPARING, READY, COMPLETED, REJECTED)
- subtotal_paise, total_paise (locked after bill issued)
- phone_verified_at (timestamp only; no phone number, D-013)
- created_at, accepted_at (PREPARING), ready_at, completed_at
- Status is stored as a string validated against a list defined in code (D-023), so V2 statuses can be added without an enum migration.
- Rejection fields: rejected_at, rejection_reason (required when REJECTED).
- commission_generated_at (set when COMPLETED).

**OrderItem:** order, menu_item (nullable), item_name_snapshot, unit_price_paise_snapshot, quantity, special_instructions, line_total_paise.

**OrderModifier:** order_item, option (nullable), name_snapshot, price_paise_snapshot.

**OrderStatusHistory (append-only):** order, from_status, to_status, changed_by (user, nullable for system), actor_role (OWNER, KITCHEN, SYSTEM), reason, changed_at.

**Bill:** restaurant, session, total_paise, status (ISSUED, PAID, VOID), issued_at, issued_by. Voiding a bill is allowed only before any payment and creates an audit entry.

**Payment:** bill, amount_paise, method (CASH, CARD, UPI_COUNTER), recorded_by, recorded_at. Append-only.

**CommissionLedgerEntry (append-only, D-016, D-018):**
- id, restaurant, order (nullable for adjustments), entry_type (COMMISSION, ADJUSTMENT; REVERSAL reserved for V2, not written in V1)
- amount_paise (+100 for COMMISSION, signed value for ADJUSTMENT)
- reference_entry (FK, used by REVERSAL in V2)
- reason, created_by (system or super admin), created_at
- Constraints: unique (order) where entry_type = COMMISSION; unique (reference_entry) where entry_type = REVERSAL. These make duplicate commissions and double reversals impossible at the database level.

**CommissionStatement:** restaurant, period_start, period_end (Mon to Sun), net_commission_paise, paid_paise, outstanding_paise, status (OPEN, PAYMENT_SUBMITTED, PAID, OVERDUE), due_at. Statement totals are recomputed from the ledger and stored as a snapshot when issued. The snapshot is never edited.

**SettlementPayment:** statement, amount_paise, reference (unique per restaurant), status (SUBMITTED, VERIFIED, REJECTED), submitted_by, submitted_at, verified_by, verified_at.

**AuditLog (append-only):** actor (user, nullable for system), actor_role, restaurant (nullable), action, entity_type, entity_id, before (JSON), after (JSON), reason, ip_address (optional), created_at.

**PhoneVerificationAttempt (D-013, D-013a):**
- Sensitive fields (cleared when expired or verified): phone, code_hash.
- Non-personal metadata (kept): id (UUID), restaurant, attempts, sends, last_sent_at, expires_at (created + 5 minutes), status (PENDING, VERIFIED, LOCKED, EXPIRED), verified_at, used_at, created_at.
- Status values are stored as strings validated in code.

Cleanup query (D-013a, run inline at the start of each verification endpoint, bounded batch):
  UPDATE phone_verification_attempt
  SET phone = NULL, code_hash = NULL, status = 'EXPIRED'
  WHERE id IN (
    SELECT id FROM phone_verification_attempt
    WHERE expires_at < now() AND (phone IS NOT NULL OR code_hash IS NOT NULL)
    LIMIT 100
  );
Also applied to a specific attempt before it is read, so an expired attempt never returns sensitive data.

Verified attempts: phone and code_hash are NULL, verified_at is set. used_at is set when the token is consumed. No account, no profile, no HMAC, no 24-hour retention.

**BillRequest:** restaurant, dining_session, status (PENDING, PROCESSING, COMPLETED), requested_at, processing_at, completed_at, handled_by. Partial unique index: one open (PENDING or PROCESSING) request per session (D-015).

**SupportRequest:** restaurant, created_by (owner), category (GENERAL, RECONSIDERATION), subject, body, status (OPEN, IN_PROGRESS, CLOSED), decision (NONE, APPROVED, REJECTED), decision_reason, decided_by (Super Admin, nullable), decided_at, created_at. A RECONSIDERATION request never creates a Restaurant, User or membership row. **SupportMessage:** support_request, author (owner or Super Admin), body, created_at. Append-only.

**Registration review:** the Super Admin reads the Restaurant row and its owner membership. Approval and rejection are recorded in RestaurantStatusHistory.

**PhoneAccessLog (D-011b, append-only):** id, administrator (User FK), restaurant (FK), owner_user (FK), screen (REGISTRATION_REVIEW, RECONSIDERATION_REVIEW), request_id, accessed_at. Written every time a full owner phone is returned. No update or delete.

## Dashboard statistics (computed from the database, D-020)
Per restaurant:
- Total orders received: all orders, including rejected.
- Completed: status COMPLETED.
- Rejected: status REJECTED.
- In progress: RECEIVED, PREPARING, READY.
- Eligible commissionable orders: count of COMMISSION entries.
- Commission generated: sum of COMMISSION entries.
- Commission already paid: sum of verified SettlementPayment.
- Adjustments: sum of ADJUSTMENT entries.
- Outstanding: commission generated plus adjustments minus paid.

Platform-wide: the same figures summed across restaurants.

## Registration and status enforcement (D-011)
- Owner registration creates User, Restaurant (PENDING_APPROVAL) and RestaurantMembership (OWNER) in one transaction.
- Allowed status transitions are enforced in code: PENDING_APPROVAL → ACTIVE, PENDING_APPROVAL → REJECTED, REJECTED → PENDING_APPROVAL or ACTIVE (Super Admin only), ACTIVE ↔ SUSPENDED, ACTIVE ↔ RESTRICTED.
- Restaurant status is checked by the backend in: order creation, cart validation, public menu ordering, bill-request creation and kitchen order acceptance. Frontend checks are display-only.
- Owner can read their restaurant's status and rejection or suspension reason. Nothing else about the decision is hidden from the owner.
- Full owner phone is returned only by the registration-review and reconsideration-review endpoints, and each call inserts a PhoneAccessLog row in the same transaction. Otherwise phone numbers are masked.
- REJECTED restaurants: a new registration cannot be created while the rejected record exists. Reconsideration uses SupportRequest category RECONSIDERATION and updates the existing restaurant row.
- Restaurant rejection fields: rejection_reason, decided_at, decided_by. Written to RestaurantStatusHistory and audit_log.

## V1 Super Admin and bill-request notes
- Restaurant status changes (approve, reject, suspend, restrict, reactivate) are recorded in RestaurantStatusHistory and audit_log.
- Commission tables are unaffected by restaurant status or bill-request settings.
- Refund monitoring is not modelled in V1 pending D-011a.

## Key constraints
- One active QR per restaurant.
- One OPEN session per table.
- One open BillRequest per session.
- Unique active table number per restaurant.
- Unique COMMISSION entry per order (exactly one per completed order).
- Unique REVERSAL per commission entry (in place for V2).
- Unique settlement reference per restaurant.

## Transactions
Order placement, status changes, bill issuing, rejection and commission creation each run in transaction.atomic(). Session and order rows use select_for_update when status changes.

## Indexes
restaurant_id on all owned tables; (restaurant, status, created_at) on orders; (dining_session) on orders; (restaurant, created_at) on ledger; (restaurant, created_at) on audit_log.
