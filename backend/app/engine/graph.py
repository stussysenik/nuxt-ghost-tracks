"""Region graph loading and caching.

The engine depends only on the :class:`RegionGraphLoader` protocol, never on
``osmnx`` directly. Production wires :class:`OsmnxRegionLoader` (a heavy,
network-backed loader behind the optional ``[osm]`` extra); tests and offline
runs inject a deterministic synthetic graph. This keeps the engine fully
testable without network access and keeps OSM data off any client.

Graph convention (matches osmnx): an undirected ``networkx`` graph whose nodes
carry ``x`` (lon) and ``y`` (lat) attributes and whose edges carry ``length``
(meters).
"""
from __future__ import annotations

from collections import OrderedDict
from pathlib import Path
from typing import Protocol

import networkx as nx

from app.engine.geo import haversine_m


class RegionGraphLoader(Protocol):
    def load(self, region_key: str) -> nx.Graph:  # pragma: no cover - interface
        ...


class LRURegionCache:
    """Wraps any loader with an in-memory LRU keyed by region.

    Bounds memory so a process never holds more than ``max_size`` regional
    graphs (the "never load a whole country" guardrail from the design).
    """

    def __init__(self, loader: RegionGraphLoader, max_size: int = 4) -> None:
        self._loader = loader
        self._max = max_size
        self._cache: "OrderedDict[str, nx.Graph]" = OrderedDict()

    def load(self, region_key: str) -> nx.Graph:
        if region_key in self._cache:
            self._cache.move_to_end(region_key)
            return self._cache[region_key]
        graph = self._loader.load(region_key)
        self._cache[region_key] = graph
        self._cache.move_to_end(region_key)
        while len(self._cache) > self._max:
            self._cache.popitem(last=False)
        return graph

    @property
    def size(self) -> int:
        return len(self._cache)


class OsmnxRegionLoader:
    """Production loader: builds a walkable OSM graph per region and caches it
    on disk as GraphML. Requires the optional ``[osm]`` extra.

    ``region_key`` is a place name resolvable by Nominatim, e.g.
    ``"San Francisco, California, USA"``.
    """

    def __init__(self, cache_dir: Path) -> None:
        self._cache_dir = cache_dir
        self._cache_dir.mkdir(parents=True, exist_ok=True)

    def load(self, region_key: str) -> nx.Graph:
        import osmnx as ox  # lazy: heavy import, optional dependency

        safe = "".join(c if c.isalnum() else "_" for c in region_key)
        path = self._cache_dir / f"{safe}.graphml"
        if path.exists():
            g = ox.load_graphml(path)
        else:
            g = ox.graph_from_place(region_key, network_type="walk")
            ox.save_graphml(g, path)
        # Collapse to a simple undirected graph with the attributes the engine
        # relies on; ensures every edge has a numeric ``length``.
        return _to_engine_graph(g)


def _to_engine_graph(g: nx.Graph) -> nx.Graph:
    out = nx.Graph()
    for n, data in g.nodes(data=True):
        out.add_node(n, x=float(data["x"]), y=float(data["y"]))
    for u, v, data in g.edges(data=True):
        length = data.get("length")
        if length is None:
            length = haversine_m(
                out.nodes[u]["x"], out.nodes[u]["y"], out.nodes[v]["x"], out.nodes[v]["y"]
            )
        if out.has_edge(u, v) and out[u][v]["length"] <= length:
            continue
        out.add_edge(u, v, length=float(length))
    return out


def build_grid_graph(
    rows: int,
    cols: int,
    center_lat: float,
    center_lon: float,
    spacing_m: float = 100.0,
) -> nx.Graph:
    """Deterministic lattice 'street grid' for tests and offline runs.

    Produces a connected 4-neighbour grid centred on (center_lat, center_lon)
    with edges spaced ``spacing_m`` apart, carrying real haversine lengths.
    """
    from app.engine.geo import local_to_latlon

    g = nx.Graph()
    for r in range(rows):
        for c in range(cols):
            east = (c - (cols - 1) / 2) * spacing_m
            north = (r - (rows - 1) / 2) * spacing_m
            lon, lat = local_to_latlon(east, north, center_lat, center_lon)
            g.add_node((r, c), x=lon, y=lat)
    for r in range(rows):
        for c in range(cols):
            for dr, dc in ((0, 1), (1, 0)):
                nr, nc = r + dr, c + dc
                if nr < rows and nc < cols:
                    a, b = g.nodes[(r, c)], g.nodes[(nr, nc)]
                    length = haversine_m(a["x"], a["y"], b["x"], b["y"])
                    g.add_edge((r, c), (nr, nc), length=length)
    return g
