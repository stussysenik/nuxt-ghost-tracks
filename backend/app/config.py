"""Application settings.

All generation tunables live here so that a request can pin them and identical
inputs yield identical candidates (determinism is part of the contract).
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="GHOST_", env_file=".env", extra="ignore")

    # --- Persistence ---------------------------------------------------------
    # When unset, the API uses an in-process job store (dev/test). In production
    # set GHOST_DATABASE_URL to the Postgres/PostGIS instance from docker-compose.
    database_url: str | None = None

    # --- Region graph cache --------------------------------------------------
    region_cache_dir: Path = Field(default=Path(".cache/regions"))
    region_cache_size: int = 4  # LRU: max regions held in memory at once

    # --- Drawing normalization ----------------------------------------------
    resample_count: int = 64  # N points on the canonical polyline

    # --- Placement search grid ----------------------------------------------
    # Mode 1 sweeps these. Pinned here (and overridable per request) so the
    # search is fully deterministic.
    search_scales_m: tuple[float, ...] = (800.0, 1200.0, 1800.0, 2600.0)
    search_rotations: int = 8  # evenly spaced rotations over [0, 2pi)
    search_centers: int = 24  # candidate placement centers sampled per region
    top_k: int = 5  # candidates returned per generation

    # --- Runnability ---------------------------------------------------------
    # Default target total-distance band, in meters. A candidate outside the
    # band is excluded.
    distance_band_min_m: float = 2000.0
    distance_band_max_m: float = 12000.0
    # Penalty weights (added to the Fréchet shape error, in meters) used only
    # for ranking, never for hard exclusion.
    overlap_penalty_m: float = 1500.0

    # --- CORS ----------------------------------------------------------------
    # The browser client is served from a different origin (the Nuxt dev server
    # or the static PWA host) than the API, so the engine must opt it in. The
    # default allows any localhost port for local dev; set
    # GHOST_CORS_ALLOW_ORIGIN_REGEX to the deployed web origin in production.
    cors_allow_origin_regex: str = r"https?://(localhost|127\.0\.0\.1)(:\d+)?"

    # --- Mode 2 --------------------------------------------------------------
    near_me_radius_m: float = 3000.0
    # Above this Fréchet error (meters) a Mode 2 best match is flagged low fidelity.
    low_fidelity_threshold_m: float = 250.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
