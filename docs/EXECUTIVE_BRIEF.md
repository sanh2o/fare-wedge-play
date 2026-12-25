> Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.

# FareWedgePlay — 60-Second Executive Brief

**Question:** Between 2019 and 2026, how much of the rising NYC ride-hail fare went to **platform net wedge**, **driver gross pay**, and **statutory government taxes/tolls** (including the Jan-2025 Manhattan CBD congestion fee) — and can transparent caps, dropoff bonuses, 60-second batching, or flat-fee dispatch beat today's upfront-pricing equilibrium?

## Headline Empirical Numbers (`292,539,009` Real NYC TLC HVFHV Trips · Zero PII)

- **Uber `2019-05 → 2026-05` Exact 3-Way Bridge (`+$13.11` rider ex-tip fare):** **`+$5.66` (`43.1%`)** platform net wedge, **`+$5.01` (`38.2%`)** driver gross pay, **`+$2.44` (`18.6%`)** statutory taxes & tolls (including **`+$0.50` = `3.8%`** Manhattan CBD congestion fee).
- **Lyft `2019-05 → 2026-05` Contrast (`+$8.81`):** **`+$7.19` (`81.5%`)** driver pay, **`+$1.43` (`16.2%`)** statutory fees (`+$0.45` CBD), **`+$0.20` (`2.2%`)** platform wedge (compressed from `31.4%` in 2019 to `22.9%` in 2026).
- **Non-Monotonic Matched-Corridor `IQR` (`16,246` Uber cells):** `0.338` (`2019-05`, `37.4%` subsidized negative-wedge trips) → `0.189` (`2023-05`) → **`0.231` (`2026-05`, `+22%` re-widening)**.
- **Jan 5, 2025 CBD Event Study & Heavy-Rain Shocks:** CBD-fee trip share jumped **`+34.86 pp`** overnight (`0.01% → 34.87%`, avg `$0.523/trip`). In heavy rain (`E4` Uber peak, `+$3.32` base fare), **`56.5%`** reached drivers while **`43.5%`** was captured by the platform wedge (`ΔP50 = +38.5 s`, `ΔP90 = +79.9 s`).
- **SEC EDGAR `10-K` (`2019–2025`):** `UBER` cut S&M intensity `35.6% → 9.4%` (op. margin `-66.1% → +10.7%`); `LYFT` cut S&M `23.5% → 14.8%` (op. margin `-78.0% → -3.2%`).

## Honest Frozen `prereg-v1` Verdicts (All 3 `FALSIFIED`)

| Hypothesis | Verdict | One-Line Structural Takeaway |
|---|:---:|---|
| **`H1`** Cherry-picking latency (`M2` vs `M1`) | **`FALSIFIED`** | Wait `P50` **fell** `-10.3%` (`4.64m → 4.16m`) and outer `P90` fell `-25.9%`: peak in-trip pay sits well above the `$24/hr` reservation wage. |
| **`H2`** Cap + continuation bonus (`M3`/`M4`) | **`FALSIFIED`** | `H2a` **PASS** (`M3` slashes take-rate `IQR` **`-86.0%`** at `100.1%` trips), but `M4` alone trimmed outer wait only `-1.3%` and outer `P75` (`$29.93`) stayed below Manhattan `P25` (`$33.29`). |
| **`H3`** 60s batch + flat-fee utility (`M5`/`M6`) | **`FALSIFIED`** | `H3a` **MASSIVE PASS (`64/64` Sobol):** `M5` cuts deadhead **`-50.3%`** & wait `P50` **`-49.5%`** (`2.10m`). `H3b` narrowly missed the `-8%` rider fare bar (`-6.2%`, unchanged statutory floor + `markup=0.95`), despite driver `$/hr` **`+30.6%`** (`$41.34`) and **`111.9%`** trips (`25/64` Sobol). |

## `EXPLORATORY (Post-PREREG_V1)` Zero-Commission Pareto Sweet Spot

Sweeping `M6` `fare_markup ∈ [0.80, 0.95]` finds **11/16** joint-passing configurations (`fare_cut >= 8%`, `driver_lift >= 12%`, `trips >= 100%`): e.g. at **`mk = 0.92, cw = 0.45`** riders save **`-8.6%`** (`$28.78`), drivers gain **`+26.6%`** (`$40.09/hr`), and trips rise **`+12.2%`**; at **`mk = 0.88, cw = 0.45`** riders save **`-12.0%`** while drivers gain **`+21.2%`**.
