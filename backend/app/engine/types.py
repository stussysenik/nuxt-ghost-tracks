"""Core engine value types.

These are internal engine dataclasses, distinct from the API DTOs in
``app.api.schemas``. The boundary is deliberate: engine internals (scores,
placement search state, graph references) never cross the wire untransformed.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

# A canonical polyline is an (N, 2) float array in a unit bounding box: x,y in
# [0, 1], origin bottom-left, preserving aspect ratio of the source drawing.
CanonicalPolyline = np.ndarray

# A geo polyline is a list of (lon, lat) WGS84 pairs.
GeoLine = list[tuple[float, float]]


@dataclass(frozen=True)
class Placement:
    """How the canonical polyline was projected onto the map for a candidate."""

    center_lat: float
    center_lon: float
    scale_m: float  # width of the unit bbox mapped to meters
    rotation_rad: float


@dataclass
class Candidate:
    """A scored, road-snapped route candidate (engine-internal)."""

    placement: Placement
    route: GeoLine  # road-snapped route, (lon, lat)
    target_outline: GeoLine  # the placed target shape, (lon, lat), for preview
    distance_m: float
    frechet_m: float  # raw shape error vs. the placed target
    overlap_ratio: float  # 0..1 fraction of route length that backtracks
    score: float  # lower is better; frechet + penalties
    low_fidelity: bool = False
    metadata: dict = field(default_factory=dict)
