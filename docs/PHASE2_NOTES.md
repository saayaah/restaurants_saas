# Phase 2 notes: accounts, tenancy, roles and registration approval

## What was built
- Login with phone and password, returning JWT access (15 min) and refresh (7 days) tokens.
- Owner registration: phone and email verification codes, then Super Admin review.
- Restaurant status rules enforced in one service (change_status), with history and audit log.
- Kitchen staff accounts created by the owner; staff verify their phone and choose a password.
- Reconsideration of rejected registrations through in-app support requests.
- Super Admin: registration list and detail, approve, reject, suspend, reactivate, reconsideration decisions, and logged access to full owner phone numbers.
- Tenant isolation: owner endpoints take the restaurant from the membership only, never from the request.
- Super Admin account created with a management command (never through the public API).

## Rules implemented (see DECISION_LOG)
- D-011: approval required before operating; rejection final; reconsideration by Super Admin only.
- D-011b: full owner phone visible to Super Admin only, every access logged with ID and time.
- D-013 / D-013b: verification codes expire after 5 minutes, lock after 5 wrong attempts, one resend per minute, single use, stored hashed.

## Known limitations (to address before production)
1. **Development code printing.** ConsoleSender prints codes to the terminal. It refuses to run unless DEBUG is on. This is an exception to "never log OTPs" and is for local development only. Production must set OTP_SENDER to a real provider (D-005).
2. **No login throttling yet.** Repeated wrong passwords are not limited. Add rate limiting on /auth/login/ before go-live.
3. **Account existence is visible.** Registration says "cannot be used" when a phone or email is taken, which reveals that an account exists. Accepted for V1 to keep the owner's path clear; revisit if abuse appears.
4. **Abandoned owner registrations stay.** An owner who never verifies keeps a pending account and phone number. Needs a decision on cleanup (see open item below).
5. **No logout blacklist.** Logout is client-side (discard tokens). Server-side revocation is a later addition.
6. **Staff deactivation** is not built. The owner cannot yet remove kitchen access; the membership is_active flag exists for this.
7. **Tokens in browser storage.** The web app keeps tokens in localStorage, which is exposed to any script injected into the page. Acceptable for V1 with strict content rules; moving to httpOnly cookies is a later option.

## Open item for owner decision (D-016a)
Abandoned owner registrations: should unverified owner accounts and their pending restaurants be deleted after a set period (for example 7 days)? The owner phone is not yet verified, so it is not a customer number, but it is still personal data. Proposed: delete unverified owner registrations after 7 days, through a scheduled job decided separately.
