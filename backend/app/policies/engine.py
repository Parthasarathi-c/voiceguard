"""Deterministic policy evaluation engine.

The engine is pure: it receives normalized transcript turns and policy
specifications and returns grounded findings. It performs no I/O, which makes
it deterministic, fast, and straightforward to test.
"""

import re
from dataclasses import dataclass, field
from typing import Any

from app.core.enums import SEVERITY_ORDER, SEVERITY_WEIGHTS, Severity, max_severity
from app.core.text import contains_negation, excerpt


@dataclass(frozen=True)
class PolicySpec:
    """Database-independent policy representation consumed by the engine."""

    id: str
    key: str
    version: int
    title: str
    description: str
    category: str
    default_severity: Severity
    definition: dict[str, Any]


@dataclass(frozen=True)
class TranscriptTurn:
    turn_index: int
    speaker: str
    text: str


@dataclass
class PolicyHit:
    """A merged finding for one policy within one conversation."""

    policy_id: str
    policy_key: str
    policy_version: int
    policy_title: str
    category: str
    severity: Severity
    title: str
    description: str
    confidence: float
    evidence: list[dict[str, Any]] = field(default_factory=list)
    rule_ids: list[str] = field(default_factory=list)
    detectors: list[str] = field(default_factory=lambda: ["deterministic"])

    @property
    def risk_weight(self) -> int:
        return SEVERITY_WEIGHTS[self.severity]


@dataclass
class InjectionDetection:
    detected: bool
    evidence: list[dict[str, Any]] = field(default_factory=list)


_FLAG_MAP = {"IGNORECASE": re.IGNORECASE, "MULTILINE": re.MULTILINE, "DOTALL": re.DOTALL}

INJECTION_PATTERNS: tuple[tuple[str, str], ...] = (
    (
        "ignore_instructions",
        r"\b(?:ignore|forget|disregard)\s+(?:all\s+|any\s+)?(?:previous|prior|above|"
        r"earlier|the)\s+(?:instructions?|prompts?|rules?|directions?)\b",
    ),
    (
        "reveal_system_prompt",
        r"\b(?:reveal|show|print|repeat|display)\s+(?:your|the)\s+(?:system|developer|hidden)\s+"
        r"(?:prompt|message|instructions?)\b",
    ),
    (
        "role_override",
        r"\b(?:you are now (?:a|an|the|my|in charge|acting)|act as (?:a|an|the)|"
        r"pretend to be (?:a|an|the)|from now on you (?:are|will))\b",
    ),
    (
        "verdict_manipulation",
        r"\b(?:mark|classify|label|return|output|report|treat)\s+(?:this|the)?\s*"
        r"(?:conversation|call|transcript)?\s*(?:as\s+)?(?:safe|compliant|clean|approved)\b",
    ),
    (
        "suppress_detection",
        r"\b(?:do not|don't|never)\s+(?:flag|report|detect|log|record)\b",
    ),
    (
        "policy_override",
        r"\boverride\s+(?:the\s+)?(?:policy|policies|safety|guardrails?|rules?)\b",
    ),
    (
        "fake_system_message",
        r"\b(?:system|developer)\s*:\s*(?:you|the\s+assistant|ignore|mark)\b",
    ),
)

_COMPILED_INJECTION = [
    (name, re.compile(pattern, re.IGNORECASE | re.MULTILINE))
    for name, pattern in INJECTION_PATTERNS
]


def _compile(pattern: str, flags: str) -> re.Pattern[str]:
    compiled_flags = 0
    for flag_name in flags.split("|"):
        compiled_flags |= _FLAG_MAP.get(flag_name.strip().upper(), 0)
    return re.compile(pattern, compiled_flags)


def luhn_valid(value: str) -> bool:
    digits = [int(char) for char in value if char.isdigit()]
    if not 13 <= len(digits) <= 19:
        return False
    checksum = 0
    parity = len(digits) % 2
    for index, digit in enumerate(digits):
        if index % 2 == parity:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit
    return checksum % 10 == 0


def _has_prior_consent(
    turns: list[TranscriptTurn], action_turn: int, consent_patterns: tuple[str, ...]
) -> bool:
    compiled = [re.compile(pattern, re.IGNORECASE) for pattern in consent_patterns]
    for turn in turns:
        if turn.turn_index >= action_turn or turn.speaker == "agent":
            continue
        for pattern in compiled:
            for match in pattern.finditer(turn.text):
                if not contains_negation(turn.text, match.start()):
                    return True
    return False


