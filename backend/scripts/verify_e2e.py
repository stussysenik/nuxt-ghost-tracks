"""End-to-end + determinism verification against the in-process ASGI app.

Drives draw -> generate (both modes) -> poll -> export GPX/preview, and asserts
that identical inputs yield identical candidates (task 9.2). Runs fully offline
against the synthetic San Francisco grid (no osmnx, no network).

    uv run python scripts/verify_e2e.py
"""
from __future__ import annotations

import sys

from fastapi.testclient import TestClient

from app.main import demo_app

SHAPE = {
    "kind": "strokes",
    "strokes": [[{"x": 0, "y": 0}, {"x": 0, "y": 2}, {"x": 1, "y": 3}, {"x": 2, "y": 2}, {"x": 2, "y": 0}]],
}


def run(client: TestClient, mode: str, constraints: dict) -> dict:
    acc = client.post("/generations", json={"drawing": SHAPE, "mode": mode, "constraints": constraints})
    acc.raise_for_status()
    jid = acc.json()["id"]
    for _ in range(60):
        job = client.get(f"/generations/{jid}").json()
        if job["status"] in ("succeeded", "failed"):
            return job
    raise AssertionError("job never finished")


def signature(cands: list[dict]) -> list[tuple]:
    return [
        (
            round(c["distance_m"], 3),
            round(c["shape_error_m"], 4),
            round(c["placement"]["center_lat"], 7),
            round(c["placement"]["scale_m"], 3),
            round(c["placement"]["rotation_rad"], 6),
        )
        for c in cands
    ]


def main() -> int:
    client = TestClient(demo_app())

    j1 = run(client, "anywhere", {"region": "sf", "distance_min_m": 300, "distance_max_m": 9000})
    assert j1["status"] == "succeeded" and j1["candidates"], j1
    top = j1["candidates"][0]
    print(f"Mode 1: {len(j1['candidates'])} candidates; top dist={top['distance_m']:.0f}m err={top['shape_error_m']:.1f}m")

    gpx = client.get(f"/candidates/{top['id']}/gpx")
    assert gpx.status_code == 200 and "<gpx" in gpx.text
    prev = client.get(f"/candidates/{top['id']}/preview").json()
    assert sorted(f["properties"]["role"] for f in prev["features"]) == ["route", "target"]
    print(f"Export: GPX {len(gpx.text)} bytes; preview features OK")

    j2 = run(
        client,
        "near_me",
        {"user_lat": 37.7749, "user_lon": -122.4194, "radius_m": 1500, "distance_min_m": 300, "distance_max_m": 9000},
    )
    assert j2["status"] == "succeeded" and j2["candidates"], j2
    print(f"Mode 2: {len(j2['candidates'])} candidates within radius")

    a = run(client, "anywhere", {"region": "sf", "distance_min_m": 300, "distance_max_m": 9000})["candidates"]
    b = run(client, "anywhere", {"region": "sf", "distance_min_m": 300, "distance_max_m": 9000})["candidates"]
    assert signature(a) == signature(b), "determinism violated"
    print(f"Determinism: identical inputs -> identical {len(a)} candidates")

    print("\nE2E + determinism: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
