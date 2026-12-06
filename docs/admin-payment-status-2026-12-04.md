# Admin and payment status — 4 December 2026

## Implemented

- `/admin` provides a protected overview and a lesson-creation form. The API enforces the admin role, not just the browser. Drafts and published lessons are distinguished. Editing, deleting, and a full content-management interface are not yet implemented.
- Administrators can save independent bKash and SSLCOMMERZ **preferences**. They are recorded in the database with an audit event. These controls do not activate a provider. Both report not operational, and paid enrollment remains blocked.
- Added migration 0004 for preferences and administrative audit; no credentials are stored in the database or accepted by the preference API.

## Payment integration NOT implemented

No bKash or SSLCOMMERZ session creation, callbacks/IPN, execution, server-to-server verification, reconciliation, refunds, or paid entitlements exist yet. Preferences must not be treated as payment enablement. Real merchant onboarding, provider-approved public HTTPS endpoints, sandbox credentials, and end-to-end tests are required. Do not take real money until the integration has been completed and independently reviewed. Provider guidance: https://developer.bka.sh/docs/execute-payment-4 and https://developer.sslcommerz.com/doc/v4/.

## Tests

31 backend tests passed, including anonymous and student access denial, separate persistent preferences, no paid checkout, audited changes, and admin lesson creation. 3 frontend component tests, lint, TypeScript and production build passed. Existing and fresh SQLite migrations to 0004 succeeded. Chromium tested an actual temporary admin account on desktop and mobile: admin login, dashboard render, provider preference independence and persistence, lesson draft creation, cross-site write rejection, and mobile horizontal overflow. The test data was removed. No bKash/SSLCOMMERZ sandbox or live payment tests, PostgreSQL tests, full accessibility audit or production security audit have been performed.

The pre-existing development `admin@codezy.dev` account was found unverified in the current database; it cannot sign in until email verification is completed. The successful browser test used a temporary verified local admin, subsequently deleted. Development seed only creates a verified demo admin in a fresh database and does not alter existing accounts.
