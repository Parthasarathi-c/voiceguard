"""Transcript ingestion, search, investigation, and review endpoints."""

import math
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Query, Response, status

from app.api.deps import LLM, DbSession
from app.core.enums import ConversationStatus, Severity
from app.core.errors import NotFoundError, ServiceUnavailableError
from app.schemas import (
    AuditEventOut,
    ConversationCreate,
    ConversationDetail,
    ConversationPage,
    IngestResponse,
    StatusUpdate,
)
from app.services.conversations import get_conversation, list_conversations
from app.services.ingestion import apply_status_update, ingest_conversation, refresh_conversation
from app.services.policies import get_active_policies, to_spec

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.post(
    "",
    response_model=IngestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a voice-agent transcript",
)
def create_conversation(
    payload: ConversationCreate,
    response: Response,
    db: DbSession,
    provider: LLM,
) -> IngestResponse:
    policies = [to_spec(policy) for policy in get_active_policies(db)]
    if not policies:
        raise ServiceUnavailableError(
            "No active policies are configured; transcripts cannot be evaluated."
        )
    conversation, duplicate = ingest_conversation(db, payload, provider, policies)
    db.commit()
    refreshed = refresh_conversation(db, conversation.id)
    if refreshed is None:  # pragma: no cover - defensive
        raise NotFoundError("Conversation disappeared after ingestion")
    if duplicate:
        response.status_code = status.HTTP_200_OK
    return IngestResponse(
        duplicate=duplicate,
        conversation=ConversationDetail.model_validate(refreshed),
    )


@router.get("", response_model=ConversationPage, summary="Search and filter conversations")
def search_conversations(
    db: DbSession,
    q: str | None = Query(default=None, max_length=200, description="Free-text search"),
    status_filter: list[ConversationStatus] | None = Query(
        default=None, alias="status", description="Repeatable status filter"
    ),
    severity_filter: list[Severity] | None = Query(
        default=None, alias="severity", description="Repeatable severity filter"
    ),
    policy: str | None = Query(default=None, max_length=80),
    from_date: datetime | None = Query(default=None, alias="from"),
    to_date: datetime | None = Query(default=None, alias="to"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort: Literal[
        "created_at", "-created_at", "started_at", "-started_at", "risk_score", "-risk_score"
    ] = "-created_at",
) -> ConversationPage:
    items, total = list_conversations(
        db,
        query=q,
        statuses=status_filter,
        severities=severity_filter,
        policy_key=policy,
        start_date=from_date,
        end_date=to_date,
        page=page,
        page_size=page_size,
        sort=sort,
    )
    return ConversationPage(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=max(1, math.ceil(total / page_size)),
    )


@router.get("/{conversation_id}", response_model=ConversationDetail)
def get_conversation_detail(conversation_id: str, db: DbSession) -> ConversationDetail:
    conversation = get_conversation(db, conversation_id)
    if conversation is None:
        raise NotFoundError("Conversation not found")
    return ConversationDetail.model_validate(conversation)


@router.get("/{conversation_id}/audit", response_model=list[AuditEventOut])
def get_audit_trail(conversation_id: str, db: DbSession) -> list[AuditEventOut]:
    conversation = get_conversation(db, conversation_id)
    if conversation is None:
        raise NotFoundError("Conversation not found")
    return [AuditEventOut.model_validate(event) for event in conversation.audit_events]


@router.patch(
    "/{conversation_id}/status",
    response_model=ConversationDetail,
    summary="Record a human review decision",
)
def update_status(conversation_id: str, payload: StatusUpdate, db: DbSession) -> ConversationDetail:
    conversation = get_conversation(db, conversation_id)
    if conversation is None:
        raise NotFoundError("Conversation not found")
    apply_status_update(
        db,
        conversation,
        new_status=ConversationStatus(payload.status),
        reviewer=payload.reviewer,
        note=payload.note,
    )
    db.commit()
    refreshed = refresh_conversation(db, conversation_id)
    if refreshed is None:  # pragma: no cover - defensive
        raise NotFoundError("Conversation not found")
    return ConversationDetail.model_validate(refreshed)
