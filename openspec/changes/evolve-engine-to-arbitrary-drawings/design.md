# Design — Evidence-driven engine evolution

## Context

The MVP shipped one assumed algorithm. The screenshot proves it is degenerate
(identical candidates). We do not yet know the right way to map an *arbitrary*
drawing onto a street network, so the architectural goal of this change is **not** a
specific algorithm — it is the machinery that lets us *discover and prove* one:
a benchmark, a scoreboard, a baseline, and a swappable engine interface. Everything
else (V2 map-matching, V3 abstraction, V_n learned) is a hypothesis tested against
that machinery.

This is deliberately the inverse of the usual order: we build the test substrate
*first* (zero-to-one, evidence-before-assertion), then iterate engines until the
board says "any drawing" is satisfied.

## Goals / Non-goals

**Goals**
- Make "it can be any drawing" a *measurable, falsifiable* requirement.
- A stable internal `Engine` interface so variants are A/B-comparable on one board.
- A numeric baseline for V1 so progress is evidenced, not asserted.
- Real candidate diversity (distinct local optima, not adjacent grid cells).
- A deterministic image → polyline front door.

**Non-goals (this change)**
- Rust/PyO3 performance core (separate change, after a winner is proven).
- VLM-assisted vectorization.
- Any change to the OpenAPI contract or the generated clients.
- Online training. Learned variants, if any, ship pinned weights and run at inference
  only.

## Key decisions

### D1 — Evaluation harness is the product, the engine is a plugin
A versioned `Engine` protocol (`generate(canonical, mode, constraints, params) ->
list[Candidate]`) sits behind the existing API. V1 (current code, moved verbatim into
`variants/v1_template.py`) is wrapped to satisfy it unchanged, so the baseline is the
*real* shipped engine, not a re-implementation. New variants are new modules selected
by config. The scoreboard runs every registered variant over the dataset and emits a
table; CI gates on the default variant not regressing.

*Why:* decouples "how do we route a shape" from "is it better," which is the only way
to climb the difficulty ladder without thrash. Trade-off: one indirection layer —
justified because it is the spine of every later experiment.

### D2 — Metrics: fidelity, diversity, runnability, robustness
- **Fidelity** — discrete (and, for V2+, continuous/weak) Fréchet between route and
  target outline, in meters; plus a normalized recognizability proxy (Fréchet ÷ shape
  diagonal) so scores compare across scales.
- **Diversity** — pairwise distance between the K returned candidates (placement
  centroid distance + route-set Jaccard). A run where all candidates are near-
  identical scores ~0 and **fails the gate** — this is the metric that would have
  caught the current bug automatically.
- **Runnability** — distance-band compliance, self-overlap ratio, turn density.
- **Robustness** — fidelity variance of the *same* drawing placed across multiple
  seeded regions/grids (Manhattan grid vs. organic European core vs. suburban
  cul-de-sac), exposing template-match brittleness.

*Why these four:* they are exactly the axes the current engine fails on, so the board
is adversarial to the known failure mode by construction.

### D3 — Dataset as a difficulty ladder, fixtures in-repo
`backend/eval/dataset/` holds versioned, deterministic fixtures: tier 0 primitives
(line, circle, square, star), tier 1 letters/initials, tier 2 complex line-art
(the ghost, a heart, a signature), tier 3 arbitrary **raster images** that exercise
`image-ingestion`. Each fixture is `{id, tier, input (strokes|svg|image), expected:
{recognizable: bool, ...}}`. Inputs are committed so runs are reproducible offline and
in CI; large rasters are downscaled/quantized fixtures, not arbitrary photos.

### D4 — V2 is Fréchet-constrained map-matching on a product graph
Replace snap-then-shortest-path with a search over (graph-node × curve-progress):
build the free-space / Fréchet DAG between the target curve and the walkable graph
(Alt–Godau; Brakatsoulas–Wenk map-matching), and find the graph walk minimizing the
Fréchet distance to the curve. This is the single shape-faithful primitive the current
design lacks. Prove it in Python first; the O(|E|·|curve|) cost is the expected future
trigger for the deferred Rust core.

### D5 — V3 adds non-rigid abstraction, V_n optionally learns
V3 decomposes the canonical polyline into directed strokes + dominant corners
(polyline simplification + corner detection), aligns *features* under bounded
deformation, and models closure/order. A learned variant (V_n) is admitted **only**
if it beats V2/V3 on the board; candidate roles for learning where geometry is weak:
stroke-saliency (which parts must be preserved), image→stroke ordering, or a route
re-ranker. Any such model is deterministic at inference.

### D6 — Image ingestion is deterministic and multi-stroke
`backend/app/drawing/image.py`: decode → grayscale → (line-art? Zhang–Suen skeleton :
Canny + contour) → trace ordered paths → emit `list[stroke]` consumed by the existing
`points_from_strokes` / `normalize`. Fixed parameters → byte-identical output, so the
determinism contract extends to images. Unvectorizable input (blank/too-noisy) raises
the same `EmptyDrawingError` family the pipeline already handles.

## Risks / open questions

- **Continuous Fréchet cost in Python** may be too slow for the full sweep at tier 3 —
  acceptable here (correctness first); it is the explicit signal to schedule the Rust
  change.
- **Diversity vs. fidelity tension** — maximizing spread can admit weaker fits; the
  board records both so the trade-off is chosen on evidence, with a Pareto view rather
  than a single scalar.
- **Recognizability is partly subjective** — the proxy metric is a stand-in; a small
  human-rated subset calibrates it but is not on the CI gate.
- **Learned variant determinism** — must pin weights + ops; if a backend cannot
  guarantee bit-stable inference it is disqualified from the default slot.
