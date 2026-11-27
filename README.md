# Ghost Tracks

Sketch a shape and get a GPX route that reproduces it on real streets.

**Reviewed 2026-11-27** · 2026-06-27 → 2026-08-20 · 4 commits

- **What it is** — Nuxt 3 SPA over a FastAPI geometry-and-routing engine that fits curves onto street graphs.
- **Focus** — Turn an arbitrary drawing into ranked, runnable routes without shipping the fitting algorithm.
- **Learning outcome** — Draw, choose fit-anywhere or near-me bounds, preview on MapLibre and export GPX.
- **Innovation** — `backend/openapi.json` is the only shared artifact: web types generate from it, the iOS sibling regenerates from the same file, and CI breaks on drift.
- **Build** — 54 days, 4 commits

## Screenshots / evidence

No captured visual surface — engine and SPA with no committed screenshots.

## Run

```bash
# backend
cd backend && uv venv && uv pip install -e . pytest httpx
uv run pytest
uv run uvicorn app.main:demo_app --factory --port 8000
# web client
npm install
npm run dev
```

## Details

The demo backend runs on a synthetic SF grid — no osmnx or network needed. Fit-anywhere takes a `region`; near-me takes `user_lat`, `user_lon` and `radius_m`; both respect `distance_min_m … distance_max_m`. Nuxt stays pinned to 3.14.x because `vite-builder` 3.21.x breaks SPA dev under Vite 7/8.
