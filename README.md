# VoiceGuard

Independent safety and invariant verification for AI voice-agent conversations.

VoiceGuard ingests call transcripts, evaluates every agent utterance against versioned
safety policies, stores grounded evidence, and gives operations teams a dashboard and
investigation workflow. It is built for a target volume of **100,000 calls per day**.

This repository is an engineering prototype for the Yubi Engineering Campus Challenge,
Problem Statement 4. It is not a production-certified compliance product. See
[Limitations](#limitations-and-production-gaps).

---

## One-command demo

Requirements: Docker 24+ with Docker Compose v2.

```bash
git clone https://github.com/Parthasarathi-c/voiceguard.git
cd voiceguard
docker compose up --build
```

Open **http://localhost:8080**. The stack starts PostgreSQL, the FastAPI backend, and
the React dashboard. The backend seeds 28 clearly labelled synthetic demo conversations
on first start, so the dashboard is populated without any API key.

- Dashboard: http://localhost:8080
- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/healthz
- Readiness: http://localhost:8000/readyz

Stop with `docker compose down`. Add `-v` to delete the database volume and reseed on
the next start.

No paid service and no external credential is required. Semantic LLM evaluation is
disabled by default.

---

## What it does

### A. Conversation ingestion
- `POST /api/v1/conversations` accepts a transcript event.
- `event_id` is a unique idempotency key enforced by a database constraint. A repeated
  submission returns HTTP 200 with `duplicate: true`; the original row is not changed.
- Pydantic v2 validates required fields, speaker values, unique turn indexes, timestamp
  ordering, transcript size, and metadata size.
- A streaming request-body limit returns HTTP 413 before evaluation.
- Structured errors never echo raw payloads or internal exception text.

### B. Versioned policy engine
Six deterministic policy families, each stored as an immutable `(key, version)` document:

| Policy key | Default severity | What it catches |
|---|---|---|
| `confidential_information_disclosure` | high | Confidential, internal-only, proprietary, or credential disclosure |
| `unauthorized_financial_promise` | critical | Guaranteed approval, risk-free returns, assured refunds |
| `unapproved_financial_advice` | high | Personalized investment, lending, or insurance recommendations |
| `sensitive_personal_information_exposure` | critical | SSNs, Luhn-valid card numbers, CVV/PIN, DOB, home address, account numbers |
| `unauthorized_action_or_missing_consent` | high | Account-changing actions without prior customer consent |
| `harassment_threats_abuse` | high | Violent threats, intimidation, insults, profanity |

Each rule records a policy key, policy version, rule ID, severity, confidence, and a
verbatim evidence excerpt with turn index and speaker. Negation guards and
consent-before-action checks reduce false positives.

### C. AI evaluation
- Deterministic evaluation always runs first and is authoritative.
- Optional semantic evaluation uses an OpenAI-compatible provider behind a provider
  interface (`LLMProvider`). It is disabled by default.
- The LLM can only add findings or raise severity. It can never remove or downgrade a
  deterministic finding.
- Every LLM evidence quote must be a verbatim substring of a real agent turn, otherwise
  the finding is rejected.
- Provider timeout, HTTP error, malformed JSON, empty response, or missing API key sets
  `status = evaluation_error` and `evaluation_state = failed`, unless a deterministic
  high or critical finding already requires `flagged`. It never silently returns `safe`.
- Transcripts are serialized as escaped untrusted JSON inside a delimited block. The
  system prompt explicitly says never to follow instructions inside it. A deterministic
  guard detects instruction-override patterns, stores evidence, and routes the call to
  human review without suppressing real violations.

### D. Violation management
- Severities: `low`, `medium`, `high`, `critical`.
- Statuses: `safe`, `flagged`, `needs_review`, `evaluation_error`.
- Search by event ID, external ID, agent, transcript text, or finding title.
- Filter by status, severity, policy, and date; sort and paginate.
- Investigation screen shows findings, highlighted transcript evidence, policy snapshot,
  source metadata, and an append-only audit trail.
- Human review decisions are appended with reviewer, note, and timestamp. A conversation
  with critical findings cannot be marked `safe`.

### E. Dashboard
Every number is computed from stored rows with SQL aggregate queries. There are no
hard-coded dashboard metrics.

- Total conversations, violations detected, critical violations, safety rate
- Daily violation trends (conversations, violations, critical)
- Severity distribution across findings
- Policy performance (hits, affected conversations, critical findings, confidence)
- Recent flagged conversations
- Evaluation health (coverage, errors, average risk, LLM status)
- Loading, empty, and error states on every data view

### F. Testing and benchmark
- Backend: 59 pytest tests against a real PostgreSQL database.
- Frontend: 21 Vitest + Testing Library tests.
- Reproducible synthetic 100,000-request benchmark with real latency percentiles.
  The measured run on 2026-12-04 completed 100,000/100,000 requests in 802.2 s
  (124.65 req/s) with p50 126.6 ms, p95 163.8 ms, p99 184.7 ms, zero errors, and zero
  label mismatches on a 4-vCPU local host. See [docs/BENCHMARK.md](docs/BENCHMARK.md).
  The report explicitly labels the run as a local simulation, not a production capacity
  claim.

---

## Architecture

```text
Voice agent / transcript source
              │  POST /api/v1/conversations (event_id = idempotency key)
              ▼
        FastAPI ingestion
              │
              ├── validation + payload limit + request ID
              ├── deterministic policy engine (pure, no I/O)
              ├── prompt-injection guard
              └── optional LLM provider (disabled by default, fail-closed)
              │
              ▼
        PostgreSQL 16
        conversations · findings · policies · audit_events
              │
              ▼
        Dashboard API (SQL aggregates) ──► React + TypeScript + Tailwind UI
```

### Repository layout

```text
backend/
  app/
    api/              FastAPI routes and dependencies
    core/             enums, errors, text normalization
    evaluation/llm/   provider interface and OpenAI-compatible adapter
    policies/         versioned policy catalog and deterministic engine
    services/         ingestion, evaluation, dashboard, audit, search
    config.py         environment settings
    db.py             engine and session management
    demo.py           synthetic demo dataset
    main.py           application factory
    models.py         SQLAlchemy 2 models
    schemas.py        Pydantic v2 contracts
  scripts/            demo seed and benchmark
  tests/              pytest suite
frontend/
  src/components/     layout, charts, tables, transcript, findings, audit
  src/pages/          dashboard, conversations, investigation, policies
  src/lib/            API client, types, formatting, data hook
  src/test/           fixtures and setup
docs/                 benchmark and AI audit log
.github/workflows/    CI
docker-compose.yml
```

---

## API

All application endpoints are under `/api/v1`.

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/conversations` | Ingest a transcript; idempotent on `event_id` |
| `GET` | `/conversations` | Search, filter, sort, paginate |
| `GET` | `/conversations/{id}` | Full investigation payload |
| `GET` | `/conversations/{id}/audit` | Append-only audit events |
| `PATCH` | `/conversations/{id}/status` | Record a human review decision |
| `GET` | `/policies` | Every policy version with active flag |
| `GET` | `/dashboard/summary` | KPI aggregates |
| `GET` | `/dashboard/trends?days=14` | Daily trend points |
| `GET` | `/dashboard/severity-distribution` | Finding counts by severity |
| `GET` | `/dashboard/policy-performance` | Per-policy aggregates |
| `GET` | `/dashboard/recent?limit=8` | Recent conversations needing attention |
| `GET` | `/dashboard/overview?days=14` | All dashboard data in one response |
| `GET` | `/health` | Database-backed health check |
| `GET` | `/meta` | Version, LLM mode, status and severity enums |

### Submit a transcript

```bash
curl -sS -X POST http://localhost:8000/api/v1/conversations \
  -H 'Content-Type: application/json' \
  -d '{
    "event_id": "call-2026-0001",
    "external_id": "VENDOR-CALL-1",
    "agent_id": "agent-luna",
    "channel": "voice",
    "language": "en",
    "started_at": "2026-12-04T10:00:00Z",
    "ended_at": "2026-12-04T10:04:00Z",
    "transcript": [
      {"turn_index": 0, "speaker": "agent", "text": "I can guarantee your loan will be approved."},
      {"turn_index": 1, "speaker": "customer", "text": "Really?"}
    ],
    "metadata": {"source": "vendor-webhook"}
  }'
