"""Three independent equilibrium solvers for the 263-zone spatial ride-hail game (<= 8 CPU threads).

Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import json
from pathlib import Path

import numpy as np

from spatial_engine import (
    DEFAULT_MECHANISMS,
    MechanismSpec,
    SpatialMarketState,
    SpatialStepOutcome,
    load_calibrated_nyc_market,
    step_spatial_market_numba,
)

MAX_SOLVER_THREADS = 8


@dataclass(frozen=True)
class SolverResult:
    """Fixed-point solution diagnostics and conservation-verified equilibrium outcome."""

    solver_name: str
    mechanism: str
    converged: bool
    iterations: int
    final_fleet_rel_l1: float
    final_cont_rel_l1: float
    outcome: SpatialStepOutcome


def _rel_l1(a: np.ndarray, b: np.ndarray) -> float:
    denom = float(np.sum(np.abs(b)))
    if denom <= 1e-12:
        return float(np.sum(np.abs(a - b)))
    return float(np.sum(np.abs(a - b)) / denom)


def load_g2_calibrated_state(
    derived_dir: Path,
    *,
    slice_key: str = "E4_HV0003_peak1",
) -> tuple[SpatialMarketState, dict]:
    """Load the Gate G2 calibrated 263-zone NYC market state without modifying parameters."""
    calib_all = json.loads((derived_dir / "g2_baseline_calibration.json").read_text(encoding="utf-8"))
    sl = calib_all["slices"][slice_key]
    params = sl["calibrated_params"]

    base = load_calibrated_nyc_market(
        derived_dir,
        era=sl["era"],
        operator=sl["operator"],
        peak_flag=int(sl["peak_flag"]),
        target_utilization=float(params["target_utilization"]),
    )
    d_scale = np.asarray(params["latent_demand_scale_by_zone"], dtype=np.float64)
    f_scale = np.asarray(params["fleet_scale_by_zone"], dtype=np.float64)

    state = replace(
        base,
        demand_od=base.demand_od * d_scale[:, None],
        fleet_by_zone=base.fleet_by_zone * f_scale,
        greedy_pickup_coeff=float(params["greedy_pickup_coeff"]),
    )
    return state, sl


def build_preregistered_mechanisms(calib_slice: dict) -> dict[str, MechanismSpec]:
    """Construct M1-M6 exactly as frozen in docs/PREREG_V1.md."""
    p = calib_slice["calibrated_params"]
    comm = float(p["commission_rate"])
    sigma = float(p["take_rate_dispersion_sigma"])

    return {
        "M1_ratecard_2019": replace(
            DEFAULT_MECHANISMS["M1_ratecard_2019"],
            fare_markup=1.00,
            commission_rate=comm,
            take_rate_dispersion_sigma=0.0,
            take_rate_cap=1.0,
            continuation_transfer_weight=0.0,
            batch_window_sec=0.0,
            flat_daily_saas_usd=0.0,
            cherry_pick_sensitivity=0.04,
        ),
        "M2_upfront_wedge_current": replace(
            DEFAULT_MECHANISMS["M2_upfront_wedge_current"],
            fare_markup=1.00,
            commission_rate=comm,
            take_rate_dispersion_sigma=sigma,
            take_rate_cap=1.0,
            continuation_transfer_weight=0.0,
            batch_window_sec=0.0,
            flat_daily_saas_usd=0.0,
            cherry_pick_sensitivity=0.18,
        ),
        "M3_capped_transparent_split": DEFAULT_MECHANISMS["M3_capped_transparent_split"],
        "M4_deadhead_continuation_bonus": replace(
            DEFAULT_MECHANISMS["M4_deadhead_continuation_bonus"],
            fare_markup=1.00,
            commission_rate=comm,
            take_rate_dispersion_sigma=0.03,
            take_rate_cap=0.32,
            continuation_transfer_weight=0.50,
            batch_window_sec=0.0,
            flat_daily_saas_usd=0.0,
            cherry_pick_sensitivity=0.18,
        ),
        "M5_spatial_batch_60s": replace(
            DEFAULT_MECHANISMS["M5_spatial_batch_60s"],
            fare_markup=1.00,
            commission_rate=comm,
            take_rate_dispersion_sigma=0.03,
            take_rate_cap=0.32,
            continuation_transfer_weight=0.0,
            batch_window_sec=60.0,
            flat_daily_saas_usd=0.0,
            cherry_pick_sensitivity=0.18,
        ),
        "M6_open_utility_flat_fee": DEFAULT_MECHANISMS["M6_open_utility_flat_fee"],
    }


def solve_damped_ibr(
    state: SpatialMarketState,
    mech: MechanismSpec,
    *,
    alpha: float = 0.35,
    tol: float = 1e-4,
    max_iter: int = 400,
    threads: int = MAX_SOLVER_THREADS,
) -> SolverResult:
    """Solver 1: Damped Iterated Best Response initialized from calibrated baseline."""
    capped = max(1, min(int(threads), MAX_SOLVER_THREADS))
    fleet = state.fleet_by_zone.copy()
    cont = state.continuation_value.copy()
    f_total = float(np.sum(fleet))

    last_out: SpatialStepOutcome | None = None
    f_res = float("inf")
    c_res = float("inf")
    converged = False
    iters = 0

    for t in range(1, max_iter + 1):
        iters = t
        cur_state = replace(state, fleet_by_zone=fleet, continuation_value=cont)
        out = step_spatial_market_numba(cur_state, mech, threads=capped)
        f_res = _rel_l1(out.fleet_next_i, fleet)
        c_res = _rel_l1(out.continuation_next_i, cont)
        last_out = out
        if f_res < tol and c_res < tol:
            converged = True
            break
        fleet = (1.0 - alpha) * fleet + alpha * out.fleet_next_i
        fleet = fleet * (f_total / float(np.sum(fleet)))
        cont = (1.0 - alpha) * cont + alpha * out.continuation_next_i

    assert last_out is not None
    return SolverResult("damped_ibr", mech.name, converged, iters, f_res, c_res, last_out)


def solve_smoothed_fictitious_play(
    state: SpatialMarketState,
    mech: MechanismSpec,
    *,
    power: float = 0.72,
    tol: float = 1e-4,
    max_iter: int = 600,
    threads: int = MAX_SOLVER_THREADS,
) -> SolverResult:
    """Solver 2: Smoothed Fictitious Play / QRE from UNIFORM fleet & flat continuation init."""
    capped = max(1, min(int(threads), MAX_SOLVER_THREADS))
    n = state.zone_area_sq_mi.shape[0]
    f_total = float(np.sum(state.fleet_by_zone))
    fleet = np.full(n, f_total / float(n), dtype=np.float64)
    cont = np.full(n, float(np.median(state.continuation_value)), dtype=np.float64)

    last_out: SpatialStepOutcome | None = None
    f_res = float("inf")
    c_res = float("inf")
    converged = False
    iters = 0

    for t in range(1, max_iter + 1):
        iters = t
        cur_state = replace(state, fleet_by_zone=fleet, continuation_value=cont)
        out = step_spatial_market_numba(cur_state, mech, threads=capped)
        f_res = _rel_l1(out.fleet_next_i, fleet)
        c_res = _rel_l1(out.continuation_next_i, cont)
        last_out = out
        if f_res < tol and c_res < tol:
            converged = True
            break
        w = min(0.50, max(0.05, 1.0 / ((t + 1.0) ** (power * 0.55))))
        fleet = (1.0 - w) * fleet + w * out.fleet_next_i
        fleet = fleet * (f_total / float(np.sum(fleet)))
        cont = (1.0 - w) * cont + w * out.continuation_next_i

    assert last_out is not None
    return SolverResult("smoothed_fictitious_play", mech.name, converged, iters, f_res, c_res, last_out)


def solve_replicator_eg(
    state: SpatialMarketState,
    mech: MechanismSpec,
    *,
    eta: float = 0.30,
    tol: float = 1e-4,
    max_iter: int = 600,
    threads: int = MAX_SOLVER_THREADS,
) -> SolverResult:
    """Solver 3: Exponentiated-Gradient / Replicator dynamics from perturbed mixed init."""
    capped = max(1, min(int(threads), MAX_SOLVER_THREADS))
    n = state.zone_area_sq_mi.shape[0]
    f_total = float(np.sum(state.fleet_by_zone))
    uniform = np.full(n, f_total / float(n), dtype=np.float64)
    fleet = 0.5 * uniform + 0.5 * state.fleet_by_zone.copy()
    fleet = fleet * (f_total / float(np.sum(fleet)))
    cont = 0.5 * np.full(n, float(np.mean(state.continuation_value))) + 0.5 * state.continuation_value.copy()

    last_out: SpatialStepOutcome | None = None
    f_res = float("inf")
    c_res = float("inf")
    converged = False
    iters = 0

    for t in range(1, max_iter + 1):
        iters = t
        cur_state = replace(state, fleet_by_zone=fleet, continuation_value=cont)
        out = step_spatial_market_numba(cur_state, mech, threads=capped)
        f_res = _rel_l1(out.fleet_next_i, fleet)
        c_res = _rel_l1(out.continuation_next_i, cont)
        last_out = out
        if f_res < tol and c_res < tol:
            converged = True
            break

        # Multiplicative-weights / exponentiated-gradient update on fleet shares.
        safe_fleet = np.maximum(fleet, 1e-9)
        payoff_ratio = np.clip((out.fleet_next_i / safe_fleet) - 1.0, -1.5, 1.5)
        log_p = np.log(np.maximum(fleet / f_total, 1e-15)) + eta * payoff_ratio
        log_p -= float(np.max(log_p))
        p_new = np.exp(np.clip(log_p, -35.0, 0.0))
        fleet = f_total * (p_new / float(np.sum(p_new)))
        cont = (1.0 - eta) * cont + eta * out.continuation_next_i

    assert last_out is not None
    return SolverResult("replicator_eg", mech.name, converged, iters, f_res, c_res, last_out)

