"""Idempotent transcript ingestion and persistence of evaluation results."""

import logging
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.enums import ConversationStatus, Detector, LLMEvaluationStatus
from app.core.text import normalize_text
from app.evaluation.llm.base import LLMProvider
from app.models import Conversation, Finding
from app.policies.engine import PolicySpec, TranscriptTurn
from app.schemas import ConversationCreate, TranscriptTurnIn
from app.services import audit
from app.services.evaluation import evaluate

logger = logging.getLogger(__name__)


def _load_existing(session: Session, event_id: str) -> Conversation | None:
    statement = (
        select(Conversation)
        .options(selectinload(Conversation.findings), selectinload(Conversation.audit_events))
        .where(Conversation.event_id == event_id)
    )
    return session.scalars(statement).first()


def _ordered_turns(payload: ConversationCreate) -> list[TranscriptTurnIn]:
    return sorted(payload.transcript, key=lambda item: item.turn_index)


def _build_turns(payload: ConversationCreate) -> list[TranscriptTurn]:
    return [
        TranscriptTurn(
            turn_index=turn.turn_index,
            speaker=turn.speaker,
            text=normalize_text(turn.text),
        )
        for turn in _ordered_turns(payload)
    ]


def _finding_from_hit(conversation_id: str, hit: Any) -> Finding:
    return Finding(
        conversation_id=conversation_id,
        policy_id=hit.policy_id,
        policy_key=hit.policy_key,
        policy_version=hit.policy_version,
        policy_title=hit.policy_title,
        category=hit.category,
        severity=hit.severity,
        title=hit.title[:240],
        description=hit.description,
        evidence=hit.evidence,
        detectors=hit.detectors,
        rule_ids=hit.rule_ids,
        confidence=hit.confidence,
    )


