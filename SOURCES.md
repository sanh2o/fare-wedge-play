> Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.

# SOURCES — FareWedgePlay Live Public Source Audit (Gate G0)

- **Checked (UTC):** `2026-12-25T05:50:06.091225+00:00`
- **Status:** `15/15` verified HTTP `200`/`206`
- **Total probe bytes saved in `data/probes/`:** `1,696,688` bytes (`1.62 MB` < `4.00 MB` Gate G0 cap)
- **Privacy:** Zero PII, zero private user data, zero Range headers sent to SEC EDGAR.

| ID | Status | Saved Bytes | Remote Size | Validation | SHA-256 (prefix) | License |
|---|---:|---:|---:|---|---|---|
| `tlc_hvfhv_2019_02` | `206 OK` | `98,304` | `513,054,623 B` | PAR1 magic=True, footer_len=12920 B, core_cols=18/18, cbd_congestion_fee=False (expected False) | `b9bce2d6c2e2c517` | NYC Open Data / TLC Public Trip Records |
| `tlc_hvfhv_2021_06` | `206 OK` | `98,304` | `394,114,750 B` | PAR1 magic=True, footer_len=12983 B, core_cols=18/18, cbd_congestion_fee=False (expected False) | `34fb38fb16103a9e` | NYC Open Data / TLC Public Trip Records |
| `tlc_hvfhv_2023_06` | `206 OK` | `98,304` | `498,799,838 B` | PAR1 magic=True, footer_len=4545 B, core_cols=18/18, cbd_congestion_fee=False (expected False) | `4e2b7e0133ca1f4c` | NYC Open Data / TLC Public Trip Records |
| `tlc_hvfhv_2024_06` | `206 OK` | `98,304` | `484,417,715 B` | PAR1 magic=True, footer_len=39907 B, core_cols=18/18, cbd_congestion_fee=False (expected False) | `01734afc011f2966` | NYC Open Data / TLC Public Trip Records |
| `tlc_hvfhv_2025_01` | `206 OK` | `98,304` | `491,076,642 B` | PAR1 magic=True, footer_len=58192 B, core_cols=18/18, cbd_congestion_fee=True (expected True) | `377a96ba6d0e32ca` | NYC Open Data / TLC Public Trip Records |
| `tlc_hvfhv_2026_09` | `206 OK` | `98,304` | `509,720,685 B` | PAR1 magic=True, footer_len=65424 B, core_cols=18/18, cbd_congestion_fee=True (expected True) | `a96d2c8fd4f814a1` | NYC Open Data / TLC Public Trip Records |
| `tlc_zone_lookup` | `200 OK` | `12,331` | `12,331 B` | CSV header valid, 265 zone rows | `1a99e105092230f8` | NYC Open Data / TLC Public Reference |
| `tlc_zones_zip` | `206 OK` | `65,536` | `1,022,574 B` | ZIP PK\x03\x04 magic=True, remote_size=1022574 B | `3c7c0121758dc577` | NYC Open Data / TLC Public Reference |
| `tlc_hvfhs_dictionary_pdf` | `200 OK` | `117,347` | `117,347 B` | PDF magic=True, 117347 B | `5458c35b4cb989c6` | NYC TLC Public Documentation |
| `tlc_monthly_reports_csv` | `200 OK` | `79,774` | `streamed` | CSV header valid, 908 data rows in probe | `47fa867bf3a72416` | NYC TLC Public Aggregate Reports |
| `open_meteo_nyc_sample` | `200 OK` | `3,566` | `streamed` | Complete Open-Meteo JSON, 72 hourly records | `afb4625a22b13233` | CC BY 4.0 (Open-Meteo historical weather archive) |
| `sec_uber_companyfacts` | `200 OK` | `262,144` | `streamed` | SEC JSON prefix valid (NO Range header), contains 'Uber Technologies' | `805e6e4d45c82230` | Public domain (US SEC EDGAR) |
| `sec_lyft_companyfacts` | `200 OK` | `262,144` | `streamed` | SEC JSON prefix valid (NO Range header), contains 'Lyft' | `7a77ce03540fbf18` | Public domain (US SEC EDGAR) |
| `sec_uber_submissions` | `200 OK` | `163,626` | `streamed` | SEC JSON prefix valid (NO Range header), contains '0001543151' | `1c6dc2860431e97b` | Public domain (US SEC EDGAR) |
| `sec_lyft_submissions` | `200 OK` | `140,396` | `streamed` | SEC JSON prefix valid (NO Range header), contains '0001759509' | `b0c93226c11f01e6` | Public domain (US SEC EDGAR) |

