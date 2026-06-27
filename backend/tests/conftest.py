"""Shared fixtures: a deterministic synthetic street grid (no network/osmnx)."""
from __future__ import annotations

import pytest

from app.engine.graph import build_grid_graph

# A dense ~40x40 walkable grid centred on San Francisco, 80 m spacing
# (~3.1 km square) — enough to host city-scale placements deterministically.
SF_LAT, SF_LON = 37.7749, -122.4194


@pytest.fixture(scope="session")
def grid_graph():
    return build_grid_graph(rows=40, cols=40, center_lat=SF_LAT, center_lon=SF_LON, spacing_m=80.0)


@pytest.fixture
def heart_strokes():
    """A simple closed-ish polyline (a coarse 'house'/peak shape)."""
    return [[(0, 0), (0, 2), (1, 3), (2, 2), (2, 0), (0, 0)]]


@pytest.fixture
def square_svg():
    return "M 0 0 L 10 0 L 10 10 L 0 10 Z"
