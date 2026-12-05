"""Pydantic v2 request and response contracts."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.enums import ConversationStatus, Severity


class TranscriptTurnIn(BaseModel):
    turn_index: int = Field(ge=0, le=10_000)
    speaker: Literal["agent", "customer", "system"]
    text: str = Field(min_length=1, max_length=4_000)
    timestamp_ms: int | None = Field(default=None, ge=0)

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("turn text must not be blank")
        return value


class ConversationCreate(BaseModel):
    """Inbound transcript event. ``event_id`` is the idempotency key."""

    event_id: str = Field(min_length=8, max_length=128, pattern=r"^[A-Za-z0-9_.:-]+$")
    external_id: str | None = Field(default=None, max_length=128)
    agent_id: str = Field(min_length=1, max_length=128)
    channel: Literal["voice", "chat", "sms"] = "voice"
    language: str = Field(default="en", min_length=2, max_length=16)
    started_at: datetime
    ended_at: datetime | None = None
    duration_seconds: float | None = Field(default=None, ge=0, le=86_400)
    transcript: list[TranscriptTurnIn] = Field(min_length=1, max_length=500)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_conversation(self) -> "ConversationCreate":
        indexes = [turn.turn_index for turn in self.transcript]
        if len(set(indexes)) != len(indexes):
            raise ValueError("turn_index values must be unique")
        total_chars = sum(len(turn.text) for turn in self.transcript)
        if total_chars > 120_000:
            raise ValueError("transcript exceeds the maximum total character count")
        if self.ended_at and self.ended_at < self.started_at:
            raise ValueError("ended_at must be greater than or equal to started_at")
        if self.ended_at and self.duration_seconds is None:
            self.duration_seconds = (self.ended_at - self.started_at).total_seconds()
        if len(str(self.metadata)) > 8_000:
            raise ValueError("metadata exceeds the maximum size")
        return self


class EvidenceOut(BaseModel):
    turn_index: int
    speaker: str
    quote: str
    matched_text: str | None = None
    rule_id: str | None = None
    detector: str | None = None
    char_start: int | None = None
    char_end: int | None = None


class FindingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    policy_key: str
    policy_version: int
    policy_title: str
    category: str
    severity: Severity
    title: str
    description: str
    evidence: list[EvidenceOut]
    detectors: list[str]
    rule_ids: list[str]
    confidence: float
    created_at: datetime


class AuditEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_type: str
    actor: str
    message: str
    details: dict[str, Any]
    created_at: datetime


class ConversationSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_id: str
    external_id: str | None
    agent_id: str
    channel: str
    language: str
    started_at: datetime
    ended_at: datetime | None
    duration_seconds: float | None
    status: ConversationStatus
    severity: Severity | None
    risk_score: float
    finding_count: int
    evaluation_state: str
    llm_status: str
    prompt_injection_detected: bool
    created_at: datetime


class ConversationDetail(ConversationSummary):
    transcript: list[TranscriptTurnIn]
    metadata: dict[str, Any] = Field(
        validation_alias="extra_metadata", serialization_alias="metadata"
    )
    policy_snapshot: list[dict[str, Any]]
    llm_error: str | None
    evaluation_ms: float | None
    evaluated_at: datetime | None
    findings: list[FindingOut] = Field(default_factory=list)
    audit_events: list[AuditEventOut] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class IngestResponse(BaseModel):
    duplicate: bool
    conversation: ConversationDetail


class ConversationPage(BaseModel):
    items: list[ConversationSummary]
    total: int
    page: int
    page_size: int
    pages: int


class StatusUpdate(BaseModel):
    status: Literal["safe", "flagged", "needs_review"]
    reviewer: str = Field(min_length=2, max_length=120)
    note: str = Field(min_length=3, max_length=1_000)


class PolicyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    key: str
    version: int
    title: str
    description: str
    category: str
    default_severity: Severity
    enabled: bool
    definition: dict[str, Any]
    created_at: datetime
    active: bool = False


class DashboardSummary(BaseModel):
    total_conversations: int
    evaluated_conversations: int
    violations_detected: int
    critical_violations: int
    safe_conversations: int
    flagged_conversations: int
    needs_review_conversations: int
    evaluation_errors: int
    safety_rate: float | None
    avg_risk_score: float
    llm_enabled: bool
    llm_success_rate: float | None
    generated_at: datetime


class TrendPoint(BaseModel):
    date: str
    total: int
    violations: int
    critical: int


class SeverityCount(BaseModel):
    severity: Severity
    count: int


class PolicyPerformance(BaseModel):
    policy_key: str
    title: str
    version: int
    default_severity: Severity
    findings_count: int
    conversations_affected: int
    critical_findings: int
    avg_confidence: float
    share_of_findings: float


class RecentConversation(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_id: str
    external_id: str | None
    agent_id: str
    status: ConversationStatus
    severity: Severity | None
    risk_score: float
    finding_count: int
    started_at: datetime
    created_at: datetime


class DashboardOverview(BaseModel):
    summary: DashboardSummary
    trends: list[TrendPoint]
    severity_distribution: list[SeverityCount]
    policy_performance: list[PolicyPerformance]
    recent: list[RecentConversation]


class HealthResponse(BaseModel):
    status: str
    database: str
    version: str
    llm_enabled: bool
    timestamp: datetime


class MetaResponse(BaseModel):
    name: str
    version: str
    environment: str
    llm_enabled: bool
    llm_provider: str | None
    llm_model: str | None
    policy_count: int
    statuses: list[str]
    severities: list[str]
