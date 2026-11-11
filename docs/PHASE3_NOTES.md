# Phase 3 notes: restaurant setup

## Built
- Restaurant profile (name, description) and settings: ordering modes, Request Bill toggle, accept-orders switch (D-010, D-015).
- Owner can complete setup while the restaurant is still pending approval. Customers still cannot order until the restaurant is ACTIVE.
- Categories: create, rename, reorder, hide and show. Duplicate names are refused. Categories are hidden, not deleted.
- Items: create, edit name, description and price, mark sold out, hide and show. Prices are entered in rupees and stored in paise. Range ₹1 to ₹50,000.
- Option groups and options on items (for example Spice level, Add-ons), with min and max choices, required flag, extra prices and availability.
- Tables: add, normalise numbers (trimmed, upper case), deactivate and reactivate. Only one active table may use a number. A deactivated number can be reused.
- One shared QR code per restaurant (D-002). Printable. Regenerating it stops the old code working at once.
- Public read-only menu at /api/v1/public/r/{token}/menu/ so the QR can be tested now. It shows only active categories, items and options, and never exposes owner or commission data.
- Tenant isolation tests: owners cannot read or change another restaurant's items, options, tables or categories.

## Deferred (not in this phase)
- **Food image upload.** Needs Supabase Storage configured, and a storage adapter kept separate from business rules. Planned as its own step.
- **Delivery address and location form.** Built later (D-009).
- **Customer ordering** and cart, which are Phase 4.
- **Staff roles other than owner and kitchen.** Not planned.

## Rules to remember
- The QR code contains only the restaurant token. Table numbers are typed by the customer and checked by the backend when ordering (Phase 4).
- Menu prices are always read from the database. Phase 4 must never trust a price sent by the browser.
- Item and option removal is by deactivation only, so existing order history stays intact.
