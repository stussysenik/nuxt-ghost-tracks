"""Scoreboard serialization: save / load JSON artifacts."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

BASELINES_DIR = Path(__file__).parent / "baselines"


def save(rows: list, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps([asdict(r) for r in rows], indent=2), encoding="utf-8")


def load_rows(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))
