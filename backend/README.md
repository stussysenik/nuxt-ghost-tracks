# Ghost Tracks — Backend (generation engine + API)

The server-side IP: a deterministic computational-geometry + graph-routing
engine that fits an arbitrary drawing onto real, runnable streets, behind an
async HTTP/OpenAPI contract. **No ML in the core path.** The algorithm never
ships to a client — clients consume the generated contract only.

## Layout

```
app/
  config.py            # all generation tunables (pinned for determinism)
  drawing/capture.py   # strokes/SVG -> canonical, resampled, unit-bbox polyline
  engine/
    geo.py             # equirectangular projection + haversine
    graph.py           # RegionGraphLoader (osmnx prod / injected test), LRU cache
    placement.py       # project unit polyline -> geo (center/scale/rotation)
    routing.py         # nearest-node snapping (KD-tree) + shortest-path routing
    scoring.py         # discrete Fréchet + backtracking/overlap penalty
    search.py          # Mode 1 (anywhere) & Mode 2 (near me) ranked search
  export/              # gpx.py, geojson.py
  jobs/                # store (in-memory/Postgres), service, async runner, providers
  api/                 # schemas (the OpenAPI DTOs), routes
  db/schema.sql        # Postgres + PostGIS production schema
main.py                # FastAPI app factory
openapi.json           # committed contract — source of truth for client codegen
```

## Run

```bash
uv venv && uv pip install -e .          # core engine + API
uv run pytest                           # 35 tests, fully offline & deterministic
uv run uvicorn app.main:create_app --factory --reload   # serve at :8000
```

OpenAPI docs at `/docs`, schema at `/openapi.json`. Regenerate the committed
contract after changing any DTO:

```bash
uv run python -c "import json;from app.main import create_app;\
json.dump(create_app(graph_provider=lambda r:None).openapi(),open('openapi.json','w'),indent=2,sort_keys=True)"
```

## Production extras (not needed for dev/tests)

- **OSM graphs** — `uv pip install -e '.[osm]'` pulls `osmnx`. The engine depends
  only on the `RegionGraphLoader` protocol; tests inject a synthetic grid, so the
  suite runs without network or the heavy geo stack.
- **Postgres/PostGIS** — `docker compose up -d db`, then set
  `GHOST_DATABASE_URL`. Without it the API uses an in-process store (the MVP
  default). Schema in `app/db/schema.sql`.

## API surface

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/generations` | submit drawing+mode+constraints → job id (async) |
| GET | `/generations/{id}` | poll status; ranked candidates on success / reason on failure |
| GET | `/candidates/{id}/gpx` | GPX export of a candidate route |
| GET | `/candidates/{id}/preview` | GeoJSON (snapped route + placed target) |
| GET | `/health` | liveness |

### Determinism

Identical (drawing, mode, constraints, tunables) → identical ordered
candidates. The search grid, resample count, and tie-breaks are all fixed; no
RNG in the generation path.
