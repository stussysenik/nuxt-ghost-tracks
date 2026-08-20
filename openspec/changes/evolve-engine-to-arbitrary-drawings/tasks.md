# Tasks — evolve-engine-to-arbitrary-drawings

Evidence first: build the harness and baseline before any new engine. A variant is
only "done" when the scoreboard says it beat the board.

## 1. Engine interface & V1 wrap (capability: route-generation)

- [x] 1.1 Define an `Engine` protocol `generate(canonical, mode, constraints, params) -> list[Candidate]` in `backend/app/engine/variants/__init__.py` with a config-driven registry + default selection
- [x] 1.2 Move the current algorithm verbatim into `variants/v1_template.py` and wrap it to satisfy the protocol; route `app/engine/search.py` callers through the registry — no behavior change
- [x] 1.3 Unit tests: registry resolves the default, V1 wrap returns byte-identical candidates to pre-refactor output (golden test)

## 2. Evaluation harness (capability: engine-evaluation)

- [x] 2.1 Scaffold `backend/eval/` (runner, metrics, dataset, scoreboard); add dev deps (`opencv-python`/`scikit-image`, scoreboard runner)
- [x] 2.2 Metrics module: fidelity (absolute + size-normalized Fréchet), diversity (centroid distance + route-set Jaccard), runnability (band/overlap/turn density), robustness (cross-region fidelity variance) — each pure + unit-tested on hand-built inputs
- [x] 2.3 Dataset loader + tier-0/1/2 fixtures (primitives, letters, line-art) committed under `backend/eval/dataset/`; determinism test (byte-identical reload)
- [x] 2.4 Scoreboard runner: run every registered variant over the dataset → per-axis table; serialize to a committed artifact
- [x] 2.5 Tests: diversity metric → ~0 on identical candidates; robustness reflects injected variance

## 3. Baseline measurement (capability: engine-evaluation)

- [x] 3.1 Run the scoreboard for V1; commit the baseline artifact
- [x] 3.2 Assert the recorded baseline shows near-minimum diversity on a known-degenerate fixture (the bug, captured as a regression fixture)
- [x] 3.3 Wire the scoreboard regression gate into CI (`.github/workflows`): default-variant fidelity/diversity must not regress beyond tolerance

## 4. Image ingestion (capability: image-ingestion)

- [x] 4.1 `backend/app/drawing/image.py`: decode → grayscale → branch (Canny+contour vs. Zhang–Suen skeleton) → ordered multi-stroke trace → `list[stroke]`
- [x] 4.2 Feed strokes into existing `points_from_strokes`/`normalize`; blank/uniform image → `EmptyDrawingError`
- [x] 4.3 Accept image input at the capture front door without changing response DTOs (new request field only)
- [x] 4.4 Add tier-3 raster fixtures to the dataset; tests: deterministic vectorization (byte-identical), line-art centerline (not double-outline), multi-component ordering, blank-image rejection

## 5. V2 — Fréchet-constrained map-matching (capability: route-generation)

- [ ] 5.1 Implement `variants/v2_frechet_match.py`: build the free-space / Fréchet DAG over (graph node × curve progress); search the graph walk minimizing Fréchet to the target curve
- [ ] 5.2 Candidate diversity selection: cluster the search space, return K distinct local optima (centroid + route-set distinctness threshold)
- [ ] 5.3 Tests: routes are real/connected; between-sample geometry preserved on a curved fixture; diversity gate passes
- [ ] 5.4 Run the scoreboard; **promote V2 to default only if it beats the V1 baseline** on the gated axes — record the run

## 6. V3 — non-rigid shape abstraction (capability: route-generation)

- [ ] 6.1 `variants/v3_abstract.py`: decompose canonical polyline into directed strokes + dominant corners (simplification + corner detection); align features under bounded deformation; model closure/order
- [ ] 6.2 Tests: corner/closure handling on star + signature fixtures; determinism per variant
- [ ] 6.3 Scoreboard run; promote to default only on evidence vs. the current default

## 7. V_n — optional learned variant (capability: route-generation) — gated, may be dropped

- [ ] 7.1 Identify the weakest board axis from §5–§6; decide if a learned component (stroke-saliency / image→stroke ordering / route re-ranker) is warranted by the evidence — if not, stop here and record why
- [ ] 7.2 If warranted: train offline, pin weights, implement `variants/vn_learned.py` deterministic at inference; scoreboard run; promote only if it beats the prior default

## 8. Validation & handoff

- [ ] 8.1 Full backend test suite + scoreboard green; confirm `openapi.json` and `app/types/api.d.ts` are unchanged (contract-drift gate passes)
- [ ] 8.2 Update `backend/README.md` engine section + a short `backend/eval/README.md` (how to run the board, read the scoreboard, add a fixture/variant)
- [ ] 8.3 `openspec validate evolve-engine-to-arbitrary-drawings --strict --no-interactive` passes
