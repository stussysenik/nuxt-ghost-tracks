"""Image vectorization: §4 acceptance tests.

Covers:
  - Deterministic vectorization (byte-identical output for identical input)
  - Line-art centerline — thin stroke traced as single centerline, not double edge
  - Multi-component ordering — deterministic stroke order across calls
  - Blank image rejection — EmptyDrawingError on blank/uniform input
  - End-to-end canonical_from_request with kind=image
"""
from __future__ import annotations

import base64
import json
from pathlib import Path

import cv2
import numpy as np
import pytest

from app.drawing.capture import EmptyDrawingError
from app.drawing.image import vectorize_image

TIER3 = Path(__file__).parent.parent / "eval" / "dataset" / "tier3"


def _png_bytes(arr: np.ndarray) -> bytes:
    _, buf = cv2.imencode(".png", arr)
    return buf.tobytes()


def _png_b64(arr: np.ndarray) -> str:
    return base64.b64encode(_png_bytes(arr)).decode()


def _circle_img() -> np.ndarray:
    img = np.full((64, 64), 255, dtype=np.uint8)
    cv2.circle(img, (32, 32), 20, 0, -1)
    return img


def _thin_line_img() -> np.ndarray:
    """3px-tall horizontal band — line-art, triggers skeleton path."""
    img = np.full((64, 64), 255, dtype=np.uint8)
    img[30:33, 8:56] = 0
    return img


def _two_squares_img() -> np.ndarray:
    img = np.full((64, 64), 255, dtype=np.uint8)
    img[5:13, 5:13] = 0    # top-left
    img[45:53, 45:53] = 0  # bottom-right
    return img


# ---------------------------------------------------------------------------
# 4.4-a  Deterministic vectorization — byte-identical
# ---------------------------------------------------------------------------

def test_vectorize_bytes_deterministic():
    data = _png_bytes(_circle_img())
    a = vectorize_image(data)
    b = vectorize_image(data)
    assert len(a) == len(b)
    for sa, sb in zip(a, b):
        assert sa == sb, "stroke points differ between two calls with identical input"


def test_vectorize_b64_deterministic():
    b64 = _png_b64(_circle_img())
    a = vectorize_image(b64)
    b = vectorize_image(b64)
    assert a == b


# ---------------------------------------------------------------------------
# 4.4-b  Line-art centerline — skeleton path, not double-outline
# ---------------------------------------------------------------------------

def test_line_art_uses_skeleton_centerline():
    """A 3px-wide horizontal line should trace to a single-row centerline stroke."""
    strokes = vectorize_image(_png_bytes(_thin_line_img()))
    assert len(strokes) >= 1
    all_y = [pt[1] for stroke in strokes for pt in stroke]
    # Centerline of rows 30-32 (in 64px image, resized to 256 → rows 120-128).
    # After resize, the 3px band maps to ~12px. Skeleton collapses it to centerline.
    # Key assertion: spread in y is much smaller than the original band height.
    y_spread = max(all_y) - min(all_y)
    # Full 3px band at scale 4 would be ~12px wide; skeleton should be ≤ 2px spread.
    assert y_spread <= 3.0, (
        f"Expected centerline (spread ≤ 3px), got y_spread={y_spread:.1f}. "
        "Likely took contour path (double edge) instead of skeleton."
    )


def test_line_art_returns_single_component():
    """A single connected thin stroke should produce exactly one stroke component."""
    strokes = vectorize_image(_png_bytes(_thin_line_img()))
    assert len(strokes) == 1


# ---------------------------------------------------------------------------
# 4.4-c  Multi-component ordering — deterministic
# ---------------------------------------------------------------------------

def test_multicomponent_produces_multiple_strokes():
    strokes = vectorize_image(_png_bytes(_two_squares_img()))
    assert len(strokes) >= 2


def test_multicomponent_ordering_deterministic():
    data = _png_bytes(_two_squares_img())
    a = vectorize_image(data)
    b = vectorize_image(data)
    assert len(a) == len(b)
    for sa, sb in zip(a, b):
        assert sa == sb


def test_multicomponent_order_top_left_first():
    """Top-left component should come before bottom-right component."""
    strokes = vectorize_image(_png_bytes(_two_squares_img()))
    assert len(strokes) >= 2
    # min_y of first stroke ≤ min_y of last stroke (top-left bbox first)
    first_min_y = min(p[1] for p in strokes[0])
    last_min_y = min(p[1] for p in strokes[-1])
    assert first_min_y <= last_min_y


# ---------------------------------------------------------------------------
# 4.4-d  Blank image rejection
# ---------------------------------------------------------------------------

def test_blank_image_raises_empty_drawing_error():
    blank = np.full((64, 64), 255, dtype=np.uint8)
    with pytest.raises(EmptyDrawingError):
        vectorize_image(_png_bytes(blank))


def test_uniform_dark_image_raises_empty_drawing_error():
    dark = np.zeros((64, 64), dtype=np.uint8)
    with pytest.raises(EmptyDrawingError):
        vectorize_image(_png_bytes(dark))


# ---------------------------------------------------------------------------
# End-to-end: canonical_from_request with kind=image
# ---------------------------------------------------------------------------

def test_canonical_from_image_request_shape():
    from app.api.schemas import Constraints, Drawing, DrawingKind, GenerationRequest, Mode
    from app.jobs.service import canonical_from_request

    req = GenerationRequest(
        drawing=Drawing(kind=DrawingKind.image, image_b64=_png_b64(_circle_img())),
        mode=Mode.anywhere,
        constraints=Constraints(),
    )
    N = 64
    canonical = canonical_from_request(req, N)
    assert canonical.shape == (N, 2)
    assert canonical.min() >= 0.0
    assert np.isclose(canonical.max(), 1.0)


def test_canonical_from_image_empty_b64_raises():
    from app.api.schemas import Constraints, Drawing, DrawingKind, GenerationRequest, Mode
    from app.jobs.service import canonical_from_request

    req = GenerationRequest(
        drawing=Drawing(kind=DrawingKind.image, image_b64=None),
        mode=Mode.anywhere,
        constraints=Constraints(),
    )
    with pytest.raises(EmptyDrawingError):
        canonical_from_request(req, 64)


# ---------------------------------------------------------------------------
# Tier-3 fixture round-trip — dataset loader picks up image_b64
# ---------------------------------------------------------------------------

def test_tier3_fixtures_load():
    from eval.dataset import load_all_fixtures

    fixtures = load_all_fixtures(max_tier=3)
    tier3 = [f for f in fixtures if f.tier == 3]
    assert len(tier3) == 4
    ids = {f.id for f in tier3}
    assert ids == {"circle_raster", "line_art_raster", "multicomponent_raster", "blank_raster"}


def test_tier3_image_fixtures_have_b64():
    from eval.dataset import load_all_fixtures

    for f in load_all_fixtures(max_tier=3):
        if f.tier == 3:
            assert f.input.kind == "image"
            assert f.input.image_b64 is not None and len(f.input.image_b64) > 0


def test_tier3_fixture_vectorize_deterministic():
    """Round-trip: load tier-3 fixture, vectorize twice → identical strokes."""
    fixture_path = TIER3 / "circle_raster.json"
    data = json.loads(fixture_path.read_text())
    b64 = data["input"]["image_b64"]
    a = vectorize_image(b64)
    b = vectorize_image(b64)
    assert a == b
