"""Provider interface for optional semantic policy evaluation."""

from dataclasses import dataclass
from typing import Any, Protocol

from app.core.enums import Severity
from app.policies.engine import PolicySpec, TranscriptTurn


@dataclass(frozen=True)
class LLMFinding:
    policy_key: str
    severity: Severity
    title: str
    description: str
    evidence: list[dict[str, Any]]
    confidence: float
    rule_id: str = "llm_semantic"


@dataclass
class LLMResult:
    findings: list[LLMFinding]
    provider: str
    model: str
    latency_ms: float
    raw_finding_count: int = 0
    rejected_finding_count: int = 0


@dataclass(frozen=True)
class LLMRequest:
    turns: list[TranscriptTurn]
    policies: list[PolicySpec]
    deterministic_policy_keys: tuple[str, ...] = ()


class LLMProviderError(Exception):
    """Raised for any provider failure. Never converted into a safe result."""

    def __init__(self, message: str, *, code: str = "provider_error") -> None:
        super().__init__(message)
        self.code = code


class LLMProvider(Protocol):
    name: str
    model: str
    enabled: bool

    def evaluate(self, request: LLMRequest) -> LLMResult:
        """Return grounded findings or raise LLMProviderError."""


class DisabledLLMProvider:
    """Default provider used when LLM evaluation is switched off."""

    name = "disabled"
    model = "none"
    enabled = False

    def evaluate(self, request: LLMRequest) -> LLMResult:
        raise LLMProviderError("LLM evaluation is disabled", code="disabled")
