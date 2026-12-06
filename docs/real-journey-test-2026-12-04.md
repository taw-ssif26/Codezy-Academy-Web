# Real user journey check — 4 December 2026

## Environment and scope

The running Next.js development frontend and FastAPI development backend were tested in Chromium against the local SQLite database. Two synthetic learner accounts were registered through the UI; those four accounts from the two test runs were removed afterwards. Verification used the explicitly labelled development link: **no email was sent**, and Brevo is not configured. This was a targeted functional/security check, not a complete security audit, production or PostgreSQL test, or performance test.

## Results

| Journey / check | Result | Evidence |
|---|---|---|
| Three-step registration | Pass | Two distinct accounts created through the browser on desktop and mobile. |
| Unverified sign-in | Pass | Both accounts received HTTP 403 before verification. |
| Verify address | Pass in development mode | Development link verified both accounts; replay was rejected with HTTP 400. Real Brevo delivery was not tested. |
| Sign in / private dashboard | Pass with caveat | Both verified users signed in; the session cookie was HttpOnly. Signed-out browser eventually redirected to login. The initial streamed dashboard response was HTTP 200, not a server-side HTTP redirect. |
| Distinct profiles and persistence | Pass | IDs differed; profile A was saved and survived reload. User B's attempted update containing user A's ID affected only B. |
| Role / admin authorization | Pass for tested case | Supplying role `admin` did not change B's student role; admin team API returned 403. |
| Browse catalog | Pass | API listed eight course entries; all eight detail URLs returned HTTP 200. These are catalog entries, not evidence of available lesson content. |
| Free course | Fail | Python Foundations has no enroll button or lesson player; page explicitly says enrollment and lesson access are unavailable. |
| Paid course | Fail | Web From Zero is listed but enrollment and payments are unavailable. |
| Enrollment API | Fail | OpenAPI contains no enrollment endpoint. There is no real learner course access to test. |
| Admin dashboard | Fail / absent | `/admin` returned HTTP 404; the team CMS API is not an admin dashboard. |
| Unknown course | Fail for HTTP status | The browser displayed a 404 page, but the response was HTTP 200 due to streaming. |
| Logout | Partial / security gap | Browser cookie cleared and dashboard redirected to login, but the already-issued bearer token still accessed `/api/v1/auth/me` with HTTP 200. Sign-out does not revoke tokens. |
| Browser errors | Pass for exercised paths | No uncaught browser runtime errors observed during these journeys. |

Other public route requests returned HTTP 200 during a basic route sweep. That does not verify that all actions on those routes work. `/admin` returned 404. The `/instructors` and `/dashboard` streamed responses returned HTTP 200; the browser redirects later, so status alone must not be treated as a successful journey.

## Automated checks

- `python -m pytest tests/ -q`: **23 passed**, one dependency deprecation warning. The Brevo adapter test is mocked.
- `npm run typecheck`: passed.
- `npm run build`: passed.
- `npm test`: **failed** because there are no frontend test files (exit 1).
- `npm run lint`: **failed/not configured**; Next.js prompted for an ESLint configuration and exited 1.
- Alembic reports revision `0002 (head)` on the existing SQLite database. PostgreSQL was not tested.

## Priority work before real teaching use

Implement course/lesson data and authorized delivery, transactional enrollment and access control, and a real learner dashboard; build the admin UI; implement revocable sessions, production rate limits and password reset; configure and test real Brevo delivery with retries; correct HTTP 404/redirect behavior; add frontend tests and configure lint; then perform production, security, accessibility and performance testing. Paid access requires a separate secure, verified and idempotent payment flow. Do not treat this check as launch approval.

## Follow-up fixes (same date)

A follow-up implementation added database-backed revocable login sessions, free-course enrollment, protected published text lessons, a learner course list, and an admin-only lesson creation API. Existing JWTs issued before the session migration must sign in again. Course pricing is checked on the server; paid enrollment remains unavailable. A single Python lesson is seeded **only in development** and explicitly identified as demo content, not official curriculum. Other courses remain closed until legitimate lessons are published. An admin dashboard has not been built.

Retest: 28 backend tests passed; 3 frontend component tests passed; lint, TypeScript and production build passed. Existing and fresh SQLite migration to 0003 succeeded. A Chromium end-to-end retest registered and verified two test accounts using development preview links, confirmed protected access and idempotent enrollment, read the demo lesson, saw the enrolled course on the dashboard, confirmed a manipulated paid enrollment was rejected, and verified the prior bearer token was invalid after logout while the second session remained valid. Unknown course returned HTTP 404, and anonymous dashboard returned 307. Test accounts were removed. The real Brevo provider and PostgreSQL were not tested, and payments remain unimplemented. This is not a security audit or production-readiness certification.
