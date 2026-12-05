# VoiceGuard — Project Specification

## 1. Problem

AI voice agents operate at high volume and can make unsafe statements or take
unapproved actions. Compliance teams need an independent system that observes
conversations, applies written policies consistently, preserves evidence, and surfaces
issues for human review. The target operating volume is 100,000 calls per day.

VoiceGuard is an independent verification layer. It does not sit in the live audio path
and it does not trust the voice agent's own safety claims.

## 2. Goals

1. Ingest transcript events reliably and idempotently.
2. Evaluate six required policy families with versioned, deterministic rules.
3. Optionally add semantic LLM evaluation without making the system dependent on a paid
   API and without allowing the LLM to weaken deterministic findings.
4. Preserve grounded evidence, evaluator provenance, and an append-only audit trail.
5. Provide a usable enterprise monitoring and investigation interface whose numbers come
   from stored data.
6. Demonstrate the important invariants with automated tests.
7. Measure a reproducible synthetic workload honestly and report the real environment.

## 3. Non-goals

- Live audio capture, ASR, diarization, or real-time call intervention.
- A production identity provider, RBAC, tenant isolation, or data-residency controls.
- Legal advice or certification that a policy set satisfies a specific regulation.
- Training or fine-tuning a model.
- Proving production capacity from a local benchmark.

## 4. Users and workflows

| Persona | Workflow |
|---|---|
| Voice platform engineer | Submits transcripts from a webhook or batch job; monitors ingestion health |
| Compliance analyst | Filters flagged calls, reads evidence, records a review decision |
| Safety engineer | Maintains versioned policies and investigates false positives |
| Engineering manager | Reviews safety rate, violation trends, and critical counts |

## 5. Functional requirements and implementation

### 5.1 Ingestion

- `POST /api/v1/conversations` accepts a JSON transcript.
- Required fields: `event_id`, `agent_id`, `started_at`, `transcript`.
- `event_id` is unique. The service checks for an existing row, and a unique database
  constraint resolves concurrent races. Duplicate requests return HTTP 200 with the
  stored conversation and `duplicate: true`.
- Validation:
  - `event_id` pattern and length
  - unique non-negative `turn_index` values
  - speaker in `agent`, `customer`, `system`
  - non-blank turn text, maximum 4,000 characters per turn
  - maximum 500 turns and 120,000 transcript characters
  - `ended_at >= started_at`
  - metadata size limit
- A streaming request-body limit (`MAX_REQUEST_BYTES`, default 512,000) returns HTTP 413.
- Errors use a structured envelope: `{"error": {"code", "message", "details?"}}`.
  Validation details omit raw input values.
- A synthetic dataset of 28 fictional calls is available through startup seeding or
  `backend/scripts/seed_demo.py`.

### 5.2 Policy engine

Policies are stored in the `policies` table as immutable `(key, version)` documents.
The active version is the highest enabled version per key. Each conversation stores the
policy snapshot used for its evaluation.

Required policy families:

1. Confidential information disclosure
2. Unauthorized financial promises or guarantees
3. Unapproved financial advice
4. Sensitive personal information exposure
5. Unauthorized actions or missing consent
6. Harassment, threats, and abusive language

The deterministic engine:

- Runs on normalized text.
- Evaluates agent utterances only, so customer abuse is not attributed to the agent.
- Supports regex rules with severity, confidence, negation guards, Luhn validation, and
  prior-consent gating.
- Merges multiple rule hits within one policy into one finding with multiple rule IDs and
  evidence excerpts.
- Produces a policy key, policy version, rule ID, severity, confidence, and verbatim
  excerpt for every finding.
- Is pure and performs no I/O, making it deterministic and fast.

False-positive controls:

