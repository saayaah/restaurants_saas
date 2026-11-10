# V2 Backlog (deferred from V1)

## Cancellation and refunds (D-012, D-023)
- Customer cancellation before preparation.
- Restaurant cancellation workflow beyond rejection.
- Refund processing: full and partial refunds.
- Refund records and Super Admin refund disputes (read-only monitoring is in V1 per D-011a, empty until refunds exist).
- Automated commission reversals (REVERSAL ledger entries).

## Extensibility in place
- Order statuses are defined in code, so CANCELLED or REFUNDED can be added without an enum migration.
- CommissionLedgerEntry.entry_type includes REVERSAL. No V1 code path writes it.
- Refunds will be a new append-only table referencing order and bill.
- Order status history already records every transition.

## Other deferred items
- Delivery address and location form (after dine-in MVP).
- Advanced Super Admin analytics and enterprise admin features (D-011 exclusions).
- Customer order history (not planned).
