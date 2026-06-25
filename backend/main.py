import os
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session, select

from analytics import compute_metrics
from database import create_db_and_tables, get_session
from models import Prediction
from schemas import AnalyticsResponse, PredictionCreate, PredictionRead, PredictionResolve


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


app = FastAPI(title="Calibration Journal API", version="1.0.0", lifespan=lifespan)

_origins = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
]
_frontend_url = os.getenv("FRONTEND_URL")
if _frontend_url:
    _origins.append(_frontend_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/predictions", response_model=PredictionRead, status_code=201)
def create_prediction(
    data: PredictionCreate,
    session: Session = Depends(get_session),
) -> Prediction:
    prediction = Prediction(**data.model_dump())
    session.add(prediction)
    session.commit()
    session.refresh(prediction)
    return prediction


@app.get("/predictions", response_model=list[PredictionRead])
def list_predictions(
    status: Optional[str] = Query(default=None, description="Filter by status: pending or resolved"),
    category: Optional[str] = Query(default=None, description="Filter by category name"),
    session: Session = Depends(get_session),
) -> list[Prediction]:
    query = select(Prediction)
    if status is not None:
        query = query.where(Prediction.status == status)
    if category is not None:
        query = query.where(Prediction.category == category)
    return list(session.exec(query).all())


@app.get("/predictions/{prediction_id}", response_model=PredictionRead)
def get_prediction(
    prediction_id: int,
    session: Session = Depends(get_session),
) -> Prediction:
    prediction = session.get(Prediction, prediction_id)
    if prediction is None:
        raise HTTPException(status_code=404, detail="Prediction not found")
    return prediction


@app.patch("/predictions/{prediction_id}/resolve", response_model=PredictionRead)
def resolve_prediction(
    prediction_id: int,
    data: PredictionResolve,
    session: Session = Depends(get_session),
) -> Prediction:
    prediction = session.get(Prediction, prediction_id)
    if prediction is None:
        raise HTTPException(status_code=404, detail="Prediction not found")
    if prediction.status == "resolved":
        raise HTTPException(status_code=400, detail="Prediction is already resolved")
    prediction.status = "resolved"
    prediction.outcome = data.outcome
    prediction.resolved_at = datetime.utcnow()
    session.add(prediction)
    session.commit()
    session.refresh(prediction)
    return prediction


@app.delete("/predictions/{prediction_id}", status_code=204)
def delete_prediction(
    prediction_id: int,
    session: Session = Depends(get_session),
) -> None:
    prediction = session.get(Prediction, prediction_id)
    if prediction is None:
        raise HTTPException(status_code=404, detail="Prediction not found")
    session.delete(prediction)
    session.commit()


# ── Analytics endpoints ───────────────────────────────────────────────────────

@app.get("/analytics", response_model=AnalyticsResponse)
def get_analytics(session: Session = Depends(get_session)) -> dict:
    predictions = list(session.exec(select(Prediction)).all())
    return compute_metrics(predictions)


@app.get("/analytics/by-category", response_model=dict[str, AnalyticsResponse])
def get_analytics_by_category(session: Session = Depends(get_session)) -> dict:
    predictions = list(session.exec(select(Prediction)).all())
    by_category: dict[str, list] = {}
    for p in predictions:
        by_category.setdefault(p.category, []).append(p)
    return {cat: compute_metrics(preds) for cat, preds in sorted(by_category.items())}
