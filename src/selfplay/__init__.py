"""Three-solver spatial equilibrium self-play and preregistered H1-H3 evaluator for FareWedgePlay.

Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.
"""
from __future__ import annotations

from .evaluator import evaluate_preregistered_hypotheses, extract_equilibrium_metrics
from .solvers import (
    SolverResult,
    build_preregistered_mechanisms,
    load_g2_calibrated_state,
    solve_damped_ibr,
    solve_replicator_eg,
    solve_smoothed_fictitious_play,
)

__all__ = [
    "SolverResult",
    "build_preregistered_mechanisms",
    "evaluate_preregistered_hypotheses",
    "extract_equilibrium_metrics",
    "load_g2_calibrated_state",
    "solve_damped_ibr",
    "solve_replicator_eg",
    "solve_smoothed_fictitious_play",
]

