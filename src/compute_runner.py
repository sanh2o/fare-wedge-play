"""Portable 8-core-capped compute context for public FareWedgePlay runs.

Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.
"""
from __future__ import annotations

from contextlib import contextmanager
import os
from typing import Iterator

OWNER = "FareWedgePlay"
MAX_THREADS = 8
THREAD_ENV_VARS = (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMBA_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "NUMEXPR_NUM_THREADS",
)


def duckdb_thread_pragma(threads: int = MAX_THREADS) -> str:
    capped = max(1, min(int(threads), MAX_THREADS))
    return f"PRAGMA threads={capped};"


def priority_env(threads: int = MAX_THREADS, base_env: dict[str, str] | None = None) -> dict[str, str]:
    capped = max(1, min(int(threads), MAX_THREADS))
    env = dict(os.environ if base_env is None else base_env)
    for var in THREAD_ENV_VARS:
        env[var] = str(capped)
    return env


@contextmanager
def priority_compute(
    reason: str,
    *,
    ttl_min: int = 120,
    threads: int = MAX_THREADS,
    allow_blackout: bool = False,
    check_resources: bool = True,
) -> Iterator[dict]:
    del reason, ttl_min, allow_blackout, check_resources
    capped = max(1, min(int(threads), MAX_THREADS))
    yield {"owner": OWNER, "threads": capped}
