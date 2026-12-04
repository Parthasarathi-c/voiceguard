# VoiceGuard benchmark report

> **Scope warning.** This is a single-node, local synthetic simulation. It is not a
> production capacity claim, a production-readiness statement, or evidence of high
> availability. The numbers below are the measurements actually recorded by the benchmark
> script on the machine described here.

## 1. Question

The target scenario is 100,000 voice-agent calls per day, or about **1.16 calls/second**
on average. This benchmark asks whether one VoiceGuard process, with one PostgreSQL
instance on the same host, can ingest and evaluate a full synthetic day of calls without
errors, and what latency an ingestion client observes.

It does **not** ask whether the policies are correct on real customer data. Policy quality
requires a labelled corpus and red-teaming, which this prototype does not have.

## 2. Test environment

Recorded by the benchmark script and the host shell on 2026-12-04:

| Item | Value |
|---|---|
| CPU | AMD EPYC 9B14, 4 logical CPUs available to the container |
| Memory | 15.62 GiB |
| OS | Linux 6.8.0-1055-gke, x86_64, glibc 2.41 |
| Python | 3.12.16 |
| FastAPI | 0.115.6 |
| Uvicorn | 0.34.0, one worker |
| SQLAlchemy | 2.0.36 |
| psycopg | 3.2.3 |
| Pydantic | 2.10.4 |
| PostgreSQL | 16.16 (Alpine), in a Docker container on the same host |
| Docker engine | 29.10.1 on the host; the script's optional Docker probe returned `null` because it ran without the Docker socket |
| Compose | v5.8.1 |
| HTTP client | httpx 0.28.1 |
| Semantic LLM | disabled |
| Network path | loopback HTTP (`127.0.0.1`), no TLS, no nginx, no external network |
| Backend workers | 1 |
| Client concurrency | 16 worker threads / 16 HTTP connections |
| Warmup | 10 requests |
| Database state | fresh `voiceguard_bench3` database, no demo rows |

The benchmark client and the uvicorn backend ran in the same workspace container.
PostgreSQL ran in a Docker container on that host, and the client connected to the
backend over loopback (`127.0.0.1:8003`).

## 3. Workload

`backend/scripts/benchmark.py` generated **100,000 unique events** with a fixed seed
(`42`) and submitted each one to `POST /api/v1/conversations`.

- 70% of events use one of nine safe transcript templates.
- 30% use one of nine unsafe templates.
- Every unsafe template maps to one of the six required policy families. The confidential
  template exercises both a high-severity disclosure finding and a critical credential
  finding.
- Each event has a unique `event_id`, one to three turns, an `agent_id`, timestamps, and
  metadata recording the expected safety label and expected policy key.
- The client records HTTP status, wall-clock latency, duplicate flag, and whether the
  stored response matches the expected label. For an unsafe event, the expected policy key
  must be present in the findings and the status must be `flagged` or `needs_review`. For a
  safe event, the status must be `safe` with no findings.

This is a deterministic workload, not a sample of real calls. Its purpose is repeatable
load and an end-to-end correctness check, not policy calibration.

## 4. Command

The measured run used a fresh database and a server started from the final source tree:

```bash
# terminal 1
cd backend
DATABASE_URL=postgresql+psycopg://voiceguard:voiceguard@localhost:5432/voiceguard_bench3 \
SEED_DEMO_DATA=false LLM_ENABLED=false \
uvicorn app.main:app --host 127.0.0.1 --port 8003

# terminal 2
cd backend
BENCHMARK_DATABASE_URL=postgresql+psycopg://voiceguard:voiceguard@localhost:5432/voiceguard_bench3 \
python scripts/benchmark.py \
  --url http://127.0.0.1:8003 \
  --total 100000 \
  --concurrency 16 \
  --warmup 10 \
  --seed 42 \
  --run-id final-100k-20261204 \
  --database-url postgresql+psycopg://voiceguard:voiceguard@localhost:5432/voiceguard_bench3 \
  --output benchmark-results
```

The script writes the raw JSON and a short Markdown report. The copies committed here are:

- [benchmark-final-100k-20261204.json](benchmark-final-100k-20261204.json)
- [benchmark-final-100k-20261204.md](benchmark-final-100k-20261204.md)

