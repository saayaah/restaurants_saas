> SUPERSEDED on 2026-11-10 by docs/SESSION_REWORK_PLAN_V2.md and decisions D-041 to D-051. Phone code per session (not per order), cookie-based session, several sessions per table, and no order tokens in the URL now apply.

# Phase 4 notes: customer ordering

## Built
- QR menu page with search, item details, option groups (required, min and max choices), quantities, sold-out handling.
- Cart kept in the browser per restaurant. It stores choices only, never prices.
- Server-side pricing on every cart change and at checkout. Client totals are never trusted.
- Table number entered by the customer for dine-in. The backend checks it belongs to this restaurant and is active (D-002).
- [SUPERSEDED 2026-11-10] One phone code per order. The corrected rule is one code per dining session (D-014, D-031). See docs/SESSION_IMPLEMENTATION_PLAN.md. Codes last 5 minutes, lock after 5 wrong tries, one resend per minute, three sends at most. The check is single use and tied to one restaurant.
- Phone number and code are cleared after a successful check. Expired checks are cleared on the next request (D-013a).
- Order creation in one database transaction: check, price, table, session, order and items are saved together, or nothing is saved.
- Each order gets a server-generated UUID (D-017) and a per-restaurant display number.
- Dine-in orders are linked to the table's open dining session. One open session per table, enforced by the database.
- Order tracking page. The customer receives a one-time order token; only its hash is stored.
- Orders are only accepted when the restaurant is ACTIVE, accepting orders, and offers the chosen mode (D-010, D-011).

## Decisions made while building (please review)
1. **Self-service orders have no table and no dining session.** The spec asks every order to belong to a session. Self-service has no table, so this is the only exception. Tell me if you want self-service to open a session too.
2. **Delivery is refused** with MODE_NOT_AVAILABLE_YET until the address form is built (D-009).
3. **The order token is in the page address** (`?t=...`). It lets the customer return to their order, but it can appear in browser history or screenshots. Acceptable for V1; if you'd rather avoid it, we can store it in the browser instead.
4. **Status updates use polling every 10 seconds.** Phase 5 replaces this with live WebSocket updates.
5. **No prices or totals are stored from the browser.** Totals shown on the cart page come from the server's last check. The final total is the server's figure saved at order time.

## Not in this phase
- Kitchen status changes and live updates (Phase 5).
- Bills, Request Bill and session closing (Phase 6).
- Commission entries on completed orders (Phase 7).
- Food images, delivery address form (deferred).
- Database protection against changing order history (Phase 8).

## Known limits (before go-live)
- Customer phone checks are not rate-limited across different checks for the same phone number. A determined person could request many codes. Add a per-restaurant or per-IP limit before go-live.
- The SMS sender is still the development console sender or a disabled sender until a provider is chosen (D-005).


## Status after 2026-11-10 review
The current code verifies a phone for every order. That contradicts the corrected D-014. The rework is planned in docs/SESSION_IMPLEMENTATION_PLAN.md and is awaiting approval.
