"""Production graph providers (network + osmnx backed).

Imported lazily and only when running the real service, so the engine and test
suite never pull the heavy optional ``[osm]`` stack.
"""
from __future__ import annotations

import networkx as nx

from app.api.schemas import GenerationRequest, Mode
from app.config import Settings
from app.engine.graph import LRURegionCache, OsmnxRegionLoader, _to_engine_graph
from app.jobs.service import GenerationError


def make_osmnx_provider(settings: Settings):
    """Build a graph provider that loads walkable OSM graphs.

    Mode 1 loads/caches a regional graph by name; Mode 2 builds a local graph
    around the user's point at radius distance.
    """
    cache = LRURegionCache(
        OsmnxRegionLoader(settings.region_cache_dir), max_size=settings.region_cache_size
    )

    def provider(req: GenerationRequest) -> nx.Graph:
        if req.mode == Mode.anywhere:
            region = req.constraints.region
            if not region:
                raise GenerationError("anywhere mode requires a region")
            return cache.load(region)

        c = req.constraints
        if c.user_lat is None or c.user_lon is None:
            raise GenerationError("near_me mode requires user_lat and user_lon")
        import osmnx as ox  # lazy

        radius = c.radius_m if c.radius_m is not None else settings.near_me_radius_m
        g = ox.graph_from_point((c.user_lat, c.user_lon), dist=radius, network_type="walk")
        return _to_engine_graph(g)

    return provider
