# VoiceGuard benchmark — final-100k-20261204

> Local synthetic simulation only. These measurements are not a production capacity claim or a production-readiness statement.

## Run
- Target: `http://127.0.0.1:8003`
- Requested: 100,000
- Concurrency workers: 16
- Warmup requests: 10
- Seed: 42
- Wall time: 802.218 s
- Successful: 100,000; failed: 0; duplicates: 0
- Classification mismatches: 0
- Stored rows before/after: 0 / 100,010

## Throughput
- Overall: 124.65 req/s
- Successful: 124.65 req/s
- Projected at measured rate: 10,770,135 calls/day

## Latency (ms)
| min | mean | p50 | p95 | p99 | p99.9 | max |
|---:|---:|---:|---:|---:|---:|---:|
| 53.631 | 128.234 | 126.58 | 163.751 | 184.736 | 217.418 | 341.082 |

## Environment
- CPU: AMD EPYC 9B14 (4 threads)
- Memory: 15.62 GiB
- OS: Linux-6.8.0-1055-gke-x86_64-with-glibc2.41
- Python client: 3.12.16
- Docker server: None
- Database: PostgreSQL 16.16 on x86_64-pc-linux-musl, compiled by gcc (Alpine 15.2.0) 15.2.0, 64-bit
- VoiceGuard: 0.1.0 (LLM enabled: False)
