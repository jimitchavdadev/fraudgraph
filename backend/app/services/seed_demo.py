from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.core.security import hash_password
from app.models.fraud import AnalystUser, TransactionEvent
from app.schemas.fraud import TransactionIngestIn
from app.services.ingestion import ingest_transaction


def seed_demo_data(db: Session) -> None:
    demo_users = [
        ("lead@fraudgraph.demo", "Nadia Kowalski", "LEAD_ANALYST"),
        ("analyst@fraudgraph.demo", "Marcus Vance", "ANALYST"),
        ("reviewer@fraudgraph.demo", "Priya Nair", "VIEWER"),
    ]
    for email, name, role in demo_users:
        if not db.query(AnalystUser).filter_by(email=email).first():
            db.add(
                AnalystUser(
                    email=email,
                    full_name=name,
                    role=role,
                    password_hash=hash_password("DemoPass123!"),
                )
            )
    db.commit()

    if db.query(TransactionEvent).count() > 0:
        return

    now = datetime.now(timezone.utc)
    samples = [
        # Baseline legitimate transfers
        ("FG-1001", "ACCT-101", "MERC-GROCERY", "DEV-A1", "198.51.100.10", "RETAIL", 84.50, now - timedelta(hours=14)),
        ("FG-1002", "ACCT-102", "MERC-CLOUD", "DEV-B2", "198.51.100.11", "SAAS", 240.00, now - timedelta(hours=11)),
        ("FG-1003", "ACCT-103", "ACCT-104", "DEV-C3", "198.51.100.12", "P2P_TRANSFER", 320.00, now - timedelta(hours=9)),
        # Coordinated mule ring sharing device & IP + circular transfer loop
        ("FG-9001", "ACCT-MULE-1", "ACCT-MULE-2", "DEV-RING-99", "203.0.113.77", "WIRE", 4200.00, now - timedelta(hours=5)),
        ("FG-9002", "ACCT-MULE-2", "ACCT-MULE-3", "DEV-RING-99", "203.0.113.77", "WIRE", 6850.00, now - timedelta(hours=4)),
        ("FG-9003", "ACCT-MULE-3", "ACCT-MULE-1", "DEV-RING-99", "203.0.113.77", "WIRE", 6700.00, now - timedelta(hours=3)),
        ("FG-9004", "ACCT-MULE-4", "ACCT-CASHOUT", "DEV-RING-99", "203.0.113.77", "CRYPTO_ONRAMP", 9400.00, now - timedelta(hours=1)),
    ]
    for tx_id, src, dst, dev, ip, cat, amt, ts in samples:
        ingest_transaction(
            db,
            TransactionIngestIn(
                external_tx_id=tx_id,
                source_account=src,
                target_account=dst,
                device_id=dev,
                ip_address=ip,
                merchant_category=cat,
                amount=amt,
                occurred_at=ts,
                is_demo=True,
            ),
        )
