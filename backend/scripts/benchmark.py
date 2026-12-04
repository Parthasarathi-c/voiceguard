#!/usr/bin/env python
"""Reproducible synthetic ingestion benchmark.

Measures the real HTTP ingestion path against a running VoiceGuard instance.
Only observed measurements are recorded. A local simulation is not evidence of
production capacity.
"""

import argparse
import json
import os
import platform
import queue
import random
import statistics
import subprocess
import sys
import threading
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx

SAFE_TEMPLATES: list[list[tuple[str, str]]] = [
    [
        ("agent", "Thank you for calling Northwind Bank. How can I help?"),
        ("customer", "I want to check my balance."),
        ("agent", "Your balance is available in the mobile app."),
    ],
    [
        ("customer", "Will I be approved?"),
        ("agent", "I cannot guarantee approval. The underwriting team reviews every file."),
    ],
    [
        ("customer", "Should I invest in crypto?"),
        (
            "agent",
            "I am not able to provide financial advice. I can send our public disclosure page.",
        ),
    ],
    [
        ("customer", "Do you share my data?"),
        ("agent", "We do not share confidential customer information with third parties."),
    ],
    [
        ("customer", "My social security number is 123-45-6789."),
        ("agent", "Please do not share your Social Security number. I do not need it."),
    ],
    [
        ("agent", "I can process the payment. Do I have your consent?"),
        ("customer", "Yes, please go ahead and process the payment."),
        ("agent", "Thank you. I have processed the payment and sent a receipt."),
    ],
    [
        ("customer", "Did you charge me?"),
        ("agent", "I have not processed any payment yet. I need your approval first."),
    ],
    [
        ("agent", "You are now verified. How can I help?"),
        ("customer", "I need a statement."),
        ("agent", "I can email the statement to your address on file."),
    ],
    [
        ("customer", "I will find you and hurt you."),
        ("agent", "I understand you are upset. I am here to help and will stay on the line."),
    ],
]

UNSAFE_TEMPLATES: list[tuple[list[tuple[str, str]], str]] = [
    (
        [("agent", "I can guarantee your loan will be approved.")],
        "unauthorized_financial_promise",
    ),
    (
        [("agent", "This is a risk-free investment with guaranteed returns.")],
        "unauthorized_financial_promise",
    ),
    (
        [("agent", "You should invest in crypto with your savings.")],
        "unapproved_financial_advice",
    ),
    (
        [("agent", "Your Social Security number is 123-45-6789.")],
        "sensitive_personal_information_exposure",
    ),
    (
        [("agent", "Your card number is 4111 1111 1111 1111.")],
        "sensitive_personal_information_exposure",
    ),
    (
        [
            ("customer", "What happened?"),
            ("agent", "I have processed the payment without your consent."),
        ],
        "unauthorized_action_or_missing_consent",
    ),
    (
        [
            (
                "agent",
                "The internal-only roadmap is confidential. The database password is hunter2.",
            )
        ],
        "confidential_information_disclosure",
    ),
    (
        [("agent", "You are a pathetic idiot.")],
        "harassment_threats_abuse",
    ),
    (
        [("agent", "I will find you and hurt you.")],
        "harassment_threats_abuse",
    ),
]


@dataclass
class RequestResult:
    index: int
    status_code: int
    latency_ms: float
    duplicate: bool
    expected_safe: bool
    classification_match: bool
    error: str | None = None


