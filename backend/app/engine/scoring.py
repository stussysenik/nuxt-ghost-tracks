"""Shape-fidelity scoring and runnability penalties.

Fidelity is the discrete Fréchet distance (meters) between the road-snapped
route and the placed target outline. Runnability adds a backtracking penalty
and is gated by a hard total-distance band (enforced in search, not here).
Lower score is better.
"""
from __future__ import annotations

import networkx as nx
import numpy as np

from app.engine.geo import haversine_m
from app.engine.types import GeoLine


def resample_geo(line: GeoLine, n: int) -> GeoLine:
    """Resample a geo polyline to ``n`` points at equal ground arc-length."""
    if len(line) <= 1:
        return [line[0]] * n if line else []
    pts = np.asarray(line, dtype=np.float64)
    seg = [haversine_m(*pts[i], *pts[i + 1]) for i in range(len(pts) - 1)]
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    total = cum[-1]
    if total <= 0:
        return [line[0]] * n
    targets = np.linspace(0.0, total, n)
    lon = np.interp(targets, cum, pts[:, 0])
    lat = np.interp(targets, cum, pts[:, 1])
    return list(zip(lon.tolist(), lat.tolist()))


def discrete_frechet(p: GeoLine, q: GeoLine) -> float:
    """Discrete Fréchet distance in meters (iterative DP, O(len(p)*len(q)))."""
    n, m = len(p), len(q)
    if n == 0 or m == 0:
        return float("inf")
    ca = np.full((n, m), -1.0)
    ca[0, 0] = haversine_m(*p[0], *q[0])
    for i in range(1, n):
        ca[i, 0] = max(ca[i - 1, 0], haversine_m(*p[i], *q[0]))
    for j in range(1, m):
        ca[0, j] = max(ca[0, j - 1], haversine_m(*p[0], *q[j]))
    for i in range(1, n):
        for j in range(1, m):
            ca[i, j] = max(
                min(ca[i - 1, j], ca[i - 1, j - 1], ca[i, j - 1]),
                haversine_m(*p[i], *q[j]),
            )
    return float(ca[n - 1, m - 1])


def overlap_ratio(graph: nx.Graph, node_path: list) -> float:
    """Fraction of route length that re-traverses already-used edges (0..1)."""
    total = 0.0
    unique: dict[frozenset, float] = {}
    for a, b in zip(node_path, node_path[1:]):
        if a == b or not graph.has_edge(a, b):
            continue
        length = graph[a][b]["length"]
        total += length
        unique[frozenset((a, b))] = length
    if total <= 0:
        return 0.0
    return max(0.0, 1.0 - sum(unique.values()) / total)
