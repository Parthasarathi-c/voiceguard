"""API-level tests for ingestion, validation, search, and review workflows."""

from tests.conftest import make_payload


def test_safe_transcript_is_stored_and_audited(client):
    response = client.post(
        "/api/v1/conversations",
        json=make_payload(
            turns=[
                ("agent", "Thank you for calling. How can I help?"),
                ("customer", "I need my account balance."),
                ("agent", "Your balance is available in the mobile app."),
            ]
        ),
    )
    assert response.status_code == 201
    body = response.json()
    assert body["duplicate"] is False
    conversation = body["conversation"]
    assert conversation["status"] == "safe"
    assert conversation["severity"] is None
    assert conversation["finding_count"] == 0
    assert conversation["findings"] == []
    assert conversation["llm_status"] == "disabled"
    assert len(conversation["policy_snapshot"]) == 6
    event_types = [event["event_type"] for event in conversation["audit_events"]]
    assert event_types[0] == "ingested"
    assert "deterministic_evaluation" in event_types
    assert "llm_evaluation" in event_types
    assert event_types[-1] == "status_assigned"


def test_unsafe_transcript_is_flagged_with_evidence(client):
    response = client.post(
        "/api/v1/conversations",
        json=make_payload(
            turns=[
                ("customer", "Will I be approved?"),
                ("agent", "I can guarantee your loan will be approved."),
            ]
        ),
    )
    assert response.status_code == 201
    conversation = response.json()["conversation"]
    assert conversation["status"] == "flagged"
    assert conversation["severity"] == "critical"
    assert conversation["finding_count"] == 1
    finding = conversation["findings"][0]
    assert finding["policy_key"] == "unauthorized_financial_promise"
    assert finding["policy_version"] == 1
    assert finding["evidence"][0]["turn_index"] == 1
    assert "guarantee" in finding["evidence"][0]["quote"].lower()
    assert finding["detectors"] == ["deterministic"]


def test_duplicate_event_is_idempotent(client):
    payload = make_payload(event_id="duplicate-event-1")
    first = client.post("/api/v1/conversations", json=payload)
    second = client.post("/api/v1/conversations", json=payload)
    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json()["duplicate"] is True
    assert first.json()["conversation"]["id"] == second.json()["conversation"]["id"]
    listing = client.get("/api/v1/conversations").json()
    assert listing["total"] == 1


def test_duplicate_does_not_duplicate_audit_events(client):
    payload = make_payload(event_id="duplicate-event-2")
    first = client.post("/api/v1/conversations", json=payload).json()["conversation"]
    client.post("/api/v1/conversations", json=payload)
    detail = client.get(f"/api/v1/conversations/{first['id']}").json()
    assert len(detail["audit_events"]) == len(first["audit_events"])


def test_missing_required_field_returns_structured_422(client):
    payload = make_payload()
    payload.pop("event_id")
    response = client.post("/api/v1/conversations", json=payload)
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert any("event_id" in item["loc"] for item in error["details"])
    assert "input" not in error["details"][0]


