"""SQLAlchemy 2.0 ORM models for VoiceGuard."""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Identity,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from app.core.enums import ConversationStatus, Severity

JSON_TYPE = JSON().with_variant(JSONB, "postgresql")


def new_id() -> str:
    return str(uuid.uuid4())


def utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class Policy(Base):
    """An immutable, versioned policy document."""

    __tablename__ = "policies"
    __table_args__ = (
        UniqueConstraint("key", "version", name="uq_policies_key_version"),
        Index("ix_policies_key_enabled", "key", "enabled"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    key: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    default_severity: Mapped[Severity] = mapped_column(String(16), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    definition: Mapped[dict[str, Any]] = mapped_column(JSON_TYPE, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    findings: Mapped[list["Finding"]] = relationship(back_populates="policy")


class Conversation(Base):
    """An ingested voice-agent transcript and its evaluation outcome."""

    __tablename__ = "conversations"
    __table_args__ = (
        Index("ix_conversations_status_created", "status", "created_at"),
        Index("ix_conversations_severity_created", "severity", "created_at"),
        Index("ix_conversations_started_at", "started_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    event_id: Mapped[str] = mapped_column(String(128), nullable=False, unique=True, index=True)
    external_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    agent_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    channel: Mapped[str] = mapped_column(String(32), nullable=False, default="voice")
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="en")

    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)

    transcript: Mapped[list[dict[str, Any]]] = mapped_column(JSON_TYPE, nullable=False)
    extra_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSON_TYPE, nullable=False, default=dict
    )

    status: Mapped[ConversationStatus] = mapped_column(String(32), nullable=False, index=True)
    severity: Mapped[Severity | None] = mapped_column(String(16), nullable=True, index=True)
    risk_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    finding_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    evaluation_state: Mapped[str] = mapped_column(String(16), nullable=False, default="completed")
    llm_status: Mapped[str] = mapped_column(String(16), nullable=False, default="disabled")
    llm_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    prompt_injection_detected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    policy_snapshot: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON_TYPE, nullable=False, default=list
    )
    evaluation_ms: Mapped[float | None] = mapped_column(Float, nullable=True)

    evaluated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    findings: Mapped[list["Finding"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Finding.created_at",
    )
    audit_events: Mapped[list["AuditEvent"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="AuditEvent.seq",
    )


class Finding(Base):
    """One policy violation per conversation, with grounded evidence."""

    __tablename__ = "findings"
    __table_args__ = (
        UniqueConstraint("conversation_id", "policy_key", name="uq_findings_conversation_policy"),
        Index("ix_findings_policy_key", "policy_key"),
        Index("ix_findings_severity", "severity"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    conversation_id: Mapped[str] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    policy_id: Mapped[str] = mapped_column(ForeignKey("policies.id"), nullable=False)
    policy_key: Mapped[str] = mapped_column(String(80), nullable=False)
    policy_version: Mapped[int] = mapped_column(Integer, nullable=False)
    policy_title: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    severity: Mapped[Severity] = mapped_column(String(16), nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[list[dict[str, Any]]] = mapped_column(JSON_TYPE, nullable=False, default=list)
    detectors: Mapped[list[str]] = mapped_column(JSON_TYPE, nullable=False, default=list)
    rule_ids: Mapped[list[str]] = mapped_column(JSON_TYPE, nullable=False, default=list)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.9)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    conversation: Mapped[Conversation] = relationship(back_populates="findings")
    policy: Mapped[Policy] = relationship(back_populates="findings")


class AuditEvent(Base):
    """Append-only audit trail for ingestion, evaluation and review actions."""

    __tablename__ = "audit_events"
    __table_args__ = (
        Index("ix_audit_events_conversation_created", "conversation_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    seq: Mapped[int] = mapped_column(Integer, Identity(always=True), unique=True, index=True)
    conversation_id: Mapped[str | None] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), nullable=True, index=True
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    actor: Mapped[str] = mapped_column(String(120), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSON_TYPE, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )

    conversation: Mapped[Conversation | None] = relationship(back_populates="audit_events")
