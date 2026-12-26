"""Order 0164's class draw on a made store (`validation/builders/dates_set_0164.py`): the rejected subjects split by
whether the store holds them under one item, the kept drawn from subjects whose every wiki date parses, the store
holds, and is the store's at its precision (10:57), each class its size, a subject once, the spent left out, a set's
kept rows left out with the rejected drawn as before, the salt moving the draw."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
D = pytest.importorskip("dates_set_0164")

DAY = {"wikibase:timePrecision": "11"}


class Store:
    """Each person "P<n>" is the item Q<n>, born and dead on day-precision dates; "Shared" names two items; names
    starting with "Z" are not in the store."""

    def items(self, label):
        if label == "Shared":
            return {"Q901", "Q902"}
        return {f"Q{label[1:]}"} if label.startswith("P") and label[1:].isdigit() else set()

    def truthy(self, qid, pid):
        if pid == 21:
            return [{"value": {"entity": "Q6581097"}}]
        if pid in (569, 570):
            return [{"value": {"typed": ["+1900-05-0%dT00:00:00Z" % (1 if pid == 569 else 2), "xsd:dateTime"]},
                     "value_node": "n", "best": True, "rank": 1}]
        return []

    def names(self, qid):
        return []

    def entity(self, qid):
        return {"nodes": {"n": DAY}}


def count(n=40):
    bad = [{"pid": ("P569", "P570")[k % 2], "subject": f"P{k}", "value": "EdnaTexas", "store": "one"} for k in range(n)]
    bad += [{"pid": "P569", "subject": f"Z{k}", "value": "c. 1836", "store": "none"} for k in range(n)]
    bad += [{"pid": "P569", "subject": "Shared", "value": "Moguer", "store": "several"},
            {"pid": "P571", "subject": "P999", "value": "HistoryOfX", "store": "one"}]
    return {"every non-date": bad}


TRIPLES = ([(f"P{k}", "BORN_ON", "1900-05-01") for k in range(100, 160)]
           + [(f"P{k}", "DIED_ON", "1900-05-02") for k in range(100, 160)]
           + [("P0", "BORN_ON", "1900-05-01"), ("P200", "BORN_ON", "1900-05-01"), ("P200", "BORN_ON", "Date19000501")]
           + [(f"P{k}", "BORN_ON", "1873-02-25") for k in range(300, 340)]      # the worlds disagree on the day
           + [(f"P{k}", "BORN_ON", "1900") for k in range(400, 440)])           # coarser than the store's day


def draw(salt="s", spent=frozenset(), used=None, sizes=(10, 5, 10, 10), out_kept=frozenset()):
    st = Store()
    return D.build(st, st, count(), TRIPLES, salt, set(spent), set() if used is None else used, sizes, out_kept)


def test_the_classes_their_sizes_and_their_truths():
    got = draw()
    by = {}
    for r in got:
        by.setdefault(r["cls"], []).append(r)
    assert {k: len(v) for k, v in by.items()} == {"rejected_store": 10, "rejected_alone": 5, "kept_P569": 10, "kept_P570": 10}
    assert all(r["truth"] and r["truth"]["date"] for c in ("rejected_store", "kept_P569", "kept_P570") for r in by[c])
    assert all(r["truth"] is None and r["qid"] is None and r["subj"].startswith("Z") for r in by["rejected_alone"])
    assert all(r["wiki"] == ["EdnaTexas"] and r["wiki_kind"] == "rejected" for r in by["rejected_store"])
    assert all(r["wiki_kind"] == "kept" and r["pid"] == c.split("_")[1] for c in ("kept_P569", "kept_P570") for r in by[c])
    subjects = [r["subj"] for r in got]
    assert len(subjects) == len(set(subjects))
    kept = {r["subj"] for c in ("kept_P569", "kept_P570") for r in by[c]}
    assert not kept & {"P0", "P200"}                  # a rejected subject, and one with a value that does not parse
    assert all(100 <= int(s[1:]) < 160 for s in kept)  # the store's day each; never a disagreement or a coarser date
    assert "Shared" not in subjects and "P999" not in subjects
    assert {r["wording_class"] for r in got} <= {c for p in D.PIDS for c, _l, _a in D.W.WORDINGS[p]}


def test_the_spent_are_left_out_by_pair_and_by_name():
    first = draw()
    pairs = {(r["qid"], r["pid"]) for r in first if r["qid"]}
    names = {r["subj"] for r in first}
    again = draw(spent=pairs, used=set(names))
    assert not {r["subj"] for r in again} & names
    assert len(again) == len(first)


def test_the_salt_moves_the_draw():
    a, b = draw("one"), draw("two")
    assert [r["subj"] for r in a] != [r["subj"] for r in b]
    assert [r["subj"] for r in draw("one")] == [r["subj"] for r in a]


def test_a_sets_kept_rows_stay_out_and_the_rejected_draw_as_before():
    first = draw("s")
    kept = {r["subj"] for r in first if r["cls"].startswith("kept_")}
    again = draw("s", out_kept=kept)
    assert [r["subj"] for r in again if r["cls"].startswith("rejected_")] == \
        [r["subj"] for r in first if r["cls"].startswith("rejected_")]
    assert not {r["subj"] for r in again if r["cls"].startswith("kept_")} & kept
