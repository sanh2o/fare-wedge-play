"""Equilibrium metric extraction and verbatim PREREG_V1 H1-H3 hypothesis evaluation.

Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from spatial_core.quantiles import summarize_distribution
from spatial_engine import SpatialStepOutcome

OUTER_BOROUGHS = {"Brooklyn", "Queens", "Bronx", "Staten Island"}


def extract_equilibrium_metrics(outcome: SpatialStepOutcome, zones_df: pd.DataFrame) -> dict:
    """Extract systemwide, borough-stratified, YMMV dispersion, and conservation metrics."""
    z = zones_df.sort_values("location_id")
    boros = z["borough"].astype(str).to_numpy()
    outer_mask = np.isin(boros, list(OUTER_BOROUGHS))
    mh_mask = boros == "Manhattan"

    served_i = np.sum(outcome.served_od, axis=1)
    tot_served = float(np.sum(served_i))
    tot_abn = float(np.sum(outcome.abandoned_od))
    tot_que = float(np.sum(outcome.queued_od))
    tot_arr = tot_served + tot_abn + tot_que

    in_trip = float(np.sum(outcome.in_trip_hr_i))
    deadhead = float(np.sum(outcome.pickup_deadhead_hr_i))
    cruising = float(np.sum(outcome.cruising_hr_i))
    active = float(np.sum(outcome.active_hr_i))

    base_sum = float(np.sum(outcome.served_od * outcome.base_fare_od))
    drv_sum = float(np.sum(outcome.served_od * outcome.driver_pay_od))
    wdg_sum = float(np.sum(outcome.served_od * outcome.wedge_od))
    stat_sum = float(np.sum(outcome.served_od * outcome.statutory_od))
    rider_ex_sum = base_sum + stat_sum

    active_pos = outcome.active_hr_i > 1e-9
    driver_hr_i = np.where(
        active_pos,
        np.sum(outcome.served_od * outcome.driver_pay_od, axis=1) / np.where(active_pos, outcome.active_hr_i, 1.0),
        np.nan,
    )

    outer_wait = summarize_distribution(outcome.pickup_wait_min_i[outer_mask], served_i[outer_mask])
    mh_wait = summarize_distribution(outcome.pickup_wait_min_i[mh_mask], served_i[mh_mask])
    outer_dhr = summarize_distribution(driver_hr_i[outer_mask], outcome.active_hr_i[outer_mask])
    mh_dhr = summarize_distribution(driver_hr_i[mh_mask], outcome.active_hr_i[mh_mask])

    return {
        "mechanism": outcome.mechanism,
        "served_trips_hr": round(tot_served, 2),
        "abandoned_trips_hr": round(tot_abn, 2),
        "queued_trips_hr": round(tot_que, 2),
        "total_arrivals_hr": round(tot_arr, 2),
        "in_trip_hr": round(in_trip, 2),
        "pickup_deadhead_hr": round(deadhead, 2),
        "cruising_hr": round(cruising, 2),
        "active_hr": round(active, 2),
        "utilization_pct": round(100.0 * (in_trip + deadhead) / max(active, 1e-9), 2),
        "rider_ex_tip_mean": round(rider_ex_sum / max(tot_served, 1e-9), 4),
        "base_fare_mean": round(base_sum / max(tot_served, 1e-9), 4),
        "driver_pay_mean": round(drv_sum / max(tot_served, 1e-9), 4),
        "platform_wedge_mean": round(wdg_sum / max(tot_served, 1e-9), 4),
        "statutory_mean": round(stat_sum / max(tot_served, 1e-9), 4),
        "agg_take_rate": round(wdg_sum / max(base_sum, 1e-9), 5),
        "wedge_p10": round(float(outcome.wedge_summary.p10), 4),
        "wedge_p50": round(float(outcome.wedge_summary.p50), 4),
        "wedge_p90": round(float(outcome.wedge_summary.p90), 4),
        "wedge_iqr": round(float(outcome.wedge_summary.iqr), 4),
        "wedge_share_negative": round(float(outcome.wedge_summary.share_negative), 5),
        "take_rate_p10": round(float(outcome.take_rate_summary.p10), 5),
        "take_rate_p50": round(float(outcome.take_rate_summary.p50), 5),
        "take_rate_p90": round(float(outcome.take_rate_summary.p90), 5),
        "take_rate_iqr": round(float(outcome.take_rate_summary.iqr), 5),
        "pickup_wait_p10_min": round(float(outcome.pickup_wait_summary.p10), 4),
        "pickup_wait_p50_min": round(float(outcome.pickup_wait_summary.p50), 4),
        "pickup_wait_p90_min": round(float(outcome.pickup_wait_summary.p90), 4),
        "pickup_wait_iqr_min": round(float(outcome.pickup_wait_summary.iqr), 4),
        "driver_hr_p10": round(float(outcome.driver_hr_summary.p10), 4),
        "driver_hr_p25": round(float(outcome.driver_hr_summary.p25), 4),
        "driver_hr_p50": round(float(outcome.driver_hr_summary.p50), 4),
        "driver_hr_p75": round(float(outcome.driver_hr_summary.p75), 4),
        "driver_hr_p90": round(float(outcome.driver_hr_summary.p90), 4),
        "driver_hr_iqr": round(float(outcome.driver_hr_summary.iqr), 4),
        "outer_wait_p50_min": round(float(outer_wait.p50), 4),
        "outer_wait_p90_min": round(float(outer_wait.p90), 4),
        "manhattan_wait_p50_min": round(float(mh_wait.p50), 4),
        "outer_driver_hr_p50": round(float(outer_dhr.p50), 4),
        "outer_driver_hr_p75": round(float(outer_dhr.p75), 4),
        "manhattan_driver_hr_p25": round(float(mh_dhr.p25), 4),
        "manhattan_driver_hr_p50": round(float(mh_dhr.p50), 4),
        "ymmv_outer_manhattan_overlap": bool(outer_dhr.p75 > mh_dhr.p25),
        "conservation_residuals": outcome.conservation_residuals,
    }


def evaluate_preregistered_hypotheses(m: dict[str, dict], sobol_df: pd.DataFrame) -> dict:
    """Evaluate frozen PREREG_V1 H1, H2, and H3 verbatim (no post-hoc tuning)."""
    m1 = m["M1_ratecard_2019"]
    m2 = m["M2_upfront_wedge_current"]
    m3 = m["M3_capped_transparent_split"]
    m4 = m["M4_deadhead_continuation_bonus"]
    m5 = m["M5_spatial_batch_60s"]
    m6 = m["M6_open_utility_flat_fee"]

    # H1: M2 vs M1 cherry-picking latency amplification & spatial IQR widening
    h1_p50_pct = 100.0 * (m2["pickup_wait_p50_min"] - m1["pickup_wait_p50_min"]) / m1["pickup_wait_p50_min"]
    h1_outer_p90_pct = 100.0 * (m2["outer_wait_p90_min"] - m1["outer_wait_p90_min"]) / m1["outer_wait_p90_min"]
    h1_iqr_widened = m2["driver_hr_iqr"] > m1["driver_hr_iqr"]
    h1_pass = (h1_p50_pct >= 10.0) and (h1_outer_p90_pct >= 15.0) and h1_iqr_widened

    # H2: M3 transparent cap & M4 continuation bonus trade-offs
    h2a_iqr_cut_pct = 100.0 * (m2["take_rate_iqr"] - m3["take_rate_iqr"]) / m2["take_rate_iqr"]
    h2a_trips_ratio_pct = 100.0 * m3["served_trips_hr"] / m2["served_trips_hr"]
    h2a_pass = (h2a_iqr_cut_pct >= 35.0) and (h2a_trips_ratio_pct >= 95.0)

    h2b_outer_wait_cut_pct = 100.0 * (m2["outer_wait_p50_min"] - m4["outer_wait_p50_min"]) / m2["outer_wait_p50_min"]
    h2b_trips_ratio_pct = 100.0 * m4["served_trips_hr"] / m2["served_trips_hr"]
    h2b_pass = (h2b_outer_wait_cut_pct >= 8.0) and (h2b_trips_ratio_pct >= 98.0)

    h2c_pass = bool(m4["outer_driver_hr_p75"] > m4["manhattan_driver_hr_p25"])
    h2_pass = h2a_pass and h2b_pass and h2c_pass

    # H3: M5 60s spatial batch clearing & M6 open-utility flat-fee dominance + Sobol robustness
    h3a_dh_cut_pct = 100.0 * (m2["pickup_deadhead_hr"] - m5["pickup_deadhead_hr"]) / m2["pickup_deadhead_hr"]
    h3a_wait_cut_pct = 100.0 * (m2["pickup_wait_p50_min"] - m5["pickup_wait_p50_min"]) / m2["pickup_wait_p50_min"]
    h3a_pass = (h3a_dh_cut_pct >= 12.0) and (h3a_wait_cut_pct >= 5.0)

    h3b_fare_cut_pct = 100.0 * (m2["rider_ex_tip_mean"] - m6["rider_ex_tip_mean"]) / m2["rider_ex_tip_mean"]
    h3b_drv_lift_pct = 100.0 * (m6["driver_hr_p50"] - m2["driver_hr_p50"]) / m2["driver_hr_p50"]
    h3b_trips_ratio_pct = 100.0 * m6["served_trips_hr"] / m2["served_trips_hr"]
    h3b_pass = (h3b_fare_cut_pct >= 8.0) and (h3b_drv_lift_pct >= 12.0) and (h3b_trips_ratio_pct >= 100.0)

    sobol_h3b_passes = int(sobol_df["h3b_pass"].sum())
    sobol_total = int(len(sobol_df))
    h3c_pass = sobol_h3b_passes >= 48
    h3_pass = h3a_pass and h3b_pass and h3c_pass

    return {
        "H1": {
            "verdict": "SUPPORTED" if h1_pass else "FALSIFIED",
            "pickup_wait_p50_change_pct": round(h1_p50_pct, 3),
            "pickup_wait_p50_threshold": ">= 10.0%",
            "outer_wait_p90_change_pct": round(h1_outer_p90_pct, 3),
            "outer_wait_p90_threshold": ">= 15.0%",
            "driver_hr_iqr_m1": m1["driver_hr_iqr"],
            "driver_hr_iqr_m2": m2["driver_hr_iqr"],
            "driver_hr_iqr_widened": bool(h1_iqr_widened),
        },
        "H2": {
            "verdict": "SUPPORTED" if h2_pass else "FALSIFIED",
            "H2a_pass": bool(h2a_pass),
            "H2a_take_rate_iqr_cut_pct": round(h2a_iqr_cut_pct, 3),
            "H2a_served_trips_pct_of_m2": round(h2a_trips_ratio_pct, 3),
            "H2b_pass": bool(h2b_pass),
            "H2b_outer_wait_p50_cut_pct": round(h2b_outer_wait_cut_pct, 3),
            "H2b_served_trips_pct_of_m2": round(h2b_trips_ratio_pct, 3),
            "H2c_pass": bool(h2c_pass),
            "H2c_outer_driver_hr_p75": m4["outer_driver_hr_p75"],
            "H2c_manhattan_driver_hr_p25": m4["manhattan_driver_hr_p25"],
        },
        "H3": {
            "verdict": "SUPPORTED" if h3_pass else "FALSIFIED",
            "H3a_pass": bool(h3a_pass),
            "H3a_deadhead_hr_cut_pct": round(h3a_dh_cut_pct, 3),
            "H3a_wait_p50_cut_pct": round(h3a_wait_cut_pct, 3),
            "H3b_pass": bool(h3b_pass),
            "H3b_rider_fare_cut_pct": round(h3b_fare_cut_pct, 3),
            "H3b_driver_hr_p50_lift_pct": round(h3b_drv_lift_pct, 3),
            "H3b_served_trips_pct_of_m2": round(h3b_trips_ratio_pct, 3),
            "H3c_pass": bool(h3c_pass),
            "H3c_sobol_h3b_passes": sobol_h3b_passes,
            "H3c_sobol_total": sobol_total,
        },
    }

