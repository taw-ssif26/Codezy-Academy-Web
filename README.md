# Codezy Academy

**BUILD WHAT DOESN'T EXIST.**

Codezy is a technology and learning community for young and beginner builders —
courses, bootcamps, events, contests, projects, collaboration, mentorship, and
opportunities, gathered in one place.

## Stack

| Layer    | Technology                                             |
|----------|--------------------------------------------------------|
| Frontend | Next.js (App Router), React, strict TypeScript, Tailwind CSS |
| Backend  | Python, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic  |
| Database | PostgreSQL (production) · SQLite (local dev default)   |
| Cache/queue | Redis-compatible (optional, justified use only)     |
| Tests    | pytest (backend), Vitest/Playwright (frontend)         |

## Quick start

### Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env        # adjust as needed
alembic upgrade head           # create schema
python -m app.seed             # seed demo content
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs · Health: http://localhost:8000/health

### Frontend

```bash
cd frontend
npm install
cp ../.env.example .env.local  # set API_PROXY_URL on the server if the API is elsewhere
npm run dev                    # http://localhost:3000
```

## Email verification and account access

Registration has three steps and requires email verification before sign-in. In
local development with `EMAIL_PROVIDER` empty, no email is sent; the UI shows an
explicit development-only verification link. To use Brevo, set `EMAIL_PROVIDER=brevo`,
`EMAIL_API_KEY` to a Brevo transactional API key, `EMAIL_FROM_ADDRESS` to a
verified sender, `EMAIL_FROM_NAME`, and `FRONTEND_URL` to the public HTTPS site.
Keep the API key server-side. Delivery has not been verified against a live Brevo
account. Verification requests are sent synchronously; a durable email queue and
production rate limiting are not implemented.

Run `alembic upgrade head` before starting the updated backend. Migration 0002
marks existing users unverified; they must request a verification link. The
frontend sets an HttpOnly SameSite session cookie through a same-origin server
route. Sign-out clears the browser cookie but does not revoke issued JWTs.
The seed creates a demo admin only in development; never use demo credentials in production.

## Project layout

See `docs/architecture.md`. The API contract lives in `contracts/`. The phased
roadmap is in `docs/implementation-plan.md`.

## Environment variables

Copy `.env.example` and fill in values. Never commit real secrets. Production
settings are validated at startup — the backend refuses insecure defaults.

## Status & honesty

This is a working build in progress, not production-ready. There is no admin dashboard, lesson player, enrollment, live payments or password reset. The Brevo adapter needs real credentials and end-to-end delivery testing. Placeholder content is marked as such. See
`docs/implementation-plan.md` for what's done and what's next.

### Learning and session update

Run `alembic upgrade head` and (for local development) `python -m app.seed`. Migration 0003 invalidates older login tokens; sign in again. In development, Python Foundations has one explicitly labelled demonstration lesson. Free enrollment is enabled only when a free, published course has a published lesson. Admins can create lesson records through the authenticated `/api/v1/admin/courses/{slug}/lessons` endpoint; there is no admin dashboard yet. Real curriculum, Brevo configuration, and paid enrollment/payment integration are still required for launch. Frontend checks: `npm test`, `npm run lint`, and `npm run typecheck`.

### Admin and payment status

Run `alembic upgrade head` to apply migration 0004. Verified administrators can use `/admin` to see an overview, create text lessons and save separate bKash/SSLCOMMERZ preferences. **These are preferences only: neither payment provider nor automatic verification is implemented**, and paid checkout remains unavailable. Do not use this for real transactions. See `docs/admin-payment-status-2026-12-04.md` for tests and remaining work.

### Security review and bot controls

Run `alembic upgrade head` through migration 0005 before starting the updated API. Authentication throttles are enabled by default and required in production; see `docs/security-privacy-review-2026-12-04.md` for proxy caveats, tests, privacy limitations and production blockers. The limits are not a substitute for a WAF or distributed DDoS defenses.

### Account recovery and admin content

Migration 0006 adds password reset. A verified learner can request an expiring, single-use reset link; resetting invalidates existing sessions. When no email provider is configured in development, the UI displays a clearly labelled preview link. The learner dashboard supports profile/enrollment export and password-confirmed student account deletion; administrative accounts require manual offboarding. Verified admins can create/update/publish courses and edit lessons at `/admin/content`. For current readiness and limitations, see `docs/client-handover-status.md`.

### Payment credential vault (incomplete integration)

Run migrations through 0007 and set `PAYMENT_CREDENTIAL_KEY` via a secure server-side secret store before using administrator credential forms. See `.env.example` for key generation. **The checkout and automatic verification flows are not implemented or wired:** saved credentials cannot yet activate payments. See `docs/payment-integration-progress.md` before any deployment.

