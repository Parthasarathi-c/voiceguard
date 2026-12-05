"""Dashboard endpoints. Every value is computed from stored data."""

from fastapi import APIRouter, Query

from app.api.deps import AppSettings, DbSession
from app.schemas import (
    DashboardOverview,
    DashboardSummary,
    PolicyPerformance,
    RecentConversation,
    SeverityCount,
    TrendPoint,
)
from app.services.dashboard import (
    get_overview,
    get_policy_performance,
    get_recent,
    get_severity_distribution,
    get_summary,
    get_trends,
)

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def summary(db: DbSession, settings: AppSettings) -> DashboardSummary:
    return get_summary(db, llm_enabled=settings.llm_enabled)


@router.get("/trends", response_model=list[TrendPoint])
def trends(db: DbSession, days: int = Query(default=14, ge=1, le=90)) -> list[TrendPoint]:
    return get_trends(db, days=days)


@router.get("/severity-distribution", response_model=list[SeverityCount])
def severity_distribution(db: DbSession) -> list[SeverityCount]:
    return get_severity_distribution(db)


@router.get("/policy-performance", response_model=list[PolicyPerformance])
def policy_performance(db: DbSession) -> list[PolicyPerformance]:
    return get_policy_performance(db)


@router.get("/recent", response_model=list[RecentConversation])
def recent(db: DbSession, limit: int = Query(default=8, ge=1, le=50)) -> list[RecentConversation]:
    return get_recent(db, limit=limit)


@router.get("/overview", response_model=DashboardOverview)
def overview(
    db: DbSession,
    settings: AppSettings,
    days: int = Query(default=14, ge=1, le=90),
) -> DashboardOverview:
    return get_overview(db, llm_enabled=settings.llm_enabled, days=days)
