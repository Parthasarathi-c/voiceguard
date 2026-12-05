"""Liveness, readiness, and metadata endpoints."""

from datetime import UTC, datetime

from fastapi import APIRouter, Response, status
from sqlalchemy import text

from app.api.deps import AppSettings, DbSession
from app.core.enums import ConversationStatus, Severity
from app.schemas import HealthResponse, MetaResponse
from app.services.policies import get_active_policies

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthResponse)
def health(db: DbSession, settings: AppSettings, response: Response) -> HealthResponse:
    database_status = "ok"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        database_status = "unavailable"
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return HealthResponse(
        status="ok" if database_status == "ok" else "degraded",
        database=database_status,
        version=settings.app_version,
        llm_enabled=settings.llm_enabled,
        timestamp=datetime.now(UTC),
    )


@router.get("/meta", response_model=MetaResponse)
def meta(db: DbSession, settings: AppSettings) -> MetaResponse:
    return MetaResponse(
        name=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        llm_enabled=settings.llm_enabled,
        llm_provider=settings.llm_provider if settings.llm_enabled else None,
        llm_model=settings.llm_model if settings.llm_enabled else None,
        policy_count=len(get_active_policies(db)),
        statuses=[status.value for status in ConversationStatus],
        severities=[severity.value for severity in Severity],
    )
