from fastapi.testclient import TestClient

from homestay_sandbox.app import create_app


def test_discover_route_returns_success():
    client = TestClient(create_app())

    response = client.get("/discover")

    assert response.status_code == 200
    assert "Homestay Support Sandbox" in response.text
