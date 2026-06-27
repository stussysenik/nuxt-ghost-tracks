## Why

The MVP engine produces **degenerate output**: in the live UI the five "candidates"
are byte-identical (5.37 km / err 73 m). This is not a tuning bug — it is a
**system-design** failure. We assumed an algorithm (rigid similarity-transform
template-match, then snap-each-point-to-nearest-node, then shortest-path between
snaps) before we had any evidence it could reproduce an *arbitrary* drawing on a real
street network. It cannot, for three structural reasons:

1. **Rigid template-match, not interpretation.** The drawing is frozen into one
   ordered 64-point polyline that is only slid/scaled/rotated. There is no
   abstraction of the shape into strokes/corners and no non-rigid give, so a shape
   can never settle onto a constrained street lattice — fidelity is capped by the
   template↔network mismatch, not by search quality.
2. **Snap-then-shortest-path destroys the shape.** `route_through_nodes` takes the
   *shortest* path between consecutive snapped nodes — which minimizes distance, not
   shape adherence — discarding the curve geometry between samples *before* scoring
   sees it. That is why Fréchet cannot separate placements and the top-K collapses to
   one route repeated.
3. **No diversity, no topology.** Top-K is the five lowest scores from adjacent grid
   cells (near-duplicates). Nothing models stroke order, closure, or the
   self-intersections an arbitrary drawing requires.

The honest fix is not "ship a better algorithm" — it is to **stop asserting the
algorithm and start discovering it with evidence**. The product requirement is "it
can be *any* drawing," so we build the measurement substrate that makes that
requirement falsifiable, establish a numeric baseline, and iterate engine variants
as experiments — promoting one only when it provably beats the board. CS and deep
learning earn their place by score, not by assertion. This is the zero-to-one,
test-dataset-first path.

## What Changes

- **Introduce an evaluation harness as the new center of gravity.** A curated
  **benchmark dataset** of drawings across a difficulty ladder (primitive shapes →
  letters/initials → complex line-art → arbitrary uploaded images) and a
  **quantitative scoreboard** (shape fidelity, candidate diversity, runnability,
  cross-region robustness) with **regression gates**. Nothing about the engine is
  considered "better" until the board says so.
- **Measure the current engine as the baseline.** Run V1 through the harness and
  record its numbers (expected: candidate diversity ≈ 0, a hard fidelity ceiling) so
  every later change is judged against evidence, not vibes.
- **Reframe `route-generation` as an engine-variant ladder.** Each algorithm is a
  falsifiable experiment behind a stable internal interface: V2 — Fréchet-constrained
  map-matching on a product graph (curve-on-graph fitting, replacing
  snap-then-shortest-path); V3 — non-rigid shape abstraction (decompose into directed
  strokes/corners, allow bounded deformation, model closure/order); V_n — an optional
  **learned** model. A variant is promoted to default only when it beats the board.
- **Add real candidate diversity.** Returned candidates must be spatially/structurally
  distinct local optima, not adjacent grid cells.
- **Add image ingestion ("load any image").** A new deterministic front door:
  arbitrary raster → edges/contour (Canny/contour) or skeleton for line-art and
  handwriting (Zhang–Suen) → ordered multi-stroke polyline → the existing canonical
  `normalize()` pipeline. No VLM in the core path.

Out of scope for this change (sequenced next, not built here): the **Rust/PyO3
hot-core** performance swap (deferred until the winning algorithm is proven in
Python and the bottleneck is measured); a VLM-assisted vectorization side-door; auth,
billing, and social features. The **OpenAPI contract and both generated clients stay
unchanged** — this is an engine-and-evidence change behind the existing boundary.

## Capabilities

### New Capabilities
- `engine-evaluation`: The benchmark drawing dataset, the quantitative metric suite
  (fidelity / diversity / runnability / robustness), the scoreboard + regression
  gate, the baseline measurement of V1, and the promotion rule by which an engine
  variant becomes the default. This is the evidence substrate that governs all engine
  work going forward.
- `image-ingestion`: Accept an arbitrary raster image and deterministically vectorize
  it into an ordered, possibly multi-stroke polyline that feeds the existing canonical
  drawing pipeline — making "load any image" a first-class input alongside strokes and
  SVG paths.

### Modified Capabilities
<!-- Expressed as ADDED requirements on route-generation because the bootstrap
     baseline spec is not yet archived; these extend, not rewrite, that capability. -->
- `route-generation`: Add an engine-variant ladder gated by `engine-evaluation`, a
  shape-faithful fitting formulation (map-matching + non-rigid abstraction) that
  replaces snap-then-shortest-path as the fidelity primitive, and a hard
  candidate-diversity requirement — while preserving the existing determinism and
  runnability contract.

## Impact

- **New code**: `backend/eval/` (dataset, metrics, scoreboard, runner);
  `backend/app/engine/variants/` (versioned engine implementations behind one
  interface); `backend/app/drawing/image.py` (vectorization). New dev deps:
  `opencv-python`/`scikit-image` (vectorization), `pytest-benchmark` or a small custom
  scoreboard runner.
- **Determinism preserved**: vectorization is fixed-parameter and reproducible; any
  learned variant must be deterministic at inference (pinned weights, fixed
  preprocessing, eval mode) — training is offline and never on the request path.
- **Contract unchanged**: no change to `backend/openapi.json`, `app/types/api.d.ts`,
  or the Swift client. Image input enters through the existing drawing DTO / a new
  request field that does not alter response shapes.
- **CI**: the scoreboard runs in CI as a regression gate so a variant that lowers
  fidelity or diversity fails the build.
- **Deferred**: Rust/PyO3 core, VLM side-door — explicitly not in this change.
