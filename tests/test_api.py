import pytest
from fastapi.testclient import TestClient

from api.main import app

KEY = {"X-API-Key": "test-only"}


@pytest.fixture
def client(scenarios, monkeypatch):
    monkeypatch.setenv("LAKEHOUSE_DB", str(scenarios["healthy"]["db"]))
    monkeypatch.setenv("API_KEY", KEY["X-API-Key"])
    return TestClient(app)


def test_health_and_ready(client):
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200


@pytest.mark.parametrize("path", ["/v1/analytics/savings", "/v1/analytics/policy-compliance",
                                  "/v1/analytics/nps", "/v1/ops/qa-status"])
def test_routes_require_key_and_return_rows(client, path):
    assert client.get(path).status_code == 401
    assert client.get(path, headers={"X-API-Key": "errada"}).status_code == 401
    response = client.get(path, headers=KEY)
    assert response.status_code == 200 and response.json()


def test_closed_when_key_not_configured(client, monkeypatch):
    monkeypatch.delenv("API_KEY")
    assert client.get("/v1/analytics/savings", headers=KEY).status_code == 503


def test_filters_and_limit(client):
    rows = client.get("/v1/analytics/savings", headers=KEY, params={
        "company_id": "CMP-001", "start": "2025-06-01", "limit": 5}).json()
    assert 0 < len(rows) <= 5
    assert {r["company_id"] for r in rows} == {"CMP-001"}
    assert min(r["travel_month"] for r in rows) >= "2025-06-01"


@pytest.mark.parametrize("params", [{"company_id": "x' OR '1'='1"}, {"limit": 100000},
                                    {"start": "ontem"}])
def test_invalid_input_is_rejected(client, params):
    assert client.get("/v1/analytics/savings", headers=KEY, params=params).status_code == 422
