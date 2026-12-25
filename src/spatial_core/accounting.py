"""Strict 3-way fare, statutory pass-through, and platform-wedge accounting.

Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np

from .conservation import ConservationError


@dataclass(frozen=True)
class TripFareComponents:
    """Raw NYC TLC HVFHV dollar components for a single trip (USD)."""

    base_passenger_fare: float
    driver_pay: float
    sales_tax: float = 0.0
    bcf: float = 0.0
    congestion_surcharge: float = 0.0
    cbd_congestion_fee: float = 0.0
    airport_fee: float = 0.0
    tolls: float = 0.0
    tips: float = 0.0


@dataclass(frozen=True)
class FareDecomposition:
    """Exact 3-way decomposition separating statutory fees from platform take-rate.

    Identity (ex-tip):
        rider_ex_tip_total == driver_gross_pay + platform_net_wedge + statutory_pass_through
    Tips are reported separately as a diagnostic and never enter platform_net_wedge
    or statutory_pass_through.
    """

    statutory_pass_through: float
    driver_gross_pay: float
    platform_net_wedge: float
    driver_tips: float
    driver_total_with_tips: float
    rider_ex_tip_total: float
    rider_total_with_tips: float
    is_platform_subsidized: bool
    platform_take_rate: float
    driver_share_ex_tip: float
    platform_share_ex_tip: float
    statutory_share_ex_tip: float


def _validate_finite_scalar(name: str, value: float) -> float:
    val = float(value)
    if not math.isfinite(val):
        raise ValueError(f"{name} must be finite, got {value!r}")
    return val


def decompose_trip_fare(trip: TripFareComponents, *, tol: float = 1e-9) -> FareDecomposition:
    """Decompose a single trip into statutory pass-through, driver pay, and platform wedge."""
    base_fare = _validate_finite_scalar("base_passenger_fare", trip.base_passenger_fare)
    driver_pay = _validate_finite_scalar("driver_pay", trip.driver_pay)
    sales_tax = _validate_finite_scalar("sales_tax", trip.sales_tax)
    bcf = _validate_finite_scalar("bcf", trip.bcf)
    congestion_surcharge = _validate_finite_scalar("congestion_surcharge", trip.congestion_surcharge)
    cbd_congestion_fee = _validate_finite_scalar("cbd_congestion_fee", trip.cbd_congestion_fee)
    airport_fee = _validate_finite_scalar("airport_fee", trip.airport_fee)
    tolls = _validate_finite_scalar("tolls", trip.tolls)
    tips = _validate_finite_scalar("tips", trip.tips)

    statutory = sales_tax + bcf + congestion_surcharge + cbd_congestion_fee + airport_fee + tolls
    driver_gross = driver_pay
    wedge = base_fare - driver_pay
    rider_ex_tip = base_fare + statutory
    driver_with_tips = driver_gross + tips
    rider_with_tips = rider_ex_tip + tips

    residual = abs(rider_ex_tip - (driver_gross + wedge + statutory))
    scale = max(1.0, abs(rider_ex_tip), abs(driver_gross), abs(wedge), abs(statutory))
    if residual > tol * scale:
        raise ConservationError(
            f"3-way fare decomposition residual {residual:.3e} exceeds tolerance {tol * scale:.3e}"
        )

    take_rate = (wedge / base_fare) if base_fare >= 1e-12 else math.nan
    if rider_ex_tip >= 1e-12:
        d_share = driver_gross / rider_ex_tip
        p_share = wedge / rider_ex_tip
        s_share = statutory / rider_ex_tip
    else:
        d_share = math.nan
        p_share = math.nan
        s_share = math.nan

    return FareDecomposition(
        statutory_pass_through=statutory,
        driver_gross_pay=driver_gross,
        platform_net_wedge=wedge,
        driver_tips=tips,
        driver_total_with_tips=driver_with_tips,
        rider_ex_tip_total=rider_ex_tip,
        rider_total_with_tips=rider_with_tips,
        is_platform_subsidized=wedge < 0.0,
        platform_take_rate=take_rate,
        driver_share_ex_tip=d_share,
        platform_share_ex_tip=p_share,
        statutory_share_ex_tip=s_share,
    )


def decompose_trip_arrays(
    *,
    base_passenger_fare: np.ndarray,
    driver_pay: np.ndarray,
    sales_tax: np.ndarray,
    bcf: np.ndarray,
    congestion_surcharge: np.ndarray,
    cbd_congestion_fee: np.ndarray,
    airport_fee: np.ndarray,
    tolls: np.ndarray,
    tips: np.ndarray | None = None,
    tol: float = 1e-9,
) -> dict[str, np.ndarray]:
    """Vectorized float64 3-way decomposition enforcing exact elementwise conservation."""
    bf = np.asarray(base_passenger_fare, dtype=np.float64)
    dp = np.asarray(driver_pay, dtype=np.float64)
    st = np.asarray(sales_tax, dtype=np.float64)
    bcf_a = np.asarray(bcf, dtype=np.float64)
    cs = np.asarray(congestion_surcharge, dtype=np.float64)
    cbd = np.asarray(cbd_congestion_fee, dtype=np.float64)
    af = np.asarray(airport_fee, dtype=np.float64)
    tl = np.asarray(tolls, dtype=np.float64)
    tp = np.zeros_like(bf) if tips is None else np.asarray(tips, dtype=np.float64)

    for name, arr in (
        ("base_passenger_fare", bf),
        ("driver_pay", dp),
        ("sales_tax", st),
        ("bcf", bcf_a),
        ("congestion_surcharge", cs),
        ("cbd_congestion_fee", cbd),
        ("airport_fee", af),
        ("tolls", tl),
        ("tips", tp),
    ):
        if arr.shape != bf.shape:
            raise ValueError(f"Shape mismatch for {name}: {arr.shape} != {bf.shape}")
        if not np.all(np.isfinite(arr)):
            raise ValueError(f"Non-finite values in {name}")

    statutory = st + bcf_a + cs + cbd + af + tl
    wedge = bf - dp
    rider_ex_tip = bf + statutory
    driver_with_tips = dp + tp
    rider_with_tips = rider_ex_tip + tp

    residual = np.abs(rider_ex_tip - (dp + wedge + statutory))
    scale = np.maximum.reduce([np.ones_like(bf), np.abs(rider_ex_tip), np.abs(dp), np.abs(wedge), np.abs(statutory)])
    if np.any(residual > tol * scale):
        worst = float(np.max(residual / scale))
        raise ConservationError(f"Vectorized 3-way decomposition max scaled residual {worst:.3e} > {tol:.3e}")

    take_rate = np.full_like(bf, np.nan)
    pos_bf = bf >= 1e-12
    take_rate[pos_bf] = wedge[pos_bf] / bf[pos_bf]

    d_share = np.full_like(bf, np.nan)
    p_share = np.full_like(bf, np.nan)
    s_share = np.full_like(bf, np.nan)
    pos_tot = rider_ex_tip >= 1e-12
    d_share[pos_tot] = dp[pos_tot] / rider_ex_tip[pos_tot]
    p_share[pos_tot] = wedge[pos_tot] / rider_ex_tip[pos_tot]
    s_share[pos_tot] = statutory[pos_tot] / rider_ex_tip[pos_tot]

    return {
        "statutory_pass_through": statutory,
        "driver_gross_pay": dp,
        "platform_net_wedge": wedge,
        "driver_tips": tp,
        "driver_total_with_tips": driver_with_tips,
        "rider_ex_tip_total": rider_ex_tip,
        "rider_total_with_tips": rider_with_tips,
        "is_platform_subsidized": wedge < 0.0,
        "platform_take_rate": take_rate,
        "driver_share_ex_tip": d_share,
        "platform_share_ex_tip": p_share,
        "statutory_share_ex_tip": s_share,
    }
