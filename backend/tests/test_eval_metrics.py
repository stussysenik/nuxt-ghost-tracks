"""Unit tests for eval/metrics.py — pure functions on hand-built inputs."""
from __future__ import annotations

import pytest

from app.engine.types import Candidate, Placement
from eval.metrics import DiversityResult, diversity, fidelity, robustness, runnability

SF_LAT, SF_LON = 37.7749, -122.4194

# Two distinct routes: A and B are identical, C is spatially separate (~10 km)
ROUTE_A = [(-122.40 + i * 0.001, 37.77 + i * 0.001) for i in range(10)]
ROUTE_B = [(-122.40 + i * 0.001, 37.77 + i * 0.001) for i in range(10)]  # same as A
ROUTE_C = [(-122.50 + i * 0.001, 37.85 + i * 0.001) for i in range(10)]  # far away


def _cand(route, frechet_m=100.0, distance_m=2000.0, overlap=0.0) -> Candidate:
    return Candidate(
        placement=Placement(SF_LAT, SF_LON, 800.0, 0.0),
        route=route,
        target_outline=route,
        distance_m=distance_m,
        frechet_m=frechet_m,
        overlap_ratio=overlap,
        score=frechet_m,
    )


# ---------------------------------------------------------------------------
# diversity
# ---------------------------------------------------------------------------

def test_diversity_identical_candidates_near_zero():
    """Identical routes → Jaccard = 1, diversity_score ≈ 0."""
    result = diversity([_cand(ROUTE_A), _cand(ROUTE_B)])
    assert result.mean_jaccard_similarity > 0.99
    assert result.mean_centroid_dist_m < 1e-3
    assert result.diversity_score < 0.1


def test_diversity_distinct_candidates_positive():
    """Spatially distinct routes → positive diversity."""
    result = diversity([_cand(ROUTE_A), _cand(ROUTE_C)])
    assert result.mean_centroid_dist_m > 100.0  # ~8+ km apart
    assert result.diversity_score > 0.1


def test_diversity_single_candidate():
    """Single candidate → diversity_score = 0 (no pairs to compare)."""
    result = diversity([_cand(ROUTE_A)])
    assert isinstance(result, DiversityResult)
    assert result.diversity_score == 0.0


def test_diversity_three_mixed():
    """Two identical + one distinct: score is between 0 and 1."""
    result = diversity([_cand(ROUTE_A), _cand(ROUTE_B), _cand(ROUTE_C)])
    assert 0.0 < result.diversity_score < 1.0


# ---------------------------------------------------------------------------
# robustness
# ---------------------------------------------------------------------------

def test_robustness_zero_variance():
    result = robustness([100.0, 100.0, 100.0])
    assert result.fidelity_variance == pytest.approx(0.0, abs=1e-9)
    assert result.mean_fidelity_m == pytest.approx(100.0)


def test_robustness_reflects_injected_variance():
    scores = [50.0, 100.0, 200.0]
    result = robustness(scores)
    assert result.fidelity_variance > 0
    assert result.mean_fidelity_m == pytest.approx(350.0 / 3, rel=1e-6)


def test_robustness_empty():
    result = robustness([])
    assert result.fidelity_variance == 0.0


# ---------------------------------------------------------------------------
# runnability
# ---------------------------------------------------------------------------

def test_runnability_no_overlap():
    c = _cand(ROUTE_A, overlap=0.0, distance_m=2000.0)
    r = runnability(c)
    assert r.overlap_ratio == 0.0
    assert r.turn_density >= 0.0


def test_runnability_high_overlap():
    c = _cand(ROUTE_A, overlap=0.9, distance_m=2000.0)
    r = runnability(c)
    assert r.overlap_ratio == pytest.approx(0.9)


# ---------------------------------------------------------------------------
# fidelity
# ---------------------------------------------------------------------------

def test_fidelity_identical_route_and_target():
    """Route == target → Fréchet ≈ 0."""
    result = fidelity(ROUTE_A, ROUTE_A)
    assert result.frechet_m == pytest.approx(0.0, abs=1.0)


def test_fidelity_empty_inputs():
    result = fidelity([], [])
    assert result.frechet_m == float("inf")


# ---------------------------------------------------------------------------
# dataset loader determinism
# ---------------------------------------------------------------------------

def test_dataset_reload_deterministic():
    """Loading the same fixture twice yields identical strokes (byte-stable)."""
    from eval.dataset import load_all_fixtures

    a = load_all_fixtures(max_tier=2)
    b = load_all_fixtures(max_tier=2)
    assert len(a) == len(b)
    for fa, fb in zip(a, b):
        assert fa.id == fb.id
        assert fa.input.strokes == fb.input.strokes
