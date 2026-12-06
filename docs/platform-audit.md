# Platform status and security audit

## Assessment

This is an early prototype, **not a production-ready coding-teaching platform**.
There is currently no admin dashboard UI. The API has admin-only team profile
CRUD, but not admin management of users, courses, lessons, commerce, analytics,
moderation or audit logs. The student dashboard is a private basic profile editor,
not a learning dashboard. Published catalog and placeholder content are not a
course delivery system.

## Account foundation implemented

- Three registration screens (one multi-step form), optional learner location and interests.
- Verification tokens are random, hashed at rest, expire after 24 hours and are consumed
  once with a database transaction. Unverified accounts cannot sign in.
- Brevo transactional-email adapter, with a development-only preview link if email is
  unconfigured. Live Brevo delivery requires credentials, an approved sender and an
  actual end-to-end delivery test. Emails are sent synchronously, not via a durable queue.
- Passwords use bcrypt with a server-side 72-byte limit; the frontend obtains an
  HttpOnly, SameSite=Strict cookie through a same-origin server route. Profile updates
  are scoped to the authenticated user and role is resolved on the server.
- Migration 0002 defaults existing accounts to unverified. Use resend verification to
  re-verify; do not blindly mark existing accounts as verified.

## Launch blockers and known risks

1. No enrollment, lesson content/player, course entitlement checks, progress,
   submissions, certificates, event registration or paid access. Public catalog
   pages are not protected course material.
2. No production payment endpoints, durable orders, signed webhook processing,
   replay/idempotency store, or transactional entitlement grant. The payment provider
   class alone is not a payment system.
3. No distributed auth/email rate limiting, password-reset flow, session revocation,
   MFA, admin UI, full audit trail, moderation or abuse controls. Sign-out clears a
   cookie but an already-issued JWT remains valid until expiry. Registration responses
   are more generic, but timing and provider errors have not been audited for enumeration.
4. Cookie CSRF defenses include SameSite Strict, JSON requests and a cross-site fetch
   check, but require an independent review and production reverse-proxy configuration.
   No complete penetration test, comprehensive IDOR test, or full XSS/CSRF audit has
   been performed. Do not place sensitive information in learner profiles yet.
5. No verified real Brevo delivery, reliable email queue, retries or bounce handling.
   A send failure after account creation requires a resend; token state is persisted.
6. PostgreSQL migrations and concurrent load have not been verified here; SQLite is
   used for local tests. Backups, recovery, monitoring and deployment security still
   need production configuration and testing.
7. Some catalog data is demonstration content; dates and availability should be reviewed
   before public use. SEO, accessibility and performance remain incompletely audited.

## Verification performed

The backend suite covers email verification, expiry/reuse, role enforcement, private
profile isolation and a mocked Brevo request. Browser checks cover development-mode
registration, verification, session cookie, profile persistence, logout and mobile and
desktop navigation. Passing these targeted checks is not a security certification.
