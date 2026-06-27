"""FastAPI application factory and wiring.

``create_app`` lets tests inject an in-memory store and a synthetic graph
provider; the default production app uses the osmnx-backed provider behind the
optional ``[osm]`` extra.
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import Settings, get_settings
from app.jobs.service import GenerationService, GraphProvider
from app.jobs.store import InMemoryJobStore, JobStore

API_TITLE = "Ghost Tracks API"
API_VERSION = "0.1.0"
API_DESCRIPTION = (
    "GPS-art route generation. Submit a drawing, poll the async job, and export "
    "the chosen candidate as GPX or GeoJSON. The generation engine is server-side "
    "only; clients hold the contract, never the algorithm."
)


def create_app(
    store: JobStore | None = None,
    graph_provider: GraphProvider | None = None,
    settings: Settings | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    store = store or InMemoryJobStore()

    if graph_provider is None:
        from app.jobs.providers import make_osmnx_provider

        graph_provider = make_osmnx_provider(settings)

    app = FastAPI(title=API_TITLE, version=API_VERSION, description=API_DESCRIPTION)
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=settings.cors_allow_origin_regex,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.state.settings = settings
    app.state.store = store
    app.state.service = GenerationService(store, graph_provider, settings)

    @app.get("/health", tags=["meta"])
    def health() -> dict:
        return {"status": "ok", "version": API_VERSION}

    app.include_router(router)
    return app


def demo_app() -> FastAPI:
    """Fully offline app backed by a synthetic San Francisco street grid.

    No osmnx, no network — for local demos and end-to-end smoke tests:
    ``uvicorn app.main:demo_app --factory``. Production uses ``create_app``.
    """
    from app.engine.graph import build_grid_graph

    grid = build_grid_graph(rows=40, cols=40, center_lat=37.7749, center_lon=-122.4194, spacing_m=80.0)
    settings = Settings(
        search_scales_m=(400.0, 800.0, 1200.0),
        search_rotations=4,
        search_centers=8,
        distance_band_min_m=300.0,
        distance_band_max_m=9000.0,
    )
    return create_app(graph_provider=lambda req: grid, settings=settings)
