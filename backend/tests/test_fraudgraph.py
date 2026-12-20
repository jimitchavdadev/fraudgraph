from datetime import datetime, timezone
import os
import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_fraudgraph.db")
os.environ.setdefault("SEED_DEMO_ON_START", "true")

from app.core.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    with TestClient(app) as c:
        yield c


def _token(client: TestClient, email: str) -> str:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": "DemoPass123!"})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_health_and_seeded_fraud_ring(client: TestClient):
    h = client.get("/api/v1/health")
    assert h.status_code == 200
    assert h.json()["graph_nodes"] > 0

    tok = _token(client, "analyst@fraudgraph.demo")
    overview = client.get("/api/v1/overview", headers={"Authorization": f"Bearer {tok}"})
    assert overview.status_code == 200
    assert overview.json()["total_transactions"] >= 7
    assert overview.json()["open_cases"] >= 1


def test_viewer_cannot_ingest_or_update_cases(client: TestClient):
    tok = _token(client, "reviewer@fraudgraph.demo")
    res = client.post(
        "/api/v1/transactions/ingest",
        headers={"Authorization": f"Bearer {tok}"},
        json={
            "external_tx_id": "FG-UNAUTH-1",
            "source_account": "ACCT-X",
            "target_account": "ACCT-Y",
            "device_id": "DEV-X",
            "ip_address": "192.0.2.1",
            "amount": 100.0,
        },
    )
    assert res.status_code == 403


def test_entity_resolution_cycle_scoring_feedback_and_subgraph(client: TestClient):
    tok = _token(client, "lead@fraudgraph.demo")
    headers = {"Authorization": f"Bearer {tok}"}

    # Ingest a circular transfer reusing DEV-RING-99
    res = client.post(
        "/api/v1/transactions/ingest",
        headers=headers,
        json={
            "external_tx_id": "FG-TEST-RING-5",
            "source_account": "ACCT-MULE-1",
            "target_account": "ACCT-MULE-3",
            "device_id": "DEV-RING-99",
            "ip_address": "203.0.113.77",
            "amount": 7500.0,
            "occurred_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    assert res.status_code == 201
    body = res.json()
    tx = body["transaction"]
    assert tx["anomaly_score"] >= 55.0
    assert tx["risk_band"] in {"HIGH", "CRITICAL"}
    assert any(f["signal"] == "SHARED_DEVICE_CLUSTER" for f in tx["explanation"]["factors"])
    case_id = body["case_id"]
    assert case_id is not None

    # Idempotent duplicate ingest returns existing transaction
    dup = client.post(
        "/api/v1/transactions/ingest",
        headers=headers,
        json={
            "external_tx_id": "FG-TEST-RING-5",
            "source_account": "ACCT-MULE-1",
            "target_account": "ACCT-MULE-3",
            "device_id": "DEV-RING-99",
            "ip_address": "203.0.113.77",
            "amount": 7500.0,
        },
    )
    assert dup.status_code == 201
    assert dup.json()["transaction"]["id"] == tx["id"]

    # Analyst submits feedback
    fb = client.post(
        f"/api/v1/cases/{case_id}/feedback",
        headers=headers,
        json={"label": "CONFIRMED_FRAUD", "confidence": 0.9, "notes": "Confirmed mule ring"},
    )
    assert fb.status_code == 201
    assert fb.json()["case_status"] == "CONFIRMED_FRAUD"
    assert fb.json()["applied_risk_delta"] > 0

    # Extract subgraph around ACCT-MULE-1
    sub = client.get("/api/v1/graph/subgraph/ACCT-MULE-1?depth=2", headers=headers)
    assert sub.status_code == 200
    assert len(sub.json()["nodes"]) >= 4
    assert len(sub.json()["edges"]) >= 4
