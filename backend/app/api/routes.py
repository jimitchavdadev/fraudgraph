from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_analyst, require_investigator
from app.models.fraud import FraudCase, TransactionEvent
from app.schemas.fraud import BatchIngestIn, SubgraphOut, TransactionIngestIn, TransactionOut
from app.services.anomaly_scorer import anomaly_scorer
from app.services.graph_engine import graph_engine
from app.services.ingestion import ingest_transaction
from app.services.kafka_stream import publish_transaction_event

router = APIRouter(prefix="/api/v1", tags=["fraudgraph"])


@router.get("/health")
def health(db: Session = Depends(get_db)):
    db.query(TransactionEvent).count()
    nodes, edges = graph_engine.counts()
    return {
        "status": "ok",
        "service": "fraudgraph-api",
        "neo4j_connected": graph_engine.neo4j_connected,
        "graph_nodes": nodes,
        "graph_edges": edges,
        "demo_mode": settings.seed_demo_on_start,
        "ml_model_source": anomaly_scorer.model_source,
    }


@router.get("/overview")
def overview(analyst: dict = Depends(get_current_analyst), db: Session = Depends(get_db)):
    total_tx = db.query(TransactionEvent).count()
    high_risk = db.query(TransactionEvent).filter(TransactionEvent.anomaly_score >= 55.0).count()
    open_cases = db.query(FraudCase).filter(FraudCase.status.in_(["OPEN", "INVESTIGATING"])).count()
    confirmed = db.query(FraudCase).filter(FraudCase.status == "CONFIRMED_FRAUD").count()
    nodes, edges = graph_engine.counts()
    return {
        "total_transactions": total_tx,
        "high_risk_alerts": high_risk,
        "open_cases": open_cases,
        "confirmed_fraud_cases": confirmed,
        "graph_nodes": nodes,
        "graph_edges": edges,
        "neo4j_connected": graph_engine.neo4j_connected,
        "demo_mode": settings.seed_demo_on_start,
        "ml_model_source": anomaly_scorer.model_source,
    }


@router.post("/transactions/ingest", status_code=201)
def ingest_single(
    payload: TransactionIngestIn,
    analyst: dict = Depends(require_investigator),
    db: Session = Depends(get_db),
):
    tx, case = ingest_transaction(db, payload, commit=True)
    return {"transaction": TransactionOut.model_validate(tx, from_attributes=True), "case_id": case.id if case else None}


@router.post("/transactions/batch", status_code=201)
def ingest_batch(
    payload: BatchIngestIn,
    analyst: dict = Depends(require_investigator),
    db: Session = Depends(get_db),
):
    try:
        results = [ingest_transaction(db, item, commit=False) for item in payload.transactions]
        db.commit()
    except HTTPException:
        db.rollback()
        graph_engine.rebuild_from_db(db)
        raise
    except IntegrityError as exc:
        db.rollback()
        graph_engine.rebuild_from_db(db)
        raise HTTPException(status_code=409, detail="Batch failed due to duplicate or invalid transaction") from exc

    for tx, _ in results:
        publish_transaction_event("fraud.transactions", {"external_tx_id": tx.external_tx_id, "score": tx.anomaly_score, "risk_band": tx.risk_band})
    anomaly_scorer.recalibrate_from_db(db)
    return {"ingested": len(results), "alerts_created": sum(1 for _, c in results if c is not None)}


@router.get("/transactions", response_model=list[TransactionOut])
def list_transactions(
    min_score: float = Query(0.0, ge=0.0, le=100.0),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    analyst: dict = Depends(get_current_analyst),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(TransactionEvent)
        .filter(TransactionEvent.anomaly_score >= min_score)
        .order_by(desc(TransactionEvent.occurred_at))
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [TransactionOut.model_validate(r, from_attributes=True) for r in rows]


@router.get("/graph/subgraph/{entity_id}", response_model=SubgraphOut)
def get_subgraph(
    entity_id: str,
    depth: int = Query(2, ge=1, le=3),
    analyst: dict = Depends(get_current_analyst),
):
    return graph_engine.extract_subgraph(entity_id, depth=depth)
