"""Append-only audit trail helpers."""

from typing import Any

from sqlalchemy.orm import Session

from app.models import AuditEvent


def record(
    session: Session,
    *,
    conversation_id: str | None,
    event_type: str,
    actor: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> AuditEvent:
    event = AuditEvent(
        conversation_id=conversation_id,
        event_type=event_type,
        actor=actor,
        message=message,
        details=details or {},
    )
    session.add(event)
    return event
