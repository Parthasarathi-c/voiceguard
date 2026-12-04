# AGENTS.md — VoiceGuard repository guide

This file is persistent context for future contributors and AI agents. Read it before
changing code.

## What this repository is

VoiceGuard is a prototype safety monitor for AI voice-agent transcripts. FastAPI +
SQLAlchemy 2 + PostgreSQL backend, React + TypeScript + Tailwind frontend, Docker Compose
delivery. The target scenario is 100,000 calls/day, but the benchmark is a local
simulation, not a production capacity claim.

## Fast commands

```bash
# Full stack
docker compose up --build          # dashboard at http://localhost:8080

# Backend local
cd backend
source .venv/bin/activate          # python3.12 -m venv .venv
export DATABASE_URL=postgresql+psycopg://voiceguard:voiceguard@localhost:5432/voiceguard
export TEST_DATABASE_URL=postgresql+psycopg://voiceguard:voiceguard@localhost:5432/voiceguard_test
pytest --cov=app --cov-report=term-missing
ruff check app tests scripts
ruff format --check app tests scripts

# Frontend
cd frontend
npm ci
npm run typecheck
npm test
npm run build
```

PostgreSQL is required for backend tests. The test fixture drops and recreates the schema
in `TEST_DATABASE_URL`, so never point it at a database with data you care about.

## Architecture map

- `backend/app/main.py` — app factory, lifespan, middleware, exception handlers.
- `backend/app/api/` — routes and dependencies. `deps.py` reads app state.
- `backend/app/models.py` — ORM schema. Schema is created with `create_all`; there are no
  migrations yet. A model change requires dropping/recreating the dev volume or adding a
  migration before claiming compatibility.
- `backend/app/schemas.py` — Pydantic request/response contracts.
- `backend/app/policies/catalog.py` — versioned policy documents. Change policy behavior by
  adding a new `(key, version)` document; never mutate an existing version in place.
- `backend/app/policies/engine.py` — pure deterministic engine and prompt-injection guard.
- `backend/app/services/evaluation.py` — deterministic + optional LLM merge and status
  assignment.
- `backend/app/services/ingestion.py` — idempotent persistence and audit writes.
- `backend/app/services/dashboard.py` — all dashboard aggregates.
- `backend/app/evaluation/llm/` — provider protocol, disabled provider, OpenAI-compatible
  adapter, factory.
- `backend/app/demo.py` — fictional 28-call demo dataset.
- `backend/tests/` — pytest suite against real PostgreSQL.
- `frontend/src/pages/*View.tsx` — presentational views, directly testable.
- `frontend/src/pages/*Page.tsx` — data-fetching containers.
- `frontend/src/components/` — layout, charts, tables, transcript, findings, audit, review.

## Invariants that must not regress

1. **Deterministic findings are authoritative.** The LLM may add a policy finding or raise
   severity. It may never remove a finding, lower severity, or change a critical verdict.
2. **Provider failure fails closed.** LLM enabled + provider error = `evaluation_error`
   unless a deterministic high/critical finding already makes the call `flagged`.
3. **Idempotency is database-enforced.** `conversations.event_id` is unique. Concurrent
   duplicates must produce one row and HTTP 200 for losers.
4. **Every finding is grounded.** Each finding has a policy key, policy version, rule IDs,
   detector provenance, and at least one evidence excerpt from an agent turn.
5. **Critical cannot be cleared to safe** by the human review endpoint.
6. **Audit events are append-only and ordered by `seq`.** Do not sort only by timestamp.
7. **Dashboard numbers come from SQL aggregates.** Never hardcode or invent metrics.
8. **Prompt injection is data, not instruction.** Do not remove the escaping, the system
   prompt warning, or the deterministic injection guard.
9. **No secrets in Git.** `.env` is ignored; `.env.example` uses placeholders only.
10. **No fabricated benchmark results.** Only report measurements the script produced and
    label the environment.

## Known pitfalls discovered during development

- `Conversation.extra_metadata` maps to the `metadata` JSON column because SQLAlchemy
  reserves `Base.metadata`. The Pydantic response aliases it back to `metadata`.
- `expire_on_commit=False` means a relationship loaded before a review action stays stale.
  `refresh_conversation()` and `get_conversation()` use
  `execution_options(populate_existing=True)`. Keep that.
- Audit ordering uses the identity column `seq`, not `created_at`, because multiple events
  can share a microsecond.
- Policy "active" is `(key, version)`, not just `key`. All historical versions remain in
  the catalog with `active=false`.
- The prompt-injection role-override regex must not match benign phrases such as
  "You are now verified."
- Test fixtures use a real local LLM stub HTTP server (`tests/conftest.py`), not mocks of
  the provider class. Keep provider tests end-to-end.
- Concurrency tests use a real uvicorn server (`live_server` fixture) because Starlette's
  `TestClient` is not designed for concurrent request races.

## Policy authoring rules

- Add a new `PolicyDefinition` version with a higher version number; seed inserts missing
  versions at startup and leaves existing documents untouched.
- Rules evaluate agent turns by default. Set `speakers` explicitly only when a rule should
  apply to another speaker.
- Use `negation_guard=True` for claims where "cannot", "not", or "never" changes meaning.
- Use `requires_consent=True` for account-changing actions and define consent patterns.
- Add positive and negative tests for every new rule.
- Keep severity defaults conservative: critical for direct financial guarantees, secret
  exposure, or threats; high for policy breaches; medium for abusive language; low for
  informational signals.

## Frontend conventions

- Presentational views take data as props and are unit-tested without network calls.
- Containers use `useApi(key, loader)`; the key must change when query parameters change.
- Every data view needs loading, empty, and error states.
- Use the existing `card`, `badge`, `btn-*`, `input`, and `table-*` classes in
  `src/index.css`.
- No fake numbers in fixtures used by production components. Test fixtures are clearly
  test-only and live under `src/test/fixtures.ts`.

## Git and review workflow

- Work on a feature branch. Never commit directly to `main`.
- Do not push or open a PR unless the task asks for it.
- Keep commits focused and messages descriptive.
- Run backend lint/tests and frontend typecheck/tests/build before committing.
- Do not commit `node_modules/`, `dist/`, `.venv/`, `.env`, `benchmark-results/`, or logs.

## Where to look first for a bug

- Ingestion/validation → `api/routes_conversations.py`, `schemas.py`, `services/ingestion.py`
- Wrong classification → `policies/catalog.py`, `policies/engine.py`, then tests
- Status wrong → `services/evaluation.py::_status_for`
- LLM behavior → `evaluation/llm/openai_compatible.py`
- Missing audit event → `services/ingestion.py`, `services/audit.py`, refresh logic
- Dashboard number wrong → `services/dashboard.py` and the dashboard API tests
- UI state → page container, `useApi`, then the presentational view
