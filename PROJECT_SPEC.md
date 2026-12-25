> Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.

# PROJECT_SPEC — FareWedgePlay (Tier 0)

## 1. Objective & Tier 0 Classification
`FareWedgePlay` is a **Tier 0** original research project (alongside `PillarTwoPlay` and `SignalCapPlay`, one step ahead of `GlobalFloodBench`) delivering an open-source, preregistered **empirical audit and 3-player spatial equilibrium self-play simulator** of:

1. Ride-hail **upfront-pricing wedges** and within-corridor take-rate dispersion (`2019–2026`).
2. **Driver cherry-picking & pickup-latency cascades** ("wild-goose-chase" distant dispatches and return-deadhead exposure).
3. **Statutory charge vs. platform wedge incidence**, including the **Jan-2025 Manhattan CBD Congestion Relief Zone fee (`cbd_congestion_fee`)**.
4. Counterfactual **batch clearing & zero-commission dispatch mechanisms** (`M1–M6`).

All empirical cells and equilibrium outcomes report within-cell heterogeneity (**`P10 / P25 / P50 / P75 / P90 / IQR`**) and the fraction of negative-wedge (platform-subsidized) trips.

## 2. Strict 3-Way Accounting Decomposition
Every NYC TLC HVFHV trip (`HV0003` Uber, `HV0005` Lyft) is decomposed identically without conflating government charges with platform take-rate:

1. **Statutory Government & Toll Pass-Throughs:** `sales_tax + bcf + congestion_surcharge + cbd_congestion_fee + airport_fee + tolls`
2. **Driver Gross Payout:** `driver_pay` (`tips` reported separately as a diagnostic)
3. **Platform Net Algorithmic Wedge:** `base_passenger_fare - driver_pay` (tracks both positive take-rate trips and negative platform-subsidized trips)

Exact conservation identity enforced in `main/src/spatial_core/accounting.py`:

```
rider_ex_tip_total == driver_gross_pay + platform_net_wedge + statutory_pass_through
```

## 3. Primary Ground-Truth Datasets (Zero PII, SHA-256 Verified)
- **NYC TLC HVFHV Trip Records (`2019–2026`):** Stratified longitudinal panel (14–16 matched seasonal months, `200M–300M` real trips across `HV0003` & `HV0005`) streamed via 8-thread DuckDB/PyArrow into `263 Taxi Zones × Destination Corridors × Hour-of-Week × Distance Band × Operator × Era` micro-segments.
- **NYC TLC Spatial & Reference Tables:** `taxi_zone_lookup.csv`, `taxi_zones.zip` (`263` polygons), `data_dictionary_trip_records_hvfhs.pdf`, and monthly aggregate reports (`data_reports_monthly.csv`).
- **Open-Meteo Historical Hourly NYC Weather (`2019–2026`):** Hourly precipitation and temperature joined to NYC local timestamps (`America/New_York`).
- **SEC EDGAR `10-K` XBRL `companyfacts`:** `UBER` (`CIK 0001543151`) and `LYFT` (`CIK 0001759509`) `2019–2025` Mobility revenue, cost of revenue, incentive intensity, and operating-margin swing.
- **Open Zero-Commission Priors:** Namma Yatri / ONDC flat daily/per-trip SaaS rules (`0%` commission) and NYC TLC statutory driver minimum-pay utilization formula.

## 4. Core Research Questions & 3-Player Spatial Equilibrium (`M1–M6`)
- **Empirical Audit (`2019 → 2026`):**
  1. Did transitioning from fixed distance/time rate cards (`2019`) to algorithmic upfront fares & driver pay (`2022–2026`) widen within-corridor take-rate `IQR`?
  2. How much of the post-2019 rider-to-driver gap is platform net wedge versus cumulative statutory taxes, surcharges, tolls, and the Jan-2025 Manhattan CBD congestion fee?
  3. During rain shocks and rush-hour peaks, how much of the rider price jump passes through to `driver_pay`, and where does match-to-scene latency break down?
