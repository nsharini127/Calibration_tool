from datetime import date, datetime
from typing import Optional

from sqlmodel import Field, SQLModel


class Prediction(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    statement: str
    category: str
    confidence: float
    created_at: datetime = Field(default_factory=datetime.utcnow)
    deadline: date
    status: str = Field(default="pending")
    outcome: Optional[bool] = Field(default=None)
    resolved_at: Optional[datetime] = Field(default=None)
