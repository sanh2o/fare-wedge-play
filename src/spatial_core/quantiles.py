"""YMMV within-cell heterogeneity quantile summaries (P10/P25/P50/P75/P90/IQR).

Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np


@dataclass(frozen=True)
class YMMVQuantileSummary:
    """Non-parametric heterogeneity summary preserving negative-wedge (subsidy) share."""

    n: int
    total_weight: float
    mean: float
    std: float
    p10: float
    p25: float
    p50: float
    p75: float
    p90: float
    iqr: float
    p90_p10_spread: float
    share_negative: float


def _weighted_quantiles(vals: np.ndarray, w: np.ndarray, qs: np.ndarray) -> np.ndarray:
    order = np.argsort(vals, kind="mergesort")
    sv = vals[order]
    sw = w[order]
    cum = np.cumsum(sw)
    total = cum[-1]
    # Midpoint CDF convention so symmetric weights match linear intuition.
    cdf = (cum - 0.5 * sw) / total
    return np.interp(qs, cdf, sv)


def summarize_distribution(
    values: np.ndarray | list[float],
    weights: np.ndarray | list[float] | None = None,
) -> YMMVQuantileSummary:
    """Compute exact unweighted or weighted P10/P25/P50/P75/P90/IQR and share_negative."""
    arr = np.asarray(values, dtype=np.float64).ravel()
    if weights is None:
        w = np.ones_like(arr)
    else:
        w = np.asarray(weights, dtype=np.float64).ravel()
        if w.shape != arr.shape:
            raise ValueError(f"weights shape {w.shape} != values shape {arr.shape}")

    valid = np.isfinite(arr) & np.isfinite(w) & (w > 0.0)
    arr = arr[valid]
    w = w[valid]

    if arr.size == 0:
        nan = math.nan
        return YMMVQuantileSummary(
            n=0,
            total_weight=0.0,
            mean=nan,
            std=nan,
            p10=nan,
            p25=nan,
            p50=nan,
            p75=nan,
            p90=nan,
            iqr=nan,
            p90_p10_spread=nan,
            share_negative=nan,
        )

    total_w = float(np.sum(w))
    mean = float(np.sum(w * arr) / total_w)
    var = float(np.sum(w * (arr - mean) ** 2) / total_w)
    std = math.sqrt(max(0.0, var))
    share_neg = float(np.sum(w[arr < 0.0]) / total_w)

    probs = np.array([0.10, 0.25, 0.50, 0.75, 0.90], dtype=np.float64)
    if weights is None:
        p10, p25, p50, p75, p90 = [float(x) for x in np.quantile(arr, probs)]
    else:
        p10, p25, p50, p75, p90 = [float(x) for x in _weighted_quantiles(arr, w, probs)]

    return YMMVQuantileSummary(
        n=int(arr.size),
        total_weight=total_w,
        mean=mean,
        std=std,
        p10=p10,
        p25=p25,
        p50=p50,
        p75=p75,
        p90=p90,
        iqr=p75 - p25,
        p90_p10_spread=p90 - p10,
        share_negative=share_neg,
    )
