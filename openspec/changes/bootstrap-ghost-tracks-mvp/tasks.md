## 1. Backend scaffold & infrastructure

- [x] 1.1 Create `/backend` FastAPI project (uv/poetry), with `osmnx`, `networkx`, `shapely`, `scipy`, `pydantic`, `gpxpy` pinned
- [x] 1.2 Add Postgres + PostGIS via docker-compose for local dev; create initial schema (drawings, generation_jobs, candidates) with PostGIS geometry columns and JSONB metadata
- [x] 1.3 Wire FastAPI app, health endpoint, and settings (region cache dir, resample count, search-grid params, distance band defaults)
- [x] 1.4 Add a background job runner (FastAPI BackgroundTasks or a worker) for async generation jobs

## 2. Drawing capture (capability: drawing-capture)

- [x] 2.1 Implement stroke-list and SVG-path parsing into a raw point list; reject empty geometry
- [x] 2.2 Implement arc-length resampling to fixed N points and unit-bbox scale normalization
- [x] 2.3 Guarantee determinism (fixed params → identical canonical polyline); unit tests for resample count, scale/translation invariance, byte-equality

## 3. Route generation engine (capability: route-generation)

- [x] 3.1 Region graph loader: build/cache walkable OSM graph per region with `osmnx`, LRU eviction, on-disk cache
- [x] 3.2 Placement model: project canonical polyline to geo coords given (location, scale, rotation); nearest-node snapping
- [x] 3.3 Routing: shortest-path between consecutive snapped nodes on the walkable graph to form a road-snapped route
- [x] 3.4 Scoring: discrete Fréchet distance vs. target + runnability penalties (distance band, self-overlap/backtracking)
- [x] 3.5 Mode 1 search: sweep location/scale/rotation over a selected region; return ranked top-K candidates
- [x] 3.6 Mode 2 search: constrain to radius around user location; best-partial-match low-fidelity fallback
- [x] 3.7 Enforce distance-band exclusion and deterministic ordering; tests covering both modes, runnability exclusion, and reproducibility

## 4. Export & preview (capability: route-export)

- [x] 4.1 GPX export for a candidate (ordered track points); not-found handling
- [x] 4.2 GeoJSON preview (snapped route line + placed target outline) in valid WGS84
- [x] 4.3 Tests: well-formed GPX, coordinate-complete GeoJSON, unknown-candidate errors

## 5. Generation API & contract (capability: generation-api)

- [x] 5.1 `POST /generations` (drawing + mode + constraints) → job id + initial status; validation rejects empty/invalid before queuing
- [x] 5.2 `GET /generations/{id}` → status (`pending|running|succeeded|failed`) + ranked candidates on success / reason on failure
- [x] 5.3 `GET /candidates/{id}/gpx` and `GET /candidates/{id}/preview` export endpoints
- [x] 5.4 Confirm FastAPI emits a complete OpenAPI schema; commit `openapi.json` as the source of truth
- [x] 5.5 API tests for accept/reject, polling, completed/failed retrieval, and "no engine internals over the wire"

## 6. Contract codegen & clients wiring

- [x] 6.1 Generate TypeScript client from `openapi.json` via `openapi-typescript`; place in the Nuxt repo
- [x] 6.2 Generate Swift client from `openapi.json` via `swift-openapi-generator`; place in `~/Desktop/swift-ghost-tracks`
- [x] 6.3 Add a CI check that regenerates both clients and fails on drift from the committed schema

## 7. Web client (Nuxt, thin)

- [x] 7.1 Drawing canvas → strokes/SVG path; mode toggle (anywhere / near me) and distance-band control
- [x] 7.2 Submit generation, poll job status, render candidate list
- [x] 7.3 MapLibre + OSM tiles preview of selected candidate; GPX download

## 8. iOS client (Swift/TCA, thin) — `~/Desktop/swift-ghost-tracks`

- [x] 8.1 Drawing capture view → strokes; mode + distance controls
- [x] 8.2 TCA feature: submit generation, poll status, hold candidate state via the generated client
- [x] 8.3 MapKit/MapLibre preview of selected candidate; share/export GPX

## 9. Verification

- [ ] 9.1 End-to-end: draw a shape → generate (both modes) → pick candidate → export GPX → import into a running app and confirm it traces the shape
  - Automated up to GPX export is verified end-to-end over live HTTP for both modes (`backend/scripts/verify_e2e.py`). The remaining step — importing the GPX into a running/navigation app and confirming the physical GPS trace — is a manual on-device check and is intentionally left open.
- [x] 9.2 Determinism check: identical inputs across two runs produce identical candidates
- [x] 9.3 Run `openspec validate bootstrap-ghost-tracks-mvp --strict` and the backend test suite green
