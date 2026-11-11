# Development Roadmap

Each phase ends with passing tests and owner approval before the next phase starts.

| Phase | Goal | Done when |
|---|---|---|
| 0 | Requirements and architecture | Docs approved (current, updated for order tracking) |
| 1 | Foundation: Django, React, Supabase PostgreSQL, health check, app shell, DB role setup | Both apps run; migrations apply |
| 2 | Accounts, tenancy and registration approval: phone + email registration, JWT, memberships, owner/kitchen roles, PENDING_APPROVAL status, super admin approve and reject | Tenant isolation tests pass; pending restaurants cannot accept orders |
| 3 | Restaurant setup: profile, settings, categories, items, images, modifiers, tables, shared QR | Owner builds a full menu; QR resolves |
| 4 | Customer app and order record: QR page, menu, cart, table validation, OTP once per dining session (D-014 corrected), server-generated order ID and display number, order saved to central DB | Order records created; totals recalculated by backend; phone not stored |
| 5 | Kitchen and status history: live WebSocket queue, RECEIVED → PREPARING → READY → COMPLETED, owner rejection with reason while RECEIVED, status history with actor and timestamp | Live updates work; every change audited; invalid transitions refused |
| 6 | Bills and bill requests: consolidated bill, counter payment, Request Bill button with owner status flow (D-015), live updates | Bill totals correct; orders locked after bill issue; one open bill request per session |
| 7 | Super Admin and commission (D-011): overview, registration approval and rejection, activation, suspension, reactivation, order monitoring, append-only commission ledger, one ₹1 COMMISSION entry on COMPLETED, statements, settlement verification, support requests, audit log | Each completed order has exactly one ₹1 entry; reconciliation matches; admin statistics match database |
| 8 | Testing and security hardening: tenant isolation, immutability (trigger tests), commission tests (no duplicates, no commission for REJECTED or unfinished orders), permission tests | All critical tests pass |
| 9 | Deployment and smoke test | Live smoke test passes |

## Gates
- Phase 7 cannot start until D-011, D-013 and D-015 are CONFIRMED (done). D-011a is CONFIRMED (read-only).
- Phase 4 uses D-013 and D-013a: phone numbers are cleared on success and on expiry by the inline cleanup query. Phase 4 has no remaining phone-handling gate.
- Phase 4 records orders. D-013a is approved, so it no longer blocks Phase 4.
- Immutability triggers and the restricted DB role are set up in Phase 1 and tested in Phase 8.

Deferred to V2: cancellations, refunds, refund disputes, commission reversals, advanced analytics (see V2_BACKLOG.md). Also deferred: delivery address form (after Phase 6). Not planned: customer order history.


## Session rework (approved direction, 2026-11-10)
Phase 4 is reopened for a session rework before Phase 5. See docs/SESSION_IMPLEMENTATION_PLAN.md. No application code changes until the plan is approved.
