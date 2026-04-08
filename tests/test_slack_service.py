from __future__ import annotations

import hashlib
import hmac
import sys
import time

from fastapi.testclient import TestClient


class FakeReplyEngine:
    def __init__(self):
        self.calls = 0

    def generate_reply(self, prompt: str) -> str:
        self.calls += 1
        return "Hello, I have confirmed your booking and escalated urgent check-in support."


class FakeScenarioService:
    def resolve_context(self, slack_identity: str) -> dict:
        return {
            "guest_name": "Zhang Lin",
            "listing_title": "Central Line Studio Loft",
            "scenario_title": "Door code not issued before arrival",
            "known_facts": ["Booking is paid", "Door code has not been generated"],
        }


class FailingScenarioService:
    def resolve_context(self, slack_identity: str) -> dict:
        raise LookupError("No active scenario found for Slack identity")


def test_slack_message_handler_returns_grounded_reply():
    from homestay_sandbox.services.slack_service import SlackMessageHandler

    reply_engine = FakeReplyEngine()
    handler = SlackMessageHandler(
        scenario_service=FakeScenarioService(),
        reply_engine=reply_engine,
    )

    reply = handler.handle_message(
        slack_identity="guest-zhanglin",
        text="I still have no code",
    )

    assert "booking" in reply.lower()
    assert "urgent" in reply.lower()
    assert reply_engine.calls == 1


def test_slack_event_handler_deduplicates_replayed_event_keys():
    from homestay_sandbox.services.slack_service import SlackMessageHandler

    reply_engine = FakeReplyEngine()
    handler = SlackMessageHandler(
        scenario_service=FakeScenarioService(),
        reply_engine=reply_engine,
    )

    first_reply = handler.handle_event(
        slack_identity="guest-zhanglin",
        text="I still have no code",
        event_key="Ev123",
    )
    second_reply = handler.handle_event(
        slack_identity="guest-zhanglin",
        text="I still have no code",
        event_key="Ev123",
    )

    assert first_reply is not None
    assert second_reply is None
    assert reply_engine.calls == 1


def test_slack_event_handler_returns_fallback_when_context_resolution_fails():
    from homestay_sandbox.services.slack_service import SlackMessageHandler

    reply_engine = FakeReplyEngine()
    handler = SlackMessageHandler(
        scenario_service=FailingScenarioService(),
        reply_engine=reply_engine,
    )

    reply = handler.handle_event(
        slack_identity="guest-zhanglin",
        text="I still have no code",
        event_key="Ev999",
    )

    assert "sorry" in reply.lower()
    assert "later" in reply.lower()
    assert reply_engine.calls == 0


def test_slack_events_route_is_available_when_credentials_exist(tmp_path, monkeypatch):
    monkeypatch.setenv("SANDBOX_DB_PATH", str(tmp_path / "sandbox.db"))
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-5-mini")
    monkeypatch.setenv("SLACK_BOT_TOKEN", "xoxb-test-token")
    monkeypatch.setenv("SLACK_SIGNING_SECRET", "test-signing-secret")
    sys.modules.pop("homestay_sandbox.config", None)
    sys.modules.pop("homestay_sandbox.app", None)

    from homestay_sandbox.app import create_app

    client = TestClient(create_app())
    body = '{"type":"url_verification","challenge":"challenge-token"}'
    timestamp = str(int(time.time()))
    signature = hmac.new(
        b"test-signing-secret",
        f"v0:{timestamp}:{body}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    response = client.post(
        "/slack/events",
        content=body,
        headers={
            "content-type": "application/json",
            "x-slack-request-timestamp": timestamp,
            "x-slack-signature": f"v0={signature}",
        },
    )

    assert response.status_code == 200
    assert response.json()["challenge"] == "challenge-token"
