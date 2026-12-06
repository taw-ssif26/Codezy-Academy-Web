# Payment integration progress — 4 December 2026

**Not complete: do not accept real payments.** The bKash and SSLCOMMERZ checkout and settlement workflows are not connected. Admin preference switches do not activate payments. The system is not ready for production.

## Implemented in this increment
- Admin forms accept bKash app key, app secret, merchant username/password or SSLCOMMERZ store ID/password. Server requires administrator authorization and password re-entry, rate-limits credential updates, encrypts credentials with Fernet using a separately supplied `PAYMENT_CREDENTIAL_KEY`, never returns saved values, and records an audit event. Replacing credentials turns off the provider preference. These credentials are not yet used to take payments.
- The credential vault fails closed if the encryption key is absent. Set `PAYMENT_CREDENTIAL_KEY` in server secret storage, not the repository. Losing or changing the key makes prior credentials unreadable; rotation/re-encryption and recovery tooling are not implemented. Admin MFA is now enforced. Never enter production secrets into the public development preview.
- Isolated validation helpers implement provider-documented SSLCommerz IPN checksum calculation and a server-side validation call, plus exact matching of provider status, identifiers, BDT amount and risk; bKash result matching checks payment, invoice, transaction, currency, amount and completed status. These helpers are **not wired into callbacks, orders, enrollment or settlement**. HTTP calls in tests use mocked transport; no provider was contacted.
- Brevo adapter and environment placeholders remain in place. Configure `EMAIL_PROVIDER=brevo`, `EMAIL_API_KEY`, a verified `EMAIL_FROM_ADDRESS`, `EMAIL_FROM_NAME`, and the correct public HTTPS `FRONTEND_URL` on the server. No actual Brevo send was tested per request; do not put secrets into chat or source files.

## Still required
1. Implement provider checkout/session creation, bKash token grant/refresh with a cross-worker cache respecting provider limits, bKash execute/query callback handling, SSLCommerz signed IPN/return callbacks, durable order and transaction state, retry/reconciliation, idempotency and transactional entitlements; restrict provider redirect hosts and preserve in-flight payment processing when a provider is disabled. Design refund, chargeback and high-risk hold flows.
2. Review how credential changes interact with pending transactions; add payment-vault key rotation and recovery. Do not use this vault in production before that work and an independent security review.
3. Sandbox and then merchant-approved production tests, PostgreSQL concurrency/failure tests, operational monitoring and deployment controls. Real provider credentials and callback URLs are needed for end-to-end testing, not for implementing the remaining code.

## Verification
44 backend tests pass including credential confidentiality/access control and mocked verification primitive tests; frontend lint, typecheck, 3 component tests and production build pass. `npm audit` and `pip-audit -r requirements.txt` report no known vulnerabilities at scan time. Existing and fresh SQLite databases migrate to 0007. No gateway sandbox/live transaction, PostgreSQL, independent security review or Brevo email delivery was tested.

References: https://developer.bka.sh/docs/create-payment-3.md ; https://developer.bka.sh/docs/grant-token.md ; https://developer.bka.sh/docs/execute-payment-4.md ; https://developer.bka.sh/docs/query-payment.md ; https://developer.sslcommerz.com/doc/v4/ ; https://developer.sslcommerz.com/docs.html
