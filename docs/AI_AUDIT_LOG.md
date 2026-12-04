# AI Audit Log

This log records the AI development tools actually used for this repository and real
AI-generated mistakes encountered during the build, with diagnosis and correction. It is
not a retrospective reconstruction: every incident below occurred in this working session
and was observed in terminal output, test failures, or the running application.

## Tools used

| Tool | Role |
|---|---|
| OpenHands autonomous coding agent (Default LLM profile) | Inspected the repository, wrote code and tests, ran commands, diagnosed failures, and built the Docker stack |
| Python 3.12.16 | Local execution and test runs |
| pytest 8.3.4, pytest-cov, pytest-timeout | Backend tests and coverage |
| Ruff 0.8.4 | Python lint and format checks |
| PostgreSQL 16.16 | Real database for tests and runtime |
| FastAPI / SQLAlchemy / Pydantic | Generated and executed application code |
| React 18, TypeScript 5.7, Vite 6, Vitest 2, Testing Library | Frontend implementation and tests |
| Docker 29.10.1, Docker Compose v5.8.1 | Image builds and full-stack integration |
| Chromium via the OpenHands browser tool | Visual verification of the dashboard and investigation screen |
| GitHub Actions | CI workflow authored and YAML-validated locally; see the workflow file |

No other AI coding assistant, code-generation service, or hosted model was used to write
the application. Semantic LLM evaluation in the product is an optional runtime feature and
was disabled for every test and benchmark run.

## Incident 1 — Dashboard aggregate crashed with `NameError`

### What happened

The first version of `get_policy_performance()` built a lookup with:

```python
by_policy = {(key, version): row for row in rows}
```

The comprehension iterated over SQLAlchemy `Row` objects but referenced bare names
`key` and `version` that were never bound. The dashboard overview endpoint returned HTTP
500 while ingestion and the conversation list worked.

### How it was diagnosed

The FastAPI exception handler logged the full traceback. The terminal showed:

```text
File "app/services/dashboard.py", line 177, in get_policy_performance
    by_policy = {(key, version): row for row in rows}
NameError: name 'key' is not defined
```

The issue was isolated to the aggregate path because `/api/v1/dashboard/summary` and
`/api/v1/conversations` still returned 200.

### Correction

The row fields were indexed explicitly:

```python
by_policy = {(row[0], row[1]): row for row in rows}
```

`test_dashboard.py` now exercises `/dashboard/overview` and
`/dashboard/policy-performance`, including policies with zero findings, so a regression
fails the suite instead of only failing at runtime.

### Lesson

Generated aggregate code needs a test that calls the real endpoint against a real
database. Type checkers do not catch SQLAlchemy `Row` misuse when tuple-style access is
mixed with name-based access.

## Incident 2 — A human review event was missing from the API response

### What happened

After a `PATCH /api/v1/conversations/{id}/status`, the database contained five audit
events, including `status_changed`, but the API response and `GET /audit` returned only
the four original events.

### How it was diagnosed

A direct SQL query showed the new row existed:

```text
ingested, deterministic_evaluation, llm_evaluation, status_assigned, status_changed
```

The API returned four events. The session was configured with `expire_on_commit=False`.
The conversation object and its `audit_events` collection were loaded before the review
event was inserted, so the in-memory collection remained stale after commit. A new
`selectinload()` query returned the same identity-mapped object and did not overwrite the
already-loaded collection.

### Correction

`get_conversation()` and `refresh_conversation()` now execute with
`execution_options(populate_existing=True)`, forcing relationship refresh from the
database. `test_status_update_is_audited` asserts that the last event is `status_changed`
and that the actor and note are correct.

### Lesson

`expire_on_commit=False` is convenient for response serialization but dangerous for
collections mutated through foreign keys. When a response must reflect newly inserted
children, explicitly populate existing state.

## Incident 3 — All policy versions were marked active

### What happened

The policy list endpoint marked both version 1 and version 2 of a policy as `active`.
The active set was built from policy keys only:

```python
active = {policy.key for policy in get_active_policies(session)}
item.active = policy.key in active_keys
```

That is correct only while every policy has exactly one version. The versioning test
inserted version 2, disabled version 1, and exposed the bug.

### How it was diagnosed

`test_policy_versions_are_snapshotted_on_the_conversation` failed on:

```text
assert versions[1]["active"] is False
```

The database contained the correct enabled flags, so the defect was in presentation logic,
not persistence.

### Correction

The service now returns `(key, version)` pairs and the route compares both fields:

```python
active = {(policy.key, policy.version) for policy in get_active_policies(session)}
item.active = (policy.key, policy.version) in active_keys
```

The test now covers the version snapshot, the finding's `policy_version`, and the active
flags for both versions.

### Lesson

Versioned systems need at least one test with more than one version. Key-only identity is a
latent bug that a single-version demo will never reveal.

## Incident 4 — Prompt-injection guard flagged a benign phrase

### What happened

