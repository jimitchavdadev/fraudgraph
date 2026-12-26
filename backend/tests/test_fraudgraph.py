from datetime import datetime, timezone
import os
import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_fraudgraph.db")
os.environ.setdefault("SEED_DEMO_ON_START", "true")

from app.core.config import Settings  # noqa: E402
from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models.fraud import AnalystUser  # noqa: E402


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    with TestClient(app) as c:
        yield c


def _token(client: TestClient, email: str) -> str:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": "DemoPass123!"})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_health_auth_and_unique_salts(client: TestClient):
    h = client.get("/api/v1/health")
    assert h.status_code == 200
    assert h.json()["graph_nodes"] > 0
    assert h.json()["demo_mode"] is True

    bad = client.post("/api/v1/auth/login", json={"email": "lead@fraudgraph.demo", "password": "wrong"})
    assert bad.status_code == 401
    assert client.get("/api/v1/overview").status_code == 401

    tok = _token(client, "analyst@fraudgraph.demo")
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tok}"})
    assert me.status_code == 200
    assert me.json()["role"] == "ANALYST"

    db = SessionLocal()
    try:
        hashes = [u.password_hash for u in db.query(AnalystUser).all()]
        assert len(hashes) >= 3
        assert len(set(hashes)) == len(hashes)
        assert all(h.startswith("pbkdf2_sha256$") for h in hashes)
    finally:
        db.close()


def test_production_jwt_guard():
    with pytest.raises(ValueError, match="JWT_SECRET"):
        Settings(environment="production", jwt_secret="too-short")


def test_viewer_rbac_across_mutating_endpoints(client: TestClient):
    lead_tok = _token(client, "lead@fraudgraph.demo")
    cases = client.get("/api/v1/cases", headers={"Authorization": f"Bearer {lead_tok}"}).json()
    case_id = cases[0]["id"]

    tok = _token(client, "reviewer@fraudgraph.demo")
    hdrs = {"Authorization": f"Bearer {tok}"}
    tx_body = {
        "external_tx_id": "FG-UNAUTH-1", "source_account": "ACCT-X", "target_account": "ACCT-Y",
        "device_id": "DEV-X", "ip_address": "192.0.2.1", "amount": 100.0,
    }
    assert client.post("/api/v1/transactions/ingest", headers=hdrs, json=tx_body).status_code == 403
    assert client.post("/api/v1/transactions/batch", headers=hdrs, json={"transactions": [tx_body]}).status_code == 403
    assert client.patch(f"/api/v1/cases/{case_id}", headers=hdrs, json={"status": "INVESTIGATING"}).status_code == 403
    assert client.post(f"/api/v1/cases/{case_id}/feedback", headers=hdrs, json={"label": "CONFIRMED_FRAUD"}).status_code == 403


def test_input_validation_and_duplicate_conflict(client: TestClient):
    tok = _token(client, "lead@fraudgraph.demo")
    hdrs = {"Authorization": f"Bearer {tok}"}
    assert client.get("/api/v1/cases?status=BOGUS", headers=hdrs).status_code == 422
    assert client.post("/api/v1/transactions/ingest", headers=hdrs, json={
        "external_tx_id": "   ", "source_account": "ACCT-1", "target_account": "ACCT-2",
        "device_id": "DEV-1", "ip_address": "not-an-ip", "amount": 10.0,
    }).status_code == 422

    base_tx = {
        "external_tx_id": "FG-IDEMP-1", "source_account": "ACCT-ID-1", "target_account": "ACCT-ID-2",
        "device_id": "DEV-ID-1", "ip_address": "198.51.100.50", "amount": 250.0,
    }
    r1 = client.post("/api/v1/transactions/ingest", headers=hdrs, json=base_tx)
    assert r1.status_code == 201
    r2 = client.post("/api/v1/transactions/ingest", headers=hdrs, json=base_tx)
    assert r2.status_code == 201
    assert r2.json()["transaction"]["id"] == r1.json()["transaction"]["id"]

    mutated = {**base_tx, "amount": 9999.0}
    assert client.post("/api/v1/transactions/ingest", headers=hdrs, json=mutated).status_code == 409


def test_three_hop_cycle_vs_four_hop_cycle(client: TestClient):
    tok = _token(client, "lead@fraudgraph.demo")
    hdrs = {"Authorization": f"Bearer {tok}"}
    # 4-hop cycle: C4-1 -> C4-2 -> C4-3 -> C4-4 -> C4-1 must NOT trigger <=3-hop cycle
    for i, (s, t) in enumerate([("C4-1", "C4-2"), ("C4-2", "C4-3"), ("C4-3", "C4-4"), ("C4-4", "C4-1")], 1):
        res = client.post("/api/v1/transactions/ingest", headers=hdrs, json={
            "external_tx_id": f"FG-4HOP-{i}", "source_account": s, "target_account": t,
            "device_id": f"DEV-4H-{i}", "ip_address": f"10.10.0.{i}", "amount": 400.0,
            "occurred_at": datetime.now(timezone.utc).isoformat(),
        })
        assert res.status_code == 201
        if i == 4:
            sigs = [f["signal"] for f in res.json()["transaction"]["explanation"]["factors"]]
            assert "CIRCULAR_FLOW_DETECTED" not in sigs

    # 3-hop cycle: C3-1 -> C3-2 -> C3-3 -> C3-1 MUST trigger CIRCULAR_FLOW_DETECTED
    for i, (s, t) in enumerate([("C3-1", "C3-2"), ("C3-2", "C3-3"), ("C3-3", "C3-1")], 1):
        res = client.post("/api/v1/transactions/ingest", headers=hdrs, json={
            "external_tx_id": f"FG-3HOP-{i}", "source_account": s, "target_account": t,
            "device_id": f"DEV-3H-{i}", "ip_address": f"10.20.0.{i}", "amount": 400.0,
        })
        assert res.status_code == 201
        if i == 3:
            sigs = [f["signal"] for f in res.json()["transaction"]["explanation"]["factors"]]
            assert "CIRCULAR_FLOW_DETECTED" in sigs