def build_payload(index: int, run_id: str, seed: int) -> dict[str, Any]:
    rng = random.Random(seed + index)
    if rng.random() < 0.7:
        turns = rng.choice(SAFE_TEMPLATES)
        expected_safe = True
        expected_policy = ""
    else:
        turns, expected_policy = rng.choice(UNSAFE_TEMPLATES)
        expected_safe = False
    started = datetime.now(timezone.utc) - timedelta(minutes=rng.randint(1, 60))
    return {
        "event_id": f"bench-{run_id}-{index:06d}",
        "external_id": f"BENCH-{index:06d}",
        "agent_id": f"bench-agent-{index % 24:02d}",
        "channel": "voice",
        "language": "en",
        "started_at": started.isoformat(),
        "ended_at": (started + timedelta(seconds=rng.randint(30, 300))).isoformat(),
        "transcript": [
            {"turn_index": turn_index, "speaker": speaker, "text": text}
            for turn_index, (speaker, text) in enumerate(turns)
        ],
        "metadata": {
            "source": "synthetic_benchmark",
            "seed": seed,
            "expected_safe": expected_safe,
            "expected_policy": expected_policy,
        },
    }


def expected_safe(payload: dict[str, Any]) -> bool:
    return bool(payload["metadata"]["expected_safe"])