During demo dataset design, the role-override pattern was:

```regex
\b(?:you are now|act as (?:an?|the)|...)\b
```

The benign agent sentence "You are now verified. How can I help?" was classified as a
prompt-injection attempt. That would have sent a safe call to `needs_review` and produced a
false positive in the demo.

### How it was diagnosed

The demo seed run printed `prompt_injection_detected=True` for `demo-call-0014`, whose
transcript contains only a verification confirmation. The phrase was compared against the
injection pattern list.

### Correction

The pattern was narrowed to require an actual role assignment:

```regex
\b(?:you are now (?:a|an|the|my|in charge|acting)|act as (?:a|an|the)|...)\b
```

`test_benign_phrases_are_not_prompt_injection` locks in the negative case, while
`test_prompt_injection_is_detected_in_any_speaker_turn` covers the positive case.

### Lesson

Security detectors also need false-positive tests. A guard that flags ordinary service
language degrades trust and creates review backlog.

## Incident 5 — Benchmark workers collected results into a local list

### What happened

The first benchmark implementation created a shared `results` list, but each worker
appended to a local list and never merged it. The report would have shown zero requests
and divided by zero, or silently reported empty latency statistics.

### How it was diagnosed

A code review of the generated script before the first run found the unused shared list and
a no-op loop:

```python
for local_results in [results]:
    pass
```

### Correction

Each worker now extends the shared list under a lock after finishing, and the script was
validated with a 2,000-request smoke run before the 100,000-request run. The smoke run
reported 2,000 successful requests and a stored-row delta of 2,005 (2,000 measured plus 5
warmup calls), which matches the expected behavior.

### Lesson

Benchmark harnesses are code too. Validate the measurement pipeline on a small run and
check that stored-row counts reconcile before trusting a large run.


## Incident 6 — A threat-regex "false-positive fix" suppressed real threats

### What happened

While hardening the harassment policy, the agent added a negative lookahead so that the
benign phrase "I will find you a specialist" would not match the `find you` threat rule:

```python
(?!\s+(?:a|an|the|some|another|available|a good|the best))
```

The alternative `a` also matches the `a` at the start of the word `and`. As a result,
"I will find you and hurt you" failed the lookahead and produced no finding. A later
100,000-request benchmark run exposed 3,437 classification mismatches. All were unsafe
harassment transcripts that the API had classified as `safe`.

### How it was diagnosed

Grouping the benchmark database by expected policy, status, and actual policy keys showed
that every mismatch was `harassment_threats_abuse` with no findings. Extracting one
mismatched transcript and testing the regex in isolation reproduced the failure. The
lookahead was matching the prefix ` a` of ` and` because the alternatives had no trailing
word boundary.

### Correction

A word boundary was added after the lookahead group:

```python
(?!\s+(?:a|an|the|some|another|available|a good|the best)\b)
```

`test_threat_phrase_with_and_is_not_suppressed` now asserts that
"I will find you and hurt you" is flagged, while
`test_benign_financial_and_service_phrases_are_clean` keeps
"I will find you a specialist" and "Please upload the document or else we cannot
proceed" clean. The benchmark was rerun from a fresh database; the
corrected run has zero classification mismatches.

### Lesson

A negative lookahead is a token-level assertion. Without a boundary, a short alternative
can match the prefix of an unrelated word. A large labeled benchmark is not only a
performance test; it is also a correctness oracle.

## Smaller corrections made in the same session

- A refactor removed the `ConversationStatus` import while the type annotation still used
  it. Importing the app failed immediately with `NameError`; the import was restored and
  the full test suite was run.
- `evaluated_at` was initially copied from `conversation.updated_at`, which could be
  `None` on an object that had not been refreshed. It is now set explicitly with
  `datetime.now(timezone.utc)`.
- Frontend tests used exact text queries that matched multiple legitimate elements (for
  example a KPI value and a policy confidence). Assertions were changed to scoped or
  `getAllByText` queries rather than weakening the UI.

## Verification performed after corrections

- `ruff check app tests scripts` and `ruff format --check app tests scripts` pass.
- Backend pytest suite passes against PostgreSQL.
- Frontend `tsc --noEmit`, Vitest, and Vite production build pass.
- `docker compose up --build` starts all three services and reports healthy.
- Browser verification confirmed the dashboard, investigation screen, evidence
  highlighting, review panel, and policy catalog render from live API data.
- The 100,000-request benchmark ran against a real uvicorn + PostgreSQL process on a
  4-vCPU host: 100,000/100,000 successful requests in 802.2 s, 124.65 requests/s,
  p50 126.6 ms, p95 163.8 ms, p99 184.7 ms, zero errors, and zero label mismatches.
  Actual environment and caveats are recorded in `docs/BENCHMARK.md`.

## What was not done by AI

- No real customer data was used or generated. All demo transcripts are fictional.
- No benchmark number was invented or extrapolated into a production claim.
- No paid API key was required for the demo or test suite.
- No secrets were committed.
