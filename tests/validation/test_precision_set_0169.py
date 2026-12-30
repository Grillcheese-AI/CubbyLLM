"""validation/builders/precision_set_0169.py (order 0169's sets): the pool's rows from the store's dump, and Cowork's
draw rule (07:10): the store's date and the live item's agree at the store's precision."""
from __future__ import annotations

import collections
import pathlib
import sys

import pytest

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[2] / "validation" / "builders")]
import precision_set_0169 as B  # noqa: E402

GREG = "wd:Q1985727"


def entity(times, kinds=("Q5",), wiki=("en", "fr")):
    return {"id": "Q900", "kinds": list(kinds), "wiki": list(wiki), "times": times,
            "names": [["en", 0, "Made Person"], ["fr", 0, "Personne Faite"], ["mul", 0, "Made Person"]]}


def test_the_pool_keeps_a_human_with_one_value_and_its_class():
    c = collections.Counter()
    rows = B.rows_of(entity([[569, "1101-01-01T00:00:00Z", 7, GREG], [570, "1150-01-01T00:00:00Z", 9, GREG],
                             [570, "1151-01-01T00:00:00Z", 9, GREG]]), c)
    assert [(r["pid"], r["class"], r["en"], r["fr"]) for r in rows] == [("P569", "century", "Made Person", "Personne Faite")]
    assert c["P570 several values, left out"] == 1


@pytest.mark.parametrize("e", [entity([[569, "1101-01-01T00:00:00Z", 7, GREG]], kinds=("Q215627",)),
                               entity([[569, "1101-01-01T00:00:00Z", 7, GREG]], wiki=())])
def test_the_pool_leaves_out_a_non_human_or_an_entity_with_no_page(e):
    assert B.rows_of(e, collections.Counter()) == []


def claims(*vals, rank="normal"):
    return {"P569": [{"rank": rank, "mainsnak": {"datavalue": {"value": {"time": t, "precision": p}}}} for t, p in vals]}


@pytest.mark.parametrize("live,held,agrees", [
    (claims(("+1101-00-00T00:00:00Z", 7)), {"time": "1101-01-01T00:00:00Z", "precision": 7}, True),
    (claims(("+1108-00-00T00:00:00Z", 9)), {"time": "1101-01-01T00:00:00Z", "precision": 7}, False),  # finer, inside:
    # the store's staleness, not kept (Cowork, 08:40)
    (claims(("+1108-00-00T00:00:00Z", 9), ("+1101-00-00T00:00:00Z", 7)), {"time": "1101-01-01T00:00:00Z",
                                                                         "precision": 7}, True),
    (claims(("+1250-00-00T00:00:00Z", 9)), {"time": "1101-01-01T00:00:00Z", "precision": 7}, False),
    (claims(("+1994-01-02T00:00:00Z", 11)), {"time": "1994-01-01T00:00:00Z", "precision": 9}, False),
    (claims(("+1994-00-00T00:00:00Z", 9)), {"time": "1994-03-05T00:00:00Z", "precision": 11}, False),  # live coarser
    (claims(("-0272-00-00T00:00:00Z", 9)), {"time": "-0271-01-01T00:00:00Z", "precision": 9}, True),   # 272 BC
    (claims(("-0271-00-00T00:00:00Z", 9)), {"time": "-0271-01-01T00:00:00Z", "precision": 9}, False),
    (claims(("-0200-00-00T00:00:00Z", 7)), {"time": "-0200-01-01T00:00:00Z", "precision": 7}, True),   # a century: as is
    (claims(("+1101-00-00T00:00:00Z", 7), rank="deprecated"), {"time": "1101-01-01T00:00:00Z", "precision": 7}, False),
])
def test_cowork_s_draw_rule_the_live_item_agrees_at_the_stores_precision(live, held, agrees):
    assert B.live_agrees(live, "P569", held)[0] is agrees
