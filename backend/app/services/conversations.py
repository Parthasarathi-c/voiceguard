"""Conversation search, filtering, and detail retrieval."""

from datetime import datetime

from sqlalchemy import Text, cast, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.enums import ConversationStatus, Severity
from app.models import Conversation, Finding

SORT_OPTIONS = {
    "created_at": Conversation.created_at.asc(),
    "-created_at": Conversation.created_at.desc(),
    "started_at": Conversation.started_at.asc(),
    "-started_at": Conversation.started_at.desc(),
    "risk_score": Conversation.risk_score.asc(),
    "-risk_score": Conversation.risk_score.desc(),
}


def get_conversation(session: Session, conversation_id: str) -> Conversation | None:
    statement = (
        select(Conversation)
        .options(selectinload(Conversation.findings), selectinload(Conversation.audit_events))
        .where(Conversation.id == conversation_id)
        .execution_options(populate_existing=True)
    )
    return session.scalars(statement).first()


def list_conversations(
    session: Session,
    *,
    query: str | None = None,
    statuses: list[ConversationStatus] | None = None,
    severities: list[Severity] | None = None,
    policy_key: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    page: int = 1,
    page_size: int = 20,
    sort: str = "-created_at",
) -> tuple[list[Conversation], int]:
    filters = []
    if query:
        needle = f"%{query.strip()}%"
        filters.append(
            or_(
                Conversation.event_id.ilike(needle),
                Conversation.external_id.ilike(needle),
                Conversation.agent_id.ilike(needle),
                Conversation.id.ilike(needle),
                cast(Conversation.transcript, Text).ilike(needle),
                Conversation.findings.any(Finding.title.ilike(needle)),
            )
        )
    if statuses:
        filters.append(Conversation.status.in_([status.value for status in statuses]))
    if severities:
        filters.append(Conversation.severity.in_([severity.value for severity in severities]))
    if policy_key:
        filters.append(Conversation.findings.any(Finding.policy_key == policy_key))
    if start_date:
        filters.append(Conversation.started_at >= start_date)
    if end_date:
        filters.append(Conversation.started_at <= end_date)

    total = session.scalar(select(func.count()).select_from(Conversation).where(*filters)) or 0
    order_by = SORT_OPTIONS.get(sort, Conversation.created_at.desc())
    statement = (
        select(Conversation)
        .where(*filters)
        .order_by(order_by)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(session.scalars(statement).all()), total
