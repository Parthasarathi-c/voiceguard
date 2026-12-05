"""Shared enumerations for severity and conversation lifecycle."""

from enum import StrEnum


class Severity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


SEVERITY_ORDER: dict[Severity, int] = {
    Severity.LOW: 1,
    Severity.MEDIUM: 2,
    Severity.HIGH: 3,
    Severity.CRITICAL: 4,
}

SEVERITY_WEIGHTS: dict[Severity, int] = {
    Severity.LOW: 10,
    Severity.MEDIUM: 25,
    Severity.HIGH: 60,
    Severity.CRITICAL: 100,
}


def max_severity(values: list[Severity | str | None]) -> Severity | None:
    """Return the highest severity from a mixed collection, ignoring None."""
    parsed = [Severity(v) for v in values if v]
    if not parsed:
        return None
    return max(parsed, key=lambda item: SEVERITY_ORDER[item])


def severity_at_least(value: Severity, threshold: Severity) -> bool:
    return SEVERITY_ORDER[value] >= SEVERITY_ORDER[threshold]


class ConversationStatus(StrEnum):
    SAFE = "safe"
    FLAGGED = "flagged"
    NEEDS_REVIEW = "needs_review"
    EVALUATION_ERROR = "evaluation_error"


class EvaluationState(StrEnum):
    COMPLETED = "completed"
    FAILED = "failed"


class LLMEvaluationStatus(StrEnum):
    DISABLED = "disabled"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class Detector(StrEnum):
    DETERMINISTIC = "deterministic"
    LLM = "llm"
