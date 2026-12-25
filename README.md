# FareWedgePlay (Tier 0)

> Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.

**Interactive Observatory:** [https://sanh2o.github.io/fare-wedge-play/](https://sanh2o.github.io/fare-wedge-play/) · **Working Paper PDF:** [`paper/fare_wedge_play.pdf`](paper/fare_wedge_play.pdf) · **60-Second Brief:** [`docs/EXECUTIVE_BRIEF.md`](docs/EXECUTIVE_BRIEF.md) · **Storyboard:** [`docs/SHORT_60S.md`](docs/SHORT_60S.md) · **Portfolio:** [sanh2o.github.io](https://sanh2o.github.io/)

**FareWedgePlay** is an open-source, preregistered **empirical audit and 3-player spatial equilibrium self-play simulator** of NYC ride-hail upfront-pricing wedges, driver cherry-picking / pickup-latency cascades, January 2025 Manhattan CBD congestion-fee incidence, and batch / zero-commission dispatch mechanisms (`M1–M6`) — calibrated directly to **292,539,009 valid NYC TLC High-Volume For-Hire Vehicle (HVFHV: Uber `HV0003` & Lyft `HV0005`) trip records (`2019–2026`)**, hourly Open-Meteo weather, and audited `SEC EDGAR` `10-K` filings (`UBER`, `LYFT`).

---

## In Plain English: Where Did Your Extra $13 Uber Fare Actually Go?

- **Exact 3-Way Fare Bridge (`2019-05 → 2026-05`, matched May months, Uber `+$13.11` ex-tip):**
  - **`+$5.66` (`43.1%`)** → Platform Net Algorithmic Wedge (`base_passenger_fare - driver_pay`)
  - **`+$5.01` (`38.2%`)** → Driver Gross Pay (`tips` tracked separately)
  - **`+$2.44` (`18.6%`)** → Statutory Taxes & Tolls (**`+$0.50` = `3.8%`** Manhattan CBD congestion fee)
  - *Lyft contrast (`+$8.81`):* **`81.5%`** driver pay, **`16.2%`** statutory fees (`5.1%` CBD), **`2.2%`** platform wedge.
- **Non-Monotonic Within-Corridor Dispersion:** Across `16,246` identical Uber corridors present in all 7 May months, take-rate `IQR` fell from `0.338` (`2019`, heavy IPO subsidies) to `0.189` (`2023`), then **re-widened `+22%` to `0.231` (`2026`)**.
- **Jan 5, 2025 CBD Jump & Heavy-Rain Surge:** Trips paying the CBD fee jumped **`+34.86 pp`** overnight (`0.01% → 34.87%`, avg `$0.523/trip`). In heavy rain (`E4` Uber peak, `+$3.32` base fare), **`56.5%`** reached drivers while **`43.5%`** went to platform wedge (`ΔP90 = +79.9 s`).
- **New to market design?** Open **[Start Here: Plain-English Guide](https://sanh2o.github.io/fare-wedge-play/#tab-guide)** and explore the **[interactive 263-zone NYC map](https://sanh2o.github.io/fare-wedge-play/#tab-map)**.

---

## Honest Preregistered Verdicts (`docs/PREREG_V1.md`, Byte-Identical SHA-256 `8c9ff4449eb51e7b…`)

All 18 central equilibria (`M1–M6` × 3 independent solvers: Damped IBR, Smoothed Fictitious Play / QRE, Exponentiated-Gradient / Replicator) converged at `tol = 1e-7` (cross-solver spread `<= 0.981%`; **`0.000%` on `M5` & `M6`**), with all 4 conservation laws `< 1e-9` and `64/64` Sobol points converged:

| Hypothesis | Verdict | Observed Result vs. Frozen Threshold |
|---|:---:|---|
| **`H1`** Cherry-picking latency (`M2` vs `M1`) | **`FALSIFIED`** | Wait `P50` fell **`-10.32%`** (`4.64m → 4.16m`), outer `P90` fell **`-25.89%`**, driver `$/hr` `IQR` narrowed `$9.60 → $9.09`: peak in-trip offers exceed the `$24/hr` reservation floor. |
| **`H2`** Cap + continuation bonus (`M3`/`M4`) | **`FALSIFIED`** | **`H2a` PASS:** `M3` cuts take-rate `IQR` **`-86.0%`** (`100.1%` trips). `H2b` FAIL: `M4` alone trims outer wait `-1.3%`. `H2c` FAIL: outer `P75` `$29.93` `<` Manhattan `P25` `$33.29`. |
| **`H3`** 60s batch + open utility (`M5`/`M6`) | **`FALSIFIED`** | **`H3a` PASS (`64/64` Sobol):** `M5` cuts deadhead **`-50.3%`** & wait `P50` **`-49.5%`** (`2.10m`). `H3b` narrowly missed `-8%` rider ex-tip fare (`-6.2%`, unchanged statutory fees + `markup=0.95`), despite driver `$/hr` **`+30.6%`** (`$41.34`) & **`111.9%`** trips (`25/64` Sobol). |

---

## `EXPLORATORY (Post-PREREG_V1)` Zero-Commission Pareto Sweet Spot

See [`docs/G4_EXPLORATORY_PARETO.md`](docs/G4_EXPLORATORY_PARETO.md): sweeping `M6` `fare_markup ∈ [0.80, 0.95]` yields **11/16** joint-passing configurations (`>= 8%` rider fare cut, `>= 12%` driver `$/hr` lift, `>= 100%` trips). Example: **`markup = 0.88, cw = 0.45`** cuts rider ex-tip fare **`-12.0%`**, lifts driver `$/active-hr` **`+21.2%`**, and serves **`112.7%`** of `M2` trips.

---

## Repository Contents & Reproducibility

- `src/spatial_core/` — 3-way fare accounting, conservation validators, `YMMV` quantiles, EPSG:2263 zone geometry builder
- `src/spatial_engine/` — Exact NumPy oracle & 8-core Numba parallel 263-zone spatial dispatch kernel (`<= 1.72e-14` parity)
- `src/selfplay/` — 3 independent equilibrium solvers & verbatim `PREREG_V1` evaluator
- `src/redesign/` — `EXPLORATORY` `M6` Pareto frontier & `H1` reservation-wage diagnostic
- `data/` — Compact aggregate JSON/CSV & `zones_263.geojson` (**zero raw dumps or `.parquet` binaries**)
- `docs/` — Byte-identical `PREREG_V1.md`, `G2..G4` reports, `EXECUTIVE_BRIEF.md`, `SHORT_60S.md`
- `paper/` — LaTeX source, 4 vector PDF figures, compiled `fare_wedge_play.pdf`
- `site/` — Zero-CDN, CSP-strict D3 v7 static observatory (GitHub Pages)
- `tests/test_public_release.py` — Standalone verification suite (`pytest -q`, `sha256sum --quiet -c SHA256SUMS`)

```bash
pip install -r requirements.txt
sha256sum --quiet -c SHA256SUMS
pytest -v
```
