"""Conservation-law validators for FareWedgePlay spatial equilibrium simulations.

Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.
"""
from __future__ import annotations

import numpy as np


class ConservationError(ValueError):
    """Raised when a simulation step creates or destroys hours, demand, dollars, or fleet mass."""


def _as_finite_array(name: str, values: float | np.ndarray) -> np.ndarray:
    arr = np.asarray(values, dtype=np.float64)
    if not np.all(np.isfinite(arr)):
        raise ConservationError(f"{name} contains non-finite values")
    return arr


def _check_non_negative(name: str, arr: np.ndarray, tol: float) -> None:
    if np.any(arr < -tol):
        raise ConservationError(f"{name} has negative value {float(np.min(arr)):.3e} < -{tol:.3e}")


def validate_driver_time_conservation(
    in_trip_hours: float | np.ndarray,
    pickup_deadhead_hours: float | np.ndarray,
    cruising_repositioning_hours: float | np.ndarray,
    active_driver_hours: float | np.ndarray,
    *,
    tol: float = 1e-9,
) -> float:
    """Enforce in_trip + pickup_deadhead + cruising_repositioning == active_driver_hours."""
    in_trip = _as_finite_array("in_trip_hours", in_trip_hours)
    pickup = _as_finite_array("pickup_deadhead_hours", pickup_deadhead_hours)
    cruising = _as_finite_array("cruising_repositioning_hours", cruising_repositioning_hours)
    active = _as_finite_array("active_driver_hours", active_driver_hours)

    _check_non_negative("in_trip_hours", in_trip, tol)
    _check_non_negative("pickup_deadhead_hours", pickup, tol)
    _check_non_negative("cruising_repositioning_hours", cruising, tol)
    _check_non_negative("active_driver_hours", active, tol)

    diff = np.abs((in_trip + pickup + cruising) - active)
    scale = np.maximum(1.0, np.abs(active))
    scaled_err = float(np.max(diff / scale)) if diff.size else 0.0
    if np.any(diff > tol * scale):
        raise ConservationError(
            f"Driver-time conservation violated: max scaled residual {scaled_err:.3e} > {tol:.3e}"
        )
    return float(np.max(diff)) if diff.size else 0.0


def validate_rider_demand_conservation(
    served_trips: float | np.ndarray,
    unserved_abandoned_trips: float | np.ndarray,
    queued_trips: float | np.ndarray,
    total_arrivals: float | np.ndarray,
    *,
    tol: float = 1e-9,
) -> float:
    """Enforce served + unserved_abandoned + queued == total_arrivals."""
    served = _as_finite_array("served_trips", served_trips)
    abandoned = _as_finite_array("unserved_abandoned_trips", unserved_abandoned_trips)
    queued = _as_finite_array("queued_trips", queued_trips)
    arrivals = _as_finite_array("total_arrivals", total_arrivals)

    _check_non_negative("served_trips", served, tol)
    _check_non_negative("unserved_abandoned_trips", abandoned, tol)
    _check_non_negative("queued_trips", queued, tol)
    _check_non_negative("total_arrivals", arrivals, tol)

    diff = np.abs((served + abandoned + queued) - arrivals)
    scale = np.maximum(1.0, np.abs(arrivals))
    if np.any(diff > tol * scale):
        raise ConservationError(
            f"Rider-demand conservation violated: max residual {float(np.max(diff)):.3e}"
        )
    return float(np.max(diff)) if diff.size else 0.0


def validate_cashflow_conservation(
    rider_ex_tip_outlay: float | np.ndarray,
    driver_gross_pay: float | np.ndarray,
    platform_net_wedge: float | np.ndarray,
    statutory_pass_through: float | np.ndarray,
    *,
    tol: float = 1e-6,
) -> float:
    """Enforce rider_ex_tip_outlay == driver_gross_pay + platform_net_wedge + statutory_pass_through.

    platform_net_wedge may be negative (platform-subsidized trips). rider_ex_tip_outlay
    and statutory_pass_through must be non-negative.
    """
    outlay = _as_finite_array("rider_ex_tip_outlay", rider_ex_tip_outlay)
    driver = _as_finite_array("driver_gross_pay", driver_gross_pay)
    wedge = _as_finite_array("platform_net_wedge", platform_net_wedge)
    statutory = _as_finite_array("statutory_pass_through", statutory_pass_through)

    _check_non_negative("rider_ex_tip_outlay", outlay, tol)
    _check_non_negative("statutory_pass_through", statutory, tol)

    diff = np.abs(outlay - (driver + wedge + statutory))
    scale = np.maximum(1.0, np.abs(outlay))
    if np.any(diff > tol * scale):
        raise ConservationError(
            f"Cashflow conservation violated: max residual {float(np.max(diff)):.3e}"
        )
    return float(np.max(diff)) if diff.size else 0.0


def validate_fleet_mass_conservation(
    drivers_prev: np.ndarray,
    drivers_next: np.ndarray,
    *,
    entrants: float = 0.0,
    exits: float = 0.0,
    tol: float = 1e-9,
) -> float:
    """Enforce non-negative zone driver counts and sum(next) == sum(prev) + entrants - exits."""
    prev_a = _as_finite_array("drivers_prev", drivers_prev)
    next_a = _as_finite_array("drivers_next", drivers_next)
    ent = float(entrants)
    ext = float(exits)
    if ent < -tol or ext < -tol:
        raise ConservationError(f"Negative entrants/exits: entrants={ent}, exits={ext}")
    _check_non_negative("drivers_prev", prev_a, tol)
    _check_non_negative("drivers_next", next_a, tol)

    total_prev = float(np.sum(prev_a))
    total_next = float(np.sum(next_a))
    expected = total_prev + ent - ext
    diff = abs(total_next - expected)
    scale = max(1.0, abs(expected))
    if diff > tol * scale:
        raise ConservationError(
            f"Fleet-mass conservation violated: sum(next)={total_next:.6f} vs expected={expected:.6f} (diff={diff:.3e})"
        )
    return diff
