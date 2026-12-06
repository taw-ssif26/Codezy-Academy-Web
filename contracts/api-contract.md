# Codezy Academy — API Contract (v1)

Base URL: `/api/v1` · Content-Type: `application/json`
Interactive docs: `/docs` (Swagger UI) and `/redoc` when the backend is running.

## Envelopes

Success: `{"data": <payload>}` — lists add `"meta": {"total", "limit", "offset"}`.
Error: `{"error": {"code": "<stable_code>", "message": "<safe message>", "request_id": "<id>"}}`

Every response carries an `X-Request-ID` header. Error messages never contain
stack traces, database details, secrets, or internal paths.

## Auth

`Authorization: Bearer <jwt>` on protected endpoints. Tokens are short-lived
JWTs signed server-side. Roles (`student`, `admin`) are enforced server-side;
the client never supplies them.

## Endpoints

### Ops (unversioned)

| Method | Path      | Auth | Description                          |
|--------|-----------|------|--------------------------------------|
| GET    | `/health` | —    | Liveness probe                       |
| GET    | `/ready`  | —    | Readiness (database reachable)       |

### Auth

| Method | Path               | Auth | Description                                  |
|--------|--------------------|------|----------------------------------------------|
| POST   | `/api/v1/auth/register` | — | Accept registration (202); email verification required, no session granted |
| POST   | `/api/v1/auth/login`    | — | Sign in → `{access_token, user}`. Generic failure message (no enumeration) |
| POST   | `/api/v1/auth/verify-email` | — | Verify a single-use, expiring token |
| POST   | `/api/v1/auth/resend-verification` | — | Generic response; issue another verification link |
| GET    | `/api/v1/auth/me`       | ✓  | Current user and private profile |
| PATCH  | `/api/v1/auth/me`       | ✓  | Update own name, bio, location, interests |

### Catalog (public, paginated, published-only)

| Method | Path                     | Description                                  |
|--------|--------------------------|----------------------------------------------|
| GET    | `/api/v1/courses`        | List courses (`?limit`, `?offset`)           |
| GET    | `/api/v1/courses/{slug}` | Course detail                                |
| GET    | `/api/v1/bootcamps`      | List bootcamps                               |
| GET    | `/api/v1/events`         | List events                                  |
| GET    | `/api/v1/events/{slug}`  | Event detail                                 |
| GET    | `/api/v1/projects`       | List projects                                |
| GET    | `/api/v1/projects/{slug}`| Project detail                               |
| GET    | `/api/v1/lab-paths`      | Codezy Lab path metadata (8 paths)           |

Prices are integer BDT (`price_bdt`) computed by the server. The client never
supplies a price.

### Team

| Method | Path                  | Auth  | Description                                  |
|--------|-----------------------|-------|----------------------------------------------|
| GET    | `/api/v1/team`        | —     | Published profiles, ordered for display      |
| GET    | `/api/v1/admin/team`  | admin | All profiles (CMS)                           |
| POST   | `/api/v1/admin/team`  | admin | Create profile (201)                         |
| PATCH  | `/api/v1/admin/team/{id}` | admin | Update / reorder / publish / unpublish   |
| DELETE | `/api/v1/admin/team/{id}` | admin | Delete profile                           |

Profile fields: `id, name, role, intro, focus, skills[], principle?, portrait?,
links[], order, published, placeholder`. `placeholder: true` marks editable
placeholder entries that are NOT real people.

### Payments (Phase C — test mode)

The provider abstraction and a test-provider helper exist. There are no order,
payment, webhook or enrollment API flows yet. No payment is processed and access
is not granted. Do not use for commerce until durable idempotency and the full
transactional flow are implemented and tested.

## Error codes

`bad_request`, `unauthorized`, `forbidden`, `not_found`, `conflict`,
`validation_error`, `rate_limited`, `invalid_credentials`, `email_taken`,
`account_disabled`, `token_expired`, `invalid_token`, `internal_error`.