### Administrator MFA and learner management
Administrator routes require TOTP MFA. Set `MFA_ENCRYPTION_KEY` to a separately generated Fernet key before enrollment; preserve it securely. Sign in as a verified administrator, open the admin dashboard and follow the setup prompt. Store the one-time recovery codes securely. An MFA-authenticated administrator can replace an authenticator using the password and a fresh authenticator or recovery code. There is no lost-factor recovery if both the authenticator and recovery codes are unavailable. An offline MFA key rotation tool is documented in the handover status. The learner management screen supports name/email search, pagination and deactivation/reactivation; it is not a complete management system. See `docs/client-handover-status.md`.

### Team and audit management
MFA-authenticated administrators can use **Manage team** to create, edit, order, publish/unpublish and delete profiles. Use approved HTTPS links and portraits only; remote portrait hosts receive visitor requests and IP addresses. The media library supports image uploads to configured S3-compatible storage. Public changes can take one minute to appear. The **Audit log** shows recorded actions, not a complete security audit. Event, bootcamp and project catalog listings can now be created and updated, and free future-event reservations and administrator rosters are available. Event attendance can be marked for current reservations, and bootcamp applications can be submitted, reviewed and withdrawn. Free-cohort admissions are capacity limited. Admin-linked courses are accessible to free-cohort admits. Event waitlists use manual staff promotion and attendance history survives cancellation. Automatic waitlist promotion, paid admission, expanded cohort management, project moderation and other workflows remain incomplete.

### Event reservations
Published future events with capacity allow authenticated users to reserve or cancel a free seat; the admin catalog displays account reservation rosters. Account export/deletion covers reservations. Existing imported or sample event counts may not match the account roster: reconcile them before using real events. PostgreSQL concurrency testing is still required.

### Bootcamp applications and attendance
Learners may apply for the listed future cohort, view previous applications on the dashboard and withdraw them. Admins review applications from **Manage catalog** and can admit eligible applicants to a published future free cohort subject to seat capacity. Shortlisting does not reserve a seat; free admission reserves a seat and grants access to published courses explicitly linked by admins, even courses normally priced. Paid admission remains blocked. Application decisions create in-app notifications, not emails. Admins can mark attendance on confirmed event reservations; records persist after cancellation until removed or the learner account is deleted. Both features are included in account exports and deletions. SQLite two-request capacity and waitlist promotion tests passed; production PostgreSQL concurrency testing and an independent security review remain necessary.

### Event waitlists
When an event is full, learners may join its waitlist. Staff use **Manage catalog** to promote the first active, verified waiting learner when capacity is available; promotion is manual and creates an in-app notification; no email is sent. Waitlisting is not a confirmed reservation. Attendance, waitlist and linked-bootcamp access are included in account exports; account deletion removes personal records.

### Project submissions
Verified learners can submit a text project from **Dashboard → Manage your projects**. Admins can approve/publish or reject pending submissions from **Moderate projects**. Learners can delete a submission and its associated public entry; account deletion removes both. Admins may provide private feedback, and learners may revise and resubmit rejected entries. Only the latest feedback and revision number are retained; complete revision history and project media uploads are not implemented. The public project listing and details fetch live data to avoid retaining deleted learner submissions in the Next.js cache.

### Image library
The administrator media library accepts public JPEG, PNG or WebP images up to 5 MiB, checks and re-encodes them, and stores objects in a private S3-compatible bucket. Configure the `STORAGE_*` variables in `.env.example` first; blank configuration disables uploads. Images are publicly retrievable through the API: do not upload sensitive files. Failed uploads retain cleanup records. This library has been tested with an S3 emulator, not a real provider; team profiles can select library images; integration into other editors, complete usage tracking and safe replacement remain unfinished. See `docs/deployment-and-recovery.md` for deployment and backup/restore guidance.

### Bootcamp cohorts
Under **Manage catalog → Bootcamps**, select a bootcamp and choose **Manage cohorts** to create dated cohorts, set capacity and price, publish/unpublish, and select the current public application cohort. Each has independent capacity and pricing; admissions to published future free cohorts are subject to capacity, while paid admissions remain blocked. Start dates are immutable. Existing applications remain attached to their original date. Only the selected cohort accepts new public applications; courses remain linked at bootcamp level. Old historical terms not present in migration must be entered with the exact historical date before admitting additional learners. Admins can add a text schedule, instructor description, HTTPS resource links and a current announcement for admitted learners. No automatic notification, announcement history, structured calendar or instructor account assignment is implemented.

### In-app notifications
The learner dashboard inbox shows notifications for bootcamp application status changes, project moderation decisions and manual event waitlist promotions. Learners can mark them read or delete them; account export and deletion include notifications. Notifications are created in the same database transaction as the underlying decision. This does not deliver email or push notifications; cohort announcements currently appear only in cohort information.

### Project reporting
Signed-in learners can privately report a published project. Administrators can dismiss reports or unpublish projects from **Project reports**; catalog management can restore a project after review. Reports are included in the reporter’s account export and removed on account deletion or deletion of the associated submitted project. This is not a complete community moderation system and does not send reporter outcome notifications.
# Codezy-Academy-Web
