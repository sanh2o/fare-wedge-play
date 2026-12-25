"""Standalone verification suite for the public sanh2o/fare-wedge-play release.

Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from publish_guard import DISCLAIMER  # noqa: E402
from spatial_core import (  # noqa: E402
    ConservationError,
    TripFareComponents,
    decompose_trip_fare,
    validate_driver_time_conservation,
)

EXPECTED_PREREG_SHA256 = "8c9ff4449eb51e7be6b3255968600d9e02111fa2912640fff533bc801714ca8f"


def test_prereg_v1_byte_identical() -> None:
    sha = hashlib.sha256((ROOT / "docs" / "PREREG_V1.md").read_bytes()).hexdigest()
    assert sha == EXPECTED_PREREG_SHA256


def test_accounting_and_conservation_invariants() -> None:
    dec = decompose_trip_fare(
        TripFareComponents(
            base_passenger_fare=24.0,
            driver_pay=18.0,
            sales_tax=2.1,
            bcf=0.6,
            congestion_surcharge=2.75,
            cbd_congestion_fee=1.50,
            airport_fee=0.0,
            tolls=0.0,
            tips=3.0,
        )
    )
    assert abs(dec.rider_ex_tip_total - (dec.driver_gross_pay + dec.platform_net_wedge + dec.statutory_pass_through)) < 1e-9
    assert dec.driver_tips == 3.0
    assert dec.platform_net_wedge == 6.0
    assert validate_driver_time_conservation(5.0, 1.5, 3.5, 10.0) == 0.0
    try:
        validate_driver_time_conservation(5.0, 1.5, 4.0, 10.0)
        raise AssertionError("Expected ConservationError")
    except ConservationError:
        pass


def test_verdicts_disclaimer_csp_and_no_binaries() -> None:
    assert DISCLAIMER in (ROOT / "README.md").read_text(encoding="utf-8")
    assert DISCLAIMER in (ROOT / "PROJECT_SPEC.md").read_text(encoding="utf-8")
    html = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    assert DISCLAIMER in html
    assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html, re.I)
    assert not re.search(r'\bstyle\s*=\s*["\']', html, re.I)
    assert (ROOT / "site" / "paper" / "fare_wedge_play.pdf").is_file()

    g3 = json.loads((ROOT / "data" / "g3_verdicts.json").read_text(encoding="utf-8"))["verdicts"]
    assert g3["H1"]["verdict"] == "FALSIFIED"
    assert g3["H2"]["verdict"] == "FALSIFIED"
    assert g3["H3"]["verdict"] == "FALSIFIED"

    for ext in ("*.parquet", "*.npy", "*.npz", "*.sqlite"):
        assert list(ROOT.rglob(ext)) == []


def test_zone_outlines_are_closed_and_clockwise() -> None:
    # d3-geo reads an outline that runs counter-clockwise as the whole globe, which would hide the map.
    raw = (ROOT / "site" / "data" / "zones_263.geojson").read_bytes()
    assert raw == (ROOT / "data" / "zones_263.geojson").read_bytes()
    features = json.loads(raw)["features"]
    assert len(features) == 263
    for feature in features:
        assert feature["geometry"]["coordinates"], feature["id"]
        for (ring,) in feature["geometry"]["coordinates"]:
            assert len(ring) >= 4 and ring[0] == ring[-1], feature["id"]
            x0, y0 = ring[0]
            turn = sum((a[0] - x0) * (b[1] - y0) - (b[0] - x0) * (a[1] - y0) for a, b in zip(ring, ring[1:]))
            assert turn < 0.0, feature["id"]


def test_sha256sums_pass() -> None:
    res = subprocess.run(["sha256sum", "--quiet", "-c", "SHA256SUMS"], cwd=ROOT, capture_output=True, text=True)
    assert res.returncode == 0, res.stderr + res.stdout
