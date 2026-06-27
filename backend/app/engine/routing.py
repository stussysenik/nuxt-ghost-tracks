"""Snapping and shortest-path routing on a walkable graph.

``GraphIndex`` precomputes a local-meters projection of all nodes (relative to
the graph centroid) plus a KD-tree, so nearest-node snapping is fast and
metric-consistent across placements. Routing concatenates shortest paths
(by edge ``length``) between consecutive snapped nodes, producing a route that
consists only of real, connected street segments.
"""
from __future__ import annotations

import networkx as nx
import numpy as np
from scipy.spatial import cKDTree

from app.engine.geo import latlon_to_local
from app.engine.types import GeoLine


class GraphIndex:
    def __init__(self, graph: nx.Graph) -> None:
        self.graph = graph
        self.node_ids = list(graph.nodes)
        lons = np.array([graph.nodes[n]["x"] for n in self.node_ids])
        lats = np.array([graph.nodes[n]["y"] for n in self.node_ids])
        self.ref_lat = float(lats.mean())
        self.ref_lon = float(lons.mean())
        local = np.array(
            [latlon_to_local(lon, lat, self.ref_lat, self.ref_lon) for lon, lat in zip(lons, lats)]
        )
        self._coords = local
        self._tree = cKDTree(local)

    def snap(self, line: GeoLine) -> list:
        """Snap each (lon, lat) point to its nearest graph node id."""
        local = np.array(
            [latlon_to_local(lon, lat, self.ref_lat, self.ref_lon) for lon, lat in line]
        )
        _, idx = self._tree.query(local)
        return [self.node_ids[i] for i in np.atleast_1d(idx)]


def route_through_nodes(graph: nx.Graph, snapped: list) -> tuple[GeoLine, float, list]:
    """Build a road-snapped route through an ordered list of node ids.

    Returns (geo_line, total_distance_m, node_path). Consecutive duplicate nodes
    are collapsed; unreachable legs raise ``nx.NetworkXNoPath`` to the caller.
    """
    node_path: list = []
    total = 0.0
    deduped = [snapped[0]]
    for n in snapped[1:]:
        if n != deduped[-1]:
            deduped.append(n)

    for a, b in zip(deduped, deduped[1:]):
        leg = nx.shortest_path(graph, a, b, weight="length")
        total += nx.shortest_path_length(graph, a, b, weight="length")
        if node_path and node_path[-1] == leg[0]:
            node_path.extend(leg[1:])
        else:
            node_path.extend(leg)

    if not node_path:
        node_path = deduped
    geo = [(graph.nodes[n]["x"], graph.nodes[n]["y"]) for n in node_path]
    return geo, total, node_path
