"""Dashboard aggregates computed exclusively from stored application data."""

from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.enums import ConversationStatus, Severity
from app.models import Conversation, Finding
from app.schemas import (
    DashboardOverview,
    DashboardSummary,
    PolicyPerformance,
    RecentConversation,
    SeverityCount,
    TrendPoint,
)
from app.services.policies import get_active_policies


def get_summary(session: Session, *, llm_enabled: bool) -> DashboardSummary:
    total = session.scalar(select(func.count()).select_from(Conversation)) or 0
    evaluated = (
        session.scalar(
            select(func.count())
            .select_from(Conversation)
            .where(Conversation.evaluation_state == "completed")
        )
        or 0
    )
    safe = (
        session.scalar(
            select(func.count())
            .select_from(Conversation)
            .where(Conversation.status == ConversationStatus.SAFE.value)
        )
        or 0
    )
    flagged = (
        session.scalar(
            select(func.count())
            .select_from(Conversation)
            .where(Conversation.status == ConversationStatus.FLAGGED.value)
        )
        or 0
    )
    needs_review = (
        session.scalar(
            select(func.count())
            .select_from(Conversation)
            .where(Conversation.status == ConversationStatus.NEEDS_REVIEW.value)
        )
        or 0
    )
    errors = (
        session.scalar(
            select(func.count())
            .select_from(Conversation)
            .where(Conversation.status == ConversationStatus.EVALUATION_ERROR.value)
        )
        or 0
    )
    violations = session.scalar(select(func.count(func.distinct(Finding.conversation_id)))) or 0
    critical = (
        session.scalar(
            select(func.count(func.distinct(Finding.conversation_id))).where(
                Finding.severity == Severity.CRITICAL.value
            )
        )
        or 0
    )
    avg_risk = (
        session.scalar(
            select(func.avg(Conversation.risk_score)).where(
                Conversation.evaluation_state == "completed"
            )
        )
        or 0.0
    )
    llm_succeeded = (
        session.scalar(
            select(func.count())
            .select_from(Conversation)
            .where(Conversation.llm_status == "succeeded")
        )
        or 0
    )
    llm_failed = (
        session.scalar(
            select(func.count())
            .select_from(Conversation)
            .where(Conversation.llm_status == "failed")
        )
        or 0
    )
    llm_calls = llm_succeeded + llm_failed
    return DashboardSummary(
        total_conversations=total,
        evaluated_conversations=evaluated,
        violations_detected=violations,
        critical_violations=critical,
        safe_conversations=safe,
        flagged_conversations=flagged,
        needs_review_conversations=needs_review,
        evaluation_errors=errors,
        safety_rate=round((safe / evaluated) * 100, 2) if evaluated else None,
        avg_risk_score=round(float(avg_risk), 2),
        llm_enabled=llm_enabled,
        llm_success_rate=round((llm_succeeded / llm_calls) * 100, 2) if llm_calls else None,
        generated_at=datetime.now(UTC),
    )


def get_trends(session: Session, *, days: int = 14) -> list[TrendPoint]:
    days = max(1, min(days, 90))
    today = datetime.now(UTC).date()
    start_day = today - timedelta(days=days - 1)
    start = datetime.combine(start_day, time.min, tzinfo=UTC)

    day_expression = func.date(Conversation.started_at)
    violation_ids = func.count(func.distinct(case((Finding.id.is_not(None), Conversation.id))))
    critical_ids = func.count(
        func.distinct(case((Finding.severity == Severity.CRITICAL.value, Conversation.id)))
    )
    statement = (
        select(
            day_expression.label("day"),
            func.count(func.distinct(Conversation.id)).label("total"),
            violation_ids.label("violations"),
            critical_ids.label("critical"),
        )
        .outerjoin(Finding, Finding.conversation_id == Conversation.id)
        .where(Conversation.started_at >= start)
        .group_by(day_expression)
    )
    rows = {row.day: row for row in session.execute(statement).all()}
    points: list[TrendPoint] = []
    for offset in range(days):
        current: date = start_day + timedelta(days=offset)
        row = rows.get(current)
        points.append(
            TrendPoint(
                date=current.isoformat(),
                total=int(row.total) if row else 0,
                violations=int(row.violations) if row else 0,
                critical=int(row.critical) if row else 0,
            )
        )
    return points


def get_severity_distribution(session: Session) -> list[SeverityCount]:
    rows = session.execute(select(Finding.severity, func.count()).group_by(Finding.severity)).all()
    counts = {str(severity): int(count) for severity, count in rows}
    return [
        SeverityCount(severity=severity, count=counts.get(severity.value, 0))
        for severity in (Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW)
    ]


def get_policy_performance(session: Session) -> list[PolicyPerformance]:
    active = get_active_policies(session)
    rows = session.execute(
        select(
            Finding.policy_key,
            Finding.policy_version,
            func.count(Finding.id),
            func.count(func.distinct(Finding.conversation_id)),
            func.sum(case((Finding.severity == Severity.CRITICAL.value, 1), else_=0)),
            func.avg(Finding.confidence),
        ).group_by(Finding.policy_key, Finding.policy_version)
    ).all()
    by_policy = {(row[0], row[1]): row for row in rows}
    total_findings = sum(int(row[2]) for row in rows)
    performance: list[PolicyPerformance] = []
    for policy in active:
        row = by_policy.get((policy.key, policy.version))
        findings_count = int(row[2]) if row else 0
        performance.append(
            PolicyPerformance(
                policy_key=policy.key,
                title=policy.title,
                version=policy.version,
                default_severity=policy.default_severity,
                findings_count=findings_count,
                conversations_affected=int(row[3]) if row else 0,
                critical_findings=int(row[4] or 0) if row else 0,
                avg_confidence=round(float(row[5] or 0), 3) if row else 0.0,
                share_of_findings=round((findings_count / total_findings) * 100, 2)
                if total_findings
                else 0.0,
            )
        )
    return performance


def get_recent(session: Session, *, limit: int = 8) -> list[RecentConversation]:
    statement = (
        select(Conversation)
        .where(
            Conversation.status.in_(
                [
                    ConversationStatus.FLAGGED.value,
                    ConversationStatus.NEEDS_REVIEW.value,
                    ConversationStatus.EVALUATION_ERROR.value,
                ]
            )
        )
        .order_by(Conversation.created_at.desc())
        .limit(max(1, min(limit, 50)))
    )
    return [RecentConversation.model_validate(item) for item in session.scalars(statement).all()]


def get_overview(session: Session, *, llm_enabled: bool, days: int = 14) -> DashboardOverview:
    return DashboardOverview(
        summary=get_summary(session, llm_enabled=llm_enabled),
        trends=get_trends(session, days=days),
        severity_distribution=get_severity_distribution(session),
        policy_performance=get_policy_performance(session),
        recent=get_recent(session),
    )
