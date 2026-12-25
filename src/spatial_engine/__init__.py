"""263-zone NYC spatial ride-hail dispatch & equilibrium engine (exact NumPy oracle + 8-core Numba).

Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.
"""
from .kernel_numba import step_spatial_market_numba
from .model import (
    DEFAULT_MECHANISMS,
    MechanismSpec,
    SpatialMarketState,
    SpatialStepOutcome,
    load_calibrated_nyc_market,
)
from .oracle_numpy import step_spatial_market_numpy

__all__ = [
    "DEFAULT_MECHANISMS",
    "MechanismSpec",
    "SpatialMarketState",
    "SpatialStepOutcome",
    "load_calibrated_nyc_market",
    "step_spatial_market_numba",
    "step_spatial_market_numpy",
]
