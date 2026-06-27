"""Drawing capture: raw input -> canonical, resampled, scale-normalized polyline.

This is the deterministic front door to generation. Given identical input and
identical parameters the output is byte-for-byte identical (the determinism
requirement of the ``drawing-capture`` capability).
"""
from __future__ import annotations

import numpy as np
from svg.path import parse_path

from app.engine.types import CanonicalPolyline

# Points closer than this (in raw input units) are treated as duplicates and
# collapsed, so zero-length segments never poison arc-length resampling.
_EPS = 1e-9


class EmptyDrawingError(ValueError):
    """Raised when input contains no drawable geometry."""


def points_from_strokes(strokes: list[list[tuple[float, float]]]) -> np.ndarray:
    """Flatten an ordered list of strokes into a single raw point array."""
    pts: list[tuple[float, float]] = []
    for stroke in strokes:
        for x, y in stroke:
            pts.append((float(x), float(y)))
    return _dedupe(np.asarray(pts, dtype=np.float64).reshape(-1, 2))


def points_from_svg_path(d: str, samples_per_segment: int = 24) -> np.ndarray:
    """Parse an SVG path ``d`` string into a raw point array.

    Curves are flattened by uniform parameter sampling; ``samples_per_segment``
    is fixed so the result is deterministic.
    """
    path = parse_path(d)
    pts: list[tuple[float, float]] = []
    for seg in path:
        for i in range(samples_per_segment + 1):
            t = i / samples_per_segment
            p = seg.point(t)
            pts.append((p.real, p.imag))
    return _dedupe(np.asarray(pts, dtype=np.float64).reshape(-1, 2))


def _dedupe(pts: np.ndarray) -> np.ndarray:
    if pts.size == 0:
        return pts.reshape(0, 2)
    keep = [pts[0]]
    for p in pts[1:]:
        if np.hypot(*(p - keep[-1])) > _EPS:
            keep.append(p)
    return np.asarray(keep, dtype=np.float64)


def _arc_length_resample(pts: np.ndarray, n: int) -> np.ndarray:
    """Resample a polyline to exactly ``n`` points at equal arc-length spacing."""
    seg = np.diff(pts, axis=0)
    seg_len = np.hypot(seg[:, 0], seg[:, 1])
    cum = np.concatenate([[0.0], np.cumsum(seg_len)])
    total = cum[-1]
    if total <= _EPS:
        raise EmptyDrawingError("drawing has zero total length")
    targets = np.linspace(0.0, total, n)
    x = np.interp(targets, cum, pts[:, 0])
    y = np.interp(targets, cum, pts[:, 1])
    return np.column_stack([x, y])


def normalize(raw: np.ndarray, resample_count: int) -> CanonicalPolyline:
    """Resample to N points and scale-normalize into a unit bounding box.

    Aspect ratio is preserved (the longer axis maps to [0, 1]); translation and
    uniform scale are removed, giving scale/translation invariance.
    """
    if raw is None or raw.size == 0 or raw.shape[0] < 2:
        raise EmptyDrawingError("drawing has no drawable geometry")
    resampled = _arc_length_resample(raw, resample_count)
    mins = resampled.min(axis=0)
    shifted = resampled - mins
    extent = shifted.max(axis=0)
    span = float(extent.max())
    if span <= _EPS:
        raise EmptyDrawingError("drawing collapses to a single point")
    return np.round(shifted / span, 9)


def canonicalize_strokes(
    strokes: list[list[tuple[float, float]]], resample_count: int
) -> CanonicalPolyline:
    return normalize(points_from_strokes(strokes), resample_count)


def canonicalize_svg_path(d: str, resample_count: int) -> CanonicalPolyline:
    if not d or not d.strip():
        raise EmptyDrawingError("empty SVG path")
    return normalize(points_from_svg_path(d), resample_count)
