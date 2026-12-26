from datetime import datetime
import ipaddress
import math
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

CaseStatus = Literal["OPEN", "INVESTIGATING", "CONFIRMED_FRAUD", "FALSE_POSITIVE"]
FeedbackLabel = Literal["CONFIRMED_FRAUD", "FALSE_POSITIVE", "SUSPICIOUS_KEEP_WATCH"]


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=160)
    password: str = Field(min_length=1, max_length=128)


class TransactionIngestIn(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    external_tx_id: str = Field(min_length=2, max_length=80)
    source_account: str = Field(min_length=2, max_length=80)
    target_account: str = Field(min_length=2, max_length=80)
    device_id: str = Field(min_length=2, max_length=80)
    ip_address: str = Field(min_length=3, max_length=64)
    merchant_category: str = Field(default="P2P_TRANSFER", min_length=2, max_length=64)
    amount: float = Field(gt=0, le=1_000_000_000)
    currency: str = Field(default="USD", min_length=3, max_length=8)
    occurred_at: datetime | None = None
    is_demo: bool = False

    @field_validator("external_tx_id", "source_account", "target_account", "device_id", "merchant_category")
    @classmethod
    def _strip_non_blank(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Identifier cannot be blank or shorter than 2 characters")
        return cleaned

    @field_validator("ip_address")
    @classmethod
    def _valid_ip(cls, v: str) -> str:
        cleaned = v.strip()
        ipaddress.ip_address(cleaned)
        return cleaned

    @field_validator("currency")
    @classmethod
    def _valid_currency(cls, v: str) -> str:
        cleaned = v.strip().upper()
        if not cleaned.isalpha() or len(cleaned) < 3:
            raise ValueError("Currency must be a valid alphabetic code")
        return cleaned

    @field_validator("amount")
    @classmethod
    def _finite_amount(cls, v: float) -> float:
        if not math.isfinite(v) or v <= 0:
            raise ValueError("Amount must be a finite positive number")
        return v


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
    status: CaseStatus
    assigned_to: str | None = Field(default=None, max_length=160)
    resolution_note: str = Field(default="", max_length=2000)


class FeedbackIn(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    label: FeedbackLabel
    confidence: float = Field(default=1.0, ge=0.1, le=1.0)
    notes: str = Field(default="", max_length=2000)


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
