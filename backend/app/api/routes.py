from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_analyst, require_investigator
from app.models.fraud import AnalystFeedback, EntityRecord, FraudCase, TransactionEvent
from app.schemas.fraud import (
    BatchIngestIn,
    CaseUpdateIn,
    FeedbackIn,
    SubgraphOut,
    TransactionIngestIn,
    TransactionOut,
)
from app.services.graph_engine import graph_engine
from app.services.ingestion import ingest_transaction

router = APIRouter(prefix="/api/v1", tags=["fraudgraph"])


@router.get("/health")
def health(db: Session = Depends(get_db)):
    db.query(TransactionEvent).count()
    return {
        "status": "ok",
        "service": "fraudgraph-api",
        "neo4j_connected": graph_engine.neo4j_connected,
        "graph_nodes": graph_engine.graph.number_of_nodes(),
        "graph_edges": graph_engine.graph.number_of_edges(),
    }


@router.get("/overview")
def overview(analyst: dict = Depends(get_current_analyst), db: Session = Depends(get_db)):
    total_tx = db.query(TransactionEvent).count()
    high_risk = db.query(TransactionEvent).filter(TransactionEvent.anomaly_score >= 55.0).count()
    open_cases = db.query(FraudCase).filter(FraudCase.status.in_(["OPEN", "INVESTIGATING"])).count()
    confirmed = db.query(FraudCase).filter(FraudCase.status == "CONFIRMED_FRAUD").count()
    return {
        "total_transactions": total_tx,
        "high_risk_alerts": high_risk,
        "open_cases": open_cases,
        "confirmed_fraud_cases": confirmed,
        "graph_nodes": graph_engine.graph.number_of_nodes(),
        "graph_edges": graph_engine.graph.number_of_edges(),
        "neo4j_connected": graph_engine.neo4j_connected,
    }


@router.post("/transactions/ingest", status_code=201)
def ingest_single(
    payload: TransactionIngestIn,
    analyst: dict = Depends(require_investigator),
    db: Session = Depends(get_db),
):
    tx, case = ingest_transaction(db, payload)
    return {
        "transaction": TransactionOut.model_validate(tx, from_attributes=True),
        "case_id": case.id if case else None,
    }


@router.post("/transactions/batch", status_code=201)
def ingest_batch(
    payload: BatchIngestIn,
    analyst: dict = Depends(require_investigator),
    db: Session = Depends(get_db),
):
    results = [ingest_transaction(db, item) for item in payload.transactions]
    return {
        "ingested": len(results),
        "alerts_created": sum(1 for _, c in results if c is not None),
    }


@router.get("/transactions", response_model=list[TransactionOut])
def list_transactions(
    min_score: float = Query(0.0, ge=0.0, le=100.0),
    analyst: dict = Depends(get_current_analyst),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(TransactionEvent)
        .filter(TransactionEvent.anomaly_score >= min_score)
        .order_by(desc(TransactionEvent.occurred_at))
        .limit(100)
        .all()
    )
    return [TransactionOut.model_validate(r, from_attributes=True) for r in rows]


@router.get("/cases")
def list_cases(
    status: str | None = None,
    analyst: dict = Depends(get_current_analyst),
    db: Session = Depends(get_db),
):
    q = db.query(FraudCase).order_by(desc(FraudCase.created_at))
    if status:
        q = q.filter(FraudCase.status == status)
    cases = q.limit(100).all()
    return [
        {
            "id": c.id,
            "title": c.title,
            "status": c.status,
            "priority": c.priority,
            "assigned_to": c.assigned_to,
            "analyst_verdict": c.analyst_verdict,
            "resolution_note": c.resolution_note,
            "created_at": c.created_at,
            "transaction": TransactionOut.model_validate(c.transaction, from_attributes=True),
        }
        for c in cases
    ]


@router.patch("/cases/{case_id}")
def update_case(
    case_id: str,
    payload: CaseUpdateIn,
    analyst: dict = Depends(require_investigator),
    db: Session = Depends(get_db),
):
    case = db.get(FraudCase, case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    case.status = payload.status
    case.assigned_to = payload.assigned_to
    case.resolution_note = payload.resolution_note
    if payload.status in {"CONFIRMED_FRAUD", "FALSE_POSITIVE"}:
        case.analyst_verdict = payload.status
    db.commit()
    db.refresh(case)
    return {"id": case.id, "status": case.status, "analyst_verdict": case.analyst_verdict}


@router.post("/cases/{case_id}/feedback", status_code=201)
def submit_feedback(
    case_id: str,
    payload: FeedbackIn,
    analyst: dict = Depends(require_investigator),
    db: Session = Depends(get_db),
):
    case = db.get(FraudCase, case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    fb = AnalystFeedback(
        case_id=case.id,
        analyst_email=analyst["email"],
        label=payload.label,
        confidence=payload.confidence,
        notes=payload.notes,
    )
    db.add(fb)
    case.analyst_verdict = payload.label
    if payload.label in {"CONFIRMED_FRAUD", "FALSE_POSITIVE"}:
        case.status = payload.label

    tx = case.transaction
    delta = 15.0 * payload.confidence if payload.label == "CONFIRMED_FRAUD" else (-10.0 * payload.confidence if payload.label == "FALSE_POSITIVE" else 5.0)
    for eid in (tx.source_account, tx.device_id, tx.ip_address):
        ent = db.get(EntityRecord, eid)
        if ent:
            ent.risk_modifier = max(-20.0, min(35.0, round(ent.risk_modifier + delta, 2)))
            if payload.label == "CONFIRMED_FRAUD":
                ent.is_watchlisted = True

    db.commit()
    graph_engine.rebuild_from_db(db)
    return {"feedback_id": fb.id, "case_status": case.status, "applied_risk_delta": delta}


@router.get("/graph/subgraph/{entity_id}", response_model=SubgraphOut)
def get_subgraph(
    entity_id: str,
    depth: int = Query(2, ge=1, le=3),
    analyst: dict = Depends(get_current_analyst),
):
    return graph_engine.extract_subgraph(entity_id, depth=depth)
