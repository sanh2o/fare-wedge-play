> Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.

# G4 `EXPLORATORY (Post-PREREG_V1)` Pareto Redesign & `H1` Diagnostic

> **Label:** Strictly **`EXPLORATORY`** — executed **after** Gate G3 evaluated and froze `H1=FALSIFIED`, `H2=FALSIFIED`, `H3=FALSIFIED` under `prereg-v1` (`8c9ff4449eb51e7be6b3255968600d9e02111fa2912640fff533bc801714ca8f`). Never retroactively replaces Gate G3 verdicts.

## 1. Why `M6` Missed the `-8%` Rider-Fare Cut at `fare_markup = 0.95` (Fixed Statutory Floor)

Under baseline `M2_upfront_wedge_current`, statutory government charges & tolls average `$5.42/trip` (`17.2%` of `$31.49` ex-tip fare). Because statutory fees are invariant to platform commission, cutting only `5%` off `base_passenger_fare` yields only `-6.2%` on `rider_ex_tip_mean` once outer-borough trip mix shifts.

## 2. `M6` Zero-Commission + 60s Batch Pareto Surplus-Split Frontier

| Config | Markup | Cont. Wt | Rider Ex-Tip | Fare Cut vs M2 | Driver `$/hr` P50 | Driver Lift | Trips vs M2 | Wait P50 (m) | Passes `H3b`-style? |
|---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| `EXP_M6_mk80_cw45` | `0.80` | `0.45` | `$25.64` | `+18.6%` | `$34.91` | `+10.3%` | `113.4%` | `2.16` | no |
| `EXP_M6_mk80_cw85` | `0.80` | `0.85` | `$25.64` | `+18.6%` | `$34.45` | `+8.8%` | `113.5%` | `2.16` | no |
| `EXP_M6_mk82_cw45` | `0.82` | `0.45` | `$26.16` | `+16.9%` | `$35.78` | `+13.0%` | `113.3%` | `2.16` | YES |
| `EXP_M6_mk82_cw85` | `0.82` | `0.85` | `$26.16` | `+16.9%` | `$35.31` | `+11.5%` | `113.3%` | `2.16` | no |
| `EXP_M6_mk84_cw45` | `0.84` | `0.45` | `$26.68` | `+15.3%` | `$36.65` | `+15.8%` | `113.1%` | `2.15` | YES |
| `EXP_M6_mk84_cw85` | `0.84` | `0.85` | `$26.68` | `+15.3%` | `$36.18` | `+14.3%` | `113.2%` | `2.16` | YES |
| `EXP_M6_mk86_cw45` | `0.86` | `0.45` | `$27.21` | `+13.6%` | `$37.51` | `+18.5%` | `112.9%` | `2.14` | YES |
| `EXP_M6_mk86_cw85` | `0.86` | `0.85` | `$27.20` | `+13.6%` | `$37.05` | `+17.0%` | `113.0%` | `2.15` | YES |
| `EXP_M6_mk88_cw45` | `0.88` | `0.45` | `$27.73` | `+12.0%` | `$38.37` | `+21.2%` | `112.7%` | `2.13` | YES |
| `EXP_M6_mk88_cw85` | `0.88` | `0.85` | `$27.72` | `+12.0%` | `$37.89` | `+19.7%` | `112.8%` | `2.14` | YES |
| `EXP_M6_mk90_cw45` | `0.90` | `0.45` | `$28.26` | `+10.3%` | `$39.22` | `+23.9%` | `112.4%` | `2.12` | YES |
| `EXP_M6_mk90_cw85` | `0.90` | `0.85` | `$28.24` | `+10.3%` | `$38.74` | `+22.4%` | `112.6%` | `2.13` | YES |
| `EXP_M6_mk92_cw45` | `0.92` | `0.45` | `$28.78` | `+8.6%` | `$40.09` | `+26.6%` | `112.2%` | `2.12` | YES |
| `EXP_M6_mk92_cw85` | `0.92` | `0.85` | `$28.77` | `+8.6%` | `$39.57` | `+25.0%` | `112.3%` | `2.12` | YES |
| `EXP_M6_mk95_cw45` | `0.95` | `0.45` | `$29.56` | `+6.2%` | `$41.34` | `+30.6%` | `111.9%` | `2.11` | no |
| `EXP_M6_mk95_cw85` | `0.95` | `0.85` | `$29.55` | `+6.2%` | `$40.82` | `+28.9%` | `112.0%` | `2.12` | no |

**Sweet spot (`combined_score` max among passing configs):** **`EXP_M6_mk92_cw45`** — rider ex-tip fare **`+8.6%`** (`$28.78`), driver `$/active-hr` `P50` **`+26.6%`** (`$40.09/hr`), served trips **`112.2%`** of `M2`, wait `P50` **`2.12 min`** (3-solver verified in `data/g4_exploratory_pareto.json`).

## 3. `H1` Structural Diagnostic — When Does Cherry-Picking Amplify Pickup Wait?

| Driver Reservation Wage | `M1` Wait P50 (m) | `M2` Wait P50 (m) | Δ Wait P50 | Δ Outer P90 | Amplifies Wait? |
|---:|---:|---:|---:|---:|:---:|
| `$24/hr` | `4.64` | `4.16` | `-10.38%` | `-26.41%` | no |
| `$30/hr` | `4.76` | `4.27` | `-10.37%` | `-27.85%` | no |
| `$36/hr` | `4.94` | `4.39` | `-11.24%` | `-27.08%` | no |
| `$42/hr` | `5.13` | `4.62` | `-10.01%` | `-17.85%` | no |
