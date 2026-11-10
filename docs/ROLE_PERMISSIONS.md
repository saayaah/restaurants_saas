# Roles and Permissions

Roles: Owner and Kitchen (restaurant), Customer (anonymous, public), Super Admin (platform).

| Capability | Owner | Kitchen | Customer | Super Admin |
|---|---|---|---|---|
| View restaurant profile and settings | Yes | No | Public subset | Read |
| Edit profile, settings, ordering modes, bill-request toggle | Yes | No | No | No |
| Manage categories, items, tables, QR | Yes | No | No | No |
| Manage kitchen accounts | Yes | No | No | No |
| Place order (after OTP) | No | No | Yes | No |
| View orders | Own restaurant | Kitchen order screen only | Own order only | All (read) |
| RECEIVED → PREPARING | Yes | Yes | No | No |
| PREPARING → READY | Yes | Yes | No | No |
| READY → COMPLETED (triggers commission; D-025) | Yes | No | No | No |
| Reject order while RECEIVED (reason required) | Yes | No | No | No |
| Request Bill (when enabled) | No | No | Yes | No |
| View and update bill requests (PENDING → PROCESSING → COMPLETED) | Yes | No | Own session status | Read |
| Generate bill, record payment | Yes | No | No | Read |
| View order status history | Own restaurant | No | No | All (read) |
| View commission ledger and statements | Own restaurant | No | No | All restaurants |
| Submit settlement payment reference | Yes | No | No | No |
| Verify or reject settlement payment | No | No | No | Yes |
| Create commission adjustment (reason required) | No | No | No | Yes, audited |
| View own registration status | Yes | No | No | Yes |
| Approve or reject restaurant registration (reason on reject) | No | No | No | Yes |
| Suspend, reactivate, restrict restaurant (reason required) | No | No | No | Yes |
| Create and respond to support requests | Create and reply | No | No | Respond and close |
| View refunds (read-only; empty in V1) | No | No | No | Read |
| Dispute or resolve refunds | No | No | No | Not in V1 |
| Edit or delete any order, ledger, status history, support message or audit row | Never | Never | Never | Never |
| View audit log | No | No | No | Yes |
| See any customer phone number or OTP | Never | Never | Never | Never |
| See own full owner phone number | Yes | No | No | Yes (registration and reconsideration review only; every access logged) |
| View masked owner phone in listings, exports, reports | Own only | No | No | Yes |
| Export full owner phone number | Never | Never | Never | Never |
| Change owner phone number | Yes (secure OTP) | No | No | No |
| Submit RECONSIDERATION request (REJECTED restaurant) | Yes | No | No | No |
| Decide RECONSIDERATION request (approve or reject, reason required) | No | No | No | Yes |
| Reconsider a REJECTED registration (only via approved request) | No | No | No | Yes |
| Submit a new registration after rejection | No (contact support) | No | No | No |

Rules:
- Nobody, including Super Admin, can delete or edit historical records. Corrections are new rows.
- Every status change, rejection, bill-request change, status change by Super Admin and commission adjustment records the actor, role and timestamp.
- Owners never see other restaurants' data.
- Kitchen users see only the kitchen order screen: items, quantities, special instructions, table number, display number and order time. They see no bills, bill requests, payments, commission, support or other restaurant screens (D-024).
- Kitchen users cannot reject orders or mark them COMPLETED.
- Restaurant suspension or restriction does not affect commission ledger records.
- A PENDING_APPROVAL, REJECTED, SUSPENDED or RESTRICTED restaurant cannot accept orders, enforced in the backend (D-011).
- Owner phone numbers are never shown publicly or to other restaurants. Masked in owner views and all exports.
- Every access to a full owner phone number is recorded in PhoneAccessLog with administrator ID and timestamp.
- Owners of PENDING_APPROVAL restaurants can complete setup (profile, menu, tables, QR) but cannot accept orders.
