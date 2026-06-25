from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, field_validator


# ── Prediction schemas ────────────────────────────────────────────────────────

class PredictionCreate(BaseModel):
    statement: str
    category: str
    confidence: float
    deadline: date

    @field_validator("confidence")
    @classmethod
    def confidence_in_range(cls, v: float) -> float:
        if not (0.01 <= v <= 0.99):
            raise ValueError("confidence must be between 0.01 and 0.99 inclusive")
        return v


class PredictionRead(BaseModel):
    id: int
    statement: str
    category: str
    confidence: float
    created_at: datetime
    deadline: date
    status: str
    outcome: Optional[bool]
    resolved_at: Optional[datetime]

    model_config = {"from_attributes": True}


class PredictionResolve(BaseModel):
    outcome: bool


# ── Analytics schemas ─────────────────────────────────────────────────────────

class Counts(BaseModel):
    total: int
    pending: int
    resolved: int


class BinEntry(BaseModel):
    bin_label: str
    count: int
    avg_confidence: float
    accuracy: float


class AnalyticsResponse(BaseModel):
    counts: Counts
    brier_score: Optional[float]
    baseline_brier: float
    brier_skill_score: Optional[float]
    overconfidence: Optional[float]
    reliability: list[BinEntry]
    ece: Optional[float]
    overall_accuracy: Optional[float]
