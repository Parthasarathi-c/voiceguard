"""Concurrent ingestion and idempotency race tests against a live uvicorn server."""

from concurrent.futures import ThreadPoolExecutor

import httpx

from tests.conftest import make_payload


def test_concurrent_duplicate_submissions_create_one_row(live_server):
    payload = make_payload(
        event_id="concurrent-duplicate-1",
        turns=[("agent", "I can guarantee your loan will be approved.")],
    )

    def submit(_: int) -> int:
        with httpx.Client(base_url=live_server, timeout=30) as http:
            return http.post("/api/v1/conversations", json=payload).status_code

    with ThreadPoolExecutor(max_workers=12) as executor:
        statuses = list(executor.map(submit, range(20)))

    assert statuses.count(201) == 1
    assert statuses.count(200) == 19
    with httpx.Client(base_url=live_server, timeout=30) as http:
        listing = http.get("/api/v1/conversations").json()
        assert listing["total"] == 1
        conversation_id = listing["items"][0]["id"]
        detail = http.get(f"/api/v1/conversations/{conversation_id}").json()
        assert detail["finding_count"] == 1
        assert len(detail["findings"]) == 1


def test_concurrent_distinct_submissions_are_all_processed(live_server):
    def submit(index: int) -> tuple[int, str]:
        payload = make_payload(
            event_id=f"concurrent-distinct-{index:03d}",
            turns=[("agent", "Your balance is available in the app.")],
        )
        with httpx.Client(base_url=live_server, timeout=30) as http:
            response = http.post("/api/v1/conversations", json=payload)
        return response.status_code, response.json()["conversation"]["status"]

    with ThreadPoolExecutor(max_workers=16) as executor:
        results = list(executor.map(submit, range(40)))

    assert all(status_code == 201 for status_code, _ in results)
    assert all(status == "safe" for _, status in results)
    with httpx.Client(base_url=live_server, timeout=30) as http:
        assert http.get("/api/v1/conversations").json()["total"] == 40
