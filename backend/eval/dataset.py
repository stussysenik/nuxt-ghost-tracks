"""Fixture loader for the evaluation dataset.

Each fixture is a JSON file with schema::

    {
      "id": str,
      "tier": int,         # 0=primitives, 1=letters, 2=line-art, 3=raster
      "description": str,
      "input": {
        "kind": "strokes" | "svg",
        "strokes": list[list[[x, y]]] | null,
        "path":    str | null              # SVG d-string
      },
      "expected": {"recognizable": bool}
    }
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

DATASET_DIR = Path(__file__).parent / "dataset"


@dataclass
class FixtureInput:
    kind: str
    strokes: list[list[tuple[float, float]]] | None = None
    path: str | None = None
    image_b64: str | None = None


@dataclass
class FixtureExpected:
    recognizable: bool


@dataclass
class Fixture:
    id: str
    tier: int
    description: str
    input: FixtureInput
    expected: FixtureExpected


def load_fixture(path: Path) -> Fixture:
    data = json.loads(path.read_text(encoding="utf-8"))
    inp = data["input"]
    strokes = None
    if inp.get("strokes") is not None:
        strokes = [[(float(x), float(y)) for x, y in stroke] for stroke in inp["strokes"]]
    return Fixture(
        id=data["id"],
        tier=int(data["tier"]),
        description=data.get("description", ""),
        input=FixtureInput(
            kind=inp["kind"],
            strokes=strokes,
            path=inp.get("path"),
            image_b64=inp.get("image_b64"),
        ),
        expected=FixtureExpected(recognizable=bool(data["expected"]["recognizable"])),
    )


def load_all_fixtures(max_tier: int = 2) -> list[Fixture]:
    """Load all committed fixtures up to *max_tier* (inclusive), sorted by tier then id."""
    fixtures: list[Fixture] = []
    for tier_dir in sorted(DATASET_DIR.iterdir()):
        if not tier_dir.is_dir() or not tier_dir.name.startswith("tier"):
            continue
        try:
            tier = int(tier_dir.name[4:])
        except ValueError:
            continue
        if tier > max_tier:
            continue
        for fp in sorted(tier_dir.glob("*.json")):
            fixtures.append(load_fixture(fp))
    return fixtures
