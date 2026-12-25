"""Core accounting, conservation, schema, and YMMV quantile helpers for FareWedgePlay.

Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.
"""
from .accounting import (
    FareDecomposition,
    TripFareComponents,
    decompose_trip_arrays,
    decompose_trip_fare,
)
from .conservation import (
    ConservationError,
    validate_cashflow_conservation,
    validate_driver_time_conservation,
    validate_fleet_mass_conservation,
    validate_rider_demand_conservation,
)
from .quantiles import YMMVQuantileSummary, summarize_distribution
from .schema import (
    CORE_HVFHV_COLUMNS,
    DEFAULT_BATCH_WINDOW_SECONDS,
    DEFAULT_OPEN_UTILITY_DAILY_SAAS_USD,
    DISTANCE_BANDS,
    ERAS,
    LICENSE_OPERATOR_MAP,
    MECHANISMS,
    NUM_NYC_ZONES,
    POST_2025_EXTRA_COLUMNS,
    STATUTORY_FEE_COLUMNS,
)

__all__ = [
    "CORE_HVFHV_COLUMNS",
    "DEFAULT_BATCH_WINDOW_SECONDS",
    "DEFAULT_OPEN_UTILITY_DAILY_SAAS_USD",
    "DISTANCE_BANDS",
    "ERAS",
    "LICENSE_OPERATOR_MAP",
    "MECHANISMS",
    "NUM_NYC_ZONES",
    "POST_2025_EXTRA_COLUMNS",
    "STATUTORY_FEE_COLUMNS",
    "ConservationError",
    "FareDecomposition",
    "TripFareComponents",
    "YMMVQuantileSummary",
    "decompose_trip_arrays",
    "decompose_trip_fare",
    "summarize_distribution",
    "validate_cashflow_conservation",
    "validate_driver_time_conservation",
    "validate_fleet_mass_conservation",
    "validate_rider_demand_conservation",
]
