"""Regression: V1 baseline captures the known candidate-diversity degeneracy.

These tests read the committed baseline artifact and assert that the recorded
numbers expose the degeneracy we shipped (candidates too similar). A future
variant must beat these numbers to earn promotion to default.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from eval.scoreboard import BASELINES_DIR

BASELINE = BASELINES_DIR / "v1_baseline.json"


def _load_baseline() -> dict[str, dict]:
    if not BASELINE.exists():
        pytest.skip("baseline artifact not committed yet")
    rows = json.loads(BASELINE.read_text(encoding="utf-8"))
    return {r["fixture_id"]: r for r in rows}


def test_v1_baseline_exists():
    assert BASELINE.exists(), "v1_baseline.json must be committed alongside the harness"


def test_v1_square_jaccard_reveals_degeneracy():
    """V1 on the closed-square fixture: ≥40% of route nodes shared across candidates.

    This is the quantitative capture of the shipped bug: snap-then-shortest-path
    collapses top-K into routes that heavily overlap. The threshold (0.4) is
    deliberately conservative — the recorded value is 0.60, so there is plenty
    of margin. A future engine variant must push Jaccard *below* baseline.
    """
    baseline = _load_baseline()
    assert "square" in baseline, "square fixture must be in baseline"
    row = baseline["square"]
    assert row["diversity_jaccard"] >= 0.4, (
        f"Expected V1 Jaccard ≥ 0.4 on square (got {row['diversity_jaccard']:.3f}). "
        "If V1 was genuinely fixed, update the baseline and this threshold."
    )
    assert row["diversity_score"] < 0.6, (
        f"Expected V1 diversity_score < 0.6 on square (got {row['diversity_score']:.3f})"
    )


def test_v1_baseline_all_fixtures_have_candidates():
    baseline = _load_baseline()
    for fid, row in baseline.items():
        assert row["candidate_count"] > 0, f"V1 produced no candidates for fixture {fid!r}"


def test_v1_baseline_covers_all_tiers():
    baseline = _load_baseline()
    tiers = {row["tier"] for row in baseline.values()}
    assert 0 in tiers and 1 in tiers and 2 in tiers, (
        f"Baseline must cover all tiers 0-2, got: {tiers}"
    )
