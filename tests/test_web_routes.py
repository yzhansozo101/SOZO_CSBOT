from __future__ import annotations

import sys

from fastapi.testclient import TestClient


def build_client(tmp_path, monkeypatch):
    db_path = tmp_path / "sandbox.db"
    monkeypatch.setenv("SANDBOX_DB_PATH", str(db_path))
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-5-mini")
    monkeypatch.delenv("SLACK_BOT_TOKEN", raising=False)
    monkeypatch.delenv("SLACK_SIGNING_SECRET", raising=False)
    sys.modules.pop("homestay_sandbox.config", None)
    sys.modules.pop("homestay_sandbox.app", None)
    from homestay_sandbox.app import create_app

    return TestClient(create_app())


def test_discover_route_returns_demo_gallery_and_trace_id(tmp_path, monkeypatch):
    client = build_client(tmp_path, monkeypatch)

    response = client.get("/discover")

    assert response.status_code == 200
    assert response.headers["x-trace-id"]
    assert "Central Line Studio Loft" in response.text
    assert "Browse the sandbox inventory" in response.text


def test_listing_detail_shows_scenario_scripts_and_trace_id(tmp_path, monkeypatch):
    client = build_client(tmp_path, monkeypatch)

    response = client.get("/listing/listing-city-001")

    assert response.status_code == 200
    assert response.headers["x-trace-id"]
    assert "Scenario Scripts" in response.text
    assert "Business guest wants an earlier check-in update" in response.text
    assert "Invoice timing for a work trip" in response.text
    assert "Invoice can be issued after check-out on request." in response.text


def test_listing_detail_contains_test_bookings_and_policies(tmp_path, monkeypatch):
    client = build_client(tmp_path, monkeypatch)

    response = client.get("/listing/listing-family-001")

    assert response.status_code == 200
    assert "Test Bookings" in response.text
    assert "Policies" in response.text


def test_slack_lab_is_available_on_separate_route(tmp_path, monkeypatch):
    client = build_client(tmp_path, monkeypatch)

    response = client.get("/slack-lab")

    assert response.status_code == 200
    assert response.headers["x-trace-id"]
    assert "Slack Testing Guide" in response.text
    assert "Zhang Lin" in response.text


def test_slack_lab_shows_recommended_prompts(tmp_path, monkeypatch):
    client = build_client(tmp_path, monkeypatch)

    response = client.get("/slack-lab")

    assert response.status_code == 200
    assert "Recommended prompts" in response.text
    assert "How should I answer a guest asking for the door code?" in response.text


def test_slack_lab_shows_stage_aligned_scenario_for_lihao(tmp_path, monkeypatch):
    client = build_client(tmp_path, monkeypatch)

    response = client.get("/slack-lab")

    assert response.status_code == 200
    assert "Li Hao" in response.text
    assert "Guest reports weak Wi-Fi in the work area" in response.text
    assert "Request for a late invoice after checkout" not in response.text


def test_api_listings_returns_minimal_contract_and_trace_id(tmp_path, monkeypatch):
    client = build_client(tmp_path, monkeypatch)

    response = client.get("/api/v1/listings")

    assert response.status_code == 200
    assert response.headers["x-trace-id"]

    payload = response.json()

    assert payload["total"] == len(payload["items"])
    assert payload["items"][0]["id"] == "listing-city-001"
    assert payload["items"][0]["room_type_count"] == 2
    assert payload["items"][0]["lowest_nightly_price_cents"] == 78000


def test_api_listing_detail_returns_structured_contract_and_error_envelope(
    tmp_path, monkeypatch
):
    client = build_client(tmp_path, monkeypatch)

    response = client.get("/api/v1/listings/listing-city-001")

    assert response.status_code == 200
    assert response.headers["x-trace-id"]

    payload = response.json()

    assert payload["id"] == "listing-city-001"
    assert payload["policy"]["listing_id"] == "listing-city-001"
    assert len(payload["room_types"]) == 2
    assert len(payload["scenarios"]) >= 2
    assert payload["scenarios"][0]["prompt_examples"]

    missing = client.get("/api/v1/listings/not-a-listing")

    assert missing.status_code == 404
    assert missing.headers["x-trace-id"]
    assert missing.json()["error"]["code"] == "not_found"
    assert missing.json()["error"]["trace_id"] == missing.headers["x-trace-id"]
