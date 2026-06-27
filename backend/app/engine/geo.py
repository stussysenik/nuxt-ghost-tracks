"""Small, dependency-light geodesy helpers.

We use a local equirectangular projection around a reference point for placing
the (unit, planar) canonical polyline onto the map, and haversine for true
ground distances. At city scale the equirectangular error is negligible and the
projection is exactly invertible, which keeps placement deterministic.
"""
from __future__ import annotations

import math

EARTH_R = 6_371_000.0  # mean Earth radius, meters
_M_PER_DEG_LAT = 110_540.0


def meters_per_deg_lon(lat_deg: float) -> float:
    return 111_320.0 * math.cos(math.radians(lat_deg))


def local_to_latlon(
    east_m: float, north_m: float, center_lat: float, center_lon: float
) -> tuple[float, float]:
    """Convert local east/north meters (relative to a center) to (lon, lat)."""
    lat = center_lat + north_m / _M_PER_DEG_LAT
    lon = center_lon + east_m / meters_per_deg_lon(center_lat)
    return lon, lat


def latlon_to_local(
    lon: float, lat: float, center_lat: float, center_lon: float
) -> tuple[float, float]:
    """Inverse of :func:`local_to_latlon`; returns (east_m, north_m)."""
    north_m = (lat - center_lat) * _M_PER_DEG_LAT
    east_m = (lon - center_lon) * meters_per_deg_lon(center_lat)
    return east_m, north_m


def haversine_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_R * math.asin(min(1.0, math.sqrt(a)))


def line_length_m(line: list[tuple[float, float]]) -> float:
    return sum(
        haversine_m(line[i][0], line[i][1], line[i + 1][0], line[i + 1][1])
        for i in range(len(line) - 1)
    )
