"""GeoJSON map-preview geometry for a candidate.

Returns a FeatureCollection with the snapped route line and the placed target
outline. All coordinates are WGS84 [lon, lat] pairs, renderable directly by
MapLibre/Leaflet without further transformation.
"""
from __future__ import annotations

from app.engine.types import Candidate


def _line_feature(line, role: str) -> dict:
    return {
        "type": "Feature",
        "properties": {"role": role},
        "geometry": {
            "type": "LineString",
            "coordinates": [[round(lon, 7), round(lat, 7)] for lon, lat in line],
        },
    }


def candidate_to_geojson(candidate: Candidate) -> dict:
    return {
        "type": "FeatureCollection",
        "features": [
            _line_feature(candidate.route, "route"),
            _line_feature(candidate.target_outline, "target"),
        ],
    }
