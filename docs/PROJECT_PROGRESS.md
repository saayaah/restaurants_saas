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
