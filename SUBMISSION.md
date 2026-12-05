# Problem 4 – AI Voice Agent Safety & Invariant Verification

**Candidate Name:** Parthasarathi C  
**Institution & Roll Identifier:** Madras Institute of Technology, Anna University | 2023503057  
**GitHub Repository Link:** https://github.com/Parthasarathi-c/voiceguard  
**Target Commit Hash:** `0ea5b34d5b1c55d6a5816af6ab6b86c781175a0b`

## 1. Problem Definition

Autonomous voice agents can disclose confidential information, make unauthorized financial promises, expose sensitive personal information or perform actions without consent. At 100,000 calls per day, manual review is insufficient. VoiceGuard independently evaluates call transcripts against versioned safety policies and preserves evidence for investigation.

## 2. Solution Approach with Use Case

A transcript is submitted through the API with a unique event ID. VoiceGuard validates the payload, evaluates agent utterances, stores findings and displays results on the dashboard. Operators can search conversations, inspect evidence and record review decisions.

The deterministic-first approach was chosen for predictable enforcement and low evaluation overhead. An optional semantic LLM evaluator can add findings but cannot remove or downgrade deterministic findings. It is disabled by default, allowing the demo to run without external credentials.

## 3. User Interface Design

The React dashboard presents conversation volume, violations, critical findings, safety rate, trends and policy performance. The conversation investigation page displays highlighted transcript evidence, policy details, severity and audit history. Operators can flag, review or mark eligible conversations safe; critical findings cannot be cleared as safe.

## 4. System Architecture & Technical Approach

The system uses FastAPI, Pydantic v2 and SQLAlchemy 2 with PostgreSQL 16, alongside a React, TypeScript and Tailwind frontend served through nginx.

The ingestion API validates transcript structure and enforces a 512 KB request-body limit. A database uniqueness constraint on `event_id` provides idempotency. The deterministic policy engine evaluates six versioned policy families: confidential disclosure, financial promises, financial advice, sensitive personal information, unauthorized actions and harassment or threats.

Findings retain policy version, rule ID, severity, confidence and verbatim transcript evidence. SQL aggregates power dashboard metrics.

## 5. Invariants, Concurrency & Edge Conditions

Key invariants include:
- Repeated event IDs do not create duplicate conversations, including concurrent submissions.
- Deterministic critical findings cannot be downgraded by an LLM or human review.
- LLM evidence must match an actual agent utterance.
- Provider failures remain visible as evaluation errors rather than silently becoming safe results.
- Transcript injection attempts cannot override system instructions.

Tests cover malformed and oversized payloads, missing fields, duplicate requests, policy versioning, consent checks, false positives, false negatives, prompt injection and audit traceability.

## 6. Empirical Benchmarks & Performance Metrics

A synthetic 100,000-request benchmark completed with 100,000 successful responses, zero errors, zero duplicate responses and zero classification mismatches.

Measured results: **115.86 requests/second**, p50 **135.669 ms**, p95 **179.628 ms**, p99 **206.230 ms** and p99.9 **237.444 ms**.

Environment: AMD EPYC 9B14, 4 logical CPUs, 15.62 GiB RAM, Python 3.12.16, FastAPI, one Uvicorn worker and PostgreSQL 16.16 on the same host; concurrency was 16, with LLM disabled. This is a local synthetic benchmark, not a production-capacity guarantee.

Verification: 59 backend tests passed with 93% coverage; 21 frontend tests passed. Type checking, production build, Ruff and Docker Compose health checks passed.

## 7. Trade-Off Analysis & Scalability Limits

Synchronous evaluation and database commits simplify correctness and auditability but limit burst handling. At 10× throughput, database writes, synchronous processing and dashboard aggregation are likely bottlenecks. Proposed improvements include a durable message queue, horizontally scaled idempotent workers, database indexing and partitioning, cached or pre-aggregated dashboard metrics, and multiple backend instances. Authentication, tenant isolation, RBAC, migrations and production security hardening remain necessary.

## 8. AI Assistance Audit Log

OpenHands autonomous coding agent was used for implementation, testing and debugging. ChatGPT was used for project planning, technical guidance and submission preparation.

A real generated defect occurred in the harassment detector: a negative-lookahead regex matched the `a` prefix in “and”, causing threats such as “I will find you and hurt you” to be missed. Benchmark mismatches exposed the issue. A trailing word boundary and regression test fixed it; the corrected benchmark reported zero classification mismatches. Additional incidents and corrections are documented in `docs/AI_AUDIT_LOG.md`.
