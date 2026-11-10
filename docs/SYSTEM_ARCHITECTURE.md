# System Architecture

## Overview
A modular monolith. One Django project with focused apps, one React single-page app, and one PostgreSQL database hosted on Supabase.

## Components
- **Frontend (React, TypeScript, Vite, Tailwind, React Router):** customer pages, owner dashboard, kitchen view. One centralized API client.
- **Backend (Django, Django REST Framework):** REST API for all reads and writes, JWT authentication, role-based permissions.
- **Real-time (Django Channels):** WebSocket consumer for kitchen order updates. The channel layer is Postgres-based, so Redis is not needed. It is a deliberate trade-off (see D-006).
- **Database (Supabase PostgreSQL):** primary store, accessed through the Django ORM.
- **Storage (Supabase Storage):** restaurant logos and food images, behind a storage adapter kept separate from business logic.
- **SMS (free-tier gateway):** sends OTP codes for customer order confirmation and owner phone verification. Provider chosen in Phase 1 after a per-region cost check (see D-005).
- **Email:** sends owner email verification.

## Backend apps
accounts, restaurants, menu, tables, ordering, dining, billing, commissions, notifications, realtime, platform_admin (scope pending).

## Request flows
1. **Owner request:** JWT → user → restaurant membership → the restaurant ID comes from the membership, never from the request body.
2. **Customer request:** QR token → restaurant (public, read-only) → table number validated against that restaurant → order created inside a DB transaction.
3. **Order placed:** the order is saved, then a WebSocket event is broadcast to the restaurant's kitchen group.
4. **Kitchen status change:** REST call to update status → status history row written → event broadcast.
5. **Bill and commission:** when the final bill is generated, the order becomes successful, and a commission ledger row is inserted in the same transaction. A unique constraint prevents duplicates.

## Commission integrity (D-016 to D-023)
- Every confirmed order is written to the central database with a server-generated UUID and the restaurant and session IDs.
- Commission entries are created by the backend when an order reaches COMPLETED, in the same transaction as the status change. The frontend cannot create or change them.
- The commission ledger, status history and audit log are append-only. Database triggers block UPDATE and DELETE. The application runs under a restricted database role without DELETE rights on these tables.
- Corrections are adjustment rows created by super admin. Reversal rows are reserved for V2 (see V2_BACKLOG.md).
- Super admin reads all restaurants' data through a separate admin API namespace (/admin/...).

## Security
- Tenant isolation enforced by a scoped queryset helper and automated tests.
- Prices, totals and commission amounts computed only on the backend.
- Secrets stored in environment variables. Env files never committed.
- WebSocket connections authenticated with the same JWT and limited to the user's restaurant group.

## Hosting (target)
Free or low-cost tiers. Final hosting decision in Phase 9.
