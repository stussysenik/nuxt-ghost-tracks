## Context

Ghost Tracks is a GPS-art generator: a user draws a shape and the system returns a route that follows real streets so closely that running it produces a GPS trace resembling the drawing. The defining technical problem is fitting an arbitrary 2D curve onto a real, runnable street network — a computational-geometry + graph-routing problem, not a learning problem. The output must be deterministic ("same input → same route"), grounded in reality (only real, connected, runnable roads), and physically runnable (sane total distance, limited backtracking).

The system spans three deployables that must stay in sync:
- a **server-side engine** (the IP) that does the fitting,
- a **Nuxt web client**, and
- a **Swift/TCA iOS client** (`~/Desktop/swift-ghost-tracks`).

Constraints established during design:
- The algorithm must remain **server-side only** — it is the SaaS moat and must never ship inside a client bundle.
- Clients are **thin** and share a **contract, not source**: one OpenAPI schema generates both the TS and Swift clients.
- MVP-first: pick the boring, owned, fast-to-iterate stack; defer performance engineering until a measured bottleneck appears.

## Goals / Non-Goals

**Goals:**
- A deterministic engine that turns a normalized drawing into ranked, runnable, road-snapped route candidates for **both** Mode 1 (fit anywhere) and Mode 2 (fit near me).
- A single OpenAPI contract as the source of truth for both clients.
- GPX export + GeoJSON preview for any chosen candidate.
- Asynchronous job semantics so the UI stays responsive during placement search.

**Non-Goals:**
- No ML/LLM/vision in the core generation path (a VLM photo-vectorizer is a later, optional side-door).
- No accounts, billing, or subscription gating in this change (designed-for, not built).
- No Rust/Valhalla/OSRM routing engine yet — `osmnx`/`networkx` is the MVP, swapped only on a proven bottleneck.
- No offline/on-device generation (the street graph + algorithm stay on the server).

## Decisions

### D1 — Core engine: deterministic geometry + graph routing (not ML)
The fitter resamples the drawing to a fixed-length normalized polyline, then for each candidate placement projects the polyline to geo-coordinates, snaps each vertex to the nearest walkable graph node, routes between consecutive snapped nodes on the OSM pedestrian graph, and scores the resulting road-polyline against the target with **discrete Fréchet distance** plus runnability penalties (distance band, self-overlap, connectivity).
- **Why:** Deterministic, cheap per request, fully owned (the moat), and able to *guarantee* real runnable roads — which a neural net cannot.
- **Alternatives considered:** Seq2seq/diffusion route generation (needs nonexistent (drawing→real-route) training data, non-deterministic, can hallucinate unroutable geometry). Pure nearest-road map-matching without placement search (can't do Mode 1's "find where it fits").

### D2 — Backend: Python / FastAPI
- **Why:** Richest geospatial ecosystem (`osmnx`, `shapely`, `networkx`, `GeoPandas`, `scipy`); FastAPI auto-emits the OpenAPI schema that drives client codegen; fastest iteration on the algorithm (the moat is algorithm quality, not raw FLOPs).
- **Alternatives considered:** Julia (elite numerics, far thinner geo/web ecosystem, smaller talent pool — premature for a v1 bottlenecked on algorithm design); Node/Nitro-only (weak geospatial libraries, would reinvent `osmnx`/`shapely`).

### D3 — Routing/graph for MVP: `osmnx` + `networkx`, in-memory per region
Build/cache a walkable graph per region from OSM; use nearest-node snapping and shortest-path routing. Graphs are cached on disk and in memory keyed by region.
- **Why:** Zero external routing dependency, deterministic, good enough to ship both modes.
- **Alternatives considered:** Self-hosted OSRM/Valhalla (faster, map-matching built-in, but heavy ops for v1) — explicitly deferred to the post-bottleneck swap. Google Roads/Directions API (per-call cost incompatible with viral scale, less control over the optimization).

### D4 — Async generation jobs
`POST /generations` returns a job id immediately; clients poll `GET /generations/{id}` (or subscribe to a stream) for `pending → running → succeeded/failed` and then read ranked candidates. Long searches never block a request.
- **Why:** Placement search over a graph is seconds, not milliseconds; both clients need a responsive UX and identical semantics.
- **Alternatives considered:** Synchronous request (blocks, times out on large Mode 1 searches); WebSocket-only (more client complexity; polling is the MVP-simple baseline, streaming optional).

### D5 — Persistence: Postgres + PostGIS (+ JSONB), pgvector-ready
Store users-to-be, drawings, generation jobs, and candidates (GPX + GeoJSON + scores + placement). PostGIS indexes candidates/routes geographically; JSONB holds unstructured candidate metadata.
- **Why:** One boring, bulletproof store covering structured + unstructured + geo; pgvector available later for shape-similarity result caching.
- **Alternatives considered:** SurrealDB (multi-model is attractive, but the heavy geo runs in-memory in `shapely`/`osmnx`, not the DB, so SurrealDB's operational risk isn't earned). SQLite (no real geo indexing at scale).

### D6 — Contract-first clients
FastAPI emits OpenAPI; `openapi-typescript` generates the Nuxt client and `swift-openapi-generator` generates the iOS client. Both regenerate from the same schema in CI.
- **Why:** Guarantees the two clients never drift; the contract is the only shared artifact; the algorithm stays server-side.

### D7 — Rendering & export
Clients render with MapLibre GL over OSM tiles; export is standards-compliant GPX (track of route points) plus GeoJSON for preview.
- **Why:** No per-load tile cost at viral scale; GPX is the universal running-app interchange format.

## Risks / Trade-offs

- **Mode 2 may find no good fit in sparse/rural grids** → return a scored "best partial match" with an explicit low-fidelity flag rather than failing; let the client surface the trade-off and suggest Mode 1.
- **`osmnx`/`networkx` placement search is slow for large Mode 1 sweeps** → bound the candidate set, cache regional graphs, and treat the Rust/Valhalla swap (D3) as the first scaling lever once profiled.
- **Determinism vs. caching** → fix all tunables (resample count, search grid, RNG seeds) in the request so identical inputs yield identical candidates and results are safely cacheable.
- **Large OSM graphs strain memory** → cache per-region with an LRU eviction policy and a bounded working-region size; never load a whole country into one process.
- **Contract drift between clients** → CI regenerates both clients from the committed OpenAPI schema and fails on diff; no hand-written DTOs.
- **IP leakage** → no engine code or graph data in any client bundle; clients only ever hold DTOs and rendered geometry.

## Migration Plan

Greenfield — no migration. Rollout order: (1) stand up FastAPI + Postgres/PostGIS and the engine behind the async API; (2) commit the OpenAPI schema and wire codegen; (3) build the Nuxt thin client; (4) build the Swift/TCA client from the same schema. Each layer is independently runnable and testable. Rollback is per-deployable (revert a client without touching the engine).

## Open Questions

- Mode 1 region search space for v1: a single user-selected city, or a fixed set of seeded metro anchors? (Leaning: user-selected city to bound search cost.)
- Default target distance band and how the user sets it (fixed presets vs. free slider).
- Candidate count returned per generation (top-K) and the exact runnability penalty weights — to be tuned empirically against real drawings.
- Streaming (SSE/WebSocket) for job status in v1, or polling only? (MVP leans polling, streaming optional.)
