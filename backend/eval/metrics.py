"""Quantitative evaluation metrics for the engine evaluation harness.

Four axes — each a pure function, unit-testable on hand-built inputs:
  fidelity    — discrete Fréchet between route and target outline (raw + normalized)
  diversity   — pairwise centroid distance + route-set Jaccard across K candidates
  runnability — backtracking ratio + turn density
  robustness  — fidelity variance across seeded placements / regions
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from app.engine.geo import haversine_m
from app.engine.scoring import discrete_frechet, resample_geo
from app.engine.types import Candidate, GeoLine


# ---------------------------------------------------------------------------
# Fidelity
# ---------------------------------------------------------------------------

@dataclass
class FidelityResult:
    frechet_m: float    # raw discrete Fréchet distance in meters
    normalized: float   # frechet_m / shape diagonal (dimensionless)


def fidelity(route: GeoLine, target: GeoLine, n: int = 64) -> FidelityResult:
    """Discrete Fréchet fidelity between route and target outline."""
    if not route or not target:
        return FidelityResult(float("inf"), float("inf"))
    r = resample_geo(route, n)
    t = resample_geo(target, n)
    f = discrete_frechet(r, t)
    lons = [p[0] for p in target]
    lats = [p[1] for p in target]
    diag = haversine_m(min(lons), min(lats), max(lons), max(lats))
    norm = f / diag if diag > 0 else float("inf")
    return FidelityResult(frechet_m=f, normalized=norm)


# ---------------------------------------------------------------------------
# Diversity
# ---------------------------------------------------------------------------

@dataclass
class DiversityResult:
    mean_centroid_dist_m: float   # mean pairwise centroid distance (higher = more diverse)
    mean_jaccard_similarity: float  # mean pairwise route-set Jaccard (lower = more diverse)
    # Composite 0..1 score: 0 = all candidates identical, 1 = maximally spread.
    # Combines (1 - jaccard) and centroid-dist (scaled to 1 km reference).
    diversity_score: float


def diversity(candidates: list[Candidate]) -> DiversityResult:
    """Pairwise diversity across a candidate set."""
    if len(candidates) < 2:
        return DiversityResult(0.0, 1.0, 0.0)

    centroids = [_centroid(c.route) for c in candidates]
    route_sets = [_route_set(c.route) for c in candidates]

    centroid_dists: list[float] = []
    jaccards: list[float] = []
    n = len(candidates)
    for i in range(n):
        for j in range(i + 1, n):
            centroid_dists.append(haversine_m(*centroids[i], *centroids[j]))
            jaccards.append(_jaccard(route_sets[i], route_sets[j]))

    mean_cd = float(np.mean(centroid_dists))
    mean_j = float(np.mean(jaccards))
    # Scale centroid distance: 1 km reference → score component saturates at 1
    score = (1.0 - mean_j) * 0.5 + min(mean_cd / 1000.0, 1.0) * 0.5
    return DiversityResult(
        mean_centroid_dist_m=mean_cd,
        mean_jaccard_similarity=mean_j,
        diversity_score=score,
    )


def _centroid(route: GeoLine) -> tuple[float, float]:
    if not route:
        return (0.0, 0.0)
    lons = [p[0] for p in route]
    lats = [p[1] for p in route]
    return (sum(lons) / len(lons), sum(lats) / len(lats))


def _route_set(route: GeoLine) -> frozenset:
    return frozenset((round(lon, 6), round(lat, 6)) for lon, lat in route)


def _jaccard(a: frozenset, b: frozenset) -> float:
    if not a and not b:
        return 1.0
    union = len(a | b)
    return len(a & b) / union if union else 1.0


# ---------------------------------------------------------------------------
# Runnability
# ---------------------------------------------------------------------------

@dataclass
class RunnabilityResult:
    overlap_ratio: float      # fraction of route that re-traverses edges (0..1)
    turn_density: float       # turns ≥ 80° per kilometre


def runnability(candidate: Candidate) -> RunnabilityResult:
    """Runnability metrics for a single candidate."""
    dist_km = candidate.distance_m / 1000.0 or 1.0
    return RunnabilityResult(
        overlap_ratio=candidate.overlap_ratio,
        turn_density=_count_turns(candidate.route) / dist_km,
    )


def _count_turns(route: GeoLine, threshold_deg: float = 80.0) -> int:
    if len(route) < 3:
        return 0
    count = 0
    for i in range(1, len(route) - 1):
        dx1 = route[i][0] - route[i - 1][0]
        dy1 = route[i][1] - route[i - 1][1]
        dx2 = route[i + 1][0] - route[i][0]
        dy2 = route[i + 1][1] - route[i][1]
        l1 = math.hypot(dx1, dy1)
        l2 = math.hypot(dx2, dy2)
        if l1 < 1e-12 or l2 < 1e-12:
            continue
        cos_a = (dx1 * dx2 + dy1 * dy2) / (l1 * l2)
        angle_deg = math.degrees(math.acos(max(-1.0, min(1.0, cos_a))))
        if angle_deg > threshold_deg:
            count += 1
    return count


# ---------------------------------------------------------------------------
# Robustness
# ---------------------------------------------------------------------------

@dataclass
class RobustnessResult:
    fidelity_variance: float  # variance of frechet_m across seeded placements
    mean_fidelity_m: float


def robustness(fidelity_scores: list[float]) -> RobustnessResult:
    """Fidelity variance across seeded placements / regions."""
    if not fidelity_scores:
        return RobustnessResult(0.0, 0.0)
    arr = np.array(fidelity_scores, dtype=float)
    return RobustnessResult(
        fidelity_variance=float(np.var(arr)),
        mean_fidelity_m=float(np.mean(arr)),
    )
