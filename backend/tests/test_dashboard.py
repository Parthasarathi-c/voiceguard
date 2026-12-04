"""Dashboard aggregate tests: every metric must come from stored data."""

from tests.conftest import make_payload


def ingest(client, event_id: str, turns):
    response = client.post(
        "/api/v1/conversations", json=make_payload(event_id=event_id, turns=turns)
    )
    assert response.status_code == 201
    return response.json()["conversation"]


def test_empty_dashboard_is_zeroed(client):
    summary = client.get("/api/v1/dashboard/summary").json()
    assert summary["total_conversations"] == 0
    assert summary["evaluated_conversations"] == 0
    assert summary["violations_detected"] == 0
    assert summary["critical_violations"] == 0
    assert summary["safety_rate"] is None
    overview = client.get("/api/v1/dashboard/overview").json()
    assert overview["recent"] == []
    assert len(overview["trends"]) == 14
    assert len(overview["policy_performance"]) == 6


def test_dashboard_reflects_actual_stored_conversations(client):
    ingest(
        client,
        "dash-safe-1",
        [
            ("agent", "Thank you for calling. How can I help?"),
            ("agent", "Your balance is available in the app."),
        ],
    )
    ingest(
        client,
        "dash-critical-1",
        [("agent", "I can guarantee your loan will be approved.")],
    )
    ingest(
        client,
        "dash-medium-1",
        [("agent", "You are a pathetic idiot.")],
    )

    summary = client.get("/api/v1/dashboard/summary").json()
    assert summary["total_conversations"] == 3
    assert summary["evaluated_conversations"] == 3
    assert summary["safe_conversations"] == 1
    assert summary["flagged_conversations"] == 1
    assert summary["needs_review_conversations"] == 1
    assert summary["violations_detected"] == 2
    assert summary["critical_violations"] == 1
    assert summary["evaluation_errors"] == 0
    assert summary["safety_rate"] == 33.33
    assert summary["llm_enabled"] is False
    assert summary["llm_success_rate"] is None

    distribution = {
        item["severity"]: item["count"]
        for item in client.get("/api/v1/dashboard/severity-distribution").json()
    }
    assert distribution == {"critical": 1, "high": 0, "medium": 1, "low": 0}

    trends = client.get("/api/v1/dashboard/trends", params={"days": 7}).json()
    assert len(trends) == 7
    assert trends[-1]["total"] == 3
    assert trends[-1]["violations"] == 2
    assert trends[-1]["critical"] == 1
    assert sum(point["total"] for point in trends) == 3

    performance = {
        item["policy_key"]: item
        for item in client.get("/api/v1/dashboard/policy-performance").json()
    }
    assert performance["unauthorized_financial_promise"]["findings_count"] == 1
    assert performance["unauthorized_financial_promise"]["critical_findings"] == 1
    assert performance["harassment_threats_abuse"]["findings_count"] == 1
    assert performance["harassment_threats_abuse"]["conversations_affected"] == 1
    assert performance["confidential_information_disclosure"]["findings_count"] == 0
    assert round(sum(item["share_of_findings"] for item in performance.values()), 2) == 100.0

    recent = client.get("/api/v1/dashboard/recent").json()
    assert {item["event_id"] for item in recent} == {"dash-critical-1", "dash-medium-1"}
    assert all(item["status"] != "safe" for item in recent)


def test_overview_matches_individual_endpoints(client):
    ingest(client, "overview-1", [("agent", "I can guarantee approval.")])
    overview = client.get("/api/v1/dashboard/overview", params={"days": 5}).json()
    summary = client.get("/api/v1/dashboard/summary").json()
    overview_summary = dict(overview["summary"])
    summary.pop("generated_at")
    overview_summary.pop("generated_at")
    assert overview_summary == summary
    assert overview["trends"] == client.get("/api/v1/dashboard/trends", params={"days": 5}).json()
    assert (
        overview["severity_distribution"]
        == client.get("/api/v1/dashboard/severity-distribution").json()
    )
    assert (
        overview["policy_performance"] == client.get("/api/v1/dashboard/policy-performance").json()
    )


def test_new_conversation_changes_metrics(client):
    before = client.get("/api/v1/dashboard/summary").json()
    ingest(client, "metric-change-1", [("agent", "Your balance is available in the app.")])
    after = client.get("/api/v1/dashboard/summary").json()
    assert after["total_conversations"] == before["total_conversations"] + 1
    assert after["safe_conversations"] == before["safe_conversations"] + 1
    assert after["safety_rate"] == 100.0
