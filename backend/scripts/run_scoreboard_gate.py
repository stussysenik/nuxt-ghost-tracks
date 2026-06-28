"""CI gate: the current default engine must not regress vs. the committed baseline.

Exits 0 on pass, 1 on regression. Skips gracefully if no baseline is committed.

Tolerances (defaults, override via env vars):
  GATE_FIDELITY_TOLERANCE_M   — maximum allowed fidelity regression in meters (default 100)
  GATE_DIVERSITY_TOLERANCE    — maximum allowed diversity_score drop (default 0.05)
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

# Make both ``app`` (installed) and ``eval`` (same dir) importable
sys.path.insert(0, str(Path(__file__).parent.parent))

from eval.runner import run_scoreboard
from eval.scoreboard import BASELINES_DIR

BASELINE_PATH = BASELINES_DIR / "v1_baseline.json"

FIDELITY_TOLERANCE = float(os.getenv("GATE_FIDELITY_TOLERANCE_M", "100"))
DIVERSITY_TOLERANCE = float(os.getenv("GATE_DIVERSITY_TOLERANCE", "0.05"))


def main() -> int:
    if not BASELINE_PATH.exists():
        print(f"WARN: baseline not found at {BASELINE_PATH}; skipping gate")
        return 0

    baseline: dict[str, dict] = {
        r["fixture_id"]: r
        for r in json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    }

    print("Running scoreboard for current default engine …")
    current: dict[str, object] = {}
    for row in run_scoreboard(max_tier=2):
        from dataclasses import asdict
        current[row.fixture_id] = asdict(row)

    failures: list[str] = []
    for fid, cur in current.items():
        if fid not in baseline:
            continue
        b = baseline[fid]
        if cur["fidelity_m"] > b["fidelity_m"] + FIDELITY_TOLERANCE:
            failures.append(
                f"  {fid}: fidelity {b['fidelity_m']:.1f}→{cur['fidelity_m']:.1f}m "
                f"(tolerance {FIDELITY_TOLERANCE}m)"
            )
        if cur["diversity_score"] < b["diversity_score"] - DIVERSITY_TOLERANCE:
            failures.append(
                f"  {fid}: diversity {b['diversity_score']:.3f}→{cur['diversity_score']:.3f} "
                f"(tolerance {DIVERSITY_TOLERANCE})"
            )

    if failures:
        print("SCOREBOARD REGRESSION DETECTED:")
        for f in failures:
            print(f)
        return 1

    print(f"Gate passed: {len(current)} fixtures checked (no regression vs. baseline)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
