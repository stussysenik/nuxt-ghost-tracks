"""route-generation: both modes, runnability exclusion, reproducibility."""
from __future__ import annotations

from app.drawing.capture import canonicalize_strokes
from app.engine.geo import haversine_m
from app.engine.search import SearchParams, generate_mode1, generate_mode2

N = 48
SF_LAT, SF_LON = 37.7749, -122.4194

SHAPE = [[(0, 0), (0, 2), (1, 3), (2, 2), (2, 0)]]


def _params(top_k=5, band=(300.0, 9000.0)):
    return SearchParams(
        scales_m=(400.0, 800.0, 1200.0),
        rotations=4,
        centers=8,
        top_k=top_k,
        distance_band_m=band,
        overlap_penalty_m=1000.0,
        low_fidelity_threshold_m=150.0,
        frechet_points=N,
    )


def test_mode1_returns_ranked_runnable_candidates(grid_graph):
    canon = canonicalize_strokes(SHAPE, N)
    cands = generate_mode1(canon, grid_graph, _params())
    assert len(cands) >= 1
    # routes use only real graph nodes
    node_coords = {(grid_graph.nodes[n]["x"], grid_graph.nodes[n]["y"]) for n in grid_graph.nodes}
    for pt in cands[0].route:
        assert pt in node_coords
    # ranked: non-decreasing score
    scores = [c.score for c in cands]
    assert scores == sorted(scores)


def test_mode1_distance_band_excludes(grid_graph):
    canon = canonicalize_strokes(SHAPE, N)
    band = (300.0, 9000.0)
    cands = generate_mode1(canon, grid_graph, _params(band=band))
    assert all(band[0] <= c.distance_m <= band[1] for c in cands)


def test_mode1_impossible_band_returns_empty(grid_graph):
    canon = canonicalize_strokes(SHAPE, N)
    cands = generate_mode1(canon, grid_graph, _params(band=(1e6, 2e6)))
    assert cands == []


def test_mode1_reproducible(grid_graph):
    canon = canonicalize_strokes(SHAPE, N)
    a = generate_mode1(canon, grid_graph, _params())
    b = generate_mode1(canon, grid_graph, _params())
    assert [(round(c.score, 6), c.distance_m) for c in a] == [
        (round(c.score, 6), c.distance_m) for c in b
    ]
    assert a[0].route == b[0].route


def test_mode2_candidates_within_radius(grid_graph):
    canon = canonicalize_strokes(SHAPE, N)
    radius = 1500.0
    cands = generate_mode2(canon, grid_graph, _params(), SF_LAT, SF_LON, radius)
    assert len(cands) >= 1
    for c in cands:
        for lon, lat in c.route:
            assert haversine_m(lon, lat, SF_LON, SF_LAT) <= radius + 1e-6


def test_mode2_graceful_partial_match_flags_low_fidelity(grid_graph):
    # No route within a 1.5 km radius can be 8 km long, so nothing meets the
    # distance band. Mode 2 must still return the best available, flagged low
    # fidelity, instead of failing.
    canon = canonicalize_strokes(SHAPE, N)
    cands = generate_mode2(
        canon, grid_graph, _params(band=(8000.0, 9000.0)), SF_LAT, SF_LON, 1500.0
    )
    assert len(cands) >= 1
    assert all(c.low_fidelity for c in cands)


def test_mode2_reproducible(grid_graph):
    canon = canonicalize_strokes(SHAPE, N)
    a = generate_mode2(canon, grid_graph, _params(), SF_LAT, SF_LON, 1500.0)
    b = generate_mode2(canon, grid_graph, _params(), SF_LAT, SF_LON, 1500.0)
    assert a[0].route == b[0].route