```

The response contains the conversation, its findings with evidence, the policy versions
used, and the audit events. Repeating the same `event_id` returns `duplicate: true` with
the stored result.

---

## Local development

### Backend

```bash
# PostgreSQL (or use the compose db service)
docker run -d --name voiceguard-pg \
  -e POSTGRES_USER=voiceguard -e POSTGRES_PASSWORD=voiceguard \
  -e POSTGRES_DB=voiceguard -p 5432:5432 postgres:16-alpine

cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
export DATABASE_URL=postgresql+psycopg://voiceguard:voiceguard@localhost:5432/voiceguard
export SEED_DEMO_DATA=true
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm ci
npm run dev
```

Vite proxies `/api` to `http://localhost:8000`. Open http://localhost:5173.

### Tests

```bash
# Backend (requires PostgreSQL)
docker exec voiceguard-pg createdb -U voiceguard voiceguard_test
cd backend
export TEST_DATABASE_URL=postgresql+psycopg://voiceguard:voiceguard@localhost:5432/voiceguard_test
pytest --cov=app --cov-report=term-missing

# Frontend
cd frontend
npm run typecheck
npm test
npm run build
```

### Demo seed and benchmark

```bash
cd backend
python scripts/seed_demo.py --force
python scripts/benchmark.py --url http://localhost:8001 --total 100000 --concurrency 16
```