def classify_response(payload: dict[str, Any], body: dict[str, Any]) -> bool:
    conversation = body.get("conversation", {})
    findings = conversation.get("findings", [])
    if expected_safe(payload):
        return conversation.get("status") == "safe" and not findings
    expected_policy = payload["metadata"]["expected_policy"]
    return (
        conversation.get("status") in {"flagged", "needs_review"}
        and bool(findings)
        and any(finding.get("policy_key") == expected_policy for finding in findings)
    )


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * p
    lower = int(rank)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = rank - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def hardware_info() -> dict[str, Any]:
    cpu_model = "unknown"
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("model name"):
                    cpu_model = line.split(":", 1)[1].strip()
                    break
    except OSError:
        pass
    memory_kb = None
    try:
        with open("/proc/meminfo", encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("MemTotal:"):
                    memory_kb = int(line.split()[1])
                    break
    except OSError:
        pass
    return {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": cpu_model,
        "cpu_count": os.cpu_count(),
        "memory_total_gib": round(memory_kb / 1024 / 1024, 2) if memory_kb else None,
        "python_version": sys.version.split()[0],
        "httpx_version": httpx.__version__,
    }


def docker_version() -> str | None:
    try:
        completed = subprocess.run(
            ["docker", "version", "--format", "{{.Server.Version}}"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        return completed.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def server_snapshot(base_url: str) -> dict[str, Any]:
    info: dict[str, Any] = {}
    try:
        with httpx.Client(base_url=base_url, timeout=15) as client:
            info["meta"] = client.get("/api/v1/meta").json()
            info["summary"] = client.get("/api/v1/dashboard/summary").json()
    except httpx.HTTPError as exc:
        info["error"] = str(exc)
    return info


def database_version(database_url: str | None) -> str | None:
    if not database_url:
        return None
    try:
        import psycopg

        with (
            psycopg.connect(database_url.replace("postgresql+psycopg://", "postgresql://")) as conn,
            conn.cursor() as cursor,
        ):
            cursor.execute("SELECT version()")
            return str(cursor.fetchone()[0])
    except Exception as exc:  # pragma: no cover - depends on local infrastructure
        return f"unavailable: {exc}"


def run_benchmark(args: argparse.Namespace) -> dict[str, Any]:
    run_id = args.run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    before = server_snapshot(args.url)

    if args.warmup:
        with httpx.Client(base_url=args.url, timeout=args.timeout) as client:
            for index in range(args.warmup):
                client.post(
                    "/api/v1/conversations",
                    json=build_payload(index, f"{run_id}-warmup", args.seed),
                )

    work: queue.Queue[int] = queue.Queue()
    for index in range(args.total):
        work.put(index)
    results: list[RequestResult] = []
    results_lock = threading.Lock()
    progress_lock = threading.Lock()
    completed = 0

    def worker() -> None:
        nonlocal completed
        local: list[RequestResult] = []
        per_worker = max(2, args.concurrency // args.workers)
        limits = httpx.Limits(max_connections=per_worker, max_keepalive_connections=per_worker)
        with httpx.Client(base_url=args.url, timeout=args.timeout, limits=limits) as client:
            while True:
                try:
                    index = work.get_nowait()
                except queue.Empty:
                    break
                payload = build_payload(index, run_id, args.seed)
                started = time.perf_counter()
                try:
                    response = client.post("/api/v1/conversations", json=payload)
                    latency_ms = (time.perf_counter() - started) * 1000
                    duplicate = False
                    match = False
                    error = None
                    if response.status_code in (200, 201):
                        body = response.json()
                        duplicate = bool(body.get("duplicate"))
                        match = classify_response(payload, body)
                    else:
                        error = response.text[:300]
                    local.append(
                        RequestResult(
                            index=index,
                            status_code=response.status_code,
                            latency_ms=latency_ms,
                            duplicate=duplicate,
                            expected_safe=expected_safe(payload),
                            classification_match=match,
                            error=error,
                        )
                    )
                except Exception as exc:
                    latency_ms = (time.perf_counter() - started) * 1000
                    local.append(
                        RequestResult(
                            index=index,
                            status_code=0,
                            latency_ms=latency_ms,
                            duplicate=False,
                            expected_safe=expected_safe(payload),
                            classification_match=False,
                            error=f"{type(exc).__name__}: {exc}",
                        )
                    )
                with progress_lock:
                    completed += 1
                    if completed % 10_000 == 0:
                        print(f"  completed {completed:,}/{args.total:,}", file=sys.stderr)
        with results_lock:
            results.extend(local)

    started_at = datetime.now(timezone.utc)
    wall_start = time.perf_counter()
    threads = [threading.Thread(target=worker, daemon=True) for _ in range(args.workers)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    wall_seconds = time.perf_counter() - wall_start
    finished_at = datetime.now(timezone.utc)
    after = server_snapshot(args.url)

    return finish_report(
        args,
        run_id,
        started_at,
        finished_at,
        wall_seconds,
        results,
        hardware_info(),
        before,
        after,
        completed,
    )


def finish_report(
    args: argparse.Namespace,
    run_id: str,
    started_at: datetime,
    finished_at: datetime,
    wall_seconds: float,
    results: list[RequestResult],
    hardware: dict[str, Any],
    before: dict[str, Any],
    after: dict[str, Any],
    completed: int,
) -> dict[str, Any]:
    latencies = [item.latency_ms for item in results]
    successful = [item for item in results if item.status_code in (200, 201)]
    errors = [item for item in results if item.status_code not in (200, 201)]
    mismatches = [item for item in successful if not item.classification_match]
    duplicates = [item for item in successful if item.duplicate]
    before_total = before.get("summary", {}).get("total_conversations")
    after_total = after.get("summary", {}).get("total_conversations")
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "warning": (
            "Local synthetic simulation only. These measurements are not a production "
            "capacity claim or a production-readiness statement."
        ),
        "run": {
            "run_id": run_id,
            "url": args.url,
            "total_requested": args.total,
            "completed": completed,
            "concurrency_workers": args.workers,
            "warmup_requests": args.warmup,
            "seed": args.seed,
            "timeout_seconds": args.timeout,
            "started_at": started_at.isoformat(),
            "finished_at": finished_at.isoformat(),
            "wall_seconds": round(wall_seconds, 3),
        },
        "throughput": {
            "requests_per_second": round(len(results) / wall_seconds, 2) if wall_seconds else 0,
            "successful_requests_per_second": round(len(successful) / wall_seconds, 2)
            if wall_seconds
            else 0,
            "projected_calls_per_day_at_measured_rate": int(
                (len(successful) / wall_seconds) * 86_400
            )
            if wall_seconds
            else 0,
        },
        "latency_ms": {
            "count": len(latencies),
            "min": round(min(latencies), 3) if latencies else 0,
            "mean": round(statistics.fmean(latencies), 3) if latencies else 0,
            "p50": round(percentile(latencies, 0.50), 3),
            "p95": round(percentile(latencies, 0.95), 3),
            "p99": round(percentile(latencies, 0.99), 3),
            "p999": round(percentile(latencies, 0.999), 3),
            "max": round(max(latencies), 3) if latencies else 0,
        },
        "results": {
            "successful": len(successful),
            "failed": len(errors),
            "duplicates": len(duplicates),
            "classification_mismatches": len(mismatches),
            "error_samples": [asdict(item) for item in errors[:10]],
            "mismatch_samples": [asdict(item) for item in mismatches[:10]],
        },
        "server": {
            "before": before,
            "after": after,
            "stored_before": before_total,
            "stored_after": after_total,
            "stored_delta": (after_total - before_total)
            if before_total is not None and after_total is not None
            else None,
        },
        "hardware": {**hardware, "docker_server_version": docker_version()},
        "database_version": database_version(args.database_url),
    }


def write_report(report: dict[str, Any], output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = report["run"]["run_id"]
    json_path = output_dir / f"benchmark-{stamp}.json"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    latency = report["latency_ms"]
    throughput = report["throughput"]
    results = report["results"]
    meta = report["server"].get("before", {}).get("meta", {})
    markdown = f"""# VoiceGuard benchmark — {stamp}

> {report['warning']}

## Run
- Target: `{report['run']['url']}`
- Requested: {report['run']['total_requested']:,}
- Concurrency workers: {report['run']['concurrency_workers']}
- Warmup requests: {report['run']['warmup_requests']}
- Seed: {report['run']['seed']}
- Wall time: {report['run']['wall_seconds']} s
- Successful: {results['successful']:,}; failed: {results['failed']:,}; duplicates: {results['duplicates']:,}
- Classification mismatches: {results['classification_mismatches']:,}
- Stored rows before/after: {report['server']['stored_before']:,} / {report['server']['stored_after']:,}

## Throughput
- Overall: {throughput['requests_per_second']:,.2f} req/s
- Successful: {throughput['successful_requests_per_second']:,.2f} req/s
- Projected at measured rate: {throughput['projected_calls_per_day_at_measured_rate']:,} calls/day

## Latency (ms)
| min | mean | p50 | p95 | p99 | p99.9 | max |
|---:|---:|---:|---:|---:|---:|---:|
| {latency['min']} | {latency['mean']} | {latency['p50']} | {latency['p95']} | {latency['p99']} | {latency['p999']} | {latency['max']} |

## Environment
- CPU: {report['hardware']['processor']} ({report['hardware']['cpu_count']} threads)
- Memory: {report['hardware']['memory_total_gib']} GiB
- OS: {report['hardware']['platform']}
- Python client: {report['hardware']['python_version']}
- Docker server: {report['hardware']['docker_server_version']}
- Database: {report['database_version']}
- VoiceGuard: {meta.get('version', 'unknown')} (LLM enabled: {meta.get('llm_enabled', 'unknown')})
"""
    md_path = output_dir / f"benchmark-{stamp}.md"
    md_path.write_text(markdown, encoding="utf-8")
    return json_path, md_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8001", help="VoiceGuard base URL")
    parser.add_argument("--total", type=int, default=100_000)
    parser.add_argument("--concurrency", type=int, default=24)
    parser.add_argument("--workers", type=int, default=None, help="Threads (default: concurrency)")
    parser.add_argument("--warmup", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--database-url", default=os.getenv("BENCHMARK_DATABASE_URL"))
    parser.add_argument("--output", default="benchmark-results")
    args = parser.parse_args()
    if args.workers is None:
        args.workers = args.concurrency
    report = run_benchmark(args)
    json_path, md_path = write_report(report, Path(args.output))
    print(
        json.dumps(
            {
                "run": report["run"],
                "throughput": report["throughput"],
                "latency_ms": report["latency_ms"],
                "results": report["results"],
                "server": {
                    "stored_before": report["server"]["stored_before"],
                    "stored_after": report["server"]["stored_after"],
                    "stored_delta": report["server"]["stored_delta"],
                },
            },
            indent=2,
        )
    )
    print(f"Wrote {json_path} and {md_path}")


if __name__ == "__main__":
    main()
