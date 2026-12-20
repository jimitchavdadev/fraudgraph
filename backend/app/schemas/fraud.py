from datetime import datetime
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str
    password: str


class TransactionIngestIn(BaseModel):
    external_tx_id: str = Field(min_length=2, max_length=80)
    source_account: str = Field(min_length=2, max_length=80)
    target_account: str = Field(min_length=2, max_length=80)
    device_id: str = Field(min_length=2, max_length=80)
    ip_address: str = Field(min_length=3, max_length=64)
    merchant_category: str = "P2P_TRANSFER"
    amount: float = Field(gt=0)
    currency: str = "USD"
    occurred_at: datetime | None = None
    is_demo: bool = False


class BatchIngestIn(BaseModel):
    transactions: list[TransactionIngestIn] = Field(min_length=1, max_length=500)


class ExplainableFactor(BaseModel):
    signal: str
    contribution: float
    detail: str


class TransactionOut(BaseModel):
    id: str
    external_tx_id: str
    source_account: str
    target_account: str
    device_id: str
    ip_address: str
    merchant_category: str
    amount: float
    currency: str
    occurred_at: datetime
    anomaly_score: float
    risk_band: str
    explanation: dict
    is_demo: bool


class CaseUpdateIn(BaseModel):
    status: str = Field(pattern="^(OPEN|INVESTIGATING|CONFIRMED_FRAUD|FALSE_POSITIVE)$")
    assigned_to: str | None = None
    resolution_note: str = ""


class FeedbackIn(BaseModel):
    label: str = Field(pattern="^(CONFIRMED_FRAUD|FALSE_POSITIVE|SUSPICIOUS_KEEP_WATCH)$")
    confidence: float = Field(default=1.0, ge=0.1, le=1.0)
    notes: str = ""


class GraphNodeOut(BaseModel):
    id: str
    type: str
    label: str
    cluster_id: str
    risk_modifier: float


class GraphEdgeOut(BaseModel):
    source: str
    target: str
    relation: str
    weight: float
    label: str = ""


class SubgraphOut(BaseModel):
    center_id: str
    nodes: list[GraphNodeOut]
    edges: list[GraphEdgeOut]
    metrics: dict
