from fastapi.testclient import TestClient
from app.core.database import SessionLocal
from app.models.fraud import EntityRecord
from app.services.anomaly_scorer import anomaly_scorer
from tests.test_fraudgraph import _token, client  # noqa: F401


def test_batch_ingest_atomicity_and_transactions_query(client: TestClient):
    tok = _token(client, "lead@fraudgraph.demo")
    hdrs = {"Authorization": f"Bearer {tok}"}

    batch_ok = client.post("/api/v1/transactions/batch", headers=hdrs, json={
        "transactions": [
            {"external_tx_id": "FG-BAT-1", "source_account": "BAT-A", "target_account": "BAT-B", "device_id": "DEV-BAT-1", "ip_address": "198.51.100.81", "amount": 120.0},
            {"external_tx_id": "FG-BAT-2", "source_account": "BAT-B", "target_account": "BAT-C", "device_id": "DEV-BAT-2", "ip_address": "198.51.100.82", "amount": 180.0},
            {"external_tx_id": "FG-BAT-3", "source_account": "BAT-C", "target_account": "BAT-D", "device_id": "DEV-BAT-3", "ip_address": "198.51.100.84", "amount": 210.0},
        ]
    })
    assert batch_ok.status_code == 201
    assert batch_ok.json()["ingested"] == 3

    # Atomic rollback: second item conflicts with FG-BAT-1, so FG-BAT-NEW must NOT be persisted
    batch_fail = client.post("/api/v1/transactions/batch", headers=hdrs, json={
        "transactions": [
            {"external_tx_id": "FG-BAT-NEW", "source_account": "BAT-X", "target_account": "BAT-Y", "device_id": "DEV-BAT-X", "ip_address": "198.51.100.83", "amount": 300.0},
            {"external_tx_id": "FG-BAT-1", "source_account": "BAT-A", "target_account": "BAT-B", "device_id": "DEV-BAT-1", "ip_address": "198.51.100.81", "amount": 9999.0},
        ]
    })
    assert batch_fail.status_code == 409

    txs = client.get("/api/v1/transactions?min_score=0&limit=100", headers=hdrs)
    assert txs.status_code == 200
    ext_ids = {t["external_tx_id"] for t in txs.json()}
    assert "FG-BAT-1" in ext_ids
    assert "FG-BAT-NEW" not in ext_ids
    assert anomaly_scorer.model_source == "calibrated_db"


def test_case_patch_false_positive_modifier_and_feedback_dedup(client: TestClient):
    tok = _token(client, "lead@fraudgraph.demo")
    hdrs = {"Authorization": f"Bearer {tok}"}

    # Seed a shared-device + off-hours high-value transaction so it crosses >=55.0 even after ML recalibration
    client.post("/api/v1/transactions/ingest", headers=hdrs, json={
        "external_tx_id": "FG-FP-PRE", "source_account": "ACCT-FP-PRE", "target_account": "ACCT-FP-DST",
        "device_id": "DEV-FP-1", "ip_address": "203.0.113.190", "amount": 200.0,
    })
    res = client.post("/api/v1/transactions/ingest", headers=hdrs, json={
        "external_tx_id": "FG-FP-TEST-1", "source_account": "ACCT-FP-1", "target_account": "ACCT-FP-DST",
        "device_id": "DEV-FP-1", "ip_address": "203.0.113.190", "amount": 15000.0,
        "occurred_at": "2026-01-01T02:00:00Z",
    })
    assert res.status_code == 201
    case_id = res.json()["case_id"]
    assert case_id is not None

    patched = client.patch(f"/api/v1/cases/{case_id}", headers=hdrs, json={
        "status": "INVESTIGATING", "assigned_to": "lead@fraudgraph.demo", "resolution_note": "Checking merchant invoice",
    })
    assert patched.status_code == 200
    assert patched.json()["status"] == "INVESTIGATING"

    fb = client.post(f"/api/v1/cases/{case_id}/feedback", headers=hdrs, json={
        "label": "FALSE_POSITIVE", "confidence": 0.9, "notes": "Verified payroll",
    })
    assert fb.status_code == 201
    assert fb.json()["case_status"] == "FALSE_POSITIVE"

    # Duplicate feedback from same analyst is blocked (409)
    dup_fb = client.post(f"/api/v1/cases/{case_id}/feedback", headers=hdrs, json={
        "label": "FALSE_POSITIVE", "confidence": 0.9, "notes": "Retry",
    })
    assert dup_fb.status_code == 409

    # Subsequent tx from ACCT-FP-1 using a brand new device/IP still preserves negative risk_modifier
    res2 = client.post("/api/v1/transactions/ingest", headers=hdrs, json={
        "external_tx_id": "FG-FP-TEST-2", "source_account": "ACCT-FP-1", "target_account": "ACCT-FP-DST2",
        "device_id": "DEV-FP-BRANDNEW", "ip_address": "203.0.113.191", "amount": 9500.0,
    })
    assert res2.status_code == 201
    factors = res2.json()["transaction"]["explanation"]["factors"]
    fp_factor = [f for f in factors if f["signal"] == "ANALYST_FEEDBACK_PRIOR"]
    assert fp_factor and fp_factor[0]["contribution"] < 0


def test_cluster_merge_unifies_prior_members_and_subgraph(client: TestClient):
    tok = _token(client, "lead@fraudgraph.demo")
    hdrs = {"Authorization": f"Bearer {tok}"}

    client.post("/api/v1/transactions/ingest", headers=hdrs, json={
        "external_tx_id": "FG-CLUST-1", "source_account": "CL-A1", "target_account": "CL-DST",
        "device_id": "CL-DEV-1", "ip_address": "198.51.100.201", "amount": 100.0,
    })
    client.post("/api/v1/transactions/ingest", headers=hdrs, json={
        "external_tx_id": "FG-CLUST-2", "source_account": "CL-A1", "target_account": "CL-DST",
        "device_id": "CL-DEV-2", "ip_address": "198.51.100.202", "amount": 100.0,
    })
    db = SessionLocal()
    try:
        c_dev1 = db.get(EntityRecord, "CL-DEV-1").cluster_id
        c_dev2 = db.get(EntityRecord, "CL-DEV-2").cluster_id
        c_acc = db.get(EntityRecord, "CL-A1").cluster_id
        assert c_dev1 == c_dev2 == c_acc
    finally:
        db.close()

    sub = client.get("/api/v1/graph/subgraph/CL-A1?depth=2", headers=hdrs)
    assert sub.status_code == 200
    assert sub.json()["metrics"]["engine"] in {"neo4j+networkx", "networkx"}
