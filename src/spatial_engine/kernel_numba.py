"""8-core-capped Numba-parallelized 263-zone spatial ride-hail dispatch kernel.

Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.
"""
from __future__ import annotations

import math

import numba
from numba import njit, prange
import numpy as np

from .model import (
    MechanismSpec,
    SpatialMarketState,
    SpatialStepOutcome,
    build_outcome_and_verify,
)

MAX_NUMBA_THREADS = 8


@njit(parallel=True, cache=False)
def _step_kernel_numba(
    demand_od: np.ndarray,
    trip_time_od: np.ndarray,
    statutory_in_od: np.ndarray,
    base_fare_ref_od: np.ndarray,
    zone_area_sq_mi: np.ndarray,
    fleet_by_zone: np.ndarray,
    continuation_value: np.ndarray,
    pickup_speed_mph: float,
    greedy_pickup_coeff: float,
    batch_thickening_coeff: float,
    driver_reservation_usd_hr: float,
    idle_reposition_share: float,
    bellman_discount: float,
    fare_markup: float,
    commission_rate: float,
    take_rate_dispersion_sigma: float,
    take_rate_cap: float,
    continuation_transfer_weight: float,
    batch_window_sec: float,
    flat_daily_saas_usd: float,
    cherry_pick_sensitivity: float,
    price_elasticity: float,
    wait_elasticity: float,
    reposition_logit_beta: float,
    step_hours: float,
    driver_trips_per_day: float,
    min_accept_floor: float,
):
    n = zone_area_sq_mi.shape[0]
    dt = step_hours

    base_fare_od = np.empty((n, n), dtype=np.float64)
    statutory_od = np.empty((n, n), dtype=np.float64)
    wedge_od = np.empty((n, n), dtype=np.float64)
    driver_pay_od = np.empty((n, n), dtype=np.float64)
    accept_prob_od = np.empty((n, n), dtype=np.float64)
    served_od = np.empty((n, n), dtype=np.float64)
    abandoned_od = np.empty((n, n), dtype=np.float64)
    queued_od = np.empty((n, n), dtype=np.float64)

    pickup_wait_min_i = np.empty(n, dtype=np.float64)
    pickup_deadhead_hr_i = np.empty(n, dtype=np.float64)
    in_trip_hr_i = np.empty(n, dtype=np.float64)
    cruising_hr_i = np.empty(n, dtype=np.float64)
    active_hr_i = np.empty(n, dtype=np.float64)
    busy_fleet_i = np.empty(n, dtype=np.float64)
    idle_fleet_i = np.empty(n, dtype=np.float64)
    served_out_i = np.empty(n, dtype=np.float64)
    earn_i = np.empty(n, dtype=np.float64)

    # Deterministic reduction for mean continuation value.
    cont_sum = 0.0
    for j in range(n):
        cont_sum += continuation_value[j]
    mean_cont = cont_sum / float(n)

    cont_bonus_j = np.zeros(n, dtype=np.float64)
    if continuation_transfer_weight > 0.0:
        for j in range(n):
            cont_bonus_j[j] = continuation_transfer_weight * (mean_cont - continuation_value[j]) * 0.18

    flat_per_trip = 0.0
    if flat_daily_saas_usd > 0.0:
        denom_trips = driver_trips_per_day if driver_trips_per_day > 1.0 else 1.0
        flat_per_trip = flat_daily_saas_usd / denom_trips

    for i in prange(n):
        area_i = zone_area_sq_mi[i] if zone_area_sq_mi[i] > 0.05 else 0.05
        act_i = fleet_by_zone[i] * dt
        active_hr_i[i] = act_i

        # Pass 1: pricing, acceptance, demand, and raw in-trip hours.
        dem_i = 0.0
        w_acc_i = 0.0
        raw_in_trip = 0.0
        for j in range(n):
            bf = base_fare_ref_od[i, j] * fare_markup
            st = statutory_in_od[i, j]
            if flat_daily_saas_usd > 0.0:
                wg = flat_per_trip
            else:
                disp = math.sin(0.37 * (float(i) + 1.0) + 0.19 * (float(j) + 1.0))
                rate = commission_rate + take_rate_dispersion_sigma * disp
                if rate < -0.10:
                    rate = -0.10
                elif rate > take_rate_cap:
                    rate = take_rate_cap
                wg = bf * rate
            if continuation_transfer_weight > 0.0:
                wg = wg - cont_bonus_j[j]
            dp = bf - wg

            base_fare_od[i, j] = bf
            statutory_od[i, j] = st
            wedge_od[i, j] = wg
            driver_pay_od[i, j] = dp

            th = trip_time_od[i, j]
            th_safe = th if th > 1e-6 else 1e-6
            est_hr = dp / th_safe
            cont_delta = 0.25 * (continuation_value[j] - mean_cont)
            arg = cherry_pick_sensitivity * (est_hr + cont_delta - driver_reservation_usd_hr)
            if arg < -12.0:
                arg = -12.0
            elif arg > 12.0:
                arg = 12.0
            ap = min_accept_floor + (1.0 - min_accept_floor) / (1.0 + math.exp(-arg))
            accept_prob_od[i, j] = ap

            d_ij = demand_od[i, j]
            dem_i += d_ij
            w_acc_i += d_ij * ap
            raw_in_trip += d_ij * dt * th

        mean_acc = (w_acc_i / dem_i) if dem_i > 1e-9 else 1.0
        if mean_acc < min_accept_floor:
            mean_acc = min_accept_floor
        elif mean_acc > 1.0:
            mean_acc = 1.0

        est_idle = act_i - raw_in_trip
        min_idle = 0.15 * act_i
        if est_idle < min_idle:
            est_idle = min_idle
        idle_dens = est_idle / area_i
        if idle_dens < 0.05:
            idle_dens = 0.05

        d_pickup_base = greedy_pickup_coeff / math.sqrt(idle_dens)
        if batch_window_sec > 0.0:
            dem_dens = dem_i / area_i
            thickening = 1.0 + batch_thickening_coeff * (batch_window_sec / 60.0) * dem_dens
            d_pu = (d_pickup_base / math.sqrt(thickening)) * (1.0 / math.sqrt(mean_acc))
            batch_oh = 0.5 * (batch_window_sec / 60.0)
        else:
            d_pu = d_pickup_base * (1.0 / mean_acc)
            batch_oh = 0.0
        if d_pu < 0.08:
            d_pu = 0.08
        elif d_pu > 4.5:
            d_pu = 4.5
        pu_hr_trip = d_pu / pickup_speed_mph
        pu_wait_min = pu_hr_trip * 60.0 + batch_oh
        pickup_wait_min_i[i] = pu_wait_min

        wait_ex = pu_wait_min - 4.0
        if wait_ex < 0.0:
            wait_ex = 0.0
        wait_mult = math.exp(-wait_elasticity * wait_ex)

        # Pass 2: elastic requests and capacity cap.
        des_in_trip = 0.0
        des_pu = 0.0
        for j in range(n):
            ref_tot = base_fare_ref_od[i, j] + statutory_in_od[i, j]
            ref_safe = ref_tot if ref_tot > 1.0 else 1.0
            pr = (base_fare_od[i, j] + statutory_od[i, j]) / ref_safe
            ef = (pr ** (-price_elasticity)) * wait_mult
            if ef < 0.05:
                ef = 0.05
            elif ef > 1.50:
                ef = 1.50
            arr = demand_od[i, j] * dt
            des = arr * ef
            if des > arr:
                des = arr
            # Store desired temporarily in served_od.
            served_od[i, j] = des
            des_in_trip += des * trip_time_od[i, j]
            des_pu += des * pu_hr_trip

        des_busy = des_in_trip + des_pu
        cap_scale = (act_i / des_busy) if des_busy > act_i else 1.0

        in_trip_sum = 0.0
        s_out = 0.0
        e_sum = 0.0
        for j in range(n):
            arr = demand_od[i, j] * dt
            des = served_od[i, j]
            srv = des * cap_scale
            uns = arr - srv
            if uns < 0.0:
                uns = 0.0
            cap_drop = des * (1.0 - cap_scale)
            que = uns if uns < cap_drop else cap_drop
            abn = uns - que
            if abn < 0.0:
                abn = 0.0
            served_od[i, j] = srv
            queued_od[i, j] = que
            abandoned_od[i, j] = abn
            in_trip_sum += srv * trip_time_od[i, j]
            s_out += srv
            e_sum += srv * driver_pay_od[i, j]

        pu_hr_sum = s_out * pu_hr_trip
        cr_hr = act_i - in_trip_sum - pu_hr_sum
        if cr_hr < 0.0:
            cr_hr = 0.0

        in_trip_hr_i[i] = in_trip_sum
        pickup_deadhead_hr_i[i] = pu_hr_sum
        cruising_hr_i[i] = cr_hr
        served_out_i[i] = s_out
        earn_i[i] = e_sum

        act_safe = act_i if act_i > 1e-9 else 1e-9
        b_share = (in_trip_sum + pu_hr_sum) / act_safe
        if b_share < 0.0:
            b_share = 0.0
        elif b_share > 1.0:
            b_share = 1.0
        b_fl = fleet_by_zone[i] * b_share
        busy_fleet_i[i] = b_fl
        idle_fleet_i[i] = fleet_by_zone[i] - b_fl

    # Deterministic fleet transition across destinations j (exact mass conservation).
    fleet_from_busy = np.zeros(n, dtype=np.float64)
    for i in range(n):
        s_out = served_out_i[i]
        b_fl = busy_fleet_i[i]
        if s_out > 1e-12:
            inv_s = b_fl / s_out
            for j in range(n):
                fleet_from_busy[j] += served_od[i, j] * inv_s
        else:
            fleet_from_busy[i] += b_fl

    c_max = continuation_value[0]
    for j in range(1, n):
        if continuation_value[j] > c_max:
            c_max = continuation_value[j]

    exp_cont = np.empty(n, dtype=np.float64)
    exp_sum = 0.0
    for j in range(n):
        x = reposition_logit_beta * (continuation_value[j] - c_max)
        if x < -20.0:
            x = -20.0
        elif x > 0.0:
            x = 0.0
        ev = math.exp(x)
        exp_cont[j] = ev
        exp_sum += ev

    idle_move_pool = 0.0
    for i in range(n):
        idle_move_pool += idle_reposition_share * idle_fleet_i[i]

    fleet_next_i = np.empty(n, dtype=np.float64)
    continuation_next_i = np.empty(n, dtype=np.float64)
    for j in range(n):
        rep_w = exp_cont[j] / exp_sum
        fleet_next_i[j] = fleet_from_busy[j] + (1.0 - idle_reposition_share) * idle_fleet_i[j] + idle_move_pool * rep_w
        realized = (earn_i[j] / active_hr_i[j]) if active_hr_i[j] > 1e-9 else continuation_value[j]
        continuation_next_i[j] = (1.0 - bellman_discount) * continuation_value[j] + bellman_discount * realized

    return (
        served_od,
        abandoned_od,
        queued_od,
        accept_prob_od,
        base_fare_od,
        driver_pay_od,
        wedge_od,
        statutory_od,
        pickup_wait_min_i,
        pickup_deadhead_hr_i,
        in_trip_hr_i,
        cruising_hr_i,
        active_hr_i,
        fleet_next_i,
        continuation_next_i,
    )


