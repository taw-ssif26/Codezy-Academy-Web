"""Background job definitions.

Workers handle email, announcements, certificates, media processing, and
reports. Design rules:
- A failed email never rolls back an enrollment (jobs run after commit).
- Bounded retries with failure states; deduplication via idempotency keys.
- Redis is a queue/cache, never the source of truth.

This module defines the job contracts. The worker runtime (arq/Celery)
is wired in Phase C; until then jobs are executed inline in tests via
`run_job` so the contracts stay testable.
"""

import logging
from dataclasses import dataclass, field

logger = logging.getLogger("codezy.workers")


@dataclass
class Job:
    kind: str
    payload: dict
    idempotency_key: str
    attempts: int = 0
    max_attempts: int = 3
    status: str = "queued"  # queued | running | done | failed
    metadata: dict = field(default_factory=dict)


def send_email(job: Job) -> Job:
    """Send (or, in test mode, log) an email. Never raises into the request path."""
    from app.core.config import get_settings

    settings = get_settings()
    job.attempts += 1
    if not settings.email_provider:
        logger.info(
            "[test-mode email] to=%s subject=%s key=%s",
            job.payload.get("to"),
            job.payload.get("subject"),
            job.idempotency_key,
        )
        job.status = "done"
        return job
    # Live provider wiring lands here when EMAIL_PROVIDER is configured.
    job.status = "failed"
    job.metadata["error"] = "email provider not implemented"
    return job


def run_job(job: Job) -> Job:
    """Execute a job with bounded retries. Returns the final job state."""
    handlers = {"send_email": send_email}
    handler = handlers.get(job.kind)
    if handler is None:
        job.status = "failed"
        job.metadata["error"] = f"unknown job kind: {job.kind}"
        return job
    while job.attempts < job.max_attempts:
        job.status = "running"
        result = handler(job)
        if result.status == "done":
            return result
    job.status = "failed"
    return job