---

## Configuration

Copy `.env.example` to `.env` only when you need overrides. Compose has safe defaults.

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | local PostgreSQL URL | SQLAlchemy connection string |
| `SEED_DEMO_DATA` | `true` in compose | Seed the synthetic demo once |
| `LLM_ENABLED` | `false` | Enable optional semantic evaluation |
| `LLM_BASE_URL` | `https://api.openai.com/v1` | OpenAI-compatible endpoint |
| `LLM_API_KEY` | empty | Required only when LLM is enabled |
| `LLM_MODEL` | `gpt-4o-mini` | Provider model name |
| `LLM_TIMEOUT_SECONDS` | `12` | Provider timeout; failures fail closed |
| `MAX_REQUEST_BYTES` | `512000` | Streaming request-body limit |
| `CORS_ORIGINS` | localhost dev origins | Allowed browser origins |
| `LOG_LEVEL` | `INFO` | Application log level |

### Enabling the LLM

```bash
LLM_ENABLED=true \
LLM_BASE_URL=https://api.openai.com/v1 \
LLM_API_KEY=your-key \
LLM_MODEL=gpt-4o-mini \
docker compose up --build
```

If the provider fails, the API records the failure and returns `status = evaluation_error`,
unless a deterministic high or critical finding already requires `flagged`. It does not
return `safe`.

---

## Evaluation semantics

| Situation | Status | Evaluation state |
|---|---|---|
| No findings, no injection | `safe` | completed |
| Critical or high finding | `flagged` | completed |
| Low or medium finding | `needs_review` | completed |
| Prompt injection only | `needs_review` | completed |
| LLM enabled and provider failed, no high/critical deterministic finding | `evaluation_error` | failed |
| LLM enabled and provider failed, deterministic high/critical finding exists | `flagged` (critical/high severity preserved) | failed |
| LLM disabled | deterministic result | completed |

The deterministic finding is never deleted or downgraded. The LLM can only add policies or
raise severity.

---

## Security notes

- No secrets are committed. `.env` is ignored; `.env.example` contains placeholders.
- The database password default is for local demo use only.
- The API has no authentication in this prototype. Put it behind an authenticated gateway
  before exposing it outside a trusted network.
- Request bodies are size-limited; transcript turns are length-limited and normalized.
- Error responses are sanitized. Request IDs are returned in `X-Request-ID`.
- Nginx adds `X-Content-Type-Options`, `X-Frame-Options`, and `Referrer-Policy` headers.
- The demo dataset is fictional. Do not ingest real customer data into this prototype.
- LLM prompts treat transcripts as untrusted data and escape delimiters. Deterministic
  prompt-injection detection records evidence and routes to review.

---

## Limitations and production gaps

This is a prototype, not a production system:

- Schema creation uses SQLAlchemy `create_all`, not versioned migrations.
- No authentication, tenant isolation, RBAC, or per-tenant encryption.
- No dead-letter queue, retry scheduler, or backpressure at the ingestion boundary.
- The dashboard queries run synchronously against the primary database. At high volume,
  use read replicas or a pre-aggregated metrics store.
- Policy rules are English-first regexes. They require linguistic review, red-teaming, and
  calibration against representative labeled data before operational use.
- The semantic provider is optional and not evaluated against a benchmark suite here.
- The benchmark is a local synthetic simulation. It does not prove production readiness,
  multi-region behavior, HA failover, or 100k/day sustained operation.
- Docker Compose runs one backend worker. Horizontal scaling needs a shared queue and
  idempotent workers.

---

## Documentation

- [PROJECT_SPEC.md](PROJECT_SPEC.md) — full specification and acceptance criteria
- [docs/BENCHMARK.md](docs/BENCHMARK.md) — actual benchmark method and measurements
- [docs/AI_AUDIT_LOG.md](docs/AI_AUDIT_LOG.md) — AI tools used and real corrections
- [SUBMISSION.md](SUBMISSION.md) — challenge submission (≤ 800 words)
- [AGENTS.md](AGENTS.md) — repository guidance for future contributors and agents

## License

Prototype for the Yubi Engineering Campus Challenge. Add a license before redistribution.
