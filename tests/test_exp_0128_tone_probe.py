"""Pins for order 0128's read: its rows are 0113's (the refit's 26,421 single-label comments with neutral capped at a
ninth, the held fifth of 8,682, draw 2's 1,000 none of draw 1's), and the order puts draw 2 first."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "validation"))
exp = pytest.importorskip("exp_0128_tone_probe")


def test_rows_are_0113s():
    try:
        p = exp.plan()
    except (FileNotFoundError, OSError, ImportError) as e:
        pytest.skip(f"GoEmotions is not on this machine: {e}")
    assert len(p["fit"]) == 26421 and len(p["held"]) == 8682 and len(p["draw2"]) == 1000
    assert p["order"][:1000] == [f"test:{i}" for i in p["draw2"]]
    assert len(p["order"]) == len(set(p["order"]))
