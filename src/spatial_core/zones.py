"""NYC Taxi Zone geometry builder with exact inverse EPSG:2263 (NAD83 / NY Long Island ft) projection.

Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.
"""
from __future__ import annotations

import csv
import io
import json
import math
from pathlib import Path
import zipfile

import numpy as np
import pandas as pd
import shapefile

# EPSG:2263 (NAD83 / New York Long Island State Plane, US Survey Feet)
_GRS80_A = 6378137.0
_GRS80_F = 1.0 / 298.257222101
_GRS80_E2 = 2.0 * _GRS80_F - _GRS80_F * _GRS80_F
_GRS80_E = math.sqrt(_GRS80_E2)
_LAT1 = math.radians(41.0 + 2.0 / 60.0)
_LAT2 = math.radians(40.0 + 40.0 / 60.0)
_LAT0 = math.radians(40.0 + 10.0 / 60.0)
_LON0 = math.radians(-74.0)
_X0_M = 300000.0
_Y0_M = 0.0
_US_FT_TO_M = 1200.0 / 3937.0

AIRPORT_LOCATION_IDS = {1, 132, 138}  # EWR, JFK, LGA


def _lcc_m(phi: float) -> float:
    return math.cos(phi) / math.sqrt(1.0 - _GRS80_E2 * math.sin(phi) ** 2)


def _lcc_t(phi: float) -> float:
    s = math.sin(phi)
    return math.tan(math.pi / 4.0 - phi / 2.0) / (((1.0 - _GRS80_E * s) / (1.0 + _GRS80_E * s)) ** (_GRS80_E / 2.0))


_M1 = _lcc_m(_LAT1)
_M2 = _lcc_m(_LAT2)
_T1 = _lcc_t(_LAT1)
_T2 = _lcc_t(_LAT2)
_T0 = _lcc_t(_LAT0)
_N = (math.log(_M1) - math.log(_M2)) / (math.log(_T1) - math.log(_T2))
_F = _M1 / (_N * (_T1 ** _N))
_RHO0 = _GRS80_A * _F * (_T0 ** _N)


