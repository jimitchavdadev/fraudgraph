from datetime import datetime, timezone
import uuid
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AnalystUser(Base):
    __tablename__ = "analyst_users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(32), default="ANALYST")
    password_hash: Mapped[str] = mapped_column(String(160))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class EntityRecord(Base):
    __tablename__ = "entities"
    id: Mapped[str] = mapped_column(String(120), primary_key=True)
    entity_type: Mapped[str] = mapped_column(String(24), index=True)
    label: Mapped[str] = mapped_column(String(160))
    cluster_id: Mapped[str] = mapped_column(String(80), index=True)
    risk_modifier: Mapped[float] = mapped_column(Float, default=0.0)
    is_watchlisted: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class TransactionEvent(Base):
    __tablename__ = "transactions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    external_tx_id: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    source_account: Mapped[str] = mapped_column(ForeignKey("entities.id"), index=True)
    target_account: Mapped[str] = mapped_column(ForeignKey("entities.id"), index=True)
    device_id: Mapped[str] = mapped_column(ForeignKey("entities.id"), index=True)
    ip_address: Mapped[str] = mapped_column(ForeignKey("entities.id"), index=True)
    merchant_category: Mapped[str] = mapped_column(String(64), default="P2P_TRANSFER")
    amount: Mapped[float] = mapped_column(Numeric(14, 2))
    currency: Mapped[str] = mapped_column(String(8), default="USD")
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    anomaly_score: Mapped[float] = mapped_column(Float, default=0.0, index=True)
    risk_band: Mapped[str] = mapped_column(String(16), default="LOW")
    explanation: Mapped[dict] = mapped_column(JSON, default=dict)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)

    __table_args__ = (
        Index("ix_tx_accounts_time", "source_account", "target_account", "occurred_at"),
        CheckConstraint("amount > 0", name="ck_tx_amount_positive"),
        CheckConstraint("anomaly_score >= 0 AND anomaly_score <= 100", name="ck_tx_score_range"),
    )


class FraudCase(Base):
    __tablename__ = "fraud_cases"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    transaction_id: Mapped[str] = mapped_column(ForeignKey("transactions.id"), unique=True)
    title: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(24), default="OPEN", index=True)
    priority: Mapped[str] = mapped_column(String(16), default="HIGH")
    assigned_to: Mapped[str | None] = mapped_column(String(160), nullable=True)
    analyst_verdict: Mapped[str | None] = mapped_column(String(32), nullable=True)
    resolution_note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    transaction: Mapped[TransactionEvent] = relationship()

    __table_args__ = (
        CheckConstraint(
            "status IN ('OPEN', 'INVESTIGATING', 'CONFIRMED_FRAUD', 'FALSE_POSITIVE')",
            name="ck_case_status_valid",
        ),
    )


class AnalystFeedback(Base):
    __tablename__ = "analyst_feedback"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    case_id: Mapped[str] = mapped_column(ForeignKey("fraud_cases.id"), index=True)
    analyst_email: Mapped[str] = mapped_column(String(160))
    label: Mapped[str] = mapped_column(String(32))
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (UniqueConstraint("case_id", "analyst_email", name="uq_feedback_case_analyst"),)