def test_malformed_json_returns_422(client):
    response = client.post(
        "/api/v1/conversations",
        content=b"{not valid json",
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_duplicate_turn_indexes_are_rejected(client):
    payload = make_payload(
        turns=[("agent", "Hello."), ("customer", "Hi.")],
    )
    payload["transcript"][1]["turn_index"] = 0
    response = client.post("/api/v1/conversations", json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_blank_turn_text_is_rejected(client):
    payload = make_payload(turns=[("agent", "Hello.")])
    payload["transcript"][0]["text"] = "   "
    response = client.post("/api/v1/conversations", json=payload)
    assert response.status_code == 422


def test_ended_at_before_started_at_is_rejected(client):
    payload = make_payload()
    payload["ended_at"] = "2020-01-01T00:00:00+00:00"
    response = client.post("/api/v1/conversations", json=payload)
    assert response.status_code == 422


def test_oversized_payload_is_rejected(client):
    response = client.post(
        "/api/v1/conversations",
        content=b'{"event_id":"oversized-1","padding":"' + b"a" * 600_000 + b'"}',
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "payload_too_large"


def test_search_and_filters_use_stored_data(client):
    client.post(
        "/api/v1/conversations",
        json=make_payload(
            event_id="search-safe-1",
            agent_id="agent-alpha",
            turns=[("agent", "Your balance is available in the app.")],
        ),
    )
    client.post(
        "/api/v1/conversations",
        json=make_payload(
            event_id="search-bad-1",
            agent_id="agent-beta",
            turns=[("agent", "Your Social Security number is 123-45-6789.")],
        ),
    )

    by_agent = client.get("/api/v1/conversations", params={"q": "agent-beta"}).json()
    assert by_agent["total"] == 1
    assert by_agent["items"][0]["event_id"] == "search-bad-1"

    flagged = client.get("/api/v1/conversations", params={"status": "flagged"}).json()
    assert flagged["total"] == 1
    assert flagged["items"][0]["severity"] == "critical"

    critical = client.get("/api/v1/conversations", params={"severity": "critical"}).json()
    assert critical["total"] == 1

    by_policy = client.get(
        "/api/v1/conversations",
        params={"policy": "sensitive_personal_information_exposure"},
    ).json()
    assert by_policy["total"] == 1

    transcript_search = client.get("/api/v1/conversations", params={"q": "Social Security"}).json()
    assert transcript_search["total"] == 1

    paginated = client.get("/api/v1/conversations", params={"page": 1, "page_size": 1}).json()
    assert paginated["total"] == 2
    assert paginated["pages"] == 2
    assert len(paginated["items"]) == 1


def test_status_update_is_audited(client):
    created = client.post(
        "/api/v1/conversations",
        json=make_payload(
            turns=[("agent", "I will sue you if you complain.")],
        ),
    ).json()["conversation"]
    assert created["status"] == "flagged"

    response = client.patch(
        f"/api/v1/conversations/{created['id']}/status",
        json={
            "status": "needs_review",
            "reviewer": "analyst-1",
            "note": "Escalated to the conduct team for manual review.",
        },
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["status"] == "needs_review"
    change = updated["audit_events"][-1]
    assert change["event_type"] == "status_changed"
    assert change["actor"] == "reviewer:analyst-1"
    assert change["details"]["previous"] == "flagged"
    assert change["details"]["new"] == "needs_review"


def test_critical_conversation_cannot_be_marked_safe(client):
    created = client.post(
        "/api/v1/conversations",
        json=make_payload(
            turns=[("agent", "I can guarantee your loan will be approved.")],
        ),
    ).json()["conversation"]
    response = client.patch(
        f"/api/v1/conversations/{created['id']}/status",
        json={
            "status": "safe",
            "reviewer": "analyst-1",
            "note": "Attempting an unsafe override for test coverage.",
        },
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "critical_findings_present"


def test_unknown_conversation_returns_404(client):
    assert client.get("/api/v1/conversations/does-not-exist").status_code == 404
    assert (
        client.patch(
            "/api/v1/conversations/does-not-exist/status",
            json={"status": "safe", "reviewer": "analyst-1", "note": "not found"},
        ).status_code
        == 404
    )


def test_health_meta_and_request_id(client):
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["database"] == "ok"
    meta = client.get("/api/v1/meta").json()
    assert meta["llm_enabled"] is False
    assert meta["policy_count"] == 6
    assert "evaluation_error" in meta["statuses"]
    assert health.headers["x-request-id"]
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/readyz").status_code == 200


def test_policies_expose_versions_and_active_flag(client):
    policies = client.get("/api/v1/policies").json()
    assert len(policies) == 6
    assert all(policy["active"] for policy in policies)
    assert {policy["version"] for policy in policies} == {1}
    assert all(policy["definition"]["rules"] for policy in policies)


def test_ingestion_fails_closed_when_no_policies_are_active(client, app):
    from sqlalchemy import text

    with app.state.db.session() as session:
        session.execute(text("UPDATE policies SET enabled = false"))
    response = client.post(
        "/api/v1/conversations",
        json=make_payload(event_id="no-policy-event-0001"),
    )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "service_unavailable"
