"""drawing-capture: parsing, resampling, normalization, determinism."""
from __future__ import annotations

import numpy as np
import pytest

from app.drawing.capture import (
    EmptyDrawingError,
    canonicalize_strokes,
    canonicalize_svg_path,
    normalize,
    points_from_strokes,
    points_from_svg_path,
)

N = 64


def test_strokes_parsed_to_points(heart_strokes):
    pts = points_from_strokes(heart_strokes)
    assert pts.ndim == 2 and pts.shape[1] == 2
    assert len(pts) >= 2


def test_svg_path_parsed_to_points(square_svg):
    pts = points_from_svg_path(square_svg)
    assert len(pts) >= 4


def test_empty_strokes_rejected():
    with pytest.raises(EmptyDrawingError):
        canonicalize_strokes([[]], N)


def test_empty_svg_rejected():
    with pytest.raises(EmptyDrawingError):
        canonicalize_svg_path("", N)


def test_single_point_rejected():
    with pytest.raises(EmptyDrawingError):
        canonicalize_strokes([[(5, 5), (5, 5)]], N)


def test_resampled_to_fixed_count(heart_strokes):
    canon = canonicalize_strokes(heart_strokes, N)
    assert canon.shape == (N, 2)


def test_unit_bbox_normalization(heart_strokes):
    canon = canonicalize_strokes(heart_strokes, N)
    assert canon.min() >= 0.0
    # longer axis maps to exactly 1.0
    assert np.isclose(canon.max(), 1.0)


def test_scale_and_translation_invariance():
    base = [[(0, 0), (0, 2), (1, 3), (2, 2), (2, 0)]]
    moved_scaled = [[(10 + 5 * x, -7 + 5 * y) for x, y in base[0]]]
    a = canonicalize_strokes(base, N)
    b = canonicalize_strokes(moved_scaled, N)
    assert np.allclose(a, b, atol=1e-7)


def test_determinism_byte_equality(heart_strokes):
    a = canonicalize_strokes(heart_strokes, N)
    b = canonicalize_strokes(heart_strokes, N)
    assert a.tobytes() == b.tobytes()


def test_equal_arc_length_spacing():
    # On a straight segment, equal arc-length spacing == equal Euclidean spacing.
    line = np.array([[0, 0], [10, 5]], dtype=float)
    canon = normalize(line, N)
    seg = np.linalg.norm(np.diff(canon, axis=0), axis=1)
    assert np.allclose(seg, seg[0], atol=1e-6)
