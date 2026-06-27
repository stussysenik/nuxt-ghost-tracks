"""route-generation scoring primitives: Fréchet, overlap, resampling."""
from __future__ import annotations

import networkx as nx

from app.engine.scoring import discrete_frechet, overlap_ratio, resample_geo


def test_frechet_identical_lines_zero():
    line = [(0.0, 0.0), (0.001, 0.0), (0.002, 0.001)]
    assert discrete_frechet(line, line) == 0.0


def test_frechet_grows_with_separation():
    a = [(0.0, 0.0), (0.0, 0.001)]
    near = [(0.00001, 0.0), (0.00001, 0.001)]
    far = [(0.001, 0.0), (0.001, 0.001)]
    assert discrete_frechet(a, near) < discrete_frechet(a, far)


def test_resample_geo_fixed_count():
    line = [(0.0, 0.0), (0.01, 0.0), (0.02, 0.01)]
    out = resample_geo(line, 32)
    assert len(out) == 32
    assert out[0] == line[0]


def test_overlap_zero_for_simple_path():
    g = nx.Graph()
    for i in range(4):
        g.add_node(i, x=float(i), y=0.0)
    for i in range(3):
        g.add_edge(i, i + 1, length=1.0)
    assert overlap_ratio(g, [0, 1, 2, 3]) == 0.0


def test_overlap_detects_backtracking():
    g = nx.Graph()
    for i in range(4):
        g.add_node(i, x=float(i), y=0.0)
    for i in range(3):
        g.add_edge(i, i + 1, length=1.0)
    # out to node 3 and back over the same edges
    ratio = overlap_ratio(g, [0, 1, 2, 3, 2, 1, 0])
    assert ratio > 0.4