- **3-Player Spatial Self-Play (`Riders × Cherry-Picking/Repositioning Drivers × Platform Rule` across 263 NYC Zones):**
  - `M1_ratecard_2019`: Fixed per-mile/per-minute driver rate card + uniform % commission + greedy nearest-car dispatch.
  - `M2_upfront_wedge_current`: Price-discriminating upfront rider fare + variable driver offer + greedy dispatch with endogenous driver cherry-picking/rejection.
  - `M3_capped_transparent_split`: Hard cap on per-trip % take-rate variance with full split transparency.
  - `M4_deadhead_continuation_bonus`: Automatic shadow-value transfer from low-deadhead to high-deadhead dropoff zones.
  - `M5_spatial_batch_60s`: 60-second spatial bipartite batch clearing to eliminate greedy crisscrossing pickups.
  - `M6_open_utility_flat_fee`: Namma-Yatri-style zero-commission public utility (flat daily SaaS fee + 60s batch clearing + destination-continuation balance).

## 5. Conservation Invariants & Preregistration Preview (`H1–H3`)
Every spatial simulation step is validated by `main/src/spatial_core/conservation.py`:
- `in_trip_hours + pickup_deadhead_hours + cruising_repositioning_hours == active_driver_hours`
- `served_trips + unserved_abandoned_trips + queued_trips == total_arrivals`
- `rider_ex_tip_outlay == driver_gross_pay + platform_net_wedge + statutory_pass_through`
- `sum(drivers_next) == sum(drivers_prev) + entrants - exits`

Hypotheses to be formally frozen at Gate G2 in `main/docs/PREREG_V1.md` (tag `prereg-v1`, using relative `data/` paths with zero local `` literals):
- **H1 (Upfront-Pricing Dispersion):** Within-corridor take-rate `IQR` widened significantly in `E3/E4` relative to `E1` even after controlling for OD corridor, hour-of-week, distance band, and operator.
- **H2 (Congestion-Fee vs. Platform-Wedge Incidence):** Statutory pass-throughs (especially post-Jan-2025 `cbd_congestion_fee`) explain a material, separable share of rider ex-tip cost growth, distinct from platform net wedge shifts.
- **H3 (Batch Clearing & Zero-Commission Pareto Dominance):** `M5_spatial_batch_60s` and `M6_open_utility_flat_fee` reduce pickup deadhead latency and platform wedge under high utilization relative to `M2_upfront_wedge_current` across low/central/high friction regimes.

Negative results and falsifications are first-class deliverables.

## 6. Non-Polemical Neutrality & Median-Reader Accessibility
- Enforced automatically by `main/src/publish_guard.py` (blocks polemics, fraud/illegality accusations, secrets, private data, and missing `YMMV` disclaimers).
- Gate G4 observatory (`127.0.0.1:8797` → `/fare-wedge-play/`) follows `Meta/DESIGN_PREFERENCES.md` (CSP-strict Mid-Tone Mineral Editorial UI, vendored `d3.v7.min.js`) and opens on **"Start Here: Plain-English Guide"** (`#tab-guide`) alongside short-equivalent `EXECUTIVE_BRIEF.md` and `SHORT_60S.md`.

## 7. Execution Gates (`G0–G5`, `method: chat` Approvals)
- **G0 (this run):** Local scaffold, lean `.venv`, `publish_guard.py`, `compute_runner.py` (`MAX_THREADS = 8`), 5-ledger `zerogpu_client.py`, `spatial_core/`, live HTTP audit (`main/SOURCES.md`), docs, `pytest`, local git commit, `Meta/` Tier 0 registration.
- **G1:** Stratified 2019–2026 NYC TLC streaming ingestion, Open-Meteo join, `taxi_zones.zip`, SEC `UBER`/`LYFT` `10-K` parser, and conservation/parity-verified 263-zone spatial matching + deadhead engine (exact NumPy vs. 8-core Numba).
- **G2:** Empirical 2019 → 2026 wedge/tax/rain audit (`G2_EMPIRICAL_WEDGE_AUDIT.md`), baseline calibration (`< 1.0%` L1 error), and frozen `main/docs/PREREG_V1.md` (`prereg-v1`).
- **G3:** 3-solver spatial self-play equilibria & 64-point Sobol sensitivity sweep (`<= 8` cores) across `M1–M6` and honest `H1–H3` evaluation.
- **G4:** Optional post-`PREREG_V1` `EXPLORATORY` Pareto redesign, `EXECUTIVE_BRIEF.md` + `SHORT_60S.md`, Tectonic LaTeX/PDF working paper, and owner-only FrontDoor observatory (`127.0.0.1:8797` → `/fare-wedge-play/`).
- **G5:** Public Tier 0 release (`sanh2o/fare-wedge-play`, GitHub Pages, `tier-0` topic, `sanh2o/sanh2o` README, public `sanh2o.github.io` tile) only after explicit owner approval.
