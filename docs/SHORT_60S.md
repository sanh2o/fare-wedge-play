> Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.

# FareWedgePlay — 52-Second Vertical Short Storyboard (`9:16`, `<= 59 s`)

**Title Card:** *Where Did Your Extra $13 Uber Fare Actually Go? (292.5M Real Trips)*
**Target Length:** `52 s` · **Format:** `1080×1920` (kinetic text + Mineral Editorial charts) · **Status:** Script/storyboard only (zero video rendering or upload until owner approval).

| Timestamp | Visual Frame (`#E6E2D9` / `#2A343B` Mineral Editorial) | On-Screen Caption / Narration | Data Anchor |
|---|---|---|---|
| **0:00 – 0:08** | Stacked NYC fare bar rising `+$13.11` (2019 → 2026) splitting into 3 colored blocks. | *"Between 2019 and 2026, the average NYC Uber jumped $13.11 before tip. Here's where every dollar actually went."* | `292.5M` valid TLC HVFHV trips |
| **0:08 – 0:19** | 3-way split pops: `43.1%` Platform (`#C0553A`), `38.2%` Driver (`#1A6B6D`), `18.6%` Taxes/Tolls (`#445B7E`). | *"43% went to Uber's algorithmic cut. 38% went to the driver. 19% went to taxes and tolls — including just 3.8% from Manhattan's new congestion fee."* | Exact bridge residual `6.0e-11` |
| **0:19 – 0:30** | Rain icon + heavy-rain bar split (`+$3.32` surge) + daily Jan-5-2025 CBD cliff (`+34.9 pp`). | *"In heavy rain, riders paid $3.32 more — drivers got $1.88 (56.5%), the app kept $1.45 (43.5%), and waits spiked +80 seconds at the 90th percentile."* | Open-Meteo × TLC `E4` peak |
| **0:30 – 0:42** | Stamp hits: **`H1, H2, H3: FALSIFIED`** followed by `M5` 60-second batch bar crashing from `4.16m → 2.10m`. | *"We locked 3 predictions first — all 3 missed strict bars! Yet 60-second batch matching slashed empty pickup driving in half (−50.3%) in every single sensitivity run."* | `prereg-v1` (`8c9ff444…`), `64/64` Sobol |
| **0:42 – 0:52** | Exploratory `M6` Pareto slider stops at `mk = 0.88` (`−12%` rider, `+21%` driver) + **`YMMV`** badge. | *"Pair 60s batching with a flat daily fee and both sides win — even with fixed taxes unchanged. Averages aren't individual pay: YMMV."* | `EXPLORATORY` `g4_exploratory_pareto.json` |

**End-Card Footer (Mandatory Verbatim):**
> *YMMV (Your Mileage May Vary): aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual earnings, quotes, or legal/financial advice. Zero private user data.*
