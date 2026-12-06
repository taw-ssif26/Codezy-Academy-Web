"""Codezy Academy API — FastAPI application entry point.

Modular monolith: routers are mounted under /api/v1. Request IDs are
attached to every response; structured logs never include secrets.
"""

import asyncio
from contextlib import asynccontextmanager
import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, catalog, health, team, learning, admin, admin_catalog, event_registrations, bootcamp_applications, project_submissions, media, cohorts, cohort_content, notifications, project_reports, admin_mail, chat, seo, avatar
from app.core.config import get_settings
from app.core.errors import new_request_id, register_exception_handlers

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("codezy")


@asynccontextmanager
async def lifespan(app: FastAPI):
    from app.services.waitlist_worker import process_batch
    from app.services.admin_mail import process_batch as process_mail_batch
    async def worker(fn):
        while True:
            await asyncio.sleep(5)
            try: await asyncio.to_thread(fn)
            except Exception: logger.exception("Background task failed; will retry")
    tasks=[]
    if get_settings().waitlist_worker_enabled: tasks.append(asyncio.create_task(worker(process_batch)))
    if get_settings().admin_mail_worker_enabled: tasks.append(asyncio.create_task(worker(process_mail_batch)))
    try:
        yield
    finally:
        for task in tasks: task.cancel()
        if tasks: await asyncio.gather(*tasks,return_exceptions=True)



def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Codezy Academy API",
        lifespan=lifespan,
        version="0.1.0",
        docs_url=None if settings.environment == "production" else "/docs",
        redoc_url=None if settings.environment == "production" else "/redoc",
        openapi_url=None if settings.environment == "production" else "/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        request.state.request_id = new_request_id()
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 1)
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        if request.url.path.startswith(("/api/v1/auth/", "/api/v1/me/", "/api/v1/admin/")):
            response.headers["Cache-Control"] = "no-store"
        logger.info(
            "%s %s -> %s (%sms) id=%s",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            request.state.request_id,
        )
        return response

    register_exception_handlers(app)

    # Unversioned ops endpoints
    app.include_router(health.router)

    # Versioned API — routers included directly so exception handlers apply.
    app.include_router(auth.router, prefix="/api/v1")
    app.include_router(catalog.router, prefix="/api/v1")
    app.include_router(team.router, prefix="/api/v1")
    app.include_router(learning.router, prefix="/api/v1")
    app.include_router(admin.router, prefix="/api/v1")
    app.include_router(admin_catalog.router, prefix="/api/v1")
    app.include_router(event_registrations.router, prefix="/api/v1")
    app.include_router(bootcamp_applications.router, prefix="/api/v1")
    app.include_router(project_submissions.router, prefix="/api/v1")
    app.include_router(media.router, prefix="/api/v1")
    app.include_router(cohorts.router, prefix="/api/v1")
    app.include_router(cohort_content.router, prefix="/api/v1")
    app.include_router(notifications.router, prefix="/api/v1")
    app.include_router(project_reports.router, prefix="/api/v1")
    app.include_router(admin_mail.router, prefix="/api/v1")
    app.include_router(chat.router, prefix="/api/v1")
    app.include_router(seo.router, prefix="/api/v1")
    app.include_router(avatar.router, prefix="/api/v1")

    return app


app = create_app()
