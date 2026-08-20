"""Generation service: orchestrates one job from request to stored candidates.

It depends on a ``graph_provider`` callable rather than on ``osmnx`` so the
engine stays network-free and testable. Production injects an osmnx-backed
provider; tests inject a synthetic grid.
"""
from __future__ import annotations

from typing import Callable

import networkx as nx

from app.api.schemas import GenerationRequest, Mode
from app.config import Settings
from app.drawing.capture import (
    EmptyDrawingError,
    canonicalize_strokes,
    canonicalize_svg_path,
)
from app.engine.search import SearchParams
from app.engine.types import CanonicalPolyline
from app.engine.variants import get_engine
from app.jobs.store import JobStore

GraphProvider = Callable[[GenerationRequest], nx.Graph]


class GenerationError(Exception):
    """Raised with a human-readable reason when a job cannot be completed."""


def canonical_from_request(req: GenerationRequest, resample_count: int) -> CanonicalPolyline:
    d = req.drawing
    if d.kind.value == "strokes":
        strokes = [[(p.x, p.y) for p in stroke] for stroke in (d.strokes or [])]
        if not any(strokes):
            raise EmptyDrawingError("no stroke points provided")
        return canonicalize_strokes(strokes, resample_count)
    if d.kind.value == "image":
        if not d.image_b64:
            raise EmptyDrawingError("no image data provided")
        from app.drawing.image import vectorize_image  # lazy: cv2/skimage are optional
        strokes = vectorize_image(d.image_b64)
        return canonicalize_strokes(strokes, resample_count)
    return canonicalize_svg_path(d.path or "", resample_count)


def _search_params(req: GenerationRequest, settings: Settings) -> SearchParams:
    c = req.constraints
    lo = c.distance_min_m if c.distance_min_m is not None else settings.distance_band_min_m
    hi = c.distance_max_m if c.distance_max_m is not None else settings.distance_band_max_m
    radius = c.radius_m if c.radius_m is not None else settings.near_me_radius_m
    return SearchParams(
        scales_m=settings.search_scales_m,
        rotations=settings.search_rotations,
        centers=settings.search_centers,
        top_k=settings.top_k,
        distance_band_m=(lo, hi),
        overlap_penalty_m=settings.overlap_penalty_m,
        low_fidelity_threshold_m=settings.low_fidelity_threshold_m,
        frechet_points=settings.resample_count,
        near_me_radius_m=radius,
    )


class GenerationService:
    def __init__(
        self, store: JobStore, graph_provider: GraphProvider, settings: Settings
    ) -> None:
        self._store = store
        self._graph_provider = graph_provider
        self._settings = settings

    def run(self, job_id: str, req: GenerationRequest) -> None:
        self._store.set_running(job_id)
        try:
            canonical = canonical_from_request(req, self._settings.resample_count)
            graph = self._graph_provider(req)
            if graph is None or graph.number_of_nodes() == 0:
                raise GenerationError("no street graph available for the requested area")
            params = _search_params(req, self._settings)

            if req.mode == Mode.near_me:
                c = req.constraints
                if c.user_lat is None or c.user_lon is None:
                    raise GenerationError("near_me mode requires user_lat and user_lon")
            engine = get_engine()
            candidates = engine.generate(canonical, req.mode, req.constraints, params, graph)

            if not candidates:
                raise GenerationError(
                    "no runnable route fits the drawing within the given constraints"
                )
            self._store.set_succeeded(job_id, candidates)
        except (EmptyDrawingError, GenerationError) as e:
            self._store.set_failed(job_id, str(e))
        except Exception as e:  # defensive: never leave a job stuck in running
            self._store.set_failed(job_id, f"internal error: {type(e).__name__}: {e}")
