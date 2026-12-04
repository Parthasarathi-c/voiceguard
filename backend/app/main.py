"""VoiceGuard FastAPI application factory."""

import logging
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.api import routes_conversations, routes_dashboard, routes_health, routes_policies
from app.config import Settings, get_settings
from app.core.errors import VoiceGuardError
from app.db import Database
from app.demo import seed_demo_conversations
from app.evaluation.llm.factory import build_llm_provider
from app.middleware import PayloadLimitMiddleware, RequestIdMiddleware
from app.models import Base
from app.services.policies import get_active_policies, seed_policy_catalog, to_spec

logger = logging.getLogger("voiceguard")


def _configure_logging(settings: Settings) -> None:
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings: Settings = app.state.settings
    database: Database = app.state.db
    database.wait_until_ready(settings.database_connect_retries)
    Base.metadata.create_all(database.engine)
    with database.session() as session:
        created = seed_policy_catalog(session)
        if created:
            logger.info("seeded %s policy versions", created)
    if settings.seed_demo_data:
        with database.session() as session:
            policies = [to_spec(policy) for policy in get_active_policies(session)]
            seeded = seed_demo_conversations(session, app.state.llm, policies)
            if seeded:
                logger.info("seeded %s synthetic demo conversations", seeded)
    logger.info("VoiceGuard %s ready (llm_enabled=%s)", settings.app_version, settings.llm_enabled)
    yield
    database.dispose()


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    _configure_logging(settings)
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Independent safety and invariant verification for AI voice-agent "
            "conversations. Deterministic policy engine first, optional LLM second."
        ),
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.db = Database(settings)
    app.state.llm = build_llm_provider(settings)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["Content-Type", "X-Request-ID", "Authorization"],
        expose_headers=["X-Request-ID"],
    )
    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(PayloadLimitMiddleware, max_bytes=settings.max_request_bytes)

    @app.exception_handler(VoiceGuardError)
    async def domain_error_handler(request: Request, exc: VoiceGuardError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = [
            {
                "loc": [str(part) for part in error.get("loc", ())],
                "msg": error.get("msg", "invalid value"),
                "type": error.get("type", "value_error"),
            }
            for error in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "validation_error",
                    "message": "Request payload failed validation",
                    "details": details,
                }
            },
        )

    @app.exception_handler(IntegrityError)
    async def integrity_error_handler(request: Request, exc: IntegrityError) -> JSONResponse:
        logger.warning(
            "database integrity error request_id=%s",
            getattr(request.state, "request_id", "-"),
        )
        return JSONResponse(
            status_code=409,
            content={
                "error": {
                    "code": "conflict",
                    "message": "The request conflicts with stored data",
                }
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "unhandled error request_id=%s path=%s",
            getattr(request.state, "request_id", "-"),
            request.url.path,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "internal_error",
                    "message": "An unexpected error occurred",
                }
            },
        )

    api_prefix = "/api/v1"
    app.include_router(routes_conversations.router, prefix=api_prefix)
    app.include_router(routes_policies.router, prefix=api_prefix)
    app.include_router(routes_dashboard.router, prefix=api_prefix)
    app.include_router(routes_health.router, prefix=api_prefix)

    @app.get("/healthz", include_in_schema=False)
    def liveness() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz", include_in_schema=False)
    def readiness(request: Request) -> JSONResponse:
        try:
            with request.app.state.db.engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except Exception:
            return JSONResponse(status_code=503, content={"status": "not_ready"})
        return JSONResponse(
            status_code=200,
            content={"status": "ready", "timestamp": datetime.now(UTC).isoformat()},
        )

    @app.get("/", include_in_schema=False)
    def root() -> dict[str, Any]:
        return {
            "name": settings.app_name,
            "version": settings.app_version,
            "docs": "/docs",
            "api": api_prefix,
            "llm_enabled": settings.llm_enabled,
        }

    return app


app = create_app()
