"""Scoreboard runner: all registered engines × all dataset fixtures → ScoreRow[].

Invoke as a script to generate / refresh baseline artifacts::

    uv run python -m eval.runner --output eval/baselines/v1_baseline.json

The runner is network-free: it uses the synthetic demo grid (same as tests).
Robustness scores use three shifted grid centers to simulate region variance.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import networkx as nx

from app.api.schemas import Constraints, Mode
from app.drawing.capture import canonicalize_strokes, canonicalize_svg_path
from app.engine.graph import build_grid_graph
from app.engine.search import SearchParams
from app.engine.variants import _REGISTRY, get_engine
from eval.dataset import Fixture, load_all_fixtures
from eval.metrics import diversity, fidelity, robustness, runnability

SF_LAT, SF_LON = 37.7749, -122.4194
RESAMPLE = 64

# Three grid centres to sample robustness (low cost — no osmnx needed)
_REGION_OFFSETS: list[tuple[float, float]] = [
    (0.0, 0.0),
    (0.01, 0.01),
    (-0.01, -0.01),
]


@dataclass
class ScoreRow:
    fixture_id: str
    tier: int
    engine: str
    fidelity_m: float
    fidelity_normalized: float
    diversity_centroid_m: float
    diversity_jaccard: float
    diversity_score: float
    runnability_overlap: float
    runnability_turns_per_km: float
    robustness_variance: float
    candidate_count: int


def _build_graphs() -> list[nx.Graph]:
    return [
        build_grid_graph(
            rows=40, cols=40,
            center_lat=SF_LAT + dlat,
            center_lon=SF_LON + dlon,
            spacing_m=80.0,
        )
        for dlat, dlon in _REGION_OFFSETS
    ]


def _demo_params() -> SearchParams:
    return SearchParams(
        scales_m=(400.0, 800.0, 1200.0),
        rotations=4,
        centers=8,
        top_k=5,
        distance_band_m=(300.0, 9000.0),
        overlap_penalty_m=1000.0,
        low_fidelity_threshold_m=150.0,
        frechet_points=RESAMPLE,
        near_me_radius_m=3000.0,
    )


def _canonical(fixture: Fixture):
    if fixture.input.kind == "strokes":
        return canonicalize_strokes(fixture.input.strokes or [], RESAMPLE)
    return canonicalize_svg_path(fixture.input.path or "", RESAMPLE)


def _run_one(engine_name: str, fixture: Fixture, graphs: list[nx.Graph]) -> ScoreRow:
    engine = get_engine(engine_name)
    params = _demo_params()
    constraints = Constraints()
    canonical = _canonical(fixture)

    cands = engine.generate(canonical, Mode.anywhere, constraints, params, graphs[0])
    if not cands:
        return ScoreRow(
            fixture_id=fixture.id, tier=fixture.tier, engine=engine_name,
            fidelity_m=float("inf"), fidelity_normalized=float("inf"),
            diversity_centroid_m=0.0, diversity_jaccard=1.0, diversity_score=0.0,
            runnability_overlap=1.0, runnability_turns_per_km=0.0,
            robustness_variance=0.0, candidate_count=0,
        )

    best = min(cands, key=lambda c: c.frechet_m)
    fid = fidelity(best.route, best.target_outline)
    div = diversity(cands)
    run = runnability(best)

    # Robustness: collect best fidelity across region seeds
    rob_scores = [best.frechet_m]
    for g in graphs[1:]:
        try:
            c2 = engine.generate(canonical, Mode.anywhere, constraints, params, g)
            if c2:
                rob_scores.append(min(c.frechet_m for c in c2))
        except Exception:
            pass
    rob = robustness(rob_scores)

    return ScoreRow(
        fixture_id=fixture.id,
        tier=fixture.tier,
        engine=engine_name,
        fidelity_m=fid.frechet_m,
        fidelity_normalized=fid.normalized,
        diversity_centroid_m=div.mean_centroid_dist_m,
        diversity_jaccard=div.mean_jaccard_similarity,
        diversity_score=div.diversity_score,
        runnability_overlap=run.overlap_ratio,
        runnability_turns_per_km=run.turn_density,
        robustness_variance=rob.fidelity_variance,
        candidate_count=len(cands),
    )


def run_scoreboard(
    engine_names: list[str] | None = None,
    max_tier: int = 2,
    graphs: list[nx.Graph] | None = None,
) -> list[ScoreRow]:
    """Run all (or named) engines over the dataset and return scored rows."""
    from app.engine.variants import _load_variants
    _load_variants()

    names = engine_names or list(_REGISTRY.keys())
    fixtures = load_all_fixtures(max_tier=max_tier)
    gs = graphs or _build_graphs()

    rows: list[ScoreRow] = []
    for name in names:
        for fixture in fixtures:
            try:
                rows.append(_run_one(name, fixture, gs))
            except Exception as exc:
                print(f"WARN: {name}/{fixture.id}: {exc}")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Run engine scoreboard and save artifact.")
    parser.add_argument("--output", default="eval/baselines/v1_baseline.json")
    parser.add_argument("--engine", nargs="*", help="Specific engine(s) to run")
    parser.add_argument("--max-tier", type=int, default=2)
    args = parser.parse_args()

    from eval.scoreboard import save

    rows = run_scoreboard(engine_names=args.engine, max_tier=args.max_tier)
    out = Path(args.output)
    save(rows, out)
    print(f"Wrote {len(rows)} rows → {out}")
    for r in rows:
        print(
            f"  {r.engine:6} {r.fixture_id:20} fidelity={r.fidelity_m:8.1f}m "
            f"diversity={r.diversity_score:.3f} candidates={r.candidate_count}"
        )


if __name__ == "__main__":
    main()
