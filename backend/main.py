import io
import os
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import datetime
from typing import Optional

import pandas as pd
from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session, select

from analytics import build_reliability_bins, compute_brier, compute_ece, compute_metrics
from database import create_db_and_tables, get_session
from models import Prediction
from recalibration import apply_temperature, fit_temperature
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


# ── Model-evaluation endpoint ────────────────────────────────────────────────

@app.post("/evaluate")
async def evaluate_model(file: UploadFile = File(...)) -> dict:
    """
    Evaluate an external model's probability outputs from a CSV upload.

    Expected CSV columns:
        predicted_probability  — float in [0, 1]
        true_label             — integer 0 or 1

    Returns discrimination metrics (accuracy/precision/recall/F1 at 0.5 threshold),
    calibration metrics before and after temperature scaling, and the fitted temperature T.
    """
    # ── 1. Parse CSV ──────────────────────────────────────────────────────────
    raw = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(raw))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse CSV: {exc}")

    missing_cols = {"predicted_probability", "true_label"} - set(df.columns)
    if missing_cols:
        raise HTTPException(
            status_code=400,
            detail=f"Missing required columns: {sorted(missing_cols)}",
        )

    df = df[["predicted_probability", "true_label"]].dropna()
    if df.empty:
        raise HTTPException(status_code=400, detail="CSV contains no valid data rows")

    # Coerce types and validate ranges.
    try:
        df["predicted_probability"] = df["predicted_probability"].astype(float)
        df["true_label"] = df["true_label"].astype(int)
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=400, detail=f"Invalid column values: {exc}")

    if not df["predicted_probability"].between(0.0, 1.0).all():
        raise HTTPException(
            status_code=400, detail="predicted_probability must be in [0, 1]"
        )
    if not df["true_label"].isin([0, 1]).all():
        raise HTTPException(status_code=400, detail="true_label must be 0 or 1")

    ps: list[float] = df["predicted_probability"].tolist()
    os_: list[int] = df["true_label"].tolist()
    n = len(ps)

    # ── 2. Discrimination metrics at 0.5 threshold ────────────────────────────
    pred_labels = [1 if p >= 0.5 else 0 for p in ps]
    tp = sum(1 for pl, ol in zip(pred_labels, os_) if pl == 1 and ol == 1)
    tn = sum(1 for pl, ol in zip(pred_labels, os_) if pl == 0 and ol == 0)
    fp = sum(1 for pl, ol in zip(pred_labels, os_) if pl == 1 and ol == 0)
    fn = sum(1 for pl, ol in zip(pred_labels, os_) if pl == 0 and ol == 1)

    accuracy = (tp + tn) / n
    precision: Optional[float] = tp / (tp + fp) if (tp + fp) > 0 else None
    recall: Optional[float] = tp / (tp + fn) if (tp + fn) > 0 else None
    f1: Optional[float] = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and (precision + recall) > 0
        else None
    )

    # ── 3. Calibration BEFORE temperature scaling ─────────────────────────────
    bins_before = build_reliability_bins(ps, os_)
    cal_before = {
        "brier": compute_brier(ps, os_),
        "ece": compute_ece(bins_before, n),
        "reliability_bins": [asdict(b) for b in bins_before],
    }

    # ── 4. Fit temperature and apply scaling ──────────────────────────────────
    T = fit_temperature(ps, os_)
    ps_scaled = apply_temperature(ps, T)

    # ── 5. Calibration AFTER temperature scaling ──────────────────────────────
    bins_after = build_reliability_bins(ps_scaled, os_)
    cal_after = {
        "brier": compute_brier(ps_scaled, os_),
        "ece": compute_ece(bins_after, n),
        "reliability_bins": [asdict(b) for b in bins_after],
    }

    return {
        "discrimination": {
            "accuracy": accuracy,
            "precision": precision,
            "recall": recall,
            "f1": f1,
        },
        "calibration_before": cal_before,
        "calibration_after": cal_after,
        "temperature": T,
    }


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
