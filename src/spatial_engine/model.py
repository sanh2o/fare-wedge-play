"""Data models, calibrated NYC market loader, and M1-M6 mechanism specifications.

Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from spatial_core.conservation import (
    validate_cashflow_conservation,
    validate_driver_time_conservation,
    validate_fleet_mass_conservation,
    validate_rider_demand_conservation,
)
from spatial_core.quantiles import YMMVQuantileSummary, summarize_distribution
from spatial_core.schema import DEFAULT_BATCH_WINDOW_SECONDS, DEFAULT_OPEN_UTILITY_DAILY_SAAS_USD, NUM_NYC_ZONES


@dataclass(frozen=True)
class SpatialMarketState:
    """263-zone NYC market snapshot calibrated from panel_od_263x263.parquet."""

    demand_od: np.ndarray            # (263, 263) baseline trip arrivals per hour
    dist_od: np.ndarray              # (263, 263) miles
    trip_time_od: np.ndarray         # (263, 263) in-trip hours
    statutory_od: np.ndarray         # (263, 263) statutory pass-through USD/trip
    base_fare_ref_od: np.ndarray     # (263, 263) reference base_passenger_fare USD/trip
    zone_area_sq_mi: np.ndarray      # (263,) zone area in sq mi
    fleet_by_zone: np.ndarray        # (263,) active drivers in zone i
    continuation_value: np.ndarray   # (263,) zone shadow $/active-hr continuation value
    pickup_speed_mph: float = 12.0
    greedy_pickup_coeff: float = 0.52
    batch_thickening_coeff: float = 0.045
    driver_reservation_usd_hr: float = 24.0
    idle_reposition_share: float = 0.55
    bellman_discount: float = 0.35

    def __post_init__(self) -> None:
        n = self.zone_area_sq_mi.shape[0]
        if self.demand_od.shape != (n, n):
            raise ValueError(f"Expected demand_od shape ({n}, {n}), got {self.demand_od.shape}")
        if self.fleet_by_zone.shape != (n,):
            raise ValueError(f"Expected fleet_by_zone shape ({n},), got {self.fleet_by_zone.shape}")


@dataclass(frozen=True)
class MechanismSpec:
    """Parameterization of a dispatch & pricing mechanism (M1-M6)."""

    name: str
    fare_markup: float
    commission_rate: float
    take_rate_dispersion_sigma: float
    take_rate_cap: float
    continuation_transfer_weight: float
    batch_window_sec: float
    flat_daily_saas_usd: float
    cherry_pick_sensitivity: float
    price_elasticity: float = 0.45
    wait_elasticity: float = 0.06
    reposition_logit_beta: float = 0.14
    step_hours: float = 1.0
    driver_trips_per_day: float = 14.0
    min_accept_floor: float = 0.25


DEFAULT_MECHANISMS: dict[str, MechanismSpec] = {
    "M1_ratecard_2019": MechanismSpec(
        name="M1_ratecard_2019",
        fare_markup=0.92,
        commission_rate=0.22,
        take_rate_dispersion_sigma=0.0,
        take_rate_cap=1.0,
        continuation_transfer_weight=0.0,
        batch_window_sec=0.0,
        flat_daily_saas_usd=0.0,
        cherry_pick_sensitivity=0.04,
    ),
    "M2_upfront_wedge_current": MechanismSpec(
        name="M2_upfront_wedge_current",
        fare_markup=1.00,
        commission_rate=0.26,
        take_rate_dispersion_sigma=0.08,
        take_rate_cap=1.0,
        continuation_transfer_weight=0.0,
        batch_window_sec=0.0,
        flat_daily_saas_usd=0.0,
        cherry_pick_sensitivity=0.18,
    ),
    "M3_capped_transparent_split": MechanismSpec(
        name="M3_capped_transparent_split",
        fare_markup=1.00,
        commission_rate=0.22,
        take_rate_dispersion_sigma=0.03,
        take_rate_cap=0.25,
        continuation_transfer_weight=0.0,
        batch_window_sec=0.0,
        flat_daily_saas_usd=0.0,
        cherry_pick_sensitivity=0.14,
    ),
    "M4_deadhead_continuation_bonus": MechanismSpec(
        name="M4_deadhead_continuation_bonus",
        fare_markup=1.00,
        commission_rate=0.24,
        take_rate_dispersion_sigma=0.03,
        take_rate_cap=0.32,
        continuation_transfer_weight=0.50,
        batch_window_sec=0.0,
        flat_daily_saas_usd=0.0,
        cherry_pick_sensitivity=0.18,
    ),
    "M5_spatial_batch_60s": MechanismSpec(
        name="M5_spatial_batch_60s",
        fare_markup=1.00,
        commission_rate=0.24,
        take_rate_dispersion_sigma=0.03,
        take_rate_cap=0.32,
        continuation_transfer_weight=0.0,
        batch_window_sec=float(DEFAULT_BATCH_WINDOW_SECONDS),
        flat_daily_saas_usd=0.0,
        cherry_pick_sensitivity=0.18,
    ),
    "M6_open_utility_flat_fee": MechanismSpec(
        name="M6_open_utility_flat_fee",
        fare_markup=0.95,
        commission_rate=0.0,
        take_rate_dispersion_sigma=0.0,
        take_rate_cap=1.0,
        continuation_transfer_weight=0.45,
        batch_window_sec=float(DEFAULT_BATCH_WINDOW_SECONDS),
        flat_daily_saas_usd=float(DEFAULT_OPEN_UTILITY_DAILY_SAAS_USD),
        cherry_pick_sensitivity=0.14,
    ),
}


@dataclass(frozen=True)
class SpatialStepOutcome:
    """Outputs, conservation residuals, and YMMV summaries of one spatial step."""

    mechanism: str
    served_od: np.ndarray
    abandoned_od: np.ndarray
    queued_od: np.ndarray
    accept_prob_od: np.ndarray
    base_fare_od: np.ndarray
    driver_pay_od: np.ndarray
    wedge_od: np.ndarray
    statutory_od: np.ndarray
    pickup_wait_min_i: np.ndarray
    pickup_deadhead_hr_i: np.ndarray
    in_trip_hr_i: np.ndarray
    cruising_hr_i: np.ndarray
    active_hr_i: np.ndarray
    fleet_next_i: np.ndarray
    continuation_next_i: np.ndarray
    conservation_residuals: dict[str, float]
    wedge_summary: YMMVQuantileSummary
    take_rate_summary: YMMVQuantileSummary
    pickup_wait_summary: YMMVQuantileSummary
    driver_hr_summary: YMMVQuantileSummary


def build_outcome_and_verify(
    state: SpatialMarketState,
    mech: MechanismSpec,
    served_od: np.ndarray,
    abandoned_od: np.ndarray,
    queued_od: np.ndarray,
    accept_prob_od: np.ndarray,
    base_fare_od: np.ndarray,
    driver_pay_od: np.ndarray,
    wedge_od: np.ndarray,
    statutory_od: np.ndarray,
    pickup_wait_min_i: np.ndarray,
    pickup_deadhead_hr_i: np.ndarray,
    in_trip_hr_i: np.ndarray,
    cruising_hr_i: np.ndarray,
    active_hr_i: np.ndarray,
    fleet_next_i: np.ndarray,
    continuation_next_i: np.ndarray,
) -> SpatialStepOutcome:
    """Run all 4 strict conservation validators and compute YMMV quantile summaries."""
    arrivals_od = state.demand_od * mech.step_hours
    err_time = validate_driver_time_conservation(
        in_trip_hr_i, pickup_deadhead_hr_i, cruising_hr_i, active_hr_i, tol=1e-9
    )
    err_demand = validate_rider_demand_conservation(
        served_od, abandoned_od, queued_od, arrivals_od, tol=1e-9
    )
    rider_outlay_od = base_fare_od + statutory_od
    err_cash = validate_cashflow_conservation(
        rider_outlay_od, driver_pay_od, wedge_od, statutory_od, tol=1e-6
    )
    err_fleet = validate_fleet_mass_conservation(
        state.fleet_by_zone, fleet_next_i, entrants=0.0, exits=0.0, tol=1e-9
    )

    served_w = served_od.ravel()
    pos_fare = base_fare_od.ravel() >= 1e-9
    take_rates = np.where(pos_fare, wedge_od.ravel() / np.where(pos_fare, base_fare_od.ravel(), 1.0), np.nan)
    served_by_i = np.sum(served_od, axis=1)
    active_pos = active_hr_i > 1e-9
    driver_hr_earn = np.where(
        active_pos,
        np.sum(served_od * driver_pay_od, axis=1) / np.where(active_pos, active_hr_i, 1.0),
        np.nan,
    )

    return SpatialStepOutcome(
        mechanism=mech.name,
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
        conservation_residuals={
            "driver_time": err_time,
            "rider_demand": err_demand,
            "cashflow": err_cash,
            "fleet_mass": err_fleet,
        },
        wedge_summary=summarize_distribution(wedge_od.ravel(), served_w),
        take_rate_summary=summarize_distribution(take_rates, served_w),
        pickup_wait_summary=summarize_distribution(pickup_wait_min_i, served_by_i),
        driver_hr_summary=summarize_distribution(driver_hr_earn, active_hr_i),
    )


def load_calibrated_nyc_market(
    derived_dir: Path,
    *,
    era: str = "E4_cbd_congestion_2025_2026",
    operator: str = "HV0003",
    peak_flag: int = 1,
    target_utilization: float = 0.68,
) -> SpatialMarketState:
    """Construct a 263-zone SpatialMarketState from Gate G1 derived Parquet tables."""
    n = NUM_NYC_ZONES
    zones_df = pd.read_parquet(derived_dir / "zones_263.parquet").sort_values("location_id")
    dist_geo = np.load(derived_dir / "zone_dist_miles.npy").astype(np.float64)
    od_df = pd.read_parquet(derived_dir / "panel_od_263x263.parquet")
    sub = od_df[(od_df["era"] == era) & (od_df["operator"] == operator) & (od_df["peak_flag"] == peak_flag)].copy()
    if sub.empty:
        raise ValueError(f"No OD rows found for era={era}, operator={operator}, peak_flag={peak_flag}")

    # Estimate representative monthly hours represented by this slice from monthly_era_summary.
    m_df = pd.read_parquet(derived_dir / "monthly_era_summary.parquet")
    n_months = int(m_df[(m_df["era"] == era) & (m_df["operator"] == operator)]["ym"].nunique())
    # Peak weekday hours per month ≈ 22 weekdays * 7 hours (7-9, 16-19) = 154 h; off-peak ≈ 576 h.
    hours_per_month = 154.0 if peak_flag == 1 else 576.0
    total_hours = max(1.0, n_months * hours_per_month)

    demand_od = np.zeros((n, n), dtype=np.float64)
    dist_od = dist_geo.copy()
    # Global fallback speed/fare rates from observed totals.
    tot_trips = float(sub["trip_count"].sum())
    tot_miles = float(sub["trip_miles_sum"].sum())
    tot_sec = float(sub["trip_time_sec_sum"].sum())
    tot_fare = float(sub["base_fare_sum"].sum())
    tot_stat = float(sub["statutory_sum"].sum())
    mean_mph = max(4.0, (tot_miles / max(tot_sec / 3600.0, 1.0)))
    fare_per_mi = max(1.0, tot_fare / max(tot_miles, 1.0))
    stat_per_trip = max(0.0, tot_stat / max(tot_trips, 1.0))

    trip_time_od = np.clip(dist_od / mean_mph, 4.0 / 60.0, 2.5)
    base_fare_ref_od = np.maximum(6.0, dist_od * fare_per_mi + 4.5)
    statutory_od = np.full((n, n), stat_per_trip, dtype=np.float64)

    pu_idx = sub["pu_zone"].to_numpy(dtype=np.int64) - 1
    do_idx = sub["do_zone"].to_numpy(dtype=np.int64) - 1
    cnt = sub["trip_count"].to_numpy(dtype=np.float64)
    demand_od[pu_idx, do_idx] = cnt / total_hours
    dist_od[pu_idx, do_idx] = np.maximum(0.15, sub["trip_miles_sum"].to_numpy(dtype=np.float64) / cnt)
    trip_time_od[pu_idx, do_idx] = np.clip(sub["trip_time_sec_sum"].to_numpy(dtype=np.float64) / (cnt * 3600.0), 2.0 / 60.0, 3.0)
    base_fare_ref_od[pu_idx, do_idx] = np.maximum(3.0, sub["base_fare_sum"].to_numpy(dtype=np.float64) / cnt)
    statutory_od[pu_idx, do_idx] = np.maximum(0.0, sub["statutory_sum"].to_numpy(dtype=np.float64) / cnt)

    # Active fleet sized so in-trip work matches target_utilization across the 263 zones.
    in_trip_demand_i = np.sum(demand_od * trip_time_od, axis=1)
    total_in_trip = float(np.sum(in_trip_demand_i))
    total_fleet = total_in_trip / max(target_utilization, 0.25)
    weights = np.maximum(in_trip_demand_i, 1e-3 * (total_in_trip / n))
    fleet_by_zone = total_fleet * (weights / np.sum(weights))

    # Initialize zone continuation shadow values from outbound fare per in-trip hour.
    out_rev_i = np.sum(demand_od * base_fare_ref_od * 0.74, axis=1)
    out_hr_i = np.sum(demand_od * trip_time_od, axis=1)
    global_hr = float(np.sum(out_rev_i) / max(np.sum(out_hr_i), 1.0))
    continuation_value = np.where(out_hr_i > 1e-6, out_rev_i / np.where(out_hr_i > 1e-6, out_hr_i, 1.0), global_hr)

    return SpatialMarketState(
        demand_od=demand_od,
        dist_od=dist_od,
        trip_time_od=trip_time_od,
        statutory_od=statutory_od,
        base_fare_ref_od=base_fare_ref_od,
        zone_area_sq_mi=np.maximum(0.05, zones_df["area_sq_mi"].to_numpy(dtype=np.float64)),
        fleet_by_zone=fleet_by_zone,
        continuation_value=continuation_value,
        pickup_speed_mph=max(6.0, min(mean_mph * 0.90, 18.0)),
    )
