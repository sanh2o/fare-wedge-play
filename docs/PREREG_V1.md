> Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.

# PREREG_V1 — Preregistered Experimental Protocol (`FareWedgePlay`, Tier 0)

**Status:** FROZEN prior to Gate G3 spatial self-play sweeps (local annotated git tag: `prereg-v1`).  
**Date:** `2026-12-25` · **Hard CPU cap:** `<= 8` threads (`compute_runner.MAX_THREADS = 8`).  
**Anchored inputs (relative paths only):**
- `data/g2_empirical_audit.json`
- `data/g2_baseline_calibration.json`
- `data/monthly_era_summary.parquet`
- `data/panel_corridor_microsegments.parquet`
- `data/panel_od_263x263.parquet`
- `data/panel_weather_shocks.parquet`
- `data/panel_daily_cbd_transition.parquet`
- `data/sec_financials_2019_2025.parquet`

> **Pre-freeze discipline disclosure:** Gate G2 performed only descriptive empirical aggregation over `292,539,009` valid NYC TLC HVFHV trips (`2019-02` → `2026-05`) and single-pass baseline calibration of `M2_upfront_wedge_current` (`E4` peak & off-peak) and `M1_ratecard_2019` (`E1` peak) to `< 1.0%` L1/relative error (`data/g2_baseline_calibration.json`). **Zero** Gate G3 multi-solver equilibrium iterations, **zero** `M3–M6` counterfactual evaluations, and **zero** 64-point Sobol sensitivity sweeps were executed prior to freezing this document.

---

## 1. Endogenous Three-Player Spatial Game Specification (Gate G3)

Across all `263` NYC Taxi Zones calibrated to `E4_cbd_congestion_2025_2026` Uber (`HV0003`) weekday peak (`peak_flag = 1`), using the steady-state calibrated `fleet_by_zone`, latent `demand_od`, `commission_rate`, `take_rate_dispersion_sigma`, and `greedy_pickup_coeff` stored in `data/g2_baseline_calibration.json`:

### Strategic Players
1. **Player 1 — Riders (Elastic OD Demand):** Given `(base_fare_od + statutory_od)` and origin pickup wait `pickup_wait_min_i`, choose to request or abandon (`served_od + abandoned_od + queued_od == latent_arrivals_od`).
2. **Player 2 — Drivers Across 263 Zones (Cherry-Picking + Repositioning):** Endogenously accept/reject offered trips based on net effective `$/hr` plus destination continuation value `continuation_value[j]` minus reservation wage, and reposition idle capacity via logit choice across zones conserving exact fleet mass (`sum(fleet_next) == sum(fleet_by_zone)`).
3. **Player 3 — Platform Dispatch & Pricing Rule (`M1–M6`):**
   - `M1_ratecard_2019`: Uniform `%` commission (`take_rate_dispersion_sigma = 0`), lower cherry-picking sensitivity (`0.04`), greedy nearest-car dispatch.
   - `M2_upfront_wedge_current`: Calibrated `E4` baseline upfront wedge (`commission_rate`, `take_rate_dispersion_sigma`), endogenous cherry-picking (`0.18`), greedy dispatch.
   - `M3_capped_transparent_split`: Hard `25%` take-rate cap with compressed dispersion (`sigma = 0.03`), full split transparency, greedy dispatch.
   - `M4_deadhead_continuation_bonus`: Automatic shadow-value transfer (`weight = 0.50`) from high-continuation to low-continuation dropoff zones, greedy dispatch.
   - `M5_spatial_batch_60s`: 60-second spatial bipartite batch clearing (`batch_window_sec = 60`, adding `0.5 min` batch hold overhead while thickening the matching pool).
   - `M6_open_utility_flat_fee`: Namma-Yatri-style zero-commission flat daily SaaS fee (`$2/day` amortized over `14` trips/day), 60-second batch clearing, and destination-continuation transfer (`weight = 0.45`).

### Three Independent Equilibrium Solvers (`<= 8` CPU Threads, Numba-Accelerated)
To prevent single-solver artifacts, every central `M1–M6` mechanism is solved to a fixed point `(fleet_by_zone, continuation_value)` using **three independent algorithms**:
1. **Damped Iterated Best Response (IBR)**
2. **Smoothed Fictitious Play / Quantal Response Equilibrium (QRE)**
3. **Exponentiated-Gradient / Replicator Spatial Flow Dynamics**

**Convergence target:** relative `L1` fleet & continuation step residual `< 1e-4` (with cross-solver outcome agreement `< 1.0%` reported explicitly, including any non-convergence or multiplicity).