def epsg2263_to_wgs84(x_ft: np.ndarray, y_ft: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Convert EPSG:2263 US-survey-foot coordinates to WGS84 (lon_deg, lat_deg)."""
    dx = np.asarray(x_ft, dtype=np.float64) * _US_FT_TO_M - _X0_M
    dy = np.asarray(y_ft, dtype=np.float64) * _US_FT_TO_M - _Y0_M
    rho_sign = 1.0 if _N >= 0.0 else -1.0
    rho = rho_sign * np.hypot(dx, _RHO0 - dy)
    theta = np.arctan2(rho_sign * dx, rho_sign * (_RHO0 - dy))
    t = (rho / (_GRS80_A * _F)) ** (1.0 / _N)

    # Iterative exact inverse for geodetic latitude (converges to < 1e-13 rad in ~6 steps).
    phi = math.pi / 2.0 - 2.0 * np.arctan(t)
    for _ in range(10):
        es = _GRS80_E * np.sin(phi)
        phi_next = math.pi / 2.0 - 2.0 * np.arctan(t * (((1.0 - es) / (1.0 + es)) ** (_GRS80_E / 2.0)))
        if float(np.max(np.abs(phi_next - phi))) < 1e-13:
            phi = phi_next
            break
        phi = phi_next

    lam = theta / _N + _LON0
    return np.degrees(lam), np.degrees(phi)


def _ring_signed_area_and_centroid(pts: np.ndarray) -> tuple[float, float, float]:
    """Shoelace signed area (sq units) and centroid of a closed 2D ring."""
    if len(pts) < 3:
        return 0.0, float(np.mean(pts[:, 0])), float(np.mean(pts[:, 1]))
    x = pts[:, 0]
    y = pts[:, 1]
    x1 = np.roll(x, -1)
    y1 = np.roll(y, -1)
    cross = x * y1 - x1 * y
    signed_a = 0.5 * float(np.sum(cross))
    if abs(signed_a) < 1e-6:
        return 0.0, float(np.mean(x)), float(np.mean(y))
    cx = float(np.sum((x + x1) * cross) / (6.0 * signed_a))
    cy = float(np.sum((y + y1) * cross) / (6.0 * signed_a))
    return signed_a, cx, cy


def ring_turn(ring: list[list[float]]) -> float:
    """Signed area of a closed ring in square degrees (negative = clockwise), taken from its first corner so tiny rings keep their sign."""
    x0, y0 = ring[0]
    return 0.5 * sum((a[0] - x0) * (b[1] - y0) - (b[0] - x0) * (a[1] - y0) for a, b in zip(ring, ring[1:]))


def _simplify_ring(lon_lat: np.ndarray, tol_deg: float = 0.00045, max_pts: int = 120) -> list[list[float]]:
    """Lightweight stride + tolerance simplification for web GeoJSON.

    Every ring returned is closed and runs the same way round as the source. d3-geo reads a ring that runs the other
    way as the whole globe except that ring: seven tiny islets turned around that way used to hide the whole map.
    """
    full = [[round(float(p[0]), 5), round(float(p[1]), 5)] for p in lon_lat]
    if len(lon_lat) <= 4:
        return full
    kept = [lon_lat[0]]
    tol2 = tol_deg * tol_deg
    for idx in range(1, len(lon_lat) - 1):
        dx = lon_lat[idx, 0] - kept[-1][0]
        dy = lon_lat[idx, 1] - kept[-1][1]
        if dx * dx + dy * dy >= tol2:
            kept.append(lon_lat[idx])
    kept.append(lon_lat[0])
    if len(kept) > max_pts:
        step = max(1, math.ceil(len(kept) / max_pts))
        sub = kept[::step]
        if not np.array_equal(sub[-1], kept[0]):
            sub.append(kept[0])
        kept = sub
    ring = [[round(float(p[0]), 5), round(float(p[1]), 5)] for p in kept]
    # Smaller than the tolerance, or turned around by it: keep every corner instead.
    if len(ring) < 4 or ring_turn(ring) * ring_turn(full) <= 0.0:
        return full
    return ring


def haversine_miles_matrix(lon_deg: np.ndarray, lat_deg: np.ndarray) -> np.ndarray:
    """Compute pairwise great-circle distance matrix in statute miles."""
    earth_r_mi = 3958.7613
    lon = np.radians(lon_deg)[:, None]
    lat = np.radians(lat_deg)[:, None]
    dlat = lat - lat.T
    dlon = lon - lon.T
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat) * np.cos(lat.T) * (np.sin(dlon / 2.0) ** 2)
    c = 2.0 * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))
    return earth_r_mi * c


def build_nyc_zones_artifacts(
    zones_zip_path: Path,
    lookup_csv_path: Path,
    out_parquet: Path,
    out_geojson: Path,
    out_dist_npy: Path,
) -> dict:
    """Parse taxi_zones.zip + taxi_zone_lookup.csv into WGS84 table, GeoJSON, and 263x263 distance matrix."""
    lookup: dict[int, dict[str, str]] = {}
    with lookup_csv_path.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            loc_id = int(row["LocationID"])
            lookup[loc_id] = {
                "borough": row["Borough"],
                "zone": row["Zone"],
                "service_zone": row["service_zone"],
            }

    polygons_by_id: dict[int, list[list[list[float]]]] = {}
    area_parts_by_id: dict[int, list[tuple[float, float, float]]] = {}

    with zipfile.ZipFile(zones_zip_path, "r") as zf:
        names = zf.namelist()
        shp_name = next(n for n in names if n.lower().endswith(".shp"))
        dbf_name = next(n for n in names if n.lower().endswith(".dbf"))
        shp_buf = io.BytesIO(zf.read(shp_name))
        dbf_buf = io.BytesIO(zf.read(dbf_name))
        reader = shapefile.Reader(shp=shp_buf, dbf=dbf_buf)
        field_names = [f[0] for f in reader.fields[1:]]
        loc_idx = field_names.index("LocationID")

        for sr in reader.shapeRecords():
            loc_id = int(sr.record[loc_idx])
            if not (1 <= loc_id <= 263):
                continue
            pts = np.asarray(sr.shape.points, dtype=np.float64)
            parts = list(sr.shape.parts) + [len(pts)]
            polygons_by_id.setdefault(loc_id, [])
            area_parts_by_id.setdefault(loc_id, [])

            for i in range(len(parts) - 1):
                ring_ft = pts[parts[i] : parts[i + 1]]
                if len(ring_ft) < 3:
                    continue
                sa_ft2, cx_ft, cy_ft = _ring_signed_area_and_centroid(ring_ft)
                lon, lat = epsg2263_to_wgs84(ring_ft[:, 0], ring_ft[:, 1])
                ring_ll = np.column_stack([lon, lat])
                simp = _simplify_ring(ring_ll)
                if len(simp) >= 4:
                    # Store each outer/part ring as a single-ring polygon in MultiPolygon
                    # (signed area in EPSG:2263 keeps area weighting exact).
                    polygons_by_id[loc_id].append([simp])
                area_sq_mi = abs(sa_ft2) / (5280.0 ** 2)
                if area_sq_mi > 0.0:
                    c_lon, c_lat = epsg2263_to_wgs84(np.array([cx_ft]), np.array([cy_ft]))
                    area_parts_by_id[loc_id].append((area_sq_mi, float(c_lon[0]), float(c_lat[0])))

    rows = []
    features = []
    for loc_id in range(1, 264):
        meta = lookup.get(loc_id, {"borough": "Unknown", "zone": f"Zone {loc_id}", "service_zone": "Unknown"})
        parts = area_parts_by_id.get(loc_id, [])
        if parts:
            total_area = sum(p[0] for p in parts)
            c_lon = sum(p[0] * p[1] for p in parts) / total_area
            c_lat = sum(p[0] * p[2] for p in parts) / total_area
        else:
            total_area = 0.0
            c_lon = math.nan
            c_lat = math.nan
        rows.append(
            {
                "location_id": loc_id,
                "borough": meta["borough"],
                "zone": meta["zone"],
                "service_zone": meta["service_zone"],
                "is_airport": loc_id in AIRPORT_LOCATION_IDS,
                "area_sq_mi": total_area,
                "centroid_lon": c_lon,
                "centroid_lat": c_lat,
            }
        )
        polys = polygons_by_id.get(loc_id, [])
        features.append(
            {
                "type": "Feature",
                "id": loc_id,
                "properties": {
                    "location_id": loc_id,
                    "borough": meta["borough"],
                    "zone": meta["zone"],
                    "service_zone": meta["service_zone"],
                    "is_airport": loc_id in AIRPORT_LOCATION_IDS,
                    "area_sq_mi": round(total_area, 4),
                },
                "geometry": {
                    "type": "MultiPolygon",
                    "coordinates": polys,
                },
            }
        )

    df = pd.DataFrame(rows)
    # Fallback for any shapefile-absent LocationID (fill with same-borough median centroid).
    for idx in df[df["centroid_lon"].isna()].index:
        b = df.loc[idx, "borough"]
        peers = df[(df["borough"] == b) & df["centroid_lon"].notna()]
        df.loc[idx, "centroid_lon"] = float(peers["centroid_lon"].median()) if len(peers) else -73.98
        df.loc[idx, "centroid_lat"] = float(peers["centroid_lat"].median()) if len(peers) else 40.75
        df.loc[idx, "area_sq_mi"] = float(peers["area_sq_mi"].median()) if len(peers) else 0.25

    df.to_parquet(out_parquet, index=False)

    geojson_obj = {"type": "FeatureCollection", "features": features}
    geojson_bytes = json.dumps(geojson_obj, separators=(",", ":")).encode("utf-8")
    out_geojson.write_bytes(geojson_bytes)

    dist = haversine_miles_matrix(df["centroid_lon"].to_numpy(), df["centroid_lat"].to_numpy())
    diag_r = np.maximum(0.15, 0.5 * np.sqrt(np.maximum(df["area_sq_mi"].to_numpy(), 0.01)))
    np.fill_diagonal(dist, diag_r)
    # Enforce exact symmetry.
    dist = 0.5 * (dist + dist.T)
    np.save(out_dist_npy, dist)

    # Landmark sanity checks.
    by_id = df.set_index("location_id")
    checks = {
        "JFK_132": (40.641, -73.778),
        "TimesSq_230": (40.758, -73.986),
        "CentralPark_43": (40.782, -73.966),
    }
    landmarks = {}
    for label, (tlat, tlon) in checks.items():
        lid = int(label.split("_")[1])
        alat = float(by_id.loc[lid, "centroid_lat"])
        alon = float(by_id.loc[lid, "centroid_lon"])
        err = max(abs(alat - tlat), abs(alon - tlon))
        if err > 0.05:
            raise ValueError(f"Zone projection sanity check failed for {label}: got ({alat:.4f}, {alon:.4f}), err={err:.4f}")
        landmarks[label] = {"lat": round(alat, 5), "lon": round(alon, 5), "max_deg_err": round(err, 5)}

    return {
        "num_zones": int(len(df)),
        "missing_shapes": int(sum(1 for loc_id in range(1, 264) if not polygons_by_id.get(loc_id))),
        "geojson_bytes": len(geojson_bytes),
        "landmarks": landmarks,
        "dist_mean_mi": round(float(np.mean(dist)), 3),
        "dist_max_mi": round(float(np.max(dist)), 3),
    }
