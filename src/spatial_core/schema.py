"""Schema constants for NYC TLC HVFHV, spatial eras, and FareWedgePlay mechanisms.

Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.
"""
from __future__ import annotations

NUM_NYC_ZONES = 263

LICENSE_OPERATOR_MAP: dict[str, str] = {
    "HV0003": "Uber",
    "HV0005": "Lyft",
}

CORE_HVFHV_COLUMNS: tuple[str, ...] = (
    "hvfhs_license_num",
    "request_datetime",
    "on_scene_datetime",
    "pickup_datetime",
    "dropoff_datetime",
    "PULocationID",
    "DOLocationID",
    "trip_miles",
    "trip_time",
    "base_passenger_fare",
    "tolls",
    "bcf",
    "sales_tax",
    "congestion_surcharge",
    "airport_fee",
    "tips",
    "driver_pay",
    "shared_request_flag",
)

POST_2025_EXTRA_COLUMNS: tuple[str, ...] = ("cbd_congestion_fee",)

STATUTORY_FEE_COLUMNS: tuple[str, ...] = (
    "sales_tax",
    "bcf",
    "congestion_surcharge",
    "cbd_congestion_fee",
    "airport_fee",
    "tolls",
)

ERAS: tuple[str, ...] = (
    "E1_ratecard_2019",
    "E2_rebound_2021",
    "E3_upfront_transition_2022_2024",
    "E4_cbd_congestion_2025_2026",
)

MECHANISMS: tuple[str, ...] = (
    "M1_ratecard_2019",
    "M2_upfront_wedge_current",
    "M3_capped_transparent_split",
    "M4_deadhead_continuation_bonus",
    "M5_spatial_batch_60s",
    "M6_open_utility_flat_fee",
)

# Half-open distance bands [lo, hi) in miles.
DISTANCE_BANDS: tuple[tuple[str, float, float], ...] = (
    ("0_1.5mi", 0.0, 1.5),
    ("1.5_3mi", 1.5, 3.0),
    ("3_6mi", 3.0, 6.0),
    ("6_12mi", 6.0, 12.0),
    ("12plus_mi", 12.0, float("inf")),
)

# Open-protocol zero-commission & statutory benchmark priors (documented in SOURCES.md).
DEFAULT_OPEN_UTILITY_DAILY_SAAS_USD = 2.0
DEFAULT_BATCH_WINDOW_SECONDS = 60