### Strict Conservation Invariants (Verified on Every Equilibrium)
- `in_trip_hours + pickup_deadhead_hours + cruising_repositioning_hours == active_driver_hours`
- `served_trips + unserved_abandoned_trips + queued_trips == total_arrivals`
- `rider_ex_tip_outlay == driver_gross_pay + platform_net_wedge + statutory_pass_through`
- `sum(drivers_next) == sum(drivers_prev)`

### Sensitivity Grid (`64`-Point Sobol Quasi-Random Sequence)
Swept jointly across `6` structural parameters:
1. `cherry_pick_sensitivity ∈ [0.06, 0.30]`
2. `price_elasticity ∈ [0.25, 0.75]`
3. `wait_elasticity ∈ [0.03, 0.12]`
4. `batch_thickening_coeff ∈ [0.015, 0.090]`
5. `target_utilization ∈ [0.55, 0.80]`
6. `idle_reposition_share ∈ [0.30, 0.80]`

---

## 2. Primary Preregistered Hypotheses & Explicit Falsification Rules

### `H1` — Cherry-Picking & Wild-Goose-Chase Latency Amplification (`M2` vs. `M1`)
Comparing calibrated `E4` peak equilibrium under **`M2_upfront_wedge_current`** vs. **`M1_ratecard_2019`** (matched `E4` demand, fleet, and aggregate take-rate, isolating cherry-picking & dispersion):
- **Pass criteria (ALL required):**
  1. Weighted median pickup wait (`P50`) increases by **`>= 10.0%`** under `M2` relative to `M1`.
  2. Outer-borough (`Brooklyn`, `Queens`, `Bronx`, `Staten Island`) `P90` pickup wait increases by **`>= 15.0%`** under `M2` relative to `M1`.
  3. Cross-zone driver `$/active-hr` `IQR` strictly widens under `M2` relative to `M1`.
- **Falsification rule:** Falsified if either wait threshold fails or driver spatial `IQR` does not widen.

### `H2` — Transparent Take-Rate Cap & Continuation-Bonus Trade-offs (`M3`/`M4` vs. `M2`)
Under calibrated `E4` peak equilibrium:
- **`(H2a)` Transparent cap (`M3_capped_transparent_split` vs. `M2`):** Within-market take-rate `IQR` falls by **`>= 35.0%`** while retaining **`>= 95.0%`** of `M2` served trips.
- **`(H2b)` Continuation bonus (`M4_deadhead_continuation_bonus` vs. `M2`):** Outer-borough `P50` pickup wait falls by **`>= 8.0%`** while keeping total served trips **`>= 98.0%`** of `M2`.
- **`(H2c)` Mandatory `YMMV` spatial overlap:** Under `M4`, outer-borough driver `$/active-hr` `P75` strictly exceeds Manhattan driver `$/active-hr` `P25` (`P75_outer > P25_manhattan`).
- **Falsification rule:** Falsified if any of `(H2a)`, `(H2b)`, or `(H2c)` fails under central calibration.

### `H3` — 60s Spatial Batch Clearing & Open-Utility Flat-Fee Dominance (`M5`/`M6` vs. `M2`)
Under calibrated `E4` peak equilibrium:
- **`(H3a)` Spatial batch clearing (`M5_spatial_batch_60s` vs. `M2`):** Aggregate pickup deadhead hours fall by **`>= 12.0%`** AND weighted `P50` pickup wait (net of the `0.5 min` batch hold overhead) falls by **`>= 5.0%`**.
- **`(H3b)` Open-utility flat-fee dominance (`M6_open_utility_flat_fee` vs. `M2`):** Simultaneously cuts mean rider ex-tip fare by **`>= 8.0%`**, lifts driver median `$/active-hr` by **`>= 12.0%`**, and serves **`>= 100.0%`** of `M2` trips.
- **`(H3c)` Sobol robustness:** Joint `(H3b)` holds across **`>= 48 / 64` (`>= 75%`)** of the Sobol sensitivity grid.
- **Falsification rule:** Falsified if `(H3a)`, `(H3b)`, or `(H3c)` fails (for example, if the 30-second batch hold outweighs spatial thickening on `P50` wait in outer zones).

---

## 3. Reporting Commitments, Negative Results & Scope Limits
1. **Negative results are first-class:** Any falsified hypothesis, solver divergence, or empirical non-monotonicity (such as `2019` IPO-subsidy `IQR` exceeding `2026` `IQR`) is reported verbatim without post-hoc threshold tuning.
2. **Deviation discipline:** Any mechanism redesign or Pareto sweep run after inspecting Gate G3 outcomes is strictly labeled `EXPLORATORY` outside this preregistered test set.
3. **Neutrality & zero private data:** Mandatory `YMMV` disclaimer on all docs, paper, and UI; zero polemics or accusations of illegality/fraud; strictly public aggregate/official data.
