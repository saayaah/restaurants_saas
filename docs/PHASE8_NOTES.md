# Phase 8 notes: security and testing

## Built in this step
- **Login protection:** 5 wrong passwords lock a phone number for 15 minutes, even against the correct password. 30 failures from one address lock that address. Phone numbers are stored only as hashes. The lock message never says whether the account exists.
- **Permanent records (enforced by the database):** once written, rows in these tables cannot be changed or deleted, even by direct database access through the app:
  - audit log
  - phone-access log (Super Admin views of owner phone numbers)
  - restaurant status history
  - order status history
  - counter payments
  - commission ledger
  Attempts are refused with a clear message. Corrections are new rows, as the decision log requires.
- **Access checks across the app:** another restaurant's owner is refused on every screen that acts on one record. Kitchen staff are refused on every owner screen and on the Super Admin screens. Anonymous visitors are refused on owner screens.
- **Hardening that is safe in development:** cookies and referrer policy.

## Setup change
Run once, from `backend`:
    python manage.py createcachetable
    python manage.py migrate
The login counters are stored in the database cache table.

## Still needed before go-live (Phase 9 or an outside review)
1. **Production settings:** DEBUG off, HTTPS only, HSTS, secure cookies on, allowed hosts set. Check with `python manage.py check --deploy`.
2. **Dependency scan:** run an automated vulnerability scan on the Python and npm packages.
3. **Outside security review:** a professional review or penetration test before real customers use the app.
4. **Rate limits at the edge:** limit requests per address at the hosting provider, in addition to the app's login limits.
5. **Backups and restore test:** a restore must be tested, not just a backup taken (Phase 9).
6. **Logging:** check that no log line contains a phone number, code, token or password. Confirmed for the code paths written so far; re-check after deployment.
