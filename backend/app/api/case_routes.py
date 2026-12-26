from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload
from app.core.database import get_db
from app.core.security import get_current_analyst, require_investigator
from app.models.fraud import AnalystFeedback, EntityRecord, FraudCase
from app.schemas.fraud import CaseStatus, CaseUpdateIn, FeedbackIn, TransactionOut
from app.services.anomaly_scorer import anomaly_scorer
from app.services.graph_engine import graph_engine

router = APIRouter(prefix="/api/v1", tags=["cases"])


@router.get("/cases")
def list_cases(
    status: CaseStatus | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    analyst: dict = Depends(get_current_analyst),
    db: Session = Depends(get_db),
):
    q = db.query(FraudCase).options(joinedload(FraudCase.transaction)).order_by(desc(FraudCase.created_at))
    if status:
        q = q.filter(FraudCase.status == status)
    cases = q.offset(offset).limit(limit).all()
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
    return {
        "id": case.id,
        "status": case.status,
        "assigned_to": case.assigned_to,
        "resolution_note": case.resolution_note,
        "analyst_verdict": case.analyst_verdict,
    }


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
    if db.query(AnalystFeedback).filter_by(case_id=case.id, analyst_email=analyst["email"]).first():
        raise HTTPException(status_code=409, detail="Feedback already submitted by this analyst for this case")

    fb = AnalystFeedback(
        case_id=case.id, analyst_email=analyst["email"], label=payload.label,
        confidence=payload.confidence, notes=payload.notes,
    )
    db.add(fb)
    case.analyst_verdict = payload.label
    if payload.notes:
        case.resolution_note = payload.notes
    if payload.label in {"CONFIRMED_FRAUD", "FALSE_POSITIVE"}:
        case.status = payload.label

    tx = case.transaction
    delta = 15.0 * payload.confidence if payload.label == "CONFIRMED_FRAUD" else (-10.0 * payload.confidence if payload.label == "FALSE_POSITIVE" else 5.0)
    for eid in (tx.source_account, tx.device_id, tx.ip_address):
        ent = db.get(EntityRecord, eid)
        if ent:
            ent.risk_modifier = max(-25.0, min(35.0, round(ent.risk_modifier + delta, 2)))
            if payload.label == "CONFIRMED_FRAUD":
                ent.is_watchlisted = True

    db.commit()
    graph_engine.rebuild_from_db(db)
    anomaly_scorer.recalibrate_from_db(db)
    return {"feedback_id": fb.id, "case_status": case.status, "applied_risk_delta": delta}
