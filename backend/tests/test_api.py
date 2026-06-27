"""generation-api: accept/reject, polling, results, export, IP boundary."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.engine.graph import build_grid_graph
from app.jobs.store import InMemoryJobStore
from app.main import create_app

SF_LAT, SF_LON = 37.7749, -122.4194


@pytest.fixture
def client():
    grid = build_grid_graph(rows=36, cols=36, center_lat=SF_LAT, center_lon=SF_LON, spacing_m=80.0)
    settings = Settings(
        resample_count=40,
        search_scales_m=(400.0, 800.0, 1200.0),
        search_rotations=4,
        search_centers=6,
        top_k=4,
        distance_band_min_m=300.0,
        distance_band_max_m=9000.0,
    )
    app = create_app(
        store=InMemoryJobStore(), graph_provider=lambda req: grid, settings=settings
    )
    return TestClient(app)


def _strokes_request(mode="anywhere", **constraints):
    return {
        "drawing": {
            "kind": "strokes",
            "strokes": [[{"x": 0, "y": 0}, {"x": 0, "y": 2}, {"x": 1, "y": 3}, {"x": 2, "y": 2}, {"x": 2, "y": 0}]],
        },
        "mode": mode,
        "constraints": {"region": "test-grid", **constraints},
    }


def _poll(client, job_id):
    for _ in range(20):
        r = client.get(f"/generations/{job_id}")
        body = r.json()
        if body["status"] in ("succeeded", "failed"):
            return body
    return body


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_openapi_served(client):
    schema = client.get("/openapi.json").json()
    assert "/generations" in schema["paths"]
    assert "/generations/{job_id}" in schema["paths"]
    assert "/candidates/{candidate_id}/gpx" in schema["paths"]


def test_submit_returns_pending_or_running(client):
    r = client.post("/generations", json=_strokes_request())
    assert r.status_code == 202
    body = r.json()
    assert body["status"] in ("pending", "running")
    assert body["id"]


def test_empty_drawing_rejected_no_job(client):
    bad = _strokes_request()
    bad["drawing"]["strokes"] = [[]]
    r = client.post("/generations", json=bad)
    assert r.status_code == 422


def test_near_me_requires_location(client):
    r = client.post("/generations", json=_strokes_request(mode="near_me"))
    assert r.status_code == 422


def test_full_lifecycle_succeeds_with_candidates(client):
    job_id = client.post("/generations", json=_strokes_request()).json()["id"]
    body = _poll(client, job_id)
    assert body["status"] == "succeeded"
    assert len(body["candidates"]) >= 1
    cand = body["candidates"][0]
    assert set(cand.keys()) == {"id", "distance_m", "shape_error_m", "low_fidelity", "placement"}


def test_failed_job_reports_reason(client):
    # impossible distance band -> no candidates -> failed with reason
    req = _strokes_request(distance_min_m=1e6, distance_max_m=2e6)
    job_id = client.post("/generations", json=req).json()["id"]
    body = _poll(client, job_id)
    assert body["status"] == "failed"
    assert body["reason"]
    assert body["candidates"] == []


def test_unknown_job_404(client):
    assert client.get("/generations/does-not-exist").status_code == 404


def test_gpx_and_preview_export(client):
    job_id = client.post("/generations", json=_strokes_request()).json()["id"]
    body = _poll(client, job_id)
    cid = body["candidates"][0]["id"]

    gpx = client.get(f"/candidates/{cid}/gpx")
    assert gpx.status_code == 200
    assert "application/gpx+xml" in gpx.headers["content-type"]
    assert "<gpx" in gpx.text

    preview = client.get(f"/candidates/{cid}/preview").json()
    assert preview["type"] == "FeatureCollection"
    assert len(preview["features"]) == 2


def test_unknown_candidate_export_404(client):
    assert client.get("/candidates/nope/gpx").status_code == 404
    assert client.get("/candidates/nope/preview").status_code == 404


def test_no_engine_internals_over_the_wire(client):
    """The job response must carry only DTO data, never route geometry or graph
    internals (those live behind the export endpoints)."""
    job_id = client.post("/generations", json=_strokes_request()).json()["id"]
    body = _poll(client, job_id)
    leaked = {"route", "graph", "node_path", "nodes", "target_outline", "overlap_ratio"}
    assert leaked.isdisjoint(set(body["candidates"][0].keys()))
