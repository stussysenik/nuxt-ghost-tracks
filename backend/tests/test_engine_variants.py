"""Engine variant registry: resolution and golden byte-identity test."""
from __future__ import annotations

import pytest

from app.api.schemas import Constraints, Mode
from app.drawing.capture import canonicalize_strokes
from app.engine.search import SearchParams, generate_mode1, generate_mode2
from app.engine.variants import get_engine

N = 48
SF_LAT, SF_LON = 37.7749, -122.4194
SHAPE = [[(0, 0), (0, 2), (1, 3), (2, 2), (2, 0)]]


def _params():
    return SearchParams(
        scales_m=(400.0, 800.0, 1200.0),
        rotations=4,
        centers=8,
        top_k=5,
        distance_band_m=(300.0, 9000.0),
        overlap_penalty_m=1000.0,
        low_fidelity_threshold_m=150.0,
        frechet_points=N,
        near_me_radius_m=1500.0,
    )


def test_registry_resolves_default():
    assert get_engine() is not None


def test_registry_resolves_v1_by_name():
    assert get_engine("v1") is not None


def test_registry_raises_for_unknown():
    with pytest.raises(KeyError, match="does_not_exist"):
        get_engine("does_not_exist")


def test_v1_mode1_byte_identical_to_direct(grid_graph):
    """V1 via registry produces byte-identical output to generate_mode1."""
    canon = canonicalize_strokes(SHAPE, N)
    params = _params()

    via_engine = get_engine("v1").generate(canon, Mode.anywhere, Constraints(), params, grid_graph)
    direct = generate_mode1(canon, grid_graph, params)

    assert len(via_engine) == len(direct)
    for a, b in zip(via_engine, direct):
        assert a.route == b.route
        assert a.distance_m == b.distance_m
        assert a.frechet_m == b.frechet_m


def test_v1_mode2_byte_identical_to_direct(grid_graph):
    """V1 via registry (near_me mode) matches generate_mode2 output."""
    canon = canonicalize_strokes(SHAPE, N)
    params = _params()
    constraints = Constraints(user_lat=SF_LAT, user_lon=SF_LON, radius_m=1500.0)

    via_engine = get_engine("v1").generate(canon, Mode.near_me, constraints, params, grid_graph)
    direct = generate_mode2(canon, grid_graph, params, SF_LAT, SF_LON, 1500.0)

    assert len(via_engine) == len(direct)
    for a, b in zip(via_engine, direct):
        assert a.route == b.route