## Institutional & Open-Protocol Parameter Priors (G1–G3 Calibration)

1. **Namma Yatri / ONDC Zero-Commission Dispatch Rules:** Published open-protocol SaaS fee schedule (`0%` per-trip commission take-rate; flat daily or capped per-trip software fee, parameterized as `DEFAULT_OPEN_UTILITY_DAILY_SAAS_USD` for `M6_open_utility_flat_fee`).
2. **NYC TLC Statutory HVFHV Driver Minimum-Pay Utilization Formula:** Published TLC rules linking driver minimum per-mile/per-minute pay floors to fleet utilization rate (used as benchmark anchor for `M1_ratecard_2019` and statutory counterfactuals).

## Full Source URLs

- **`tlc_hvfhv_2019_02`** — FHVHV Trip Records 2019-02 (E1 Rate-Card / Pre-Upfront Era; 96 KB footer probe): <https://d37ci6vzurychx.cloudfront.net/trip-data/fhvhv_tripdata_2019-02.parquet>
- **`tlc_hvfhv_2021_06`** — FHVHV Trip Records 2021-06 (E2 Post-Lockdown Rebound Era; 96 KB footer probe): <https://d37ci6vzurychx.cloudfront.net/trip-data/fhvhv_tripdata_2021-06.parquet>
- **`tlc_hvfhv_2023_06`** — FHVHV Trip Records 2023-06 (E3 Upfront-Pricing Transition; 96 KB footer probe): <https://d37ci6vzurychx.cloudfront.net/trip-data/fhvhv_tripdata_2023-06.parquet>
- **`tlc_hvfhv_2024_06`** — FHVHV Trip Records 2024-06 (E3 Pre-CBD-Congestion Baseline; 96 KB footer probe): <https://d37ci6vzurychx.cloudfront.net/trip-data/fhvhv_tripdata_2024-06.parquet>
- **`tlc_hvfhv_2025_01`** — FHVHV Trip Records 2025-01 (E4 Manhattan CBD Congestion Fee Launch; 96 KB footer probe): <https://d37ci6vzurychx.cloudfront.net/trip-data/fhvhv_tripdata_2025-01.parquet>
- **`tlc_hvfhv_2026_09`** — FHVHV Trip Records 2026-09 (E4 Mature CBD Congestion Era; 96 KB footer probe): <https://d37ci6vzurychx.cloudfront.net/trip-data/fhvhv_tripdata_2026-09.parquet>
- **`tlc_zone_lookup`** — NYC Taxi Zone Lookup Table (CSV, 265 rows / 263 zones): <https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv>
- **`tlc_zones_zip`** — NYC Taxi Zone Boundary Shapefile Archive (ZIP, 64 KB prefix probe): <https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip>
- **`tlc_hvfhs_dictionary_pdf`** — NYC TLC HVFHV Trip Records Data Dictionary (PDF): <https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_hvfhs.pdf>
- **`tlc_monthly_reports_csv`** — NYC TLC Monthly Aggregate Reports (CSV): <https://www.nyc.gov/assets/tlc/downloads/csv/data_reports_monthly.csv>
- **`open_meteo_nyc_sample`** — Open-Meteo NYC Hourly Weather Sample (2025-01-05 to 2025-01-07, America/New_York): <https://archive-api.open-meteo.com/v1/archive?latitude=40.7128&longitude=-74.0060&start_date=2025-01-05&end_date=2025-01-07&hourly=temperature_2m,precipitation,rain,snowfall,wind_speed_10m&timezone=America/New_York>
- **`sec_uber_companyfacts`** — Uber Technologies, Inc. (CIK 0001543151) XBRL companyfacts (256 KB prefix read): <https://data.sec.gov/api/xbrl/companyfacts/CIK0001543151.json>
- **`sec_lyft_companyfacts`** — Lyft, Inc. (CIK 0001759509) XBRL companyfacts (256 KB prefix read): <https://data.sec.gov/api/xbrl/companyfacts/CIK0001759509.json>
- **`sec_uber_submissions`** — Uber Technologies, Inc. (CIK 0001543151) EDGAR submissions index (256 KB prefix read): <https://data.sec.gov/submissions/CIK0001543151.json>
- **`sec_lyft_submissions`** — Lyft, Inc. (CIK 0001759509) EDGAR submissions index (256 KB prefix read): <https://data.sec.gov/submissions/CIK0001759509.json>