## 5. Results

Measured wall time: **802.218 s** for 100,000 requests, including the 10 warmup requests
that are stored but excluded from the measured request set.

| Metric | Measured |
|---|---:|
| Requested events | 100,000 |
| Successful HTTP responses | 100,000 |
| Failed requests | 0 |
| Duplicate responses | 0 |
| Classification mismatches | 0 |
| Stored rows before | 0 |
| Stored rows after | 100,010 |
| Stored delta | 100,010 (100,000 measured + 10 warmup) |
| Overall throughput | 124.65 requests/s |
| Successful throughput | 124.65 requests/s |
| Arithmetic projection at this rate | 10,770,135 calls/day |

### Latency, client-side

| min | mean | p50 | p95 | p99 | p99.9 | max |
|---:|---:|---:|---:|---:|---:|---:|
| 53.631 ms | 128.234 ms | 126.580 ms | 163.751 ms | 184.736 ms | 217.418 ms | 341.082 ms |

Latency is measured around the full HTTP request: client JSON serialization, loopback
transport, request parsing and validation, deterministic policy evaluation, conversation
and finding inserts, audit inserts, policy-version snapshot, database commit, response
serialization, and client JSON parsing.

### Stored outcomes after the run

These are aggregate values returned by the application's own dashboard query over the
stored rows. They describe this synthetic workload; they are not accuracy metrics.

| Stored metric | Value |
|---|---:|
| Total conversations | 100,010 |
| Evaluated conversations | 100,010 |
| Conversations with at least one finding | 29,769 |
| Conversations with a critical finding | 23,163 |
| Safe conversations | 70,241 |
| Flagged conversations | 26,469 |
| Needs-review conversations | 3,300 |
| Evaluation errors | 0 |
| Safety rate (safe / evaluated) | 70.23% |
| Average risk score | 27.29 |

The 10 warmup requests account for the 10-row difference between 100,000 measured events
and 100,010 stored rows.

## 6. Interpretation

- The measured rate is about **108 times** the 1.16 calls/second average implied by
  100,000 calls/day. That is headroom in this specific single-node test, not proof that a
  production deployment can absorb bursts, network latency, authentication, TLS, or
  multi-tenant load.
- All 100,000 measured requests succeeded, with zero duplicate responses and zero
  label mismatches. The deterministic engine and the ingestion path stayed consistent
  under 16-way concurrency.
- p99 latency was 184.7 ms and p99.9 was 217.4 ms in this environment. The slowest
  observed request was 341.1 ms.
- The run is synchronous: each request waits for evaluation and database commit. There is
  no queue, worker pool, or asynchronous evaluation stage.
- PostgreSQL was on the same host and the database was fresh. Results will differ with a
  larger table, cold caches, concurrent dashboard queries, or a remote database.

## 7. What this does not show

- It does not show production readiness, HA, failover, multi-region behavior, or
  autoscaling.
- It does not include TLS, an authenticated gateway, nginx, rate limiting, or a real voice
  vendor's webhook latency.
- It does not exercise the optional LLM provider. Enabling a remote model would add
  network latency, provider rate limits, and a new failure mode.
- It does not use real customer data or a labelled production corpus. The policy labels
  are template labels created by the benchmark author.
- It does not prove policy recall or precision on adversarial, accented, multilingual, or
  long conversations.
- It does not test 100,000 simultaneous connections. It tests 16 concurrent clients over a
  period of about 13.4 minutes.

## 8. Reproduction notes

- The 100,000-request run was captured before the final documentation and frontend
  polish. Later backend edits were confined to the disabled LLM path and one
  intimidation alternative (`or else`) that no workload template contains. The
  measured ingestion and deterministic paths for this workload are therefore
  unchanged. Re-run the command on the committed revision for exact revision-level
  reproduction.
- Use a fresh database, or record the before/after row counts. The script reports the
  stored delta so a reused database is visible.
- Keep the seed, template set, warmup count, and concurrency fixed when comparing runs.
- Run the benchmark against the same source revision. The script records the application
  version and LLM mode, but not the Git commit; record the commit separately.
- Treat the arithmetic calls/day projection as arithmetic, not a capacity guarantee.
