"""Engine variant registry.

Variants are registered by decorating their class with ``@register("name")``.
``get_engine()`` returns a fresh instance, so variants must be stateless.
The active default is ``GHOST_ENGINE_VARIANT`` env var (default: ``"v1"``).
"""
from __future__ import annotations

import os
from typing import Protocol

import networkx as nx

from app.api.schemas import Constraints, Mode
from app.engine.search import SearchParams
from app.engine.types import Candidate, CanonicalPolyline

_REGISTRY: dict[str, type] = {}
_DEFAULT_NAME = "v1"


class Engine(Protocol):
    def generate(
        self,
        canonical: CanonicalPolyline,
        mode: Mode,
        constraints: Constraints,
        params: SearchParams,
        graph: nx.Graph,
    ) -> list[Candidate]: ...


def register(name: str):
    """Class decorator: registers the class under *name* in the engine registry."""
    def decorator(cls):
        _REGISTRY[name] = cls
        return cls
    return decorator


def _load_variants() -> None:
    if not _REGISTRY:
        from app.engine.variants import v1_template  # noqa: F401


def get_engine(name: str | None = None) -> Engine:
    """Return a fresh engine instance for *name* (or the configured default)."""
    _load_variants()
    key = name or os.getenv("GHOST_ENGINE_VARIANT", _DEFAULT_NAME)
    if key not in _REGISTRY:
        raise KeyError(f"no engine registered under {key!r}; available: {list(_REGISTRY)}")
    return _REGISTRY[key]()
