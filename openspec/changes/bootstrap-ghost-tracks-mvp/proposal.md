## Why

People love GPS art ("Strava art") but creating a route that actually traces a recognizable shape on real streets is painful, manual, and rarely runnable. Ghost Tracks turns any drawing into a road-snapped, runnable route a person can physically run so their GPS trace draws the picture. The hard, valuable part is a deterministic geometry-and-routing engine that fits an arbitrary shape onto a real street network — that engine is the product and the IP. This change bootstraps the MVP: the server-side engine plus the API contract that thin web (Nuxt) and iOS (Swift/TCA) clients consume.

## What Changes

- Introduce a **server-side route-generation engine** (Python/FastAPI) that converts a normalized drawing into ranked, runnable, road-snapped route candidates using deterministic computational geometry + graph routing — no machine learning in the core path.
- Support **two generation modes** in v1:
  - **Mode 1 — fit anywhere**: search candidate regions (a chosen city or a set of anchors) for the best-fitting placement, free over location/scale/rotation.
  - **Mode 2 — fit near me**: constrain the fit to streets within a radius of the user's location, with a graceful "best partial match" fallback when the local grid can't host the shape.
- Define a single **OpenAPI contract** as the source of truth from which the TypeScript (Nuxt) and Swift (iOS) clients are generated — shared contract, not shared source. The algorithm never ships to a client (IP boundary).
- Provide **GPX export and map-preview geometry** for a chosen candidate so the route can be loaded into running apps and rendered on a map (MapLibre + OSM tiles).
- Establish **asynchronous generation semantics** (submit job → poll/stream status → fetch ranked candidates) because placement search over a street graph is not sub-second.

Out of scope for this change (noted for sequencing, not built here): user accounts, SaaS billing/subscriptions, photo-upload vectorization (the optional VLM side-door), social sharing, and the Rust/Valhalla performance swap (deferred until a measured bottleneck).

## Capabilities

### New Capabilities
- `drawing-capture`: Normalize an arbitrary user drawing (freehand strokes or an SVG path) into a canonical, resampled, scale-normalized polyline that is the deterministic input to generation.
- `route-generation`: The core engine — given a canonical drawing, a mode, and constraints (target distance band, location/radius), produce ranked runnable route candidates by searching placement, snapping to the OSM walkable graph, routing between points, and scoring shape fidelity (discrete Fréchet) plus runnability.
- `route-export`: Export a chosen candidate as a standards-compliant GPX file and as map-preview geometry (GeoJSON) for client rendering.
- `generation-api`: The public HTTP/OpenAPI contract both clients consume — async generation jobs (submit, status, candidates), the canonical request/response DTOs, and error semantics. This is the shared kernel boundary.

### Modified Capabilities
<!-- None — greenfield project, no existing specs. -->

## Impact

- **New systems**: Python/FastAPI backend service (`/backend`); `osmnx` + `networkx` + `shapely` + `scipy` for the geometry/routing core; Postgres + PostGIS for persistence and geo-indexed candidate/route storage.
- **Clients**: This repo (`nuxt-ghost-tracks`) becomes the thin Nuxt web client consuming the generated TS client; a sibling iOS project (`~/Desktop/swift-ghost-tracks`, Swift/TCA) consumes the generated Swift client. Both are downstream of the OpenAPI contract.
- **Contract/codegen**: OpenAPI schema emitted by FastAPI; `openapi-typescript` → web client, `swift-openapi-generator` → iOS client.
- **Data/infra dependencies**: OpenStreetMap extracts (graph build), MapLibre GL for rendering. No third-party routing API required for MVP (self-contained `osmnx`/`networkx`).
- **Deferred**: Rust/Valhalla/OSRM routing swap, auth/billing, photo vectorization — explicitly not in this change.