def step_spatial_market_numba(
    state: SpatialMarketState,
    mech: MechanismSpec,
    *,
    threads: int = MAX_NUMBA_THREADS,
) -> SpatialStepOutcome:
    """Run the 8-core-capped Numba 263-zone spatial dispatch step with conservation checks."""
    capped = max(1, min(int(threads), MAX_NUMBA_THREADS))
    numba.set_num_threads(capped)

    res = _step_kernel_numba(
        np.ascontiguousarray(state.demand_od, dtype=np.float64),
        np.ascontiguousarray(state.trip_time_od, dtype=np.float64),
        np.ascontiguousarray(state.statutory_od, dtype=np.float64),
        np.ascontiguousarray(state.base_fare_ref_od, dtype=np.float64),
        np.ascontiguousarray(state.zone_area_sq_mi, dtype=np.float64),
        np.ascontiguousarray(state.fleet_by_zone, dtype=np.float64),
        np.ascontiguousarray(state.continuation_value, dtype=np.float64),
        float(state.pickup_speed_mph),
        float(state.greedy_pickup_coeff),
        float(state.batch_thickening_coeff),
        float(state.driver_reservation_usd_hr),
        float(state.idle_reposition_share),
        float(state.bellman_discount),
        float(mech.fare_markup),
        float(mech.commission_rate),
        float(mech.take_rate_dispersion_sigma),
        float(mech.take_rate_cap),
        float(mech.continuation_transfer_weight),
        float(mech.batch_window_sec),
        float(mech.flat_daily_saas_usd),
        float(mech.cherry_pick_sensitivity),
        float(mech.price_elasticity),
        float(mech.wait_elasticity),
        float(mech.reposition_logit_beta),
        float(mech.step_hours),
        float(mech.driver_trips_per_day),
        float(mech.min_accept_floor),
    )
    return build_outcome_and_verify(state, mech, *res)
