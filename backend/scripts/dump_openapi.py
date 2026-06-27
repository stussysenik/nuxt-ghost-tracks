"""Write the OpenAPI schema to backend/openapi.json (deterministic, sorted).

The committed openapi.json is the single source of truth for client codegen.
Run after changing any DTO, and in CI to detect drift.
"""
from __future__ import annotations

import json
from pathlib import Path

from app.main import create_app

OUT = Path(__file__).resolve().parent.parent / "openapi.json"


def main() -> None:
    schema = create_app(graph_provider=lambda req: None).openapi()
    OUT.write_text(json.dumps(schema, indent=2, sort_keys=True) + "\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