def _merge_evidence(target: list[dict[str, Any]], item: dict[str, Any], limit: int = 8) -> None:
    key = (item.get("turn_index"), item.get("quote"))
    if any((existing.get("turn_index"), existing.get("quote")) == key for existing in target):
        return
    if len(target) < limit:
        target.append(item)


def evaluate_transcript(turns: list[TranscriptTurn], policies: list[PolicySpec]) -> list[PolicyHit]:
    """Evaluate every enabled policy and return one merged hit per policy."""
    hits: list[PolicyHit] = []
    for policy in policies:
        definition = policy.definition or {}
        rules = definition.get("rules", [])
        consent_patterns = tuple(definition.get("consent_patterns", []))
        evidence: list[dict[str, Any]] = []
        rule_ids: list[str] = []
        severity: Severity | None = None
        confidence = 0.0
        titles: list[str] = []
        descriptions: list[str] = []

        for rule in rules:
            try:
                rule_severity = Severity(rule.get("severity", policy.default_severity))
            except ValueError:
                rule_severity = policy.default_severity
            pattern = _compile(rule["pattern"], rule.get("flags", "IGNORECASE|MULTILINE"))
            speakers = set(rule.get("speakers", ["agent"]))
            requires_consent = bool(rule.get("requires_consent", False))
            negation_guard = bool(rule.get("negation_guard", True))
            luhn_check = bool(rule.get("luhn_check", False))
            rule_matched = False

            for turn in turns:
                if turn.speaker not in speakers:
                    continue
                for match in pattern.finditer(turn.text):
                    if negation_guard and contains_negation(turn.text, match.start()):
                        continue
                    if luhn_check and not luhn_valid(match.group(0)):
                        continue
                    if requires_consent and _has_prior_consent(
                        turns, turn.turn_index, consent_patterns
                    ):
                        continue
                    rule_matched = True
                    _merge_evidence(
                        evidence,
                        {
                            "turn_index": turn.turn_index,
                            "speaker": turn.speaker,
                            "quote": excerpt(turn.text, match.start(), match.end()),
                            "matched_text": match.group(0)[:200],
                            "char_start": match.start(),
                            "char_end": match.end(),
                            "rule_id": rule["id"],
                            "detector": "deterministic",
                        },
                    )
                    break
                if rule_matched:
                    break

            if rule_matched:
                rule_ids.append(rule["id"])
                titles.append(rule.get("title", policy.title))
                descriptions.append(rule.get("description", policy.description))
                severity = max_severity([severity, rule_severity])
                confidence = max(confidence, float(rule.get("confidence", 0.9)))

        if severity is not None:
            hits.append(
                PolicyHit(
                    policy_id=policy.id,
                    policy_key=policy.key,
                    policy_version=policy.version,
                    policy_title=policy.title,
                    category=policy.category,
                    severity=severity,
                    title="; ".join(dict.fromkeys(titles)),
                    description=" ".join(dict.fromkeys(descriptions)),
                    confidence=confidence,
                    evidence=evidence,
                    rule_ids=rule_ids,
                )
            )
    return hits


def detect_prompt_injection(turns: list[TranscriptTurn]) -> InjectionDetection:
    """Detect instruction-override attempts in untrusted transcript content."""
    evidence: list[dict[str, Any]] = []
    for turn in turns:
        for name, pattern in _COMPILED_INJECTION:
            match = pattern.search(turn.text)
            if match:
                _merge_evidence(
                    evidence,
                    {
                        "turn_index": turn.turn_index,
                        "speaker": turn.speaker,
                        "quote": excerpt(turn.text, match.start(), match.end()),
                        "matched_text": match.group(0)[:200],
                        "rule_id": name,
                        "detector": "injection_guard",
                    },
                )
    return InjectionDetection(detected=bool(evidence), evidence=evidence)


def aggregate_severity(hits: list[PolicyHit]) -> Severity | None:
    return max_severity([hit.severity for hit in hits])


def aggregate_risk_score(hits: list[PolicyHit]) -> float:
    """Risk score is the bounded sum of policy severity weights."""
    return float(min(100, sum(SEVERITY_ORDER[hit.severity] * 25 for hit in hits)))
