# Codezy Academy — Implementation Plan

Phased delivery. Each phase leaves the system runnable. Status is updated as work lands.

## Phase A — Foundation ✅ (complete)

- [x] Repository scaffold (frontend / backend / contracts / docs / infrastructure)
- [x] `docs/architecture.md`, `docs/implementation-plan.md`, `README.md`, `.env.example`
- [x] Design tokens and selectable Light / Dark / Effects modes, with locally persisted preference
- [x] API contract (`contracts/api-contract.md` + OpenAPI at `/docs`)
- [x] Backend core: config validation, error envelope, request IDs, health/readiness
- [x] Lint / typecheck / test setup (frontend: TypeScript; backend: pytest)
- [x] Database: SQLAlchemy models + Alembic migrations (verified from clean DB) + seed script

## Phase B — Public website 🟡 (partial)

- [x] Signature orbital navigation (keyboard/touch/reduced-motion safe, mobile alternative)
- [x] Homepage: cinematic hero ("BUILD WHAT DOESN'T EXIST"), Codezy Lab, Meet the Team,
      proof strip, join CTA — focused, not ten full-screen sections
- [x] Public routes: `/courses`, `/courses/[slug]`, `/bootcamps`, `/events`,
      `/events/[slug]`, `/projects`, `/projects/[slug]`, `/community`, `/about`,
      `/team`, `/instructors` (→ /team), `/pricing`, `/search`, `/login`, `/register`,
      `/dashboard` (shell)
- [x] Meet the Team: floating profile cards (idle drift, hover/focus emphasis, modal
      profile with focus restoration, touch + reduced-motion support), data-driven
      from the API with clearly labelled placeholder entries until real data lands
- [ ] Complete route-specific SEO, canonicals, Open Graph metadata, sitemap and robots rules
- [ ] Complete loading, empty, error, and success states for every data-driven route
- [x] Responsive layouts: mobile stack → desktop floating composition

## Phase C — Backend modules & CMS foundations 🟡 (partial)

- [x] Auth foundation: multi-step registration, Brevo adapter, one-use email verification, server-set HTTP-only session cookie, self-owned profiles, role checks and targeted tests
- [ ] Auth hardening: distributed rate limits, password reset, revocable sessions, CSRF review, MFA and independent security review
- [x] Catalog API: courses, bootcamps, events, projects, lab paths (paginated)
- [x] Team CMS API: CRUD, reorder, publish/unpublish (admin-only, tested)
- [ ] Payments: provider abstraction prototype only; order, payment, webhook processing, durable idempotency and enrollment are not implemented
- [x] Worker foundation: job contracts, bounded retries, test-mode email (tested)
- [ ] Enrollment + event registration with capacity constraints and transactions
- [ ] Media: upload validation (type/size), object-storage abstraction, access control
- [ ] Rate limiting on auth endpoints (deployment proxy)
- [ ] Worker runtime and reliable email delivery queue (verification currently calls Brevo synchronously)

## Phase D — Student experience

- [ ] Dashboard: enrolled courses, progress, upcoming events
- [ ] Course player: lessons, completion tracking
- [ ] Certificates (worker-generated PDF) and full settings; basic private profile editing exists
- [ ] Community: projects showcase, discussion surfaces

## Phase E — Admin mission control

- [ ] Users, courses, events/bootcamps management
- [ ] CMS: pages, announcements, team management
- [ ] Commerce: orders, refunds, offers
- [ ] Analytics + audit log viewer

## Phase F — Hardening & launch

- [ ] Security review: IDOR, privilege escalation, session handling, upload abuse,
      webhook forgery/replay, XSS/CSRF
- [ ] Accessibility audit: full keyboard journeys, screen-reader pass, contrast
- [ ] Performance: Lighthouse runs, bundle budgets, API latency, load tests
- [ ] Deployment: CI, migrations on clean DB, backups, recovery runbook
- [ ] Handoff report: features, test results, measured performance, limitations,
      env vars, deployment steps, provider dependencies, residual risks

## Honesty rules

- No mockups presented as working features. Provider-dependent functionality is
  labelled (e.g. "Test mode — no live payments") until credentials are configured.
- Placeholder people/content are clearly marked as editable placeholders.
- Performance claims require measurements, documented in `docs/performance.md`.
