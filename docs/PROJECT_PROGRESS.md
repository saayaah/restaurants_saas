# Project Progress

| Phase | Task | Status |
|---|---|---|
| 0 | Initial requirements, architecture, DB, API, roles, roadmap | COMPLETED |
| 0 | Order tracking and commission integrity (D-016 to D-023) | COMPLETED |
| 0 | D-012 confirmed for V1; cancellations and refunds deferred to V2 | CONFIRMED |
| 0 | D-013 simplified customer phone verification | CONFIRMED |
| 0 | D-011 restaurant registration approval and final rejection policy | CONFIRMED for V1 |
| 0 | D-013 customer phone verification | CONFIRMED |
| 0 | D-013b owner phone storage (labelled D-013 in approval message) | CONFIRMED for V1 |
| 0 | D-011 in-app reconsideration requests (RECONSIDERATION category) | CONFIRMED for V1 |
| 0 | D-011b Super Admin access to full owner phone, logged | CONFIRMED for V1 |
| 0 | D-013a: expired attempts cleared on access and by inline cleanup query (Option A) | APPROVED |
| 0 | D-015 bill request confirmed | CONFIRMED |
| 0 | D-011 Super Admin scope confirmed (refund monitoring held as D-011a) | CONFIRMED except D-011a |
| 0 | D-011a: refund monitoring in Super Admin | CONFIRMED read-only |
| 0 | Kitchen role limited to order screen, PREPARING and READY only (D-024) | CONFIRMED by owner |
| 0 | D-025: only the owner marks COMPLETED | CONFIRMED |
| 0 | Owner approval of Phase 0 documents | COMPLETED |
| 1 | Backend foundation: Django settings from env, Supabase PostgreSQL via DATABASE_URL, custom User model, health check, OpenAPI docs, tests | WRITTEN, NOT RUN in the authoring environment (no network, no Windows) |
| 1 | Frontend foundation: Vite, React, TypeScript, Tailwind, router, API client, layouts, placeholder screens | WRITTEN, NOT BUILT in the authoring environment |
| 1 | Run on owner's Windows machine: migrate, test, runserver, npm run build, npm run dev | COMPLETED by owner (tests passed; migrations applied) |
| 1 | Git repository initialised and first commit | NOT STARTED |
| 2 | Backend: login, registration with verification, restaurant status and approval, roles, reconsideration, staff accounts, tenant isolation tests | WRITTEN, NOT RUN (run tests on owner's machine) |
| 2 | Frontend: login, registration, staff activation, owner status and staff pages, Super Admin registration and reconsideration screens | WRITTEN, NOT BUILT (run npm run build on owner's machine) |
| 2 | Open: abandoned owner registration cleanup (see docs/PHASE2_NOTES.md) | PROPOSED, needs decision |
| 7 | Super Admin and commission | NOT STARTED (awaiting Phase 2 and approval to proceed) |

Tests: Phase 1 backend tests written (apps/core/tests.py: public health check, no error leakage). Not yet executed.
Open items: none. All Phase 0 decisions are confirmed.
Next task: Git commit of Phase 1, then Phase 2 when approved.


## Phase 3: restaurant setup
| Task | Status |
|---|---|
| Backend: profile and settings, categories, items with paise prices, option groups, tables, shared QR, public read-only menu, tests | WRITTEN, NOT RUN |
| Frontend: settings, menu editor, tables and QR (print and regenerate) | WRITTEN, NOT BUILT |
| Food image upload (needs Supabase Storage) | DEFERRED, see docs/PHASE3_NOTES.md |
| Delivery address form | DEFERRED (D-009) |


## Phase 4: customer ordering
| Task | Status |
|---|---|
| Backend: phone checks (one per order), dining sessions, server-side pricing, order creation, order tracking, tests | WRITTEN, NOT RUN |
| Frontend: menu with options, cart, checkout with phone code, order status | WRITTEN, NOT BUILT |
| Self-service session decision, delivery refusal, order token in address | FLAGGED FOR REVIEW, see docs/PHASE4_NOTES.md |


## Session rework (analysis only, 2026-11-10)
| Task | Status |
|---|---|
| Decisions D-026 to D-031 recorded; D-014 corrected; D-008 and D-013 clarified | DONE |
| D-032 self-service and sessions | OPEN |
| Contradictions identified (C1 to C11) | DONE, see docs/SESSION_IMPLEMENTATION_PLAN.md |
| Implementation plan | AWAITING APPROVAL |
| Application code changes | NOT STARTED (by instruction) |


## Session rework (final requirement, 2026-11-10)
| Task | Status |
|---|---|
| Inspect code and decisions; identify conflicts C1 to C15 | DONE, see docs/SESSION_REWORK_PLAN_V2.md |
| Decision records D-041 to D-051 proposed; D-027 superseded; D-028 amended | DONE, awaiting approval |
| Plan v2 written; v1 marked partly superseded | DONE |
| Application code changes | NOT STARTED (awaiting approval) |
| Open: D-032 self-service, decisions in plan section 15 | OPEN |

## Session rework: implementation (approved 2026-11-10)
| Task | Status |
|---|---|
| Decisions D-032, D-041 to D-051 confirmed | DONE |
| Backend: sessions (one per guest per table, restaurant-scoped self-service), HttpOnly cookie, identity HMAC with DINING_IDENTITY_KEY, restore rules, idempotent orders, Origin check, expiry command, owner session view, table cleaned rule, tests | WRITTEN, NOT RUN |
| Frontend: cart with restore-first checkout, session page with all orders, owner guest sessions page, table occupancy and mark cleaned | WRITTEN, NOT BUILT |
| Local database reset and new migrations (dining, customers, ordering, tables) | OWNER TO RUN |
| Phase 5 (kitchen) and Phase 6 (bills, closing sessions) | NOT STARTED |

## Phase 5: kitchen and live updates
| Task | Status |
|---|---|
| Backend: status rules by role, history, kitchen and owner endpoints, WebSocket consumers (kitchen, session), tests | WRITTEN, NOT RUN |
| Frontend: live kitchen screen with actions, socket feed with polling fallback, WebSocket proxy | WRITTEN, NOT BUILT |
| Postgres-based channel layer for production (D-006) | OPEN, to choose and verify before go-live |
| Live updates on guest session page | DEFERRED (polling for now) |
