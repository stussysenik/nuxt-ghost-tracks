"""route-export: GPX well-formedness, GeoJSON completeness."""
from __future__ import annotations

import xml.etree.ElementTree as ET

import gpxpy

from app.engine.types import Candidate, Placement
from app.export.geojson import candidate_to_geojson
from app.export.gpx import route_to_gpx

ROUTE = [(-122.42, 37.77), (-122.419, 37.771), (-122.418, 37.7705)]
TARGET = [(-122.4205, 37.7695), (-122.4185, 37.7715)]


def _candidate():
    return Candidate(
        placement=Placement(37.77, -122.42, 800.0, 0.0),
        route=ROUTE,
        target_outline=TARGET,
        distance_m=1234.0,
        frechet_m=42.0,
        overlap_ratio=0.0,
        score=42.0,
    )


def test_gpx_is_well_formed_and_ordered():
    xml = route_to_gpx(ROUTE)
    ET.fromstring(xml)  # parses => well-formed XML
    parsed = gpxpy.parse(xml)
    pts = parsed.tracks[0].segments[0].points
    assert len(pts) == len(ROUTE)
    for (lon, lat), p in zip(ROUTE, pts):
        assert abs(p.longitude - lon) < 1e-9
        assert abs(p.latitude - lat) < 1e-9


def test_geojson_coordinate_complete_wgs84():
    fc = candidate_to_geojson(_candidate())
    assert fc["type"] == "FeatureCollection"
    roles = {f["properties"]["role"] for f in fc["features"]}
    assert roles == {"route", "target"}
    for feature in fc["features"]:
        for lon, lat in feature["geometry"]["coordinates"]:
            assert -180.0 <= lon <= 180.0
            assert -90.0 <= lat <= 90.0
