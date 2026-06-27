"""
Temperature scaling for post-hoc probability calibration.

A single scalar T rescales every predicted probability through the mapping:

    z   = logit(p) = ln(p / (1 - p))   — convert probability to log-odds
    p_T = sigmoid(z / T)                — re-scale log-odds, then back to prob

Intuition:
    T > 1  →  softer (more uncertain) predictions  →  fixes overconfidence
    T < 1  →  sharper predictions                  →  fixes underconfidence
    T = 1  →  identity (no change)

T is fit by minimising binary log-loss over the calibration set.
"""
from __future__ import annotations

import math

from scipy.optimize import minimize_scalar

# Probabilities are clipped to this range before taking logits so that
# log(0) is never evaluated.
_CLIP_EPS = 1e-6


def _logit(p: float) -> float:
    p = max(_CLIP_EPS, min(1.0 - _CLIP_EPS, p))
    return math.log(p / (1.0 - p))


def _sigmoid(z: float) -> float:
    # Stable form: avoid exp(+∞) for very negative z.
    return 1.0 / (1.0 + math.exp(-z))


def _log_loss(ps: list[float], os: list[int], T: float) -> float:
    """Mean binary log-loss after applying temperature T."""
    total = 0.0
    for p, o in zip(ps, os):
        q = _sigmoid(_logit(p) / T)
        # Clip again so log is always finite.
        q = max(_CLIP_EPS, min(1.0 - _CLIP_EPS, q))
        total += -(o * math.log(q) + (1 - o) * math.log(1.0 - q))
    return total / len(ps)


def fit_temperature(ps: list[float], os: list[int]) -> float:
    """
    Find T in [0.05, 20] that minimises log-loss (Brent's method via scipy).
    Returns 1.0 (no-op) when the input has fewer than 2 samples.
    """
    if len(ps) < 2:
        return 1.0
    result = minimize_scalar(
        lambda T: _log_loss(ps, os, T),
        bounds=(0.05, 20.0),
        method="bounded",
    )
    return float(result.x)


def apply_temperature(ps: list[float], T: float) -> list[float]:
    """Return new probabilities with logits divided by T."""
    return [_sigmoid(_logit(p) / T) for p in ps]
