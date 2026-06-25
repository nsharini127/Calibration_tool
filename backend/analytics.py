"""
Pure metric computation functions for calibration analysis.

All inner functions (compute_brier, build_reliability_bins, compute_ece) accept
plain Python lists so they can be unit-tested without a database or ORM.
compute_metrics is the single orchestrator that accepts ORM objects.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Optional


@dataclass
class BinEntry:
    bin_label: str
    count: int
    avg_confidence: float
    accuracy: float


def compute_brier(ps: list[float], os: list[int]) -> Optional[float]:
    """
    Brier score = mean((p - o)^2) over resolved predictions.
    Lower is better. The no-skill baseline for a 50/50 guesser is 0.25.
    Returns None when the list is empty.
    """
    n = len(ps)
    if n == 0:
        return None
    return sum((p - o) ** 2 for p, o in zip(ps, os)) / n


def build_reliability_bins(ps: list[float], os: list[int]) -> list[BinEntry]:
    """
    Partition predictions into 10 equal-width confidence bins ([0,0.1), [0.1,0.2), …, [0.9,1.0]).
    For each non-empty bin, return avg_confidence (mean p) and accuracy (fraction with o=1).

    A perfectly calibrated forecaster has avg_confidence == accuracy in every bin —
    the reliability diagram sits on the diagonal.
    """
    # pre-allocate 10 buckets: idx -> (list of p, list of o)
    buckets: dict[int, tuple[list[float], list[int]]] = {i: ([], []) for i in range(10)}

    for p, o in zip(ps, os):
        # p == 1.0 would give idx=10; clamp to 9 so it falls in the last bin
        idx = min(int(p * 10), 9)
        buckets[idx][0].append(p)
        buckets[idx][1].append(o)

    entries: list[BinEntry] = []
    for i in range(10):
        bin_ps, bin_os = buckets[i]
        if not bin_ps:
            continue  # skip empty bins — no contribution to ECE
        lo, hi = i / 10, (i + 1) / 10
        entries.append(BinEntry(
            bin_label=f"{lo:.1f}-{hi:.1f}",
            count=len(bin_ps),
            avg_confidence=sum(bin_ps) / len(bin_ps),
            accuracy=sum(bin_os) / len(bin_os),
        ))
    return entries


def compute_ece(bins: list[BinEntry], n: int) -> Optional[float]:
    """
    Expected Calibration Error = sum_b (|bin|/N) * |accuracy_b - avg_confidence_b|.
    Sample-weighted so larger bins pull the ECE more. Returns None when n == 0.
    """
    if n == 0:
        return None
    return sum((b.count / n) * abs(b.accuracy - b.avg_confidence) for b in bins)


def compute_metrics(predictions: list) -> dict:
    """
    Compute the full analytics payload for an arbitrary slice of Prediction ORM objects
    (all predictions, or predictions for a single category, etc.).

    Counts cover all statuses; every other metric uses only resolved predictions
    where outcome is not null.
    """
    total = len(predictions)
    pending_count = sum(1 for p in predictions if p.status == "pending")
    resolved = [p for p in predictions if p.status == "resolved" and p.outcome is not None]
    n = len(resolved)

    # extract plain lists so the metric functions stay ORM-agnostic
    ps: list[float] = [p.confidence for p in resolved]
    os: list[int] = [int(p.outcome) for p in resolved]

    brier = compute_brier(ps, os)
    baseline = 0.25
    # skill score > 0 means better than random; < 0 means worse
    brier_skill = (1 - brier / baseline) if brier is not None else None

    # positive overconfidence → mean confidence exceeds mean accuracy (overconfident)
    overconfidence = (sum(ps) / n - sum(os) / n) if n > 0 else None
    overall_accuracy = (sum(os) / n) if n > 0 else None

    bins = build_reliability_bins(ps, os)
    ece = compute_ece(bins, n)

    return {
        "counts": {"total": total, "pending": pending_count, "resolved": n},
        "brier_score": brier,
        "baseline_brier": baseline,
        "brier_skill_score": brier_skill,
        "overconfidence": overconfidence,
        "reliability": [asdict(b) for b in bins],
        "ece": ece,
        "overall_accuracy": overall_accuracy,
    }
