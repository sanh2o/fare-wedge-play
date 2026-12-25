> Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.

# G2 Empirical Wedge Audit (`2019–2026`, `292.5M` Real NYC TLC HVFHV Trips)

- **Generated (UTC):** `2026-12-25T06:14:47.149837+00:00`
- **Valid Trips Audited:** **`292,539,009`** (Uber `HV0003` & Lyft `HV0005`, 16 matched months `2019-02` → `2026-05`)
- **Data References (relative):** `data/monthly_era_summary.parquet`, `data/panel_corridor_microsegments.parquet`, `data/panel_od_263x263.parquet`, `data/panel_weather_shocks.parquet`, `data/panel_daily_cbd_transition.parquet`, `data/sec_financials_2019_2025.parquet`

## 1. Exact 3-Way Fare Bridge (`2019-05 → 2026-05`, Matched May Months)

| Operator | Δ Rider Ex-Tip | Δ Driver Pay (% of Δ) | Δ Platform Wedge (% of Δ) | Δ Statutory Fees (% of Δ) | CBD Fee Sub-Share | Residual |
|---|---:|---:|---:|---:|---:|---:|
| Uber (`HV0003`) | `+$13.11` | `+$5.01` (`38.2%`) | `+$5.66` (`43.1%`) | `+$2.44` (`18.6%`) | `+$0.50` (`3.8%`) | `6.0e-11` |
| Lyft (`HV0005`) | `+$8.81` | `+$7.19` (`81.5%`) | `+$0.20` (`2.2%`) | `+$1.43` (`16.2%`) | `+$0.45` (`5.1%`) | `6.6e-11` |

### Matched May Series — Uber (`HV0003`)

| Month | Era | Trips | Rider Ex-Tip | Driver Pay | Platform Wedge | Statutory (CBD) | Agg Take % | P50 Take | Take IQR | Neg Wedge % | Wait P50 (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `2019-05` | `E1` | `15,413,698` | `$19.63` | `$15.68` | `$0.69` | `$3.26` (`$0.00`) | `4.2%` | `0.093` | `0.356` | `37.6%` | `252` |
| `2021-05` | `E2` | `10,425,807` | `$25.31` | `$17.62` | `$3.43` | `$4.26` (`$0.00`) | `16.3%` | `0.183` | `0.221` | `17.9%` | `319` |
| `2022-05` | `E3` | `12,759,229` | `$29.40` | `$19.48` | `$4.75` | `$5.17` (`$0.00`) | `19.6%` | `0.206` | `0.208` | `13.7%` | `296` |
| `2023-05` | `E3` | `13,695,875` | `$29.33` | `$19.25` | `$5.02` | `$5.06` (`$0.00`) | `20.7%` | `0.231` | `0.216` | `12.9%` | `251` |
| `2024-05` | `E3` | `14,909,049` | `$30.29` | `$19.36` | `$5.85` | `$5.08` (`$0.00`) | `23.2%` | `0.248` | `0.261` | `11.5%` | `230` |
| `2025-05` | `E4` | `14,319,820` | `$32.14` | `$20.34` | `$6.27` | `$5.53` (`$0.50`) | `23.6%` | `0.259` | `0.306` | `16.3%` | `252` |
| `2026-05` | `E4` | `14,654,485` | `$32.74` | `$20.70` | `$6.35` | `$5.70` (`$0.50`) | `23.5%` | `0.243` | `0.280` | `15.7%` | `261` |

## 2. Matched Within-Corridor Take-Rate Dispersion (`IQR` Trajectory)

Restricting strictly to identical `(pu_zone, do_macro_region, hour_block, is_weekend, dist_band)` cells present in **all 7 May months**: Uber **`16,246`** matched cells (min `50` trips/cell), Lyft **`9,742`** matched cells.

| Month | Uber Weighted Cell IQR | Uber Neg-Wedge % | Lyft Weighted Cell IQR | Lyft Neg-Wedge % |
|---|---:|---:|---:|---:|
| `2019-05` | `0.338` | `37.4%` | `0.484` | `7.3%` |
| `2021-05` | `0.229` | `18.0%` | `0.203` | `9.6%` |
| `2022-05` | `0.207` | `13.7%` | `0.196` | `8.3%` |
| `2023-05` | `0.189` | `12.8%` | `0.167` | `10.3%` |
| `2024-05` | `0.197` | `11.3%` | `0.164` | `5.5%` |
| `2025-05` | `0.226` | `15.9%` | `0.179` | `9.9%` |
| `2026-05` | `0.231` | `15.5%` | `0.176` | `7.2%` |

> **Empirical finding (non-monotonic dispersion):** On identical Uber corridors, within-cell take-rate `IQR` was widest in `2019-05` (heavy IPO-era negative-wedge rider/driver subsidies), compressed sharply in `2021-05` and `2022-05`, and then **re-widened substantially during the `2022 → 2025` upfront-pricing transition** even as negative-wedge subsidies stabilized well below 2019 levels.

## 3. Jan 5, 2025 Manhattan CBD Congestion Relief Zone Event Study

- **Pre-launch (`2024-12-15..2025-01-04`):** CBD-fee trip share **`0.01%`**, avg CBD fee `$0.000`, total statutory `$4.762`, platform wedge `$5.429`.
- **Post-launch (`2025-01-05..2025-01-31`):** CBD-fee trip share **`34.87%`** (`+34.86 pp`), avg CBD fee `$0.523` (`+$0.523`), total statutory `$5.067` (`+$0.305`), platform wedge `$5.353` (`-0.076`).

## 4. Rain-Shock Pass-Through & Pickup Latency (`E4`, Uber Peak)

- **Heavy rain vs. dry:** `Δbase_fare = +$3.32`, `Δdriver_pay = +$1.88` (**`56.5%`** marginal pass-through), `Δplatform_wedge = +$1.45` (**`43.5%`** marginal capture).
- **Pickup wait blowup:** `ΔP50 = +38.5 s`, `ΔP90 = +79.9 s`.

## 5. Single-Pass Baseline Calibration (`< 1.0%` L1 / Relative Error Gate)

No Gate G3 self-play equilibrium sweeps or `M3–M6` counterfactuals executed prior to freezing `PREREG_V1.md`.

| Slice | Borough L1 Err | Take-Rate Rel Err | Take-Rate IQR Rel Err | Wait P50 Rel Err | Max Cons. Residual |
|---|---:|---:|---:|---:|---:|
| `E4_HV0003_peak1` | `0.362%` | `0.007%` | `0.003%` | `0.149%` | `1.82e-12` |
| `E4_HV0003_peak0` | `0.222%` | `0.006%` | `0.003%` | `0.261%` | `5.68e-14` |
| `E1_HV0003_peak1` | `0.302%` | `0.000%` | `100.000%` | `0.061%` | `2.84e-14` |

Calibrated `E4_HV0003_peak1` baseline parameters: `commission_rate=0.233332`, `take_rate_dispersion_sigma=0.214016`, `greedy_pickup_coeff=4.813101`.
