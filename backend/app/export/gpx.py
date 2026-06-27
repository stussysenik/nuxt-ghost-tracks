"""GPX export for a candidate route.

Emits a standards-compliant GPX 1.1 document with a single track whose points
trace the road-snapped route in order, suitable for import into running apps.
"""
from __future__ import annotations

import gpxpy
import gpxpy.gpx

from app.engine.types import GeoLine


def route_to_gpx(route: GeoLine, name: str = "Ghost Track") -> str:
    gpx = gpxpy.gpx.GPX()
    gpx.creator = "Ghost Tracks"
    track = gpxpy.gpx.GPXTrack(name=name)
    gpx.tracks.append(track)
    segment = gpxpy.gpx.GPXTrackSegment()
    track.segments.append(segment)
    for lon, lat in route:
        segment.points.append(gpxpy.gpx.GPXTrackPoint(latitude=lat, longitude=lon))
    return gpx.to_xml()
