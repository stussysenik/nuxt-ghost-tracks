"""Public API DTOs — the OpenAPI contract.

These models ARE the contract from which the TypeScript and Swift clients are
generated. They expose only inputs, job status, candidate summaries, and
placements: never graph data, scoring matrices, or algorithm internals.
"""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Mode(str, Enum):
    anywhere = "anywhere"  # Mode 1
    near_me = "near_me"  # Mode 2


class JobStatus(str, Enum):
    pending = "pending"
    running = "running"
    succeeded = "succeeded"
    failed = "failed"


class DrawingKind(str, Enum):
    strokes = "strokes"
    svg = "svg"
    image = "image"


class Point(BaseModel):
    x: float
    y: float


class Drawing(BaseModel):
    kind: DrawingKind
    # Present when kind == strokes: ordered list of strokes, each a point list.
    strokes: list[list[Point]] | None = None
    # Present when kind == svg: an SVG path `d` string.
    path: str | None = None
    # Present when kind == image: base64-encoded raster image (PNG/JPEG).
    image_b64: str | None = None


class Constraints(BaseModel):
    region: str | None = Field(
        default=None, description="Region key for Mode 1 (e.g. a city name)."
    )
    distance_min_m: float | None = None
    distance_max_m: float | None = None
    user_lat: float | None = None
    user_lon: float | None = None
    radius_m: float | None = None


class GenerationRequest(BaseModel):
    drawing: Drawing
    mode: Mode
    constraints: Constraints = Field(default_factory=Constraints)


class Placement(BaseModel):
    center_lat: float
    center_lon: float
    scale_m: float
    rotation_rad: float


class CandidateSummary(BaseModel):
    id: str
    distance_m: float
    shape_error_m: float = Field(description="Discrete Fréchet error; lower is closer.")
    low_fidelity: bool
    placement: Placement


class AcceptedJob(BaseModel):
    """Returned immediately by POST /generations."""

    id: str
    status: JobStatus


class GenerationJob(BaseModel):
    id: str
    mode: Mode
    status: JobStatus
    reason: str | None = None
    candidates: list[CandidateSummary] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    detail: str