def ingest_conversation(
    session: Session,
    payload: ConversationCreate,
    provider: LLMProvider,
    policies: list[PolicySpec],
) -> tuple[Conversation, bool]:
    """Persist one transcript and evaluate it. Returns (conversation, duplicate)."""
    existing = _load_existing(session, payload.event_id)
    if existing is not None:
        return existing, True

    ordered = _ordered_turns(payload)
    turns = _build_turns(payload)
    outcome = evaluate(turns, policies, provider)

    conversation = Conversation(
        event_id=payload.event_id,
        external_id=payload.external_id,
        agent_id=payload.agent_id,
        channel=payload.channel,
        language=payload.language,
        started_at=payload.started_at,
        ended_at=payload.ended_at,
        duration_seconds=payload.duration_seconds,
        transcript=[
            {**original.model_dump(), "text": normalized.text}
            for original, normalized in zip(ordered, turns, strict=True)
        ],
        extra_metadata=payload.metadata,
        status=outcome.status.value,
        severity=outcome.severity.value if outcome.severity else None,
        risk_score=outcome.risk_score,
        finding_count=len(outcome.findings),
        evaluation_state=outcome.evaluation_state,
        llm_status=outcome.llm_status.value,
        llm_error=outcome.llm_error,
        prompt_injection_detected=outcome.prompt_injection_detected,
        policy_snapshot=outcome.policy_snapshot,
        evaluation_ms=outcome.evaluation_ms,
        evaluated_at=None,
    )
    session.add(conversation)
    try:
        session.flush()
    except IntegrityError:
        # A concurrent request won the idempotency race.
        session.rollback()
        concurrent = _load_existing(session, payload.event_id)
        if concurrent is None:
            raise
        return concurrent, True

    for hit in outcome.findings:
        session.add(_finding_from_hit(conversation.id, hit))

    audit.record(
        session,
        conversation_id=conversation.id,
        event_type="ingested",
        actor="api:ingestion",
        message="Transcript accepted for evaluation.",
        details={
            "event_id": payload.event_id,
            "external_id": payload.external_id,
            "agent_id": payload.agent_id,
            "channel": payload.channel,
            "turns": len(turns),
            "transcript_chars": sum(len(turn.text) for turn in turns),
        },
    )
    if outcome.prompt_injection_detected:
        audit.record(
            session,
            conversation_id=conversation.id,
            event_type="prompt_injection_detected",
            actor="guardrail:injection",
            message="Instruction-override patterns were found and treated as untrusted data.",
            details={"evidence": outcome.injection_evidence},
        )
    audit.record(
        session,
        conversation_id=conversation.id,
        event_type="deterministic_evaluation",
        actor="evaluator:deterministic",
        message=f"Deterministic engine evaluated {len(policies)} policy versions.",
        details={
            "policy_versions": [
                {"key": item["key"], "version": item["version"]} for item in outcome.policy_snapshot
            ],
            "findings": outcome.deterministic_findings_count,
            "duration_ms": outcome.deterministic_ms,
            "rule_ids": sorted(
                {
                    rule
                    for hit in outcome.findings
                    for rule in hit.rule_ids
                    if Detector.DETERMINISTIC.value in hit.detectors
                }
            ),
        },
    )
    if outcome.llm_status == LLMEvaluationStatus.DISABLED:
        audit.record(
            session,
            conversation_id=conversation.id,
            event_type="llm_evaluation",
            actor="evaluator:llm",
            message="LLM semantic evaluation is disabled by configuration.",
            details={"status": "disabled"},
        )
    elif outcome.llm_status == LLMEvaluationStatus.FAILED:
        audit.record(
            session,
            conversation_id=conversation.id,
            event_type="llm_evaluation",
            actor="evaluator:llm",
            message="LLM semantic evaluation failed; result is not considered safe.",
            details={"status": "failed", "error": outcome.llm_error, **outcome.llm_details},
        )
    else:
        audit.record(
            session,
            conversation_id=conversation.id,
            event_type="llm_evaluation",
            actor="evaluator:llm",
            message="LLM semantic evaluation completed.",
            details={"status": "succeeded", **outcome.llm_details},
        )
    audit.record(
        session,
        conversation_id=conversation.id,
        event_type="status_assigned",
        actor="evaluator:policy-engine",
        message=outcome.status_reason,
        details={
            "status": outcome.status.value,
            "severity": outcome.severity.value if outcome.severity else None,
            "finding_count": len(outcome.findings),
            "risk_score": outcome.risk_score,
            "prompt_injection_detected": outcome.prompt_injection_detected,
            "llm_status": outcome.llm_status.value,
        },
    )
    conversation.evaluated_at = datetime.now(UTC)
    session.flush()
    logger.info(
        "evaluated conversation event_id=%s status=%s findings=%s duration_ms=%s",
        payload.event_id,
        outcome.status.value,
        len(outcome.findings),
        outcome.evaluation_ms,
    )
    return conversation, False


def refresh_conversation(session: Session, conversation_id: str) -> Conversation | None:
    statement = (
        select(Conversation)
        .options(selectinload(Conversation.findings), selectinload(Conversation.audit_events))
        .where(Conversation.id == conversation_id)
        .execution_options(populate_existing=True)
    )
    return session.scalars(statement).first()


def apply_status_update(
    session: Session,
    conversation: Conversation,
    *,
    new_status: ConversationStatus,
    reviewer: str,
    note: str,
) -> Conversation:
    from app.core.errors import ConflictError

    previous = conversation.status
    if new_status == ConversationStatus.SAFE and any(
        finding.severity == "critical" for finding in conversation.findings
    ):
        raise ConflictError(
            "A conversation with critical findings cannot be marked safe; "
            "keep it flagged or move it to needs_review.",
            code="critical_findings_present",
        )
    conversation.status = new_status.value
    audit.record(
        session,
        conversation_id=conversation.id,
        event_type="status_changed",
        actor=f"reviewer:{reviewer}",
        message=f"Status changed from {previous} to {new_status.value}.",
        details={"previous": previous, "new": new_status.value, "note": note},
    )
    session.flush()
    return conversation
