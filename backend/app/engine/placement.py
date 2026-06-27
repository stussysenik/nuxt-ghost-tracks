"""Placement model: project the unit canonical polyline onto the map.

A placement is (center, scale, rotation). The unit polyline is centred about
its bbox midpoint, scaled to meters, rotated, then offset from the placement
center and converted to WGS84. Rotation is about the shape centre so scale and
rotation are independent controls.
"""
from __future__ import annotations

import numpy as np

from app.engine.geo import local_to_latlon
from app.engine.types import CanonicalPolyline, GeoLine, Placement


def project(canonical: CanonicalPolyline, placement: Placement) -> GeoLine:
    """Project a unit-bbox polyline to a list of (lon, lat) points."""
    centred = canonical - canonical.mean(axis=0)
    cos_t, sin_t = np.cos(placement.rotation_rad), np.sin(placement.rotation_rad)
    rot = np.array([[cos_t, -sin_t], [sin_t, cos_t]])
    local = (centred * placement.scale_m) @ rot.T  # (N, 2) east/north meters
    return [
        local_to_latlon(e, n, placement.center_lat, placement.center_lon)
        for e, n in local
    ]
