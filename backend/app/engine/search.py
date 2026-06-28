"""Placement search: canonical drawing -> ranked runnable candidates.

Mode 1 sweeps centre/scale/rotation across a region; Mode 2 constrains the
search to a radius of the user and degrades gracefully to a flagged partial
match. Both are fully deterministic: the search grid is fixed by parameters,
candidate centres are chosen by a stable geographic sort, and ties break on
placement, so identical inputs yield identical ordered candidates.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import networkx as nx
import numpy as np

from app.engine import placement as placement_mod
from app.engine.geo import haversine_m
from app.engine.routing import GraphIndex, route_through_nodes
from app.engine.scoring import discrete_frechet, overlap_ratio, resample_geo
from app.engine.types import Candidate, CanonicalPolyline, Placement


@dataclass(frozen=True)
class SearchParams:
    scales_m: tuple[float, ...]
    rotations: int
    centers: int
    top_k: int
    distance_band_m: tuple[float, float]
    overlap_penalty_m: float
    low_fidelity_threshold_m: float
    frechet_points: int = 64
    near_me_radius_m: float = 3000.0


def _candidate_centers(index: GraphIndex, node_ids: list, n: int) -> list:
    """Deterministically pick up to ``n`` placement centres by geographic sort."""
    if not node_ids:
        return []
    ordered = sorted(
        node_ids, key=lambda nid: (index.graph.nodes[nid]["y"], index.graph.nodes[nid]["x"])
    )
    if len(ordered) <= n:
        return ordered
    picks = np.linspace(0, len(ordered) - 1, n).round().astype(int)
    seen, out = set(), []
    for i in picks:
        if i not in seen:
            seen.add(i)
            out.append(ordered[i])
    return out


def _evaluate(
    canonical: CanonicalPolyline, index: GraphIndex, placement: Placement, frechet_n: int
) -> Candidate | None:
    target = placement_mod.project(canonical, placement)
    snapped = index.snap(target)
    try:
        route, distance_m, node_path = route_through_nodes(index.graph, snapped)
    except nx.NetworkXNoPath:
        return None
    if len(route) < 2:
        return None
    frechet = discrete_frechet(resample_geo(route, frechet_n), resample_geo(target, frechet_n))
    overlap = overlap_ratio(index.graph, node_path)
    return Candidate(
        placement=placement,
        route=route,
        target_outline=target,
        distance_m=distance_m,
        frechet_m=frechet,
        overlap_ratio=overlap,
        score=0.0,  # filled by caller (depends on penalty weight)
        metadata={"node_count": len(node_path)},
    )


def _rank(cands: list[Candidate], penalty_m: float, top_k: int) -> list[Candidate]:
    for c in cands:
        c.score = c.frechet_m + penalty_m * c.overlap_ratio
    cands.sort(
        key=lambda c: (
            round(c.score, 6),
            round(c.placement.center_lat, 9),
            round(c.placement.center_lon, 9),
            round(c.placement.scale_m, 6),
            round(c.placement.rotation_rad, 9),
        )
    )
    return cands[:top_k]


def _sweep(
    canonical: CanonicalPolyline,
    index: GraphIndex,
    centers: list,
    params: SearchParams,
) -> list[Candidate]:
    rotations = np.linspace(0.0, 2 * math.pi, params.rotations, endpoint=False)
    out: list[Candidate] = []
    for nid in centers:
        clat = index.graph.nodes[nid]["y"]
        clon = index.graph.nodes[nid]["x"]
        for scale in params.scales_m:
            for rot in rotations:
                cand = _evaluate(
                    canonical,
                    index,
                    Placement(clat, clon, float(scale), float(rot)),
                    params.frechet_points,
                )
                if cand is not None:
                    out.append(cand)
    return out


def generate_mode1(
    canonical: CanonicalPolyline, graph: nx.Graph, params: SearchParams
) -> list[Candidate]:
    index = GraphIndex(graph)
    centers = _candidate_centers(index, list(graph.nodes), params.centers)
    cands = _sweep(canonical, index, centers, params)
    lo, hi = params.distance_band_m
    cands = [c for c in cands if lo <= c.distance_m <= hi]  # hard distance-band exclusion
    return _rank(cands, params.overlap_penalty_m, params.top_k)


def generate_mode2(
    canonical: CanonicalPolyline,
    graph: nx.Graph,
    params: SearchParams,
    user_lat: float,
    user_lon: float,
    radius_m: float,
) -> list[Candidate]:
    index = GraphIndex(graph)
    in_radius = [
        n
        for n in graph.nodes
        if haversine_m(graph.nodes[n]["x"], graph.nodes[n]["y"], user_lon, user_lat) <= radius_m
    ]
    centers = _candidate_centers(index, in_radius, params.centers)
    cands = _sweep(canonical, index, centers, params)

    def within_radius(c: Candidate) -> bool:
        return all(haversine_m(lon, lat, user_lon, user_lat) <= radius_m for lon, lat in c.route)

    cands = [c for c in cands if within_radius(c)]
    lo, hi = params.distance_band_m
    in_band = [c for c in cands if lo <= c.distance_m <= hi]

    # Graceful degradation: never fail on a sparse local grid. Prefer in-band
    # candidates; if none, fall back to the best available, flagged low fidelity.
    pool = in_band if in_band else cands
    ranked = _rank(pool, params.overlap_penalty_m, params.top_k)
    for c in ranked:
        if not in_band or c.frechet_m > params.low_fidelity_threshold_m:
            c.low_fidelity = True
    return ranked
