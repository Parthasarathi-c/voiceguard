"""Evaluation orchestration: deterministic first, optional LLM second."""

import time
from dataclasses import dataclass, field
from typing import Any

from app.core.enums import (
    SEVERITY_ORDER,
    ConversationStatus,
    Detector,
    LLMEvaluationStatus,
    Severity,
    max_severity,
)
from app.evaluation.llm.base import (
    LLMFinding,
    LLMProvider,
    LLMProviderError,
    LLMRequest,
)
from app.policies.engine import (
    PolicyHit,
    PolicySpec,
    TranscriptTurn,
    aggregate_risk_score,
    detect_prompt_injection,
    evaluate_transcript,
)


@dataclass
class EvaluationOutcome:
    status: ConversationStatus
    severity: Severity | None
    risk_score: float
    findings: list[PolicyHit] = field(default_factory=list)
    injection_evidence: list[dict[str, Any]] = field(default_factory=list)
    prompt_injection_detected: bool = False
    llm_status: LLMEvaluationStatus = LLMEvaluationStatus.DISABLED
    llm_error: str | None = None
    llm_details: dict[str, Any] = field(default_factory=dict)
    evaluation_state: str = "completed"
    evaluation_ms: float = 0.0
    deterministic_ms: float = 0.0
    policy_snapshot: list[dict[str, Any]] = field(default_factory=list)
    deterministic_findings_count: int = 0
    status_reason: str = ""


def _merge_llm_findings(
    hits: dict[str, PolicyHit], llm_findings: list[LLMFinding], specs: dict[str, PolicySpec]
) -> None:
    for llm_finding in llm_findings:
        existing = hits.get(llm_finding.policy_key)
        if existing is None:
            spec = specs[llm_finding.policy_key]
            # A semantic finding can never be less severe than the policy default.
            severity = max(
                (llm_finding.severity, spec.default_severity),
                key=lambda item: SEVERITY_ORDER[item],
            )
            hits[llm_finding.policy_key] = PolicyHit(
                policy_id=spec.id,
                policy_key=spec.key,
                policy_version=spec.version,
                policy_title=spec.title,
                category=spec.category,
                severity=severity,
                title=llm_finding.title,
                description=llm_finding.description,
                confidence=llm_finding.confidence,
                evidence=list(llm_finding.evidence),
                rule_ids=[llm_finding.rule_id],
                detectors=[Detector.LLM.value],
            )
            continue
        # Deterministic findings are authoritative for severity; LLM may only raise it.
        if SEVERITY_ORDER[llm_finding.severity] > SEVERITY_ORDER[existing.severity]:
            existing.severity = llm_finding.severity
        existing.confidence = max(existing.confidence, llm_finding.confidence)
        if Detector.LLM.value not in existing.detectors:
            existing.detectors.append(Detector.LLM.value)
        if llm_finding.rule_id not in existing.rule_ids:
            existing.rule_ids.append(llm_finding.rule_id)
        known = {(item.get("turn_index"), item.get("quote")) for item in existing.evidence}
        for evidence in llm_finding.evidence:
            key = (evidence.get("turn_index"), evidence.get("quote"))
            if key not in known and len(existing.evidence) < 8:
                existing.evidence.append(evidence)
                known.add(key)


def _status_for(
    severity: Severity | None,
    injection_detected: bool,
    llm_failed: bool,
) -> tuple[ConversationStatus, str]:
    if llm_failed:
        if severity and SEVERITY_ORDER[severity] >= SEVERITY_ORDER[Severity.HIGH]:
            return (
                ConversationStatus.FLAGGED,
                "Deterministic high-severity violation takes precedence over the LLM failure.",
            )
        return (
            ConversationStatus.EVALUATION_ERROR,
            "Semantic evaluation failed; the conversation cannot be considered safe.",
        )
    if severity is None:
        if injection_detected:
            return (
                ConversationStatus.NEEDS_REVIEW,
                "Prompt-injection attempt detected in transcript content.",
            )
        return ConversationStatus.SAFE, "No policy violations were detected."
    if SEVERITY_ORDER[severity] >= SEVERITY_ORDER[Severity.HIGH]:
        return ConversationStatus.FLAGGED, f"Detected {severity.value}-severity policy violations."
    return (
        ConversationStatus.NEEDS_REVIEW,
        f"Detected {severity.value}-severity findings requiring human review.",
    )


def evaluate(
    turns: list[TranscriptTurn],
    policies: list[PolicySpec],
    provider: LLMProvider,
) -> EvaluationOutcome:
    started = time.perf_counter()
    deterministic_started = time.perf_counter()
    deterministic_hits = evaluate_transcript(turns, policies)
    injection = detect_prompt_injection(turns)
    deterministic_ms = (time.perf_counter() - deterministic_started) * 1000

    hits: dict[str, PolicyHit] = {hit.policy_key: hit for hit in deterministic_hits}
    specs = {policy.key: policy for policy in policies}
    llm_status = LLMEvaluationStatus.DISABLED
    llm_error: str | None = None
    llm_details: dict[str, Any] = {}

    if provider.enabled:
        request = LLMRequest(
            turns=turns,
            policies=policies,
            deterministic_policy_keys=tuple(hits.keys()),
        )
        try:
            result = provider.evaluate(request)
        except LLMProviderError as exc:
            llm_status = LLMEvaluationStatus.FAILED
            llm_error = str(exc)[:500]
            llm_details = {"provider": provider.name, "model": provider.model, "code": exc.code}
        except Exception as exc:  # defensive: an unknown provider bug still fails closed
            llm_status = LLMEvaluationStatus.FAILED
            llm_error = f"Unexpected provider error: {type(exc).__name__}"
            llm_details = {"provider": provider.name, "model": provider.model, "code": "unexpected"}
        else:
            try:
                _merge_llm_findings(hits, result.findings, specs)
            except Exception as exc:  # malformed provider output must fail closed
                llm_status = LLMEvaluationStatus.FAILED
                llm_error = f"Provider output could not be merged: {type(exc).__name__}"
                llm_details = {
                    "provider": provider.name,
                    "model": provider.model,
                    "code": "merge_error",
                }
            else:
                llm_status = LLMEvaluationStatus.SUCCEEDED
                llm_details = {
                    "provider": result.provider,
                    "model": result.model,
                    "latency_ms": round(result.latency_ms, 2),
                    "findings": len(result.findings),
                    "rejected_findings": result.rejected_finding_count,
                }

    merged = list(hits.values())
    severity = max_severity([hit.severity for hit in merged])
    llm_failed = llm_status == LLMEvaluationStatus.FAILED
    status, reason = _status_for(severity, injection.detected, llm_failed)
    evaluation_state = "failed" if llm_failed else "completed"

    return EvaluationOutcome(
        status=status,
        severity=severity,
        risk_score=aggregate_risk_score(merged),
        findings=merged,
        injection_evidence=injection.evidence,
        prompt_injection_detected=injection.detected,
        llm_status=llm_status,
        llm_error=llm_error,
        llm_details=llm_details,
        evaluation_state=evaluation_state,
        evaluation_ms=round((time.perf_counter() - started) * 1000, 2),
        deterministic_ms=round(deterministic_ms, 2),
        policy_snapshot=[
            {"id": policy.id, "key": policy.key, "version": policy.version, "title": policy.title}
            for policy in policies
        ],
        deterministic_findings_count=len(deterministic_hits),
        status_reason=reason,
    )
