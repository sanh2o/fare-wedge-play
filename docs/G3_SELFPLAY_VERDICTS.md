> Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.

# G3 Spatial Self-Play Equilibria & Preregistered `H1–H3` Verdicts

- **Frozen `PREREG_V1.md` SHA-256:** `8c9ff4449eb51e7be6b3255968600d9e02111fa2912640fff533bc801714ca8f` (annotated tag `prereg-v1`)
- **Solvers (`<= 8` CPU threads, Numba-parallelized):** Damped IBR (`calibrated` init), Smoothed Fictitious Play / QRE (`uniform` init), Exponentiated-Gradient / Replicator (`perturbed` init).
- **Data references (relative):** `data/g3_equilibria_central.json`, `data/g3_sobol_64.parquet`, `data/g3_verdicts.json`.

## 1. Preregistered Hypothesis Verdicts (Verbatim Thresholds)

| Hypothesis | Verdict | Observed Metrics vs. Frozen Thresholds |
|---|---|---|
| **`H1`** (Cherry-picking latency) | **`FALSIFIED`** | Wait `P50`: `-10.38%` (req `>= +10.0%`), Outer `P90`: `-26.43%` (req `>= +15.0%`), Driver `$/hr` `IQR`: `9.61 → 9.08` (`widened=False`) |
| **`H2`** (Cap + continuation bonus) | **`FALSIFIED`** | `H2a` (`M3`): IQR cut `86.0%` (req `>= 35%`), trips `100.1%` (`>= 95%`, pass `True`); `H2b` (`M4`): outer wait cut `1.3%` (`>= 8%`), trips `100.8%` (`>= 98%`, pass `False`); `H2c` YMMV overlap: outer `P75` `$29.93` vs. Manhattan `P25` `$33.30` (`pass=False`) |
| **`H3`** (60s batch + open utility) | **`FALSIFIED`** | `H3a` (`M5`): deadhead cut `50.3%` (`>= 12%`), wait `P50` cut `49.5%` (`>= 5%`, pass `True`); `H3b` (`M6`): fare cut `6.2%` (`>= 8%`), driver `$/hr` `P50` lift `+30.6%` (`>= +12%`), trips `111.9%` (`>= 100%`, pass `False`); `H3c` Sobol: **`25/64`** (`>= 48/64`, pass `False`) |

## 2. Central `M1–M6` Equilibrium Comparison & 3-Solver Agreement

| Mechanism | Served/hr | Rider Ex-Tip | Driver `$/hr` P50 (IQR) | Take IQR | Wait P50 (m) | Outer P90 (m) | Deadhead hr | Max 3-Solver Spread |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `M1_ratecard_2019` | `23,615` | `$31.95` | `$30.10` (`$9.61`) | `0.000` | `4.64` | `15.60` | `2,350` | `0.0679%` |
| `M2_upfront_wedge_current` | `25,043` | `$31.49` | `$31.66` (`$9.08`) | `0.301` | `4.16` | `11.48` | `2,156` | `0.1996%` |
| `M3_capped_transparent_split` | `25,074` | `$31.48` | `$32.01` (`$9.08`) | `0.042` | `4.20` | `12.16` | `2,150` | `0.9811%` |
| `M4_deadhead_continuation_bonus` | `25,253` | `$31.42` | `$30.63` (`$8.55`) | `0.041` | `4.22` | `11.49` | `2,138` | `0.3112%` |
| `M5_spatial_batch_60s` | `27,923` | `$30.79` | `$33.95` (`$7.51`) | `0.042` | `2.10` | `5.94` | `1,072` | `0.0000%` |
| `M6_open_utility_flat_fee` | `28,027` | `$29.56` | `$41.34` (`$8.01`) | `0.027` | `2.11` | `5.94` | `1,082` | `0.0000%` |

## 3. 64-Point Sobol Sensitivity Envelopes (`P10 / P50 / P90`)

- **All 64 × 4 runs converged:** `64/64`
- **`H1` pass rate:** `0/64` (wait `P50` Δ: `P10=-13.68%`, `P50=-9.09%`, `P90=+3.11%`)
- **`H3a` (`M5` batch) pass rate:** `64/64` (deadhead cut `P50=+49.86%`, wait `P50` cut `P50=+48.51%`)
- **`H3b` (`M6` flat fee) pass rate:** `25/64` (fare cut `P50=+6.56%`, driver `$/hr` lift `P50=+32.68%`, trips `P50=114.57%`)

> **Commitment to honesty:** Falsified verdicts and sub-criteria above are reported verbatim as frozen in `PREREG_V1.md` without post-hoc threshold adjustment. Any follow-on mechanism redesign belongs strictly to an explicitly labeled `EXPLORATORY` section in Gate G4.
