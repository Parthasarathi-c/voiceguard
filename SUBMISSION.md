# VoiceGuard — Independent Safety Verification for AI Voice Agents

**Yubi Engineering Campus Challenge · Problem Statement 4**

## The problem

An AI voice agent can guarantee a loan approval, read out a Social Security number,
transfer money without consent, or threaten a customer. At 100,000 calls per day, human
review cannot cover every conversation, and asking the voice agent to police itself is not
independent verification.

## The solution

VoiceGuard is an out-of-band monitor. A transcript is submitted with a unique event ID,
evaluated against versioned policies, and stored with grounded evidence, evaluator
provenance, and an append-only audit trail. Operators get a dashboard and an investigation
workflow; they do not have to trust the voice agent's own safety claim.

The demo runs with one command and needs no external credential:

```bash
docker compose up --build
# http://localhost:8080
```

The stack is PostgreSQL 16, a FastAPI/SQLAlchemy 2 backend, and a React/TypeScript/Tailwind
frontend behind nginx. Twenty-eight fictional demo calls are seeded on first start.

## What is implemented

**Ingestion.** `POST /api/v1/conversations` validates required fields, speaker values,
unique turn indexes, timestamps, transcript size, and metadata size. A streaming body
limit returns HTTP 413. `event_id` is a database-enforced idempotency key; concurrent
duplicate submissions produce one row and HTTP 200 for the losers.

**Policy engine.** Six required policy families are versioned as immutable
`(key, version)` documents: confidential disclosure, unauthorized financial promises,
unapproved financial advice, sensitive PII exposure, unauthorized actions or missing
consent, and harassment/threats/abuse. The deterministic engine evaluates agent turns,
supports negation guards, Luhn validation, and prior-consent gating, and records a rule
ID, policy version, severity, confidence, and verbatim evidence excerpt for every finding.

**AI evaluation.** Deterministic rules always run first. Semantic evaluation is optional
and disabled by default. When enabled, the LLM can only add findings or raise severity; it
can never remove or downgrade a deterministic finding. Every LLM evidence quote must be a
verbatim substring of an agent turn or it is rejected. Timeouts, HTTP errors, invalid JSON,
empty responses, and missing keys produce `evaluation_error`, never a silent `safe`.
Transcripts are escaped inside a delimited untrusted-data block, the system prompt forbids
following transcript instructions, and a deterministic guard detects instruction-override
attempts without suppressing real violations.

**Violation management.** Severities are low, medium, high, and critical. Statuses are
safe, flagged, needs_review, and evaluation_error. Search, filters, sorting, pagination,
full investigation payloads, transcript evidence highlighting, and an append-only audit
trail are implemented. A conversation with critical findings cannot be marked safe.

**Dashboard.** Every number is a SQL aggregate over stored rows: total conversations,
violations, critical violations, safety rate, daily trends, severity distribution, policy
performance, recent flagged calls, and evaluation health. There are no hard-coded metrics.
Loading, empty, and error states are handled.

## Evidence

- **59 backend tests** run against a real PostgreSQL database. They cover safe and unsafe
  transcripts, all six policies, false positives and false negatives, duplicate and
  concurrent submissions, malformed and oversized payloads, missing fields, provider
  failure, timeout, invalid JSON, hallucinated evidence, prompt injection, critical
  precedence, policy versioning, audit traceability, and dashboard aggregates.
- **21 frontend tests** cover formatting, badges, empty/error states, dashboard KPIs,
  filters, investigation rendering, evidence highlighting, and review validation.
- `docker compose up --build` was run; all three services reported healthy, and the
  dashboard, investigation screen, and API were exercised through nginx.
- A reproducible **100,000-request synthetic benchmark** was executed against a real
  uvicorn + PostgreSQL process. Actual hardware, software, concurrency, throughput, and
  p50/p95/p99 latency are recorded in `docs/BENCHMARK.md`. It is explicitly a local
  simulation, not a production capacity claim.

## AI audit

Development used the OpenHands autonomous coding agent (Default LLM profile) with terminal,
file, test, Docker, and browser tools. One real AI-generated defect: the first dashboard
aggregate used `{(key, version): row for row in rows}` without binding `key` or `version`,
causing a `NameError` and HTTP 500 on `/dashboard/overview`. The traceback isolated it to
`get_policy_performance`; the fix indexes `row[0]` and `row[1]`, and dashboard tests now
exercise the endpoint. A second real defect was a stale SQLAlchemy relationship that hid
the `status_changed` audit event after a review; it was fixed with
`populate_existing=True`. Details, including a policy-versioning bug and a
prompt-injection false positive, are in `docs/AI_AUDIT_LOG.md`.

## Limitations

This is a prototype. It has no authentication, tenant isolation, or RBAC, and uses
`create_all` rather than migrations. Policies are English-first regexes that need
red-teaming and labeled calibration. The benchmark is a single-node local simulation; it
does not demonstrate HA, multi-region behavior, or production readiness. Docker Compose
runs one backend worker; horizontal scale needs a queue and idempotent workers.

## Why it matters

VoiceGuard separates the safety decision from the system it judges. Deterministic
policy is authoritative, the optional model can only make the result stricter, failures
fail closed, and every decision is evidence-backed and auditable. That is the minimum
architecture for deploying AI voice agents at scale without relying on trust.
