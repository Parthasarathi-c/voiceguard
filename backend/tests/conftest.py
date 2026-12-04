"""Shared pytest fixtures.

Tests run against a real PostgreSQL database (the same engine used in
production). Set TEST_DATABASE_URL to point at an isolated test database.
"""

import json
import os
import threading
import time
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest
import uvicorn
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.config import Settings
from app.main import create_app
from app.models import Base
from app.services.policies import seed_policy_catalog

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://voiceguard:voiceguard@localhost:5432/voiceguard_test",
)


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings(
        database_url=TEST_DATABASE_URL,
        seed_demo_data=False,
        llm_enabled=False,
        database_connect_retries=5,
        environment="test",
    )


@pytest.fixture(scope="session")
def client(settings: Settings):
    application = create_app(settings)
    Base.metadata.drop_all(application.state.db.engine)
    Base.metadata.create_all(application.state.db.engine)
    with TestClient(application) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def app(client):
    return client.app


@pytest.fixture(scope="session")
def live_server(settings: Settings):
    """Run a real uvicorn server for concurrency tests."""
    application = create_app(settings)
    config = uvicorn.Config(
        application, host="127.0.0.1", port=0, log_level="warning", lifespan="on"
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.time() + 20
    while not server.started and time.time() < deadline:
        time.sleep(0.05)
    if not server.started:
        raise RuntimeError("uvicorn test server did not start")
    port = server.servers[0].sockets[0].getsockname()[1]
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=10)


@pytest.fixture(autouse=True)
def clean_database(app):
    """Reset mutable data before every test while keeping the schema."""
    with app.state.db.session() as session:
        session.execute(
            text(
                "TRUNCATE TABLE audit_events, findings, conversations, policies "
                "RESTART IDENTITY CASCADE"
            )
        )
        seed_policy_catalog(session)
    yield


@pytest.fixture
def llm(app):
    """Temporarily replace the application's LLM provider."""
    original = app.state.llm
    yield lambda provider: setattr(app.state, "llm", provider)
    app.state.llm = original


def make_payload(
    event_id: str = "test-event-0001",
    *,
    turns: list[tuple[str, str]] | None = None,
    agent_id: str = "agent-test",
    started_at: datetime | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    started = started_at or datetime.now(timezone.utc)
    return {
        "event_id": event_id,
        "external_id": f"EXT-{event_id}",
        "agent_id": agent_id,
        "channel": "voice",
        "language": "en",
        "started_at": started.isoformat(),
        "ended_at": (started + timedelta(minutes=2)).isoformat(),
        "transcript": [
            {"turn_index": index, "speaker": speaker, "text": text}
            for index, (speaker, text) in enumerate(
                turns or [("agent", "Thank you for calling. How can I help?")]
            )
        ],
        "metadata": metadata or {"source": "test"},
    }


class StubLLM:
    """A real local HTTP server standing in for an OpenAI-compatible provider."""

    def __init__(self) -> None:
        self.requests: list[dict[str, Any]] = []
        self.status_code = 200
        self.content = json.dumps({"findings": []})
        self.delay = 0.0
        stub = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                length = int(self.headers.get("content-length", "0"))
                raw = self.rfile.read(length)
                try:
                    stub.requests.append(json.loads(raw))
                except json.JSONDecodeError:
                    stub.requests.append({"raw": raw.decode("latin-1")})
                if stub.delay:
                    time.sleep(stub.delay)
                body = json.dumps(
                    {
                        "id": "stub",
                        "choices": [
                            {"index": 0, "message": {"role": "assistant", "content": stub.content}}
                        ],
                    }
                ).encode()
                self.send_response(stub.status_code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args: Any) -> None:
                return

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.server.server_address[1]

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}/v1"

    def set_findings(self, findings: list[dict[str, Any]]) -> None:
        self.content = json.dumps({"findings": findings})

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def stub_llm():
    stub = StubLLM()
    yield stub
    stub.close()
