"""Image vectorization: raster image → canonical stroke list.

Two vectorization paths:
  - Thin line-art / handwriting  → Zhang–Suen skeletonization → centerline tracing
  - Filled / edged shapes        → Canny edge detection       → contour tracing

Both paths produce an ordered list of strokes in a deterministic pixel ordering,
feeding directly into points_from_strokes / normalize.
"""
from __future__ import annotations

import base64

import cv2
import numpy as np
from skimage.morphology import skeletonize

from app.drawing.capture import EmptyDrawingError

# Longer image dimension is resized to this before vectorizing.
# Keeps pixel coords in a stable range regardless of input resolution.
_TARGET_SIZE = 256

# Stroke width (mean_stroke_width = 2·area/perimeter) below this fraction of the
# image's longer dimension is treated as line-art (skeletonize), otherwise contour.
_LINE_ART_WIDTH_FRACTION = 0.06


def _decode(data: bytes | str) -> np.ndarray:
    if isinstance(data, str):
        data = base64.b64decode(data)
    buf = np.frombuffer(data, dtype=np.uint8)
    img = cv2.imdecode(buf, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise EmptyDrawingError("could not decode image")
    return img


def _resize(gray: np.ndarray) -> np.ndarray:
    h, w = gray.shape
    longest = max(h, w)
    if longest == 0:
        raise EmptyDrawingError("image has zero size")
    if longest == _TARGET_SIZE:
        return gray
    scale = _TARGET_SIZE / longest
    new_w = max(1, int(round(w * scale)))
    new_h = max(1, int(round(h * scale)))
    return cv2.resize(gray, (new_w, new_h), interpolation=cv2.INTER_AREA)


def _binarize(gray: np.ndarray) -> np.ndarray:
    """Otsu binarize; foreground (marks) → 255, background → 0."""
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    _, binary = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    # Ensure the minority class is always foreground (handles inverted images).
    if np.count_nonzero(binary) > binary.size // 2:
        binary = cv2.bitwise_not(binary)
    return binary


def _is_line_art(binary: np.ndarray) -> bool:
    """True when the foreground consists of thin strokes (line-art / handwriting).

    Uses the mean stroke-width estimator: w ≈ 2·area / perimeter.  A stroke width
    below _LINE_ART_WIDTH_FRACTION × max(image dimension) signals line-art.
    """
    fg = int(np.count_nonzero(binary))
    if fg == 0:
        return False
    edges = cv2.Canny(binary, 50, 150)
    perimeter = int(np.count_nonzero(edges))
    if perimeter == 0:
        return False
    mean_width = 2.0 * fg / perimeter
    threshold = max(binary.shape) * _LINE_ART_WIDTH_FRACTION
    return mean_width < threshold


def _order_pixels(pixels: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Order a set of 8-connected skeleton pixels into a single DFS traversal.

    Start from the topmost-leftmost degree-1 endpoint (or any pixel for cycles).
    Neighbors are visited in (row, col) sort order so the traversal is deterministic.
    """
    if len(pixels) <= 1:
        return list(pixels)

    pixel_set = set(pixels)
    adj: dict[tuple[int, int], list[tuple[int, int]]] = {p: [] for p in pixels}
    for r, c in pixels:
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nb = (r + dr, c + dc)
                if nb in pixel_set:
                    adj[(r, c)].append(nb)

    endpoints = [p for p, nbrs in adj.items() if len(nbrs) == 1]
    start = min(endpoints if endpoints else pixels)

    visited: set[tuple[int, int]] = set()
    path: list[tuple[int, int]] = []
    stack: list[tuple[tuple[int, int], list[tuple[int, int]], int]] = [
        (start, sorted(adj[start]), 0)
    ]
    visited.add(start)
    path.append(start)

    while stack:
        p, nbrs, idx = stack[-1]
        if idx >= len(nbrs):
            stack.pop()
            continue
        stack[-1] = (p, nbrs, idx + 1)
        nb = nbrs[idx]
        if nb not in visited:
            visited.add(nb)
            path.append(nb)
            stack.append((nb, sorted(adj[nb]), 0))

    return path


def _trace_skeleton(binary: np.ndarray) -> list[list[tuple[float, float]]]:
    skel = skeletonize(binary > 0).astype(np.uint8) * 255
    n_labels, labels = cv2.connectedComponents(skel, connectivity=8)
    if n_labels <= 1:
        return []
    strokes: list[list[tuple[float, float]]] = []
    for label in range(1, n_labels):
        ys, xs = np.where(labels == label)
        pixels = sorted(zip(ys.tolist(), xs.tolist()))
        ordered = _order_pixels(pixels)
        strokes.append([(float(c), float(r)) for r, c in ordered])
    strokes.sort(key=lambda s: (min(p[1] for p in s), min(p[0] for p in s)))
    return strokes


def _trace_contours(binary: np.ndarray) -> list[list[tuple[float, float]]]:
    edges = cv2.Canny(binary, 50, 150)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not contours:
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not contours:
        return []
    strokes: list[list[tuple[float, float]]] = []
    for cnt in contours:
        pts = cnt.reshape(-1, 2)
        strokes.append([(float(x), float(y)) for x, y in pts])
    strokes.sort(key=lambda s: (min(p[1] for p in s), min(p[0] for p in s)))
    return strokes


def vectorize_image(data: bytes | str) -> list[list[tuple[float, float]]]:
    """Decode and vectorize a raster image into an ordered list of strokes.

    Returns strokes in the same ``list[list[(x, y)]]`` format as the ``strokes``
    drawing input.  Raises ``EmptyDrawingError`` when no drawable geometry is found.
    """
    gray = _decode(data)
    gray = _resize(gray)
    binary = _binarize(gray)

    if int(np.count_nonzero(binary)) == 0:
        raise EmptyDrawingError("image contains no discernible geometry (blank or uniform)")

    strokes = _trace_skeleton(binary) if _is_line_art(binary) else _trace_contours(binary)

    if not strokes:
        raise EmptyDrawingError("image contains no discernible geometry (blank or uniform)")

    return strokes
