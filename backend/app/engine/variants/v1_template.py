"""V1 engine: the original template-match + snap-then-shortest-path algorithm.

This is the current shipped algorithm moved verbatim behind the Engine protocol.
It exists so the evaluation harness can measure its degeneracy as the baseline
against which every future variant is judged.
"""
from __future__ import annotations

import networkx as nx

from app.api.schemas import Constraints, Mode
from app.engine.search import SearchParams, generate_mode1, generate_mode2
from app.engine.types import Candidate, CanonicalPolyline
from app.engine.variants import register


@register("v1")
class V1TemplateEngine:
    def generate(
        self,
        canonical: CanonicalPolyline,
        mode: Mode,
        constraints: Constraints,
        params: SearchParams,
        graph: nx.Graph,
    ) -> list[Candidate]:
        if mode == Mode.near_me:
            if constraints.user_lat is None or constraints.user_lon is None:
                raise ValueError("near_me mode requires user_lat and user_lon in constraints")
            return generate_mode2(
                canonical,
                graph,
                params,
                constraints.user_lat,
                constraints.user_lon,
                params.near_me_radius_m,
            )
        return generate_mode1(canonical, graph, params)