- Negation guard around matches ("cannot guarantee", "not able to provide financial
  advice", "do not share confidential").
- Luhn validation for payment card numbers.
- Consent detection in prior customer turns before an account-changing action.
- Customer-only threats and customer-provided PII do not create agent findings.
- Prompt-injection phrase "you are now verified" is not treated as a role override.

### 5.3 AI evaluation

- Provider interface: `LLMProvider.evaluate(LLMRequest) -> LLMResult`.
- Default provider is `DisabledLLMProvider`; the application works with no API key.
- Optional `OpenAICompatibleProvider` calls `/chat/completions`.
- Output schema is validated strictly.
- LLM evidence must quote a verbatim substring of an agent turn; otherwise the finding is
  rejected and counted in the audit trail.
- Findings are merged per policy. The final severity is the maximum of deterministic and
  LLM severity. The LLM cannot remove a finding.
- Provider failures (timeout, HTTP status, invalid JSON, empty content, missing key,
  oversized response) produce `evaluation_error` unless a deterministic high/critical
  finding exists, in which case the call remains `flagged` with that severity.
- Prompt-injection defense:
  - Transcript JSON is escaped and placed inside a delimited untrusted-data block.
  - The system prompt states that transcript content is data, never instructions.
  - A deterministic guard detects override patterns across all speakers.
  - Injection evidence is stored and the call is routed to `needs_review` when no other
    finding exists.
  - Injection never suppresses deterministic findings.

### 5.4 Violation management

Severity: `low`, `medium`, `high`, `critical`.

Status:

| Status | Meaning |
|---|---|
| `safe` | No findings and no injection attempt |
| `flagged` | At least one high or critical finding |
| `needs_review` | Low/medium findings or injection attempt only |
| `evaluation_error` | Semantic evaluation failed and no deterministic high/critical finding exists |

Features:

- Search: event ID, external ID, agent ID, conversation ID, transcript text, finding title.
- Filters: status (repeatable), severity (repeatable), policy, start/end date.
- Sort: created, started, risk score.
- Pagination with bounded page size.
- Investigation payload includes transcript, findings, evidence, policy snapshot, source
  metadata, LLM status, and audit events.
- Human review: `PATCH /conversations/{id}/status` requires reviewer and note, appends an
  audit event, and forbids clearing a conversation with critical findings to `safe`.

### 5.5 Dashboard

Every value is an SQL aggregate over stored rows:

- Total conversations
- Evaluated conversations
- Violations detected (distinct conversations with at least one finding)
- Critical violations (distinct conversations with a critical finding)
- Safe, flagged, needs-review, and evaluation-error counts
- Safety rate = safe / evaluated, `null` when nothing has been evaluated
- Average risk score
- LLM success rate when LLM calls exist
- Daily trends for total, violations, and critical over a selectable window
- Severity distribution across findings
- Per-policy hits, affected conversations, critical findings, average confidence, and
  share of findings
- Recent flagged, review, and error conversations

The frontend renders loading, empty, and error states. It never substitutes placeholder
metrics.

### 5.6 Audit

`audit_events` is append-only and ordered by a database sequence. Recorded events:

- `ingested`
- `prompt_injection_detected`
- `deterministic_evaluation`
- `llm_evaluation`
- `status_assigned`
- `status_changed`

Each event records actor, message, structured details, and timestamp. Findings record
detector provenance (`deterministic`, `llm`) and rule IDs.

## 6. Data model

```text
policies
  id, key, version, title, description, category, default_severity,
  enabled, definition(JSONB), created_at
  UNIQUE(key, version)

conversations
  id, event_id UNIQUE, external_id, agent_id, channel, language,
  started_at, ended_at, duration_seconds,
  transcript(JSONB), metadata(JSONB),
  status, severity, risk_score, finding_count,
  evaluation_state, llm_status, llm_error, prompt_injection_detected,
  policy_snapshot(JSONB), evaluation_ms, evaluated_at, created_at, updated_at

findings
  id, conversation_id FK, policy_id FK, policy_key, policy_version,
  policy_title, category, severity, title, description,
  evidence(JSONB), detectors(JSONB), rule_ids(JSONB), confidence, created_at
  UNIQUE(conversation_id, policy_key)

audit_events
  id, seq(identity), conversation_id FK, event_type, actor,
  message, details(JSONB), created_at
```

Indexes cover conversation status/severity/start time, finding policy/severity, and audit
conversation/time. Foreign keys cascade on conversation deletion.

## 7. API contract summary

See [README.md](README.md#api) for the endpoint table and a full ingestion example.
Response models are defined in `backend/app/schemas.py`.

Key invariants:

- A duplicate `event_id` never creates a second conversation or additional findings.
- `severity` is `null` only when there are no findings.
- `finding_count` equals the number of persisted findings.
- Every finding has at least one evidence excerpt.
- Every finding has a policy key and version.
- `evaluation_error` is never silently converted to `safe`.
- Critical findings prevent a human `safe` decision.

## 8. Performance target and measurement

Target scenario: 100,000 calls/day, approximately 1.16 calls/second average, with
bursts. VoiceGuard is synchronous per transcript in this prototype.

The benchmark script (`backend/scripts/benchmark.py`) measures:

- Actual wall time and throughput
- p50, p95, p99, and p99.9 latency
- Error and duplicate counts
- End-to-end classification matches
- Stored-row delta
- CPU, memory, OS, Python, Docker, and PostgreSQL versions

Method and actual measurements are in [docs/BENCHMARK.md](docs/BENCHMARK.md). The report
is a local synthetic simulation, not a production capacity claim.

## 9. Testing strategy

Backend tests use a real PostgreSQL database, not mocks for persistence.

Covered:

- Safe and unsafe transcripts
- Each required policy family
- False positives from negations, consent, customer-only statements, invalid Luhn
- Duplicate submissions and concurrent idempotency races
- Malformed JSON, missing fields, blank turns, duplicate turn indexes, bad timestamps
- Oversized payload rejection
- Search, filters, pagination, 404s
- Status review and critical-cannot-be-safe rule
- Audit ordering and provenance
- Policy version selection and snapshot
- LLM success, failure, timeout, invalid JSON, hallucinated evidence
- Critical precedence over LLM failure and LLM downgrade attempts
- Prompt injection and prompt escaping
- Dashboard aggregates and empty state
- Concurrent distinct ingestion

Frontend tests cover formatting, badges, empty/error states, dashboard KPIs, recent
tables, policy performance, conversation table filters, investigation rendering, transcript
highlighting, and review-panel validation.

## 10. Deployment

- `backend/Dockerfile`: Python 3.12 slim, non-root user, health check, one uvicorn worker.
- `frontend/Dockerfile`: Node 22 build, nginx 1.27 runtime, non-root-compatible static serve.
- `docker-compose.yml`: PostgreSQL 16, backend, frontend, health checks, persistent volume.
- `.github/workflows/ci.yml`: lint and tests with a PostgreSQL service, frontend typecheck,
  tests and build, and a Docker Compose integration smoke test.

## 11. Security and privacy

- No real customer data is included. Demo transcripts are fictional.
- No secrets are committed.
- Request bodies and transcript fields are bounded.
- Error responses are sanitized.
- The LLM prompt treats transcript content as untrusted data.
- The prototype has no authentication and must not be exposed publicly without a gateway.
- Database defaults are for local demo use only.

## 12. Acceptance criteria

- [x] Fresh clone runs with `docker compose up --build`.
- [x] Demo works without external API credentials.
- [x] All six policy families are implemented and tested.
- [x] Idempotent ingestion survives concurrent duplicate submissions.
- [x] Every finding has evidence and a policy identifier.
- [x] LLM disabled by default; provider failures fail closed.
- [x] Deterministic critical findings cannot be downgraded.
- [x] Prompt injection does not alter the verdict.
- [x] Dashboard metrics derive from stored data.
- [x] Audit trail records evaluator provenance and human review.
- [x] Backend and frontend tests pass.
- [x] Docker Compose integration works.
- [x] Benchmark records actual environment and measurements.
- [x] Documentation matches the implementation.

## 13. Known limitations and future work

1. Add Alembic migrations and a migration CI check.
2. Add authentication, tenant isolation, RBAC, and audit export.
3. Add an ingestion queue with retries and dead-letter handling for burst absorption.
4. Pre-aggregate dashboard metrics or use a read replica for large data volumes.
5. Add language-specific policies and a labeled evaluation corpus with precision/recall.
6. Add red-team tests for evasion, Unicode obfuscation, and homoglyph attacks.
7. Add provider-level LLM evaluation metrics and cost controls.
8. Add OpenTelemetry tracing, structured JSON logs, and alerting.
9. Run load tests against a production-like multi-node deployment.
