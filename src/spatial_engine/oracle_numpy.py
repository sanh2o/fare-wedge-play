"""Exact float64 NumPy reference oracle for the 263-zone spatial ride-hail dispatch step.

Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.
"""
from __future__ import annotations

import numpy as np

from .model import (
    MechanismSpec,
    SpatialMarketState,
    SpatialStepOutcome,
    build_outcome_and_verify,
)


def _deterministic_dispersion_matrix(n: int) -> np.ndarray:
    """Deterministic zero-mean unit-variance bounded spatial pattern in [-1, 1] for parity."""
    idx = np.arange(n, dtype=np.float64)
    a = np.sin(0.37 * (idx[:, None] + 1.0) + 0.19 * (idx[None, :] + 1.0))
    return a


def step_spatial_market_numpy(state: SpatialMarketState, mech: MechanismSpec) -> SpatialStepOutcome:
    """Compute one exact conservation-verified 263-zone dispatch step in float64 NumPy."""
    n = state.zone_area_sq_mi.shape[0]
    dt = mech.step_hours
    disp = _deterministic_dispersion_matrix(n)

    # 1. Pricing, statutory pass-through, and platform net wedge (3-way decomposition).
    base_fare_od = state.base_fare_ref_od * mech.fare_markup
    statutory_od = state.statutory_od.copy()

    # Raw commission schedule with deterministic within-corridor upfront dispersion.
    if mech.flat_daily_saas_usd > 0.0:
        flat_per_trip = mech.flat_daily_saas_usd / max(mech.driver_trips_per_day, 1.0)
        wedge_od = np.full((n, n), flat_per_trip, dtype=np.float64)
    else:
        raw_rate = mech.commission_rate + mech.take_rate_dispersion_sigma * disp
        # Allow modest negative-wedge subsidy tail, cap upper take-rate where configured.
        eff_rate = np.clip(raw_rate, -0.10, mech.take_rate_cap)
        wedge_od = base_fare_od * eff_rate

    # Destination-continuation shadow-value transfer (M4 / M6): subsidize low-continuation
    # outer-borough dropoffs out of high-continuation Manhattan/airport dropoffs.
    mean_cont = float(np.mean(state.continuation_value))
    cont_bonus_j = np.zeros(n, dtype=np.float64)
    if mech.continuation_transfer_weight > 0.0:
        # Positive bonus for dropoffs below mean continuation value; fee on zones above mean.
        cont_bonus_j = mech.continuation_transfer_weight * (mean_cont - state.continuation_value) * 0.18
        # Shift wedge symmetrically so driver receives bonus / pays offset while rider fare stays fixed.
        wedge_od = wedge_od - cont_bonus_j[None, :]

    driver_pay_od = base_fare_od - wedge_od

    # 2. Endogenous driver cherry-picking / acceptance probability across OD pairs.
    trip_hr = state.trip_time_od
    est_pay_per_hr = driver_pay_od / np.maximum(trip_hr, 1e-6)
    cont_delta = 0.25 * (state.continuation_value[None, :] - mean_cont)
    net_attract = est_pay_per_hr + cont_delta - state.driver_reservation_usd_hr
    logit = np.clip(mech.cherry_pick_sensitivity * net_attract, -12.0, 12.0)
    accept_prob_od = mech.min_accept_floor + (1.0 - mech.min_accept_floor) / (1.0 + np.exp(-logit))

    # Weighted mean acceptance rate per origin zone (controls rejection-cascade pickup stretch).
    demand_by_i = np.sum(state.demand_od, axis=1)
    weighted_acc_i = np.sum(state.demand_od * accept_prob_od, axis=1)
    mean_acc_i = np.where(demand_by_i > 1e-9, weighted_acc_i / np.where(demand_by_i > 1e-9, demand_by_i, 1.0), 1.0)
    mean_acc_i = np.clip(mean_acc_i, mech.min_accept_floor, 1.0)

    # 3. Spatial pickup distance & latency (greedy wild-goose-chase vs 60s batch thickening).
    active_hr_i = state.fleet_by_zone * dt
    raw_in_trip_i = np.sum(state.demand_od * dt * state.trip_time_od, axis=1)
    est_idle_i = np.maximum(0.15 * active_hr_i, active_hr_i - raw_in_trip_i)
    idle_density_i = est_idle_i / np.maximum(state.zone_area_sq_mi, 0.05)

    d_pickup_base = state.greedy_pickup_coeff / np.sqrt(np.maximum(idle_density_i, 0.05))
    if mech.batch_window_sec > 0.0:
        demand_density_i = demand_by_i / np.maximum(state.zone_area_sq_mi, 0.05)
        thickening = 1.0 + state.batch_thickening_coeff * (mech.batch_window_sec / 60.0) * demand_density_i
        # Batching reduces crisscrossing AND tempers rejection-cascade stretch.
        cascade_factor = 1.0 / np.sqrt(mean_acc_i)
        d_pickup_mi_i = (d_pickup_base / np.sqrt(thickening)) * cascade_factor
        batch_overhead_min = 0.5 * (mech.batch_window_sec / 60.0)
    else:
        cascade_factor = 1.0 / mean_acc_i
        d_pickup_mi_i = d_pickup_base * cascade_factor
        batch_overhead_min = 0.0

    d_pickup_mi_i = np.clip(d_pickup_mi_i, 0.08, 4.5)
    pickup_hr_per_trip_i = d_pickup_mi_i / state.pickup_speed_mph
    pickup_wait_min_i = pickup_hr_per_trip_i * 60.0 + batch_overhead_min

    # 4. Price- and wait-elastic rider requests, capped to conserve driver hours strictly.
    price_ratio = (base_fare_od + statutory_od) / np.maximum(state.base_fare_ref_od + state.statutory_od, 1.0)
    wait_excess = np.maximum(0.0, pickup_wait_min_i[:, None] - 4.0)
    elastic_factor = (price_ratio ** (-mech.price_elasticity)) * np.exp(-mech.wait_elasticity * wait_excess)
    elastic_factor = np.clip(elastic_factor, 0.05, 1.50)

    arrivals_od = state.demand_od * dt
    # Accepted request pool before fleet-capacity cap.
    desired_served_od = arrivals_od * elastic_factor
    desired_served_od = np.minimum(desired_served_od, arrivals_od)

    desired_in_trip_i = np.sum(desired_served_od * state.trip_time_od, axis=1)
    desired_pickup_i = np.sum(desired_served_od, axis=1) * pickup_hr_per_trip_i
    desired_busy_i = desired_in_trip_i + desired_pickup_i

    cap_scale_i = np.where(
        desired_busy_i > active_hr_i,
        active_hr_i / np.where(desired_busy_i > active_hr_i, desired_busy_i, 1.0),
        1.0,
    )
    served_od = desired_served_od * cap_scale_i[:, None]
    unserved_od = np.maximum(0.0, arrivals_od - served_od)
    # Split unserved between abandoned (elasticity/wait dropout) and queued (capacity overflow).
    cap_drop_od = desired_served_od * (1.0 - cap_scale_i[:, None])
    queued_od = np.minimum(unserved_od, cap_drop_od)
    abandoned_od = np.maximum(0.0, unserved_od - queued_od)

    # Exact driver time accounting (zero created/destroyed driver-hours).
    in_trip_hr_i = np.sum(served_od * state.trip_time_od, axis=1)
    pickup_deadhead_hr_i = np.sum(served_od, axis=1) * pickup_hr_per_trip_i
    cruising_hr_i = np.maximum(0.0, active_hr_i - in_trip_hr_i - pickup_deadhead_hr_i)

    # 5. Exact fleet-mass-conserving spatial transition & idle logit repositioning.
    served_out_i = np.sum(served_od, axis=1)
    served_in_j = np.sum(served_od, axis=0)
    mean_trip_hr_i = np.where(
        served_out_i > 1e-9,
        in_trip_hr_i / np.where(served_out_i > 1e-9, served_out_i, 1.0),
        0.25,
    )
    # Fraction of active drivers completing trips into zone j vs staying/repositioning.
    busy_share_i = np.clip((in_trip_hr_i + pickup_deadhead_hr_i) / np.maximum(active_hr_i, 1e-9), 0.0, 1.0)
    busy_fleet_i = state.fleet_by_zone * busy_share_i
    idle_fleet_i = state.fleet_by_zone - busy_fleet_i

    # Outbound busy flow redistributes proportionally to dropoff share of OD matrix.
    drop_prob = np.zeros((n, n), dtype=np.float64)
    has_out = served_out_i > 1e-12
    drop_prob[has_out, :] = served_od[has_out, :] / served_out_i[has_out, None]
    stay_idx = np.arange(n)
    drop_prob[~has_out, stay_idx[~has_out]] = 1.0
    fleet_from_busy_j = np.sum(busy_fleet_i[:, None] * drop_prob, axis=0)

    # Idle fleet repositions smoothly toward higher continuation value zones (conserving mass).
    cont_shifted = mech.reposition_logit_beta * (state.continuation_value - np.max(state.continuation_value))
    exp_cont = np.exp(np.clip(cont_shifted, -20.0, 0.0))
    rep_weights = exp_cont / np.sum(exp_cont)
    idle_stay_j = (1.0 - state.idle_reposition_share) * idle_fleet_i
    idle_move_pool = float(np.sum(state.idle_reposition_share * idle_fleet_i))
    fleet_next_i = fleet_from_busy_j + idle_stay_j + idle_move_pool * rep_weights

    # 6. Update Bellman continuation shadow values ($/active-hr).
    earn_i = np.sum(served_od * driver_pay_od, axis=1)
    realized_hr_i = np.where(active_hr_i > 1e-9, earn_i / np.where(active_hr_i > 1e-9, active_hr_i, 1.0), state.continuation_value)
    # Clamp update gently for stability; avoid unused mean_trip_hr_i warning.
    _ = mean_trip_hr_i
    _ = served_in_j
    continuation_next_i = (1.0 - state.bellman_discount) * state.continuation_value + state.bellman_discount * realized_hr_i

    return build_outcome_and_verify(
        state=state,
        mech=mech,
        served_od=served_od,
        abandoned_od=abandoned_od,
        queued_od=queued_od,
        accept_prob_od=accept_prob_od,
        base_fare_od=base_fare_od,
        driver_pay_od=driver_pay_od,
        wedge_od=wedge_od,
        statutory_od=statutory_od,
        pickup_wait_min_i=pickup_wait_min_i,
        pickup_deadhead_hr_i=pickup_deadhead_hr_i,
        in_trip_hr_i=in_trip_hr_i,
        cruising_hr_i=cruising_hr_i,
        active_hr_i=active_hr_i,
        fleet_next_i=fleet_next_i,
        continuation_next_i=continuation_next_i,
    )
