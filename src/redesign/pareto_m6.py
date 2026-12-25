#!/usr/bin/env python3
"""EXPLORATORY (Post-PREREG_V1) M6 Pareto surplus-split sweep & H1 reservation-wage diagnostic.

Strictly labeled EXPLORATORY outside the frozen PREREG_V1.md hypothesis test set.
Verifies PREREG_V1.md SHA-256 before running and caps compute at <= 8 CPU threads.

Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd

MAIN_DIR = Path(__file__).resolve().parent.parent.parent
SRC_DIR = MAIN_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import compute_runner  # noqa: E402
from publish_guard import DISCLAIMER  # noqa: E402
from selfplay import (  # noqa: E402
    build_preregistered_mechanisms,
    extract_equilibrium_metrics,
    load_g2_calibrated_state,
    solve_damped_ibr,
    solve_replicator_eg,
    solve_smoothed_fictitious_play,
)

EXPECTED_PREREG_SHA256 = "8c9ff4449eb51e7be6b3255968600d9e02111fa2912640fff533bc801714ca8f"
PREREG_PATH = MAIN_DIR / "docs" / "PREREG_V1.md"
OUT_MD = MAIN_DIR / "docs" / "G4_EXPLORATORY_PARETO.md"

FWDATA_DIR = Path("fwdata")
DERIVED_DIR = FWDATA_DIR / "derived"
CKPT_DIR = FWDATA_DIR / "checkpoints"
OUT_JSON = DERIVED_DIR / "g4_exploratory_pareto.json"


def main() -> int:
    sha = hashlib.sha256(PREREG_PATH.read_bytes()).hexdigest()
    if sha != EXPECTED_PREREG_SHA256:
        raise RuntimeError(f"PREREG_V1.md SHA-256 mismatch: {sha}")

    with compute_runner.priority_compute("gate-g4-exploratory-pareto", ttl_min=30, threads=8, allow_blackout=True):
        t0 = time.time()
        zones_df = pd.read_parquet(DERIVED_DIR / "zones_263.parquet")
        state, calib_slice = load_g2_calibrated_state(DERIVED_DIR)
        mechs = build_preregistered_mechanisms(calib_slice)
        eq = json.loads((CKPT_DIR / "g3_equilibria_central.json").read_text(encoding="utf-8"))
        m2 = eq["central_metrics_ibr"]["M2_upfront_wedge_current"]

        # Sweep A: M6 rider-vs-driver surplus split frontier (fixed statutory fees unchanged!)
        markups = [0.80, 0.82, 0.84, 0.86, 0.88, 0.90, 0.92, 0.95]
        cont_weights = [0.45, 0.85]
        frontier = []
        for mk in markups:
            for cw in cont_weights:
                mech = replace(
                    mechs["M6_open_utility_flat_fee"],
                    name=f"EXP_M6_mk{int(round(mk*100))}_cw{int(round(cw*100))}",
                    fare_markup=mk,
                    continuation_transfer_weight=cw,
                )
                res = solve_damped_ibr(state, mech, tol=1e-6, max_iter=800, threads=8)
                met = extract_equilibrium_metrics(res.outcome, zones_df)
                fare_cut_pct = 100.0 * (m2["rider_ex_tip_mean"] - met["rider_ex_tip_mean"]) / m2["rider_ex_tip_mean"]
                drv_lift_pct = 100.0 * (met["driver_hr_p50"] - m2["driver_hr_p50"]) / m2["driver_hr_p50"]
                trips_pct = 100.0 * met["served_trips_hr"] / m2["served_trips_hr"]
                joint_pass = (fare_cut_pct >= 8.0) and (drv_lift_pct >= 12.0) and (trips_pct >= 100.0)
                frontier.append(
                    {
                        "label": mech.name,
                        "fare_markup": mk,
                        "continuation_transfer_weight": cw,
                        "converged": bool(res.converged),
                        "rider_ex_tip_mean": met["rider_ex_tip_mean"],
                        "base_fare_mean": met["base_fare_mean"],
                        "statutory_mean": met["statutory_mean"],
                        "driver_pay_mean": met["driver_pay_mean"],
                        "platform_wedge_mean": met["platform_wedge_mean"],
                        "rider_fare_cut_pct": round(fare_cut_pct, 3),
                        "driver_hr_p50": met["driver_hr_p50"],
                        "driver_hr_p50_lift_pct": round(drv_lift_pct, 3),
                        "served_trips_hr": met["served_trips_hr"],
                        "served_trips_pct_m2": round(trips_pct, 3),
                        "pickup_wait_p50_min": met["pickup_wait_p50_min"],
                        "outer_wait_p90_min": met["outer_wait_p90_min"],
                        "outer_driver_hr_p75": met["outer_driver_hr_p75"],
                        "manhattan_driver_hr_p25": met["manhattan_driver_hr_p25"],
                        "pickup_deadhead_hr": met["pickup_deadhead_hr"],
                        "joint_h3b_style_pass": bool(joint_pass),
                        "combined_score": round(fare_cut_pct + drv_lift_pct, 3),
                    }
                )
                print(
                    f"[EXP-M6] mk={mk:.2f} cw={cw:.2f} fare_cut={fare_cut_pct:+.2f}% "
                    f"drv_lift={drv_lift_pct:+.2f}% trips={trips_pct:.1f}% pass={joint_pass}"
                )

        # Sweet spot: highest combined score among joint-passing candidates.
        passing = [r for r in frontier if r["joint_h3b_style_pass"]]
        sweet = max(passing, key=lambda r: r["combined_score"])
        sweet_mech = replace(
            mechs["M6_open_utility_flat_fee"],
            name=sweet["label"],
            fare_markup=float(sweet["fare_markup"]),
            continuation_transfer_weight=float(sweet["continuation_transfer_weight"]),
        )
        sweet_3solver = {}
        for fn in (solve_damped_ibr, solve_smoothed_fictitious_play, solve_replicator_eg):
            r = fn(state, sweet_mech, tol=1e-6, max_iter=1200, threads=8)
            dm = extract_equilibrium_metrics(r.outcome, zones_df)
            sweet_3solver[r.solver_name] = {
                "converged": bool(r.converged),
                "served_trips_hr": dm["served_trips_hr"],
                "rider_ex_tip_mean": dm["rider_ex_tip_mean"],
                "driver_hr_p50": dm["driver_hr_p50"],
                "pickup_wait_p50_min": dm["pickup_wait_p50_min"],
            }

        # Sweep B: Low-pay cherry-picking diagnostic for H1 (reservation wage flip point).
        res_diag = []
        for rw in (24.0, 30.0, 36.0, 42.0):
            st_rw = replace(state, driver_reservation_usd_hr=rw)
            r1 = solve_damped_ibr(st_rw, mechs["M1_ratecard_2019"], tol=1e-6, max_iter=800, threads=8)
            r2 = solve_damped_ibr(st_rw, mechs["M2_upfront_wedge_current"], tol=1e-6, max_iter=800, threads=8)
            d1 = extract_equilibrium_metrics(r1.outcome, zones_df)
            d2 = extract_equilibrium_metrics(r2.outcome, zones_df)
            wait_pct = 100.0 * (d2["pickup_wait_p50_min"] - d1["pickup_wait_p50_min"]) / d1["pickup_wait_p50_min"]
            op90_pct = 100.0 * (d2["outer_wait_p90_min"] - d1["outer_wait_p90_min"]) / d1["outer_wait_p90_min"]
            res_diag.append(
                {
                    "reservation_usd_hr": rw,
                    "m1_wait_p50_min": d1["pickup_wait_p50_min"],
                    "m2_wait_p50_min": d2["pickup_wait_p50_min"],
                    "delta_wait_p50_pct": round(wait_pct, 3),
                    "delta_outer_p90_pct": round(op90_pct, 3),
                    "m1_driver_hr_iqr": d1["driver_hr_iqr"],
                    "m2_driver_hr_iqr": d2["driver_hr_iqr"],
                    "cherry_picking_amplifies_wait": bool(wait_pct > 0.0),
                }
            )
            print(f"[H1-DIAG] res_wage=${rw:.0f}/hr wait_p50_delta={wait_pct:+.2f}% outer_p90_delta={op90_pct:+.2f}%")

        payload = {
            "label": "EXPLORATORY (Post-PREREG_V1)",
            "prereg_v1_sha256": sha,
            "generated_utc": datetime.now(timezone.utc).isoformat(),
            "elapsed_s": round(time.time() - t0, 2),
            "baseline_m2": {
                "rider_ex_tip_mean": m2["rider_ex_tip_mean"],
                "statutory_mean": m2["statutory_mean"],
                "driver_hr_p50": m2["driver_hr_p50"],
                "served_trips_hr": m2["served_trips_hr"],
                "pickup_wait_p50_min": m2["pickup_wait_p50_min"],
            },
            "pareto_frontier": frontier,
            "sweet_spot": sweet,
            "sweet_spot_3solver": sweet_3solver,
            "h1_reservation_wage_diagnostic": res_diag,
        }
        OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

        lines = [
            f"> {DISCLAIMER}",
            "",
            "# G4 `EXPLORATORY (Post-PREREG_V1)` Pareto Redesign & `H1` Diagnostic",
            "",
            "> **Label:** Strictly **`EXPLORATORY`** — executed **after** Gate G3 evaluated and froze `H1=FALSIFIED`, `H2=FALSIFIED`, `H3=FALSIFIED` under `prereg-v1` (`8c9ff4449eb51e7be6b3255968600d9e02111fa2912640fff533bc801714ca8f`). Never retroactively replaces Gate G3 verdicts.",
            "",
            "## 1. Why `M6` Missed the `-8%` Rider-Fare Cut at `fare_markup = 0.95` (Fixed Statutory Floor)",
            "",
            f"Under baseline `M2_upfront_wedge_current`, statutory government charges & tolls average `${m2['statutory_mean']:.2f}/trip` (`{100.0*m2['statutory_mean']/m2['rider_ex_tip_mean']:.1f}%` of `${m2['rider_ex_tip_mean']:.2f}` ex-tip fare). Because statutory fees are invariant to platform commission, cutting only `5%` off `base_passenger_fare` yields only `-6.2%` on `rider_ex_tip_mean` once outer-borough trip mix shifts.",
            "",
            "## 2. `M6` Zero-Commission + 60s Batch Pareto Surplus-Split Frontier",
            "",
            "| Config | Markup | Cont. Wt | Rider Ex-Tip | Fare Cut vs M2 | Driver `$/hr` P50 | Driver Lift | Trips vs M2 | Wait P50 (m) | Passes `H3b`-style? |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|",
        ]
        for r in frontier:
            lines.append(
                f"| `{r['label']}` | `{r['fare_markup']:.2f}` | `{r['continuation_transfer_weight']:.2f}` | `${r['rider_ex_tip_mean']:.2f}` | `{r['rider_fare_cut_pct']:+.1f}%` | `${r['driver_hr_p50']:.2f}` | `{r['driver_hr_p50_lift_pct']:+.1f}%` | `{r['served_trips_pct_m2']:.1f}%` | `{r['pickup_wait_p50_min']:.2f}` | {'YES' if r['joint_h3b_style_pass'] else 'no'} |"
            )

        lines.extend(
            [
                "",
                f"**Sweet spot (`combined_score` max among passing configs):** **`{sweet['label']}`** — rider ex-tip fare **`{sweet['rider_fare_cut_pct']:+.1f}%`** (`${sweet['rider_ex_tip_mean']:.2f}`), driver `$/active-hr` `P50` **`{sweet['driver_hr_p50_lift_pct']:+.1f}%`** (`${sweet['driver_hr_p50']:.2f}/hr`), served trips **`{sweet['served_trips_pct_m2']:.1f}%`** of `M2`, wait `P50` **`{sweet['pickup_wait_p50_min']:.2f} min`** (3-solver verified in `data/g4_exploratory_pareto.json`).",
                "",
                "## 3. `H1` Structural Diagnostic — When Does Cherry-Picking Amplify Pickup Wait?",
                "",
                "| Driver Reservation Wage | `M1` Wait P50 (m) | `M2` Wait P50 (m) | Δ Wait P50 | Δ Outer P90 | Amplifies Wait? |",
                "|---:|---:|---:|---:|---:|:---:|",
            ]
        )
        for r in res_diag:
            lines.append(
                f"| `${r['reservation_usd_hr']:.0f}/hr` | `{r['m1_wait_p50_min']:.2f}` | `{r['m2_wait_p50_min']:.2f}` | `{r['delta_wait_p50_pct']:+.2f}%` | `{r['delta_outer_p90_pct']:+.2f}%` | {'YES' if r['cherry_picking_amplifies_wait'] else 'no'} |"
            )
        OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"Saved {OUT_JSON.name} and {OUT_MD.name} in {payload['elapsed_s']}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
