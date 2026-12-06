# Codezy Academy — Architecture

## Overview

Codezy Academy is a modular monolith: a Next.js (App Router, React, strict TypeScript,
Tailwind CSS) frontend and a Python FastAPI backend backed by PostgreSQL. The frontend
consumes a versioned JSON API (`/api/v1`) defined by the contract in `contracts/`.
There are no microservices; scale is achieved by keeping API instances stateless and
adding workers/cache only where justified.

```
Browser
  │
  ▼
Next.js (App Router, RSC by default)
  │  server-side fetch (secrets stay server-side)
  ▼
FastAPI /api/v1  ──►  PostgreSQL (source of truth)
  │                     ▲
  ├──► Workers (email, media, certificates) ──┘
  └──► Object storage (media) / Redis (cache, queue) — optional
```

## Repository layout

```
codezy/
  frontend/
    app/            Routes (App Router), loading/error boundaries, metadata
    components/     Shared UI primitives (buttons, cards, skeletons, dialogs)
    features/       Feature modules (lab, team, courses, nav, themes)
    design/         Design tokens (CSS custom properties), theme definitions
    lib/            API client, env, utils, typed content source
    public/         Static assets
  backend/
    app/
      core/         Config, security, errors, logging, database session
      modules/      Domain modules: users, catalog, team, enrollment, payments, events
      api/          Versioned routers (/api/v1), health/readiness
      workers/      Background job definitions (arq/Celery-ready)
    migrations/     Alembic migrations
    tests/          Unit + integration tests (pytest)
  contracts/        API contract (OpenAPI export + notes)
  docs/             Architecture, implementation plan, runbooks
  infrastructure/   Deployment manifests (Docker Compose, etc.)
```

## Architecture goals (not all implemented)

- Business logic lives in backend modules and frontend `features/`/`lib/` — never in
  route handlers or presentational components.
- Secrets live only on the server. Nothing secret is exposed via `NEXT_PUBLIC_*`.
- Every trust boundary validates input (Pydantic on the API; Zod-style checks in the
  frontend forms). Typed request/response schemas everywhere.
- Multi-step writes run in transactions. Schema changes go through Alembic migrations.
- API versioning: `/api/v1`. The frontend consumes the contract; it never invents endpoints.
- The server never trusts client-supplied roles, ownership, prices, or payment status.
  Catalog prices are returned server-side. Payment access is not implemented; a verified,
  idempotent webhook is a requirement for any future paid access.
- No large media binaries in PostgreSQL; media goes to object storage. No local-filesystem
  durable storage in production.
- No fake persistence, dead buttons, or pretend success. Provider-dependent features
  are labelled accurately. No live payment flow exists; Brevo verification email needs configuration.

## Data model (target entities; Lesson, Enrollment, EventRegistration, Order, Payment and AuditLog do not yet exist)

- `User` — id, email, password hash, role (`student` | `admin`), display name, status
- `Course`, `Lesson` — catalog content with slug, level, price (cents), published flag
- `Bootcamp` — cohort programs (extends course-like fields + schedule)
- `Event` — dated gatherings with capacity and registration
- `Project` — community showcase entries
- `TeamMember` — CMS-managed profiles (name, role, bio, portrait ref, links, order, published)
- `Enrollment` — user ↔ course/bootcamp, status, timestamps (unique constraint per pair)
- `EventRegistration` — user ↔ event with capacity enforcement
- `Order` / `Payment` — server-computed amounts, provider refs, idempotency keys
- `AuditLog` — admin actions (append-only)

## Auth

- Passwords hashed with bcrypt. JWT access tokens (12-hour expiry) signed
  with `SECRET_KEY`. Role checks enforced server-side on every admin route.
- The profile endpoint resolves the current user on the server. Comprehensive IDOR auditing remains.
- Auth rate limiting is not implemented and is a production blocker.

## Payments

Provider abstraction prototype (`backend/app/modules/payments.py`):
`PaymentProvider` interface → `TestProvider` (default, clearly labelled) → future
Stripe/bKash/etc. No API payment flow exists today. Target flow: server computes price → creates order + idempotency key →
provider charges → signed webhook verified → idempotency checked → transaction updates
order/payment → enrollment granted → worker sends confirmation. A redirect alone never
grants access.

## Workers & reliability

A job contract exists, but no worker pool or durable queue is wired. Verification emails
currently call Brevo synchronously; enrollment does not exist. Redis is not a source of truth.

## Performance

- Frontend: Server Components by default, small client boundaries, dynamic imports for
  heavy features, optimized images with explicit dimensions, lazy below-the-fold content,
  debounced search with request cancellation, route-level JS budgets.
- Backend: paginated lists, indexes on real query patterns, no N+1 (eager loading),
  connection pooling with timeouts, public catalog caching with invalidation.
- Targets (75th percentile, ordinary phones): LCP ≤ 2.5s, INP ≤ 200ms, CLS ≤ 0.1.
  No Core Web Vitals measurements have been completed.

## Accessibility & themes

WCAG 2.2 AA target: semantic HTML, keyboard support, visible focus, reduced-motion
support, no hover-only functionality. Three selectable modes (Light, Dark and Effects) use shared semantic tokens and persist the user’s choice locally. Effects adds a technical grid treatment; reduced-motion preferences remain respected.

## Observability

Structured JSON logs with request IDs, `/health` and `/ready` endpoints, consistent
error envelope `{ code, message, request_id }`, metrics-ready instrumentation hooks.
Secrets and unnecessary personal data are never logged.

## Environments

Development (SQLite + test providers), staging, production (PostgreSQL + real
providers). Required production settings are validated at startup; the app refuses to
boot with insecure defaults in production.

## Cinematic entrance
The homepage adapts ClubOS visual language with a decorative Codezy learning pass rather than a real ticket. The three appearance modes use shared semantic tokens; Effects adds optional grid, pointer atmosphere and scan motion. Reduced-motion and reduced-data preferences disable motion effects where supported.
