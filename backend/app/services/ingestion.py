from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.models.fraud import EntityRecord, FraudCase, TransactionEvent
from app.schemas.fraud import TransactionIngestIn
from app.services.anomaly_scorer import anomaly_scorer
from app.services.graph_engine import graph_engine
from app.services.kafka_stream import publish_transaction_event


def _resolve_entity(
    db: Session, *, entity_id: str, entity_type: str, label: str, cluster_hint: str
) -> EntityRecord:
    existing = db.get(EntityRecord, entity_id)
    if existing:
        return existing
    record = EntityRecord(id=entity_id, entity_type=entity_type, label=label, cluster_id=cluster_hint)
    db.add(record)
    db.flush()
    return record


def _merge_cluster(db: Session, src: EntityRecord, device: EntityRecord, ip: EntityRecord) -> str:
    shared_cluster = device.cluster_id or src.cluster_id
    old_clusters = {c for c in (src.cluster_id, device.cluster_id, ip.cluster_id) if c and c != shared_cluster}
    if old_clusters:
        db.query(EntityRecord).filter(EntityRecord.cluster_id.in_(old_clusters)).update(
            {"cluster_id": shared_cluster}, synchronize_session=False
        )
        src.cluster_id = shared_cluster
        device.cluster_id = shared_cluster
        ip.cluster_id = shared_cluster
    return shared_cluster


def _net_risk_modifier(*entities: EntityRecord) -> float:
    mods = [e.risk_modifier for e in entities]
    pos = max([0.0, *mods])
    neg = min([0.0, *mods])
    return round(max(-25.0, min(35.0, pos + neg)), 2)


def _check_idempotent_match(existing: TransactionEvent, payload: TransactionIngestIn) -> None:
    same = (
        existing.source_account == payload.source_account
        and existing.target_account == payload.target_account
        and existing.device_id == payload.device_id
        and existing.ip_address == payload.ip_address
        and round(float(existing.amount), 2) == round(float(payload.amount), 2)
    )
    if not same:
        raise HTTPException(status_code=409, detail="Conflicting payload for existing external_tx_id")


def ingest_transaction(
    db: Session, payload: TransactionIngestIn, *, commit: bool = True
) -> tuple[TransactionEvent, FraudCase | None]:
    existing = db.query(TransactionEvent).filter_by(external_tx_id=payload.external_tx_id).first()
    if existing:
        _check_idempotent_match(existing, payload)
        existing_case = db.query(FraudCase).filter_by(transaction_id=existing.id).first()
        return existing, existing_case

    occurred = payload.occurred_at or datetime.now(timezone.utc)
    if occurred.tzinfo is None:
        occurred = occurred.replace(tzinfo=timezone.utc)

    dev_ent = _resolve_entity(db, entity_id=payload.device_id, entity_type="DEVICE", label=f"Device {payload.device_id}", cluster_hint=payload.device_id)
    ip_ent = _resolve_entity(db, entity_id=payload.ip_address, entity_type="IP", label=payload.ip_address, cluster_hint=dev_ent.cluster_id)
    src_ent = _resolve_entity(db, entity_id=payload.source_account, entity_type="ACCOUNT", label=payload.source_account, cluster_hint=dev_ent.cluster_id)
    dst_ent = _resolve_entity(db, entity_id=payload.target_account, entity_type="ACCOUNT", label=payload.target_account, cluster_hint=payload.target_account)
    _merge_cluster(db, src_ent, dev_ent, ip_ent)

    window_start = occurred - timedelta(hours=24)
    recent_count = (
        db.query(TransactionEvent)
        .filter(TransactionEvent.source_account == payload.source_account, TransactionEvent.occurred_at >= window_start)
        .count()
    )

    tx = TransactionEvent(
        external_tx_id=payload.external_tx_id, source_account=payload.source_account,
        target_account=payload.target_account, device_id=payload.device_id,
        ip_address=payload.ip_address, merchant_category=payload.merchant_category,
        amount=payload.amount, currency=payload.currency, occurred_at=occurred, is_demo=payload.is_demo,
    )
    db.add(tx)
    db.flush()

    graph_engine.upsert_transaction_graph(tx=tx, entities=[src_ent, dst_ent, dev_ent, ip_ent])
    signals = graph_engine.account_graph_signals(payload.source_account, payload.target_account, payload.device_id, payload.ip_address)
    modifier = _net_risk_modifier(src_ent, dev_ent, ip_ent)
    watchlisted = any(e.is_watchlisted for e in (src_ent, dev_ent, ip_ent))
    score, band, explanation = anomaly_scorer.score_transaction(
        amount=float(payload.amount), hour_utc=occurred.hour, graph_signals=signals,
        recent_tx_count=recent_count + 1, entity_risk_modifier=modifier, is_watchlisted=watchlisted,
    )
    tx.anomaly_score = score
    tx.risk_band = band
    tx.explanation = explanation

    created_case = None
    if score >= 55.0:
        priority = "CRITICAL" if score >= 75.0 else "HIGH"
        top_signal = explanation["factors"][0]["signal"] if explanation.get("factors") else "ANOMALY"
        created_case = FraudCase(
            transaction_id=tx.id,
            title=f"{priority}: {payload.source_account} → {payload.target_account} ({top_signal})",
            status="OPEN", priority=priority,
        )
        db.add(created_case)

    if commit:
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            graph_engine.rebuild_from_db(db)
            raise HTTPException(status_code=409, detail="Duplicate or invalid transaction conflict") from exc
        db.refresh(tx)
        if created_case:
            db.refresh(created_case)
        publish_transaction_event("fraud.transactions", {"external_tx_id": tx.external_tx_id, "score": score, "risk_band": band})
    return tx, created_case
